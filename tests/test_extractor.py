"""Basic tests for PDFExtractor."""

import pytest
from dd_extract.pdf import PDFExtractor


def test_init_defaults():
    ext = PDFExtractor()
    assert ext.engine == "pypdf"
    assert ext.max_chars == 12_000


def test_init_docling():
    ext = PDFExtractor(engine="docling", max_chars=5000)
    assert ext.engine == "docling"
    assert ext.max_chars == 5000


def test_invalid_engine():
    with pytest.raises(ValueError, match="Unknown engine"):
        PDFExtractor(engine="invalid")


def test_repr():
    ext = PDFExtractor(engine="pypdf", max_chars=8000)
    assert repr(ext) == "PDFExtractor(engine='pypdf', max_chars=8000)"


# ---- extraction itself, on a PDF made here ----------------------------------------------------------------------------------------------

def _pdf(tmp_path, pages=("first page text", "second page text")):
    pymupdf = pytest.importorskip("pymupdf", reason="needs PyMuPDF to make a test PDF (pip install 'dd-extract[chapters]')")
    doc = pymupdf.open()
    for text in pages:
        doc.new_page().insert_text((72, 72), text)
    path = tmp_path / "t.pdf"
    doc.save(str(path))
    return path


def test_from_file_and_from_bytes_return_the_text(tmp_path):
    path = _pdf(tmp_path)
    ext = PDFExtractor()
    assert "first page text" in ext.from_file(path) and "second page text" in ext.from_file(path)
    assert "first page text" in ext.from_bytes(path.read_bytes())


def test_output_is_cut_to_max_chars(tmp_path):
    path = _pdf(tmp_path, pages=("a" * 200, "b" * 200))
    assert len(PDFExtractor(max_chars=50).from_file(path)) == 50


def test_docling_falls_back_to_pypdf_when_it_is_not_installed(tmp_path):
    from unittest.mock import patch
    path = _pdf(tmp_path)
    with patch.dict("sys.modules", {"docling": None, "docling.document_converter": None}):
        assert "first page text" in PDFExtractor(engine="docling").from_file(path)


def test_from_url_downloads_and_extracts_and_raises_on_an_http_error(tmp_path):
    from unittest.mock import MagicMock, patch
    import httpx
    path = _pdf(tmp_path)
    ok = MagicMock(content=path.read_bytes())
    with patch("dd_extract.pdf.httpx.get", return_value=ok) as get:
        assert "first page text" in PDFExtractor().from_url("https://example.org/a.pdf")
        assert get.call_args.kwargs["follow_redirects"] is True
    bad = MagicMock()
    bad.raise_for_status.side_effect = httpx.HTTPStatusError("404", request=MagicMock(), response=MagicMock())
    with patch("dd_extract.pdf.httpx.get", return_value=bad):
        with pytest.raises(httpx.HTTPStatusError):
            PDFExtractor().from_url("https://example.org/missing.pdf")


def test_cli_reports_a_missing_file(tmp_path):
    from click.testing import CliRunner
    from dd_extract.cli import main
    r = CliRunner().invoke(main, [str(tmp_path / "nope.pdf")])
    assert r.exit_code == 1 and "file not found" in r.output

"""dd_extract.chapters: a PDF textbook's chapters and sections, on a PDF made here."""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

pymupdf = pytest.importorskip("pymupdf", reason="needs PyMuPDF (pip install 'dd-extract[chapters]')")

from dd_extract import extract_chapter, list_chapters  # noqa: E402
from dd_extract.cli import main  # noqa: E402


def make_pdf(path: Path) -> Path:
    doc = pymupdf.open()
    pages = ["Chapter 1 Basics\nA quantity is something measured.", "7\nRates compare two quantities.",
             "Chapter 2 More\nSpeed is a rate.\nAccess for free at openstax.org"]
    for text in pages:
        doc.new_page().insert_text((72, 72), text)
    doc.set_toc([[1, "Preface", 1], [1, "Chapter 1 Basics", 1], [2, "1.1 Quantities", 1], [2, "1.2 Rates", 2], [2, "Glossary", 2],
                 [1, "Chapter 2 More", 3], [2, "2.1 Speed", 3]])
    doc.save(str(path))
    return path


def test_chapters_sections_and_cleaning(tmp_path):
    pdf = make_pdf(tmp_path / "book.pdf")
    assert [(n, t) for n, t, _ in list_chapters(pdf)] == [(1, "Chapter 1 Basics"), (2, "Chapter 2 More")]
    c = extract_chapter(pdf, 1, attribution="test").to_dict()
    assert c["chapter_title"] == "Chapter 1 Basics" and c["source_attribution"] == "test"
    assert [(x["section_id"], x["page_start"], x["page_end"]) for x in c["chunks"]] == [("ch01_s1_1", 1, 1), ("ch01_s1_2", 2, 2)]
    assert "7" not in c["chunks"][1]["text"].split() and "Rates compare" in c["chunks"][1]["text"]        # page number dropped
    two = extract_chapter(pdf, 2).to_dict()
    assert "Access for free" not in two["chunks"][0]["text"]
    assert two["source_attribution"] == "Extracted from: Book."                                            # no licence claim by default
    with pytest.raises(ValueError, match="Chapter 9 not found"):
        extract_chapter(pdf, 9)


def test_progress_goes_to_the_log_callable(tmp_path):
    lines: list[str] = []
    extract_chapter(make_pdf(tmp_path / "b.pdf"), 1, log=lines.append)
    assert any("Reading b.pdf chapter 1" in l for l in lines)


def test_cli_lists_and_extracts_and_the_old_form_still_works(tmp_path):
    pdf = make_pdf(tmp_path / "book.pdf")
    r = CliRunner()
    assert "Chapter 2 More" in r.invoke(main, ["chapters", str(pdf)]).output
    out = tmp_path / "sub" / "chunks.yaml"
    assert r.invoke(main, ["chapter", str(pdf), "-n", "2", "-o", str(out)]).exit_code == 0
    assert yaml.safe_load(out.read_text())["chunks"][0]["section_id"] == "ch02_s2_1"
    assert r.invoke(main, ["chapter", str(pdf), "-n", "9"]).exit_code == 1
    old = r.invoke(main, [str(pdf)])                       # `dd-extract book.pdf`: plain text, as before
    assert old.exit_code == 0 and "A quantity is something measured" in old.output

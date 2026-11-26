"""dd-extract CLI: extract text from PDFs, or list and extract the chapters of a PDF textbook.

    dd-extract paper.pdf [--engine docling]          text (the original form; `dd-extract text paper.pdf` is the same)
    dd-extract chapters book.pdf                     list the chapters by the PDF's bookmarks
    dd-extract chapter book.pdf -n 3 -o chunks.yaml  one chapter, one chunk per section (needs dd-extract[chapters])
"""

from __future__ import annotations

import sys
from pathlib import Path

import click

from dd_extract.pdf import PDFExtractor


class _DefaultToText(click.Group):
    """`dd-extract paper.pdf` keeps working: anything that is not a subcommand name is the `text` command's arguments."""

    def parse_args(self, ctx, args):
        if args and args[0] not in self.commands and args[0] not in ("-h", "--help"):
            args = ["text", *args]
        return super().parse_args(ctx, args)


@click.group(cls=_DefaultToText, context_settings={"help_option_names": ["-h", "--help"]})
def main() -> None:
    """Extract text from PDFs, or the chapters of a PDF textbook."""


@main.command("text")
@click.argument("source")
@click.option(
    "--engine",
    type=click.Choice(["pypdf", "docling"]),
    default="pypdf",
    show_default=True,
    help="Extraction engine.",
)
@click.option(
    "--max-chars",
    default=12_000,
    type=int,
    show_default=True,
    help="Truncate output to N characters.",
)
@click.option(
    "--out",
    default="",
    help="Output file (default: stdout).",
)
def text_cmd(source: str, engine: str, max_chars: int, out: str) -> None:
    """Extract text from a PDF file or URL.

    SOURCE is a local file path or an http(s) URL to a PDF.

    \b
    Examples:
      dd-extract paper.pdf
      dd-extract paper.pdf --engine docling --max-chars 24000
      dd-extract https://arxiv.org/pdf/2312.12345 --out paper.md
      dd-extract paper.pdf --out paper.md
    """
    extractor = PDFExtractor(engine=engine, max_chars=max_chars)

    if source.startswith("http://") or source.startswith("https://"):
        click.echo(f"Downloading {source} ...", err=True)
        text = extractor.from_url(source)
    else:
        path = Path(source)
        if not path.exists():
            click.echo(f"Error: file not found: {source}", err=True)
            sys.exit(1)
        text = extractor.from_file(path)

    click.echo(f"Extracted {len(text):,} characters ({engine})", err=True)

    if out:
        Path(out).write_text(text, encoding="utf-8")
        click.echo(f"Written to {out}", err=True)
    else:
        click.echo(text)


@main.command("chapters")
@click.argument("pdf")
def chapters_cmd(pdf: str) -> None:
    """List the chapters of a PDF textbook, by its bookmarks (number, first page, title)."""
    from dd_extract.chapters import list_chapters

    try:
        for num, title, page in list_chapters(pdf):
            click.echo(f"{num:3d}  p.{page:<5d} {title}")
    except ImportError as e:
        raise click.ClickException(str(e))


@main.command("chapter")
@click.argument("pdf")
@click.option("-n", "--number", type=int, required=True, help="Chapter number, as `dd-extract chapters` shows it.")
@click.option("-o", "--out", default="", help="Write the chunks as YAML to this file (default: print it).")
@click.option("--attribution", default=None, help="Source attribution to record (default: the source file's name only).")
def chapter_cmd(pdf: str, number: int, out: str, attribution: str | None) -> None:
    """Extract one chapter of a PDF textbook: its sections as chunks, with page numbers and running headers removed.

    \b
    Examples:
      dd-extract chapter book.pdf -n 2 -o ch02/chunks.yaml
      dd-extract chapter book.pdf -n 2 --attribution "CC BY 4.0, OpenStax"
    """
    from dd_extract.chapters import extract_chapter

    try:
        content = extract_chapter(pdf, number, attribution=attribution, log=lambda *a, **k: click.echo(" ".join(map(str, a)), err=True))
    except ImportError as e:
        raise click.ClickException(str(e))
    except ValueError as e:
        raise click.ClickException(str(e))
    if out:
        content.save_yaml(Path(out))
        click.echo(f"wrote {out}: {len(content.chunks)} section(s)", err=True)
    else:
        import yaml

        click.echo(yaml.dump(content.to_dict(), sort_keys=False, allow_unicode=True, width=120))


if __name__ == "__main__":
    main()

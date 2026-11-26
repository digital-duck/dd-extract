# dd-extract

Abstraction layer for text extraction from PDF.

```python
from dd_extract import PDFExtractor, list_chapters, extract_chapter

text = PDFExtractor().from_file("paper.pdf")                  # text or markdown (pypdf, or docling for layout)

list_chapters("book.pdf")                                      # [(number, title, first page), ...] from the PDF's bookmarks
ch = extract_chapter("book.pdf", 3)                            # a chapter: one Chunk per section, headers and page numbers removed
ch.save_yaml(Path("chapters/ch03/chunks.yaml"))                # the chunks.yaml that book-graph's `extract` step reads
```

```
dd-extract paper.pdf [--engine docling]       text (also: dd-extract text paper.pdf)
dd-extract chapters book.pdf                  list the chapters
dd-extract chapter book.pdf -n 3 -o chunks.yaml
```

Chapter extraction needs `pip install "dd-extract[chapters]"` (PyMuPDF, which is AGPL-3.0; it is an extra and imported only by `dd_extract.chapters`).

## Changelog

- **0.2.0**: `dd_extract.chapters` (`list_chapters`, `extract_chapter`, `ChapterContent`, `Chunk`), moved from book-graph's `ingest`; `dd-extract chapters` and
  `dd-extract chapter`; the old `dd-extract FILE` form still works. The default attribution only names the source file (book-graph keeps its OpenStax default).

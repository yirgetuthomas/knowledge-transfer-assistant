"""Reads your documents from disk, one page at a time.

You don't need to change this file.

PDFs are read with plain text extraction: the text is pulled out in the
order it is stored in the file. That works well for ordinary paragraphs and
badly for tables and forms. Milestone 1 gives you a better way to read the
pages that need it.
"""

from pathlib import Path

from pypdf import PdfReader

from helpers.shapes import Page

FILE_TYPES = (".pdf", ".txt", ".md")


def find_documents(folder: Path) -> list[Path]:
    """The documents in a folder that this project can read, in name order."""
    if not folder.is_dir():
        raise SystemExit(f"❌ There is no folder named {folder.name}. Check documents_folder in settings.toml.")
    return sorted(path for path in folder.iterdir() if path.suffix.lower() in FILE_TYPES)


def read_pages(path: Path) -> list[Page]:
    """Read one document and return its pages as text.

    A text or Markdown file has no pages, so it comes back as a single page.
    """
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(path)
        return [Page(source=path.name, page=number, text=page.extract_text() or "")
                for number, page in enumerate(reader.pages, start=1)]
    return [Page(source=path.name, page=1, text=path.read_text(encoding="utf-8", errors="replace"))]

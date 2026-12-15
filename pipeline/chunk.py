"""Milestone 1: Documents. Pipeline step 2: chunk.

This file cuts the pages of your documents into chunks: pieces small
enough to search and to give to the model.

`python build_index.py` calls chunk_pages once, with all the pages, after
they have been cleaned in pipeline/parse.py.

chunk_pages starts as a simple placeholder. Replace its body and keep its
name, what it takes in and what it returns, so the rest of the project
keeps working. After each change, run `python build_index.py` and then
`python run_eval.py --label "what you changed"`.
"""

from pathlib import Path

from helpers import config
from helpers.shapes import Chunk, Page


def chunk_pages(pages: list[Page]) -> list[Chunk]:
    """Cut the pages into chunks.

    Each chunk records the file and the pages it came from, so an answer can
    say where it was found. A chunk that begins on one page and ends on the
    next has a first_page and a last_page that differ.

    Every chunk needs an id of its own.

    What to build:

    - Cut at the end of a paragraph or a sentence, never in the middle of
      one. A blank line marks the end of a paragraph.
    - chunk_size in settings.toml is the number of characters to aim for,
      not a hard limit. A chunk can be a little longer so that a paragraph
      stays whole.
    - Keep a table in one chunk, even when it continues on the next page.
      That chunk's last_page is then the later page. A table here means
      lines that start with |, which is how a table is written in Markdown.
      Pages read with read_page_with_model in pipeline/parse.py have them.
      Plain text extraction does not mark where a table is.

    Starter version: cuts each page every chunk_size characters, at that
    exact character, even in the middle of a word. It cuts through the
    middle of sentences and tables.
    """
    size = config.settings.chunk_size
    chunks = []
    for page in pages:
        name = Path(page.source).stem
        pieces = [page.text[start:start + size] for start in range(0, len(page.text), size)]
        for number, piece in enumerate(pieces):
            if piece.strip():
                chunks.append(Chunk(
                    id=f"{name}-p{page.page}-c{number}",
                    source=page.source,
                    first_page=page.page,
                    last_page=page.page,
                    text=piece,
                ))
    return chunks

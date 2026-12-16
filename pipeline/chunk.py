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

# Fix 2: added for chunk_pages.
# Why: `re` finds sentence ends, `groupby` groups lines into paragraphs and
# tables, and `textwrap` cuts an over-long sentence between words.
import re
import textwrap
from itertools import groupby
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
    # ----- Previous version (starter), kept for reference -----
    # Why it was replaced: it cut every chunk_size characters, even in the
    # middle of a word, a sentence or a table.
    # size = config.settings.chunk_size
    # chunks = []
    # for page in pages:
    #     name = Path(page.source).stem
    #     pieces = [page.text[start:start + size] for start in range(0, len(page.text), size)]
    #     for number, piece in enumerate(pieces):
    #         if piece.strip():
    #             chunks.append(Chunk(
    #                 id=f"{name}-p{page.page}-c{number}",
    #                 source=page.source,
    #                 first_page=page.page,
    #                 last_page=page.page,
    #                 text=piece,
    #             ))
    # return chunks

    # ----- Fix 2: new version -----
    # Why: chunks are what search finds and the model reads, so each one must
    # hold whole sentences and whole tables. Work one document at a time, so a
    # chunk never mixes two files.
    size = config.settings.chunk_size
    chunks = []
    for source, doc_pages in groupby(pages, key=lambda page: page.source):
        pieces = [piece for block in _blocks(doc_pages) for piece in _fit(block, size)]
        chunks += _pack(source, pieces, size, first_number=len(chunks))
    return chunks


# Fix 2: new helper.
# Why: a sentence ends at . ! or ? followed by a space; we only cut there.
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


# Fix 2: new helper.
def _split_blocks(text: str) -> list[tuple[str, bool]]:
    """Split a page into (text, is_table) blocks: paragraphs and Markdown tables.

    Why: a blank line ends a paragraph, and lines starting with | form a table.
    These are the units of meaning we must never cut through.
    """
    def kind(line: str) -> str:
        return "blank" if not line.strip() else "table" if line.lstrip().startswith("|") else "text"
    return [("\n".join(lines).strip(), k == "table")
            for k, lines in groupby(text.splitlines(), kind) if k != "blank"]


# Fix 2: new helper.
def _blocks(pages) -> list[list]:
    """All blocks of one document as [text, first_page, last_page, is_table].

    Why: a table that ends one page and continues at the top of the next is
    joined into one block, so its rows stay with the header row and the block's
    last_page is the later page.
    """
    blocks = []
    for page in pages:
        for i, (text, is_table) in enumerate(_split_blocks(page.text)):
            prev = blocks[-1] if blocks else None
            if i == 0 and is_table and prev and prev[3] and prev[2] == page.page - 1:
                prev[0], prev[2] = f"{prev[0]}\n{text}", page.page
            else:
                blocks.append([text, page.page, page.page, is_table])
    return blocks


# Fix 2: new helper.
def _fit(block: list, size: int) -> list[tuple[str, int, int]]:
    """Cut a paragraph longer than size at sentence ends; keep tables whole.

    Why: chunk_size is a target, not a hard limit. A table is never split, and
    a sentence longer than size is wrapped between words, never mid-word.
    """
    text, first, last, is_table = block
    if is_table or len(text) <= size:
        return [(text, first, last)]
    parts = [""]
    for sentence in SENTENCE_END.split(text):
        for piece in textwrap.wrap(sentence, size) if len(sentence) > size else [sentence]:
            if len(parts[-1]) + len(piece) + 1 > size:
                parts.append(piece)
            else:
                parts[-1] = f"{parts[-1]} {piece}".strip()
    return [(part, first, last) for part in parts if part]


# Fix 2: new helper.
def _pack(source: str, pieces: list, size: int, first_number: int) -> list[Chunk]:
    """Put whole pieces into chunks of about size characters.

    Why: small chunks search precisely, but each must hold a complete idea, so
    we add whole pieces until the next one would go past size.
    """
    groups = [[]]
    for piece in pieces:
        if groups[-1] and sum(len(text) + 2 for text, *_ in groups[-1]) + len(piece[0]) > size:
            groups.append([])
        groups[-1].append(piece)
    return [_make_chunk(source, first_number + n, group) for n, group in enumerate(groups) if group]


# Fix 2: new helper.
def _make_chunk(source: str, number: int, group: list) -> Chunk:
    """Build one Chunk from its pieces.

    Why: the running number makes every id unique, and first/last page let an
    answer point to exactly where it was found.
    """
    first, last = group[0][1], group[-1][2]
    return Chunk(id=f"{Path(source).stem}-p{first}-c{number}", source=source,
                 first_page=first, last_page=last, text="\n\n".join(text for text, *_ in group))

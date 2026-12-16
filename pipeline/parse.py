"""Milestone 1: Documents. Pipeline step 1: parse.

Parsing means getting usable text out of a file. helpers/reading.py pulls
the plain text out of each page. The two functions here make that text
better.

`python build_index.py` calls them in this order:

    read_page_with_model   only for the pages you list in settings.toml
    clean_pages            once, with all the pages

Each one starts as a simple placeholder. Replace the body of each function
and keep its name, what it takes in and what it returns, so the rest of the
project keeps working. After each change, run `python build_index.py` and
then `python run_eval.py --label "what you changed"`.
"""

# Fix 1: added for clean_pages.
# Why: `re` lets us describe a page-number line as a pattern ("Page 3 of 6"),
# and `Counter` counts how many pages each line appears on, so we can tell
# a repeating header/footer apart from real content.
import re
from collections import Counter
from pathlib import Path

# Fix 3: added for read_page_with_model.
# Why: pypdfium2 draws a PDF page as a picture; base64 + io turn that picture
# into text the model's API accepts; models.chat sends it to your chat model.
import base64
import io

import pypdfium2 as pdfium

from helpers import models
from helpers.shapes import Page


def read_page_with_model(pdf_path: Path, page_number: int) -> str:
    """Read one PDF page by showing it to an AI model, and return the text.

    Plain text extraction scrambles tables and forms. A model that can look
    at the page as a picture can write the table out properly.

    This is only called for the pages listed under pages_to_read_with_model
    in settings.toml. That list starts empty.

    What to build:

    - Draw the page as a picture. pypdfium2 and pillow do this; they are in
      requirements.txt and are already installed. page_number is 1 for the
      first page, and pypdfium2 counts from 0.
    - Send the picture to the chat model with models.chat, in the same
      message as your instructions. Ask for all the text on the page as
      Markdown, with every table as a Markdown table: one row per line,
      with | between the cells.
    - A full page is longer than a chat answer. models.chat cuts a reply
      off at max_reply_tokens in settings.toml unless you pass a larger
      limit, like this: models.chat(messages, max_tokens=3000)
    - Return the text of the reply.

    The chat model has to accept pictures; not every model does. If yours
    doesn't, choose one that does: python setup_check.py --switch

    Starter version: not built yet.
    """
    # ----- Previous version (starter), kept for reference -----
    # Why it was replaced: it could not read anything, so tables on scanned
    # or complex pages came out scrambled by plain text extraction.
    # raise NotImplementedError(
    #     "read_page_with_model is not built yet. That is part of Milestone 1. "
    #     "Until then, leave pages_to_read_with_model empty in settings.toml."
    # )

    # ----- Fix 3: new version -----
    # Step 1: draw the page as a PNG picture.
    # Why: page_number counts from 1, pypdfium2 from 0. scale=2 keeps small text sharp.
    image = pdfium.PdfDocument(pdf_path)[page_number - 1].render(scale=2).to_pil()
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    picture = base64.b64encode(buffer.getvalue()).decode()

    # Step 2: send the instructions and the picture together in one message.
    # Why: plain text extraction scrambles tables; a model that sees the page can rebuild them.
    messages = [{"role": "user", "content": [
        {"type": "text", "text": READ_PAGE_PROMPT},
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{picture}"}},
    ]}]

    # Step 3: return the reply text.
    # Why max_tokens=3000: a full page is longer than a normal reply (max_reply_tokens).
    return models.chat(messages, max_tokens=3000).strip()


# Fix 3: new helper.
# Why: tell the model exactly what format we need, so tables come back as Markdown tables.
READ_PAGE_PROMPT = ("Write out all the text on this page as Markdown. Write every table as a "
                    "Markdown table: one row per line, with | between the cells. "
                    "Return only the page's content, with no comments of your own.")


def clean_pages(pages: list[Page]) -> list[Page]:
    """Tidy up the text of every page before it is cut into chunks.

    Real documents repeat things on every page that are not part of the
    content: a title at the top, a page number at the bottom. Left in,
    they end up in the middle of your chunks. This function gets all the
    pages at once, so it can see what repeats from page to page.

    Return the same pages, in the same order, with their text cleaned.

    What to remove:

    - Lines that repeat at the top or bottom of the pages of one document,
      such as a title or a footer.
    - Page numbers. "Page 2 of 6" and "Page 3 of 6" are the same line with
      a different number.
    - Runs of one-letter lines. Text printed in a circle, such as a seal or
      a logo, comes out one letter per line.

    Keep everything else. A line that appears on only a few pages, in the
    middle of the page, is content.

    Starter version: returns the pages unchanged.
    """
    # ----- Previous version (starter), kept for reference -----
    # Why it was replaced: it returned the pages untouched, so headers,
    # footers and page numbers ended up inside every chunk.
    # return pages

    # ----- Fix 1: new version -----
    # Step 1: group the pages by document.
    # Why: a header in one PDF says nothing about another PDF, so repeats
    # must be counted inside each document separately.
    by_source: dict[str, list[Page]] = {}
    for page in pages:
        by_source.setdefault(page.source, []).append(page)

    # Step 2: for each document, find the lines that repeat at the edges of its pages.
    # Why: headers and footers sit at the top or bottom of a page and repeat on
    # most pages. Real content can repeat too, but rarely on most pages and at
    # the edges. "More than half the pages" keeps content like "Decision: approved"
    # that appears on only 2 of 4 pages.
    repeated: dict[str, set[str]] = {}
    for source, doc_pages in by_source.items():
        counts: Counter[str] = Counter()
        for page in doc_pages:
            lines = [line for line in page.text.splitlines() if line.strip()]
            edges = lines[:EDGE_LINES] + lines[-EDGE_LINES:]  # top 3 + bottom 3 lines
            counts.update({_shape(line) for line in edges})  # a set: count each line once per page
        if len(doc_pages) >= 2:
            repeated[source] = {shape for shape, n in counts.items() if n > len(doc_pages) / 2}
        else:
            repeated[source] = set()  # a one-page document: nothing can repeat

    # Step 3: rebuild each page without the repeated lines, page numbers and seal letters.
    # Why: we only change the text. Source, page number and order stay the
    # same, so answers can still point to the right page.
    cleaned = []
    for page in pages:
        lines = page.text.splitlines()
        kept = [line for line in lines
                if _shape(line) not in repeated[page.source] and not PAGE_NUMBER.match(line.strip())]
        kept = _drop_one_letter_runs(kept)
        cleaned.append(Page(source=page.source, page=page.page, text="\n".join(kept).strip()))
    return cleaned


# Fix 1: new helper.
# How many lines at the top and bottom of a page can hold a header or footer.
# Why 3: real headers and footers are usually 1 to 3 lines. Looking deeper
# would start catching real content.
EDGE_LINES = 3

# Fix 1: new helper.
# A line that is only a page number: "Page 3", "Page 3 of 6", "3 of 6", "3 / 6", "- 3 -", "3".
# Why: page numbers carry no knowledge but appear on every page, and they
# differ on each page, so the repeat counting in Step 2 might miss them.
PAGE_NUMBER = re.compile(r"^[-–\s]*(page\s*)?\d+(\s*(of|/)\s*\d+)?[-–\s]*$", re.IGNORECASE)


# Fix 1: new helper.
def _shape(line: str) -> str:
    """A line with its digits replaced and spaces trimmed, so "Page 2" and "Page 3" look the same.

    Why: a footer like "Acme Report - Page 2" changes its number on every page.
    Swapping digits for "#" lets Step 2 see it as one repeating line.
    """
    return re.sub(r"\d+", "#", line.strip().lower())


# Fix 1: new helper.
def _drop_one_letter_runs(lines: list[str], shortest_run: int = 3) -> list[str]:
    """Remove runs of shortest_run or more lines that hold a single character each.

    Why: text printed around a seal or logo comes out of a PDF one letter per
    line (W, A, T, E, R...). That's noise. A single lone letter or bullet is
    kept, because it can be real content.
    """
    kept, run = [], []
    for line in lines:
        if len(line.strip()) == 1:
            run.append(line)
            continue
        if len(run) < shortest_run:
            kept += run  # a short run, like a lone "a" or bullet, is kept
        run = []
        kept.append(line)
    if len(run) < shortest_run:
        kept += run
    return kept

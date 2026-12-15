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

from pathlib import Path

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
    raise NotImplementedError(
        "read_page_with_model is not built yet. That is part of Milestone 1. "
        "Until then, leave pages_to_read_with_model empty in settings.toml."
    )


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
    return pages

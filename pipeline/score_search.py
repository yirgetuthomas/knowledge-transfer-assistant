"""Milestone 2: Search. Scoring the search.

This file scores one search: did it find the places where your questions
file says the answer is?

`python run_eval.py` calls retrieval_scores for every question that has
sources, and averages the results into the recall and precision columns
of results.csv.
"""

from helpers.shapes import Chunk, Source


def _is_hit(chunk: Chunk, place: Source) -> bool:
    """True when the chunk is from the expected file and covers the expected page."""
    # Same file, and the expected page falls between the chunk's first and last page.
    return chunk.source == place.source and chunk.first_page <= place.first_page <= chunk.last_page


def retrieval_scores(found: list[Chunk], expected: list[Source]) -> tuple[float | None, float | None]:
    """Score one search: return (recall, precision), each between 0 and 1.

    `found` is what search returned. `expected` is where your questions file
    says the answer is. A chunk counts as relevant when it comes from an
    expected file and the expected page is inside the chunk's pages
    (from chunk.first_page to chunk.last_page).

    Recall: of the expected places, what share did the search find?
    Precision: of the chunks the search returned, what share were relevant?

    If the search returned nothing, precision is 0.

    Starter version: returns (None, None), which leaves both columns of the
    results table blank.
    """
    # Previous version (starter): returned blanks, so results.csv had no scores.
    # return None, None

    # Recall: the share of expected places that at least one found chunk covers.
    # Left blank (None) when there are no expected places, so we never divide by zero.
    recall = sum(any(_is_hit(c, p) for c in found) for p in expected) / len(expected) if expected else None
    # Precision: the share of found chunks that cover at least one expected place.
    # 0.0 when search returned nothing, as the docstring asks.
    precision = sum(any(_is_hit(c, p) for p in expected) for c in found) / len(found) if found else 0.0
    return recall, precision

"""Milestone 2: Search. Scoring the search.

This file scores one search: did it find the places where your questions
file says the answer is?

`python run_eval.py` calls retrieval_scores for every question that has
sources, and averages the results into the recall and precision columns
of results.csv.
"""

from helpers.shapes import Chunk, Source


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
    return None, None

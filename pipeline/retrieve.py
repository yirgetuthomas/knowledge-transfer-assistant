"""Milestone 2: Search. Pipeline step 5: retrieve.

This file finds the chunks most likely to hold the answer to a question.

`search` is called for every question, by the app and by the tests. Which
kind of search it runs is set by search_mode in settings.toml, so you can
switch between them and compare.

The starter can only search by shared words. In this milestone you build
search by meaning, measure it, then add one improvement and measure again.
"""

from helpers import config
from helpers.shapes import Chunk
from pipeline import store
from pipeline.embed import embed


def search(question: str, k: int) -> list[Chunk]:
    """Return the k chunks most likely to answer the question, best first."""
    mode = config.settings.search_mode
    match mode:
        case "shared_words":
            return search_by_shared_words(question, k)
        case "meaning":
            return search_by_meaning(question, k)
        case "improved":
            return search_improved(question, k)
        case _:
            raise ValueError(f'search_mode in settings.toml is "{mode}". It should be "shared_words", "meaning" or "improved".')


def search_by_shared_words(question: str, k: int) -> list[Chunk]:
    """The starter search: rank chunks by how many of the question's words they contain.

    It reads every chunk and counts. A chunk that says the same thing in
    different words scores zero.
    """
    question_words = set(question.lower().split())
    scored = []
    for chunk in store.all_chunks():
        chunk_words = set(chunk.text.lower().split())
        chunk.score = len(question_words & chunk_words)
        scored.append(chunk)
    scored.sort(key=lambda chunk: chunk.score, reverse=True)
    return scored[:k]


def search_by_meaning(question: str, k: int) -> list[Chunk]:
    """Search with embeddings: find the chunks whose meaning is closest to the question's.

    Two steps: turn the question into a vector, then ask the store for the
    nearest chunks. Look in pipeline/embed.py and pipeline/store.py for the
    two functions you need.
    """
    question_vector = embed([question])[0]               # step 1: question -> vector
    return store.search_by_meaning(question_vector, k)   # step 2: nearest k chunks, best first


def search_improved(question: str, k: int) -> list[Chunk]:
    """Your one improvement on search by meaning: hybrid search or a reranker.

    Hybrid search runs a search by meaning and a search by keyword, and
    merges the two lists. A reranker scores the chunks a first search found
    and keeps the best. pipeline/store.py and helpers/models.py have the
    calls for both.

    Whichever you build, return exactly k chunks, best first, each chunk
    only once. Set chunk.score on each one so that a higher score means a
    better match.

    For hybrid search, merge by each chunk's position in the two lists, not
    by its scores. The two searches score on different scales, so their
    scores can't be added or compared.

    For a reranker, first add a line to .env that names the model, like
    RERANK_MODEL=qwen/qwen3-reranker-8b. Not every provider has a reranker.

    Built: hybrid search, merged with Reciprocal Rank Fusion (RRF). Each chunk
    gets 1 / (60 + rank) from each list it appears in, and those add up.
    Weighted (2026-12-29): the keyword list's share is multiplied by
    keyword_weight from settings.toml, so keyword search counts less than meaning.
    """
    pool = k * 5                                        # look deeper than k in each list
    by_meaning = search_by_meaning(question, pool)
    by_keyword = store.search_by_keyword(question, pool)

    RRF_K = 60
    chunks: dict[str, Chunk] = {}                       # chunk.id -> chunk, each kept once
    fused: dict[str, float] = {}                        # chunk.id -> combined score
    # Previous version (equal weights), kept for reference:
    # for results in (by_meaning, by_keyword):
    #     for rank, chunk in enumerate(results, start=1):
    #         chunks.setdefault(chunk.id, chunk)
    #         fused[chunk.id] = fused.get(chunk.id, 0.0) + 1 / (RRF_K + rank)
    # Why changed: with the new documents, words like "canvas", "app" and "flow"
    # are common, so keyword search ranked the right chunk 13-15 for q02 and q03
    # and the equal-weight merge pushed it out of the top k.
    # Weighted RRF: the meaning list counts in full; the keyword list's share is
    # scaled by keyword_weight (settings.toml), so it can still lift exact-term
    # matches (like q07) without overruling a strong meaning match.
    weighted = ((by_meaning, 1.0), (by_keyword, config.settings.keyword_weight))
    for results, weight in weighted:
        for rank, chunk in enumerate(results, start=1):
            chunks.setdefault(chunk.id, chunk)
            fused[chunk.id] = fused.get(chunk.id, 0.0) + weight / (RRF_K + rank)

    best = sorted(chunks.values(), key=lambda c: fused[c.id], reverse=True)[:k]
    for chunk in best:
        chunk.score = fused[chunk.id]                   # higher = better
    return best

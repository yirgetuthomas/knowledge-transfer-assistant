"""Pipeline step 4: store.

You don't need to change this file. The functions you will use are:

    all_chunks()                    every chunk, with its text
    search_by_meaning(vector, k)    the k chunks whose vectors are closest to `vector`
    search_by_keyword(text, k)      the k chunks that best match the words in `text`

Your chunks are stored in Pinecone. Pinecone is a vector database: a
service that keeps each chunk's text next to its vector and can find the
nearest vectors quickly. Your chunks live there, not in this repository.
`python build_index.py` puts them there, and the app only reads them.

The calls to Pinecone are in helpers/pinecone_calls.py.
"""

from helpers import pinecone_calls
from helpers.shapes import Chunk


def replace_index(chunks: list[Chunk], vectors: list[list[float]]) -> None:
    """Throw away what is stored and store these chunks, each with its vector."""
    pinecone_calls.replace_index(chunks, vectors)


def all_chunks() -> list[Chunk]:
    """Every stored chunk, in a steady order."""
    return pinecone_calls.all_chunks()


def search_by_meaning(vector: list[float], k: int) -> list[Chunk]:
    """The k chunks whose vectors are closest to `vector`, best first.

    `vector` is the embedding of the question. Each chunk's score is its
    cosine similarity to that vector: higher means closer in meaning.
    """
    return pinecone_calls.search_by_meaning(vector, k)


def search_by_keyword(text: str, k: int) -> list[Chunk]:
    """The k chunks that best match the words in `text`, best first.

    Rare words count for more than common ones. These scores are on a
    different scale from search_by_meaning, so the two can't be compared
    or added. Compare the order of the results instead.
    """
    return pinecone_calls.search_by_keyword(text, k)

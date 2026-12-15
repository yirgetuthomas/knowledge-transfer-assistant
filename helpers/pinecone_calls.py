"""The calls to Pinecone: stores your chunks and searches them.

You don't need to change this file. pipeline/store.py passes these
functions on to you:

    all_chunks()                         every chunk, with its text
    search_by_meaning(vector, k)         the k chunks whose vectors are closest to `vector`
    search_by_keyword(text, k)           the k chunks that best match the words in `text`

Both searches take an optional `source` to look in one document only.

Pinecone is a vector database: a service that keeps each chunk's text next
to its vector and can find the nearest vectors quickly. Your chunks live
there, not in this repository. `python build_index.py` puts them there, and
the app only reads them.

Pinecone's Python library changed how it works in 2026. If an AI coding
assistant writes Pinecone code for you in an older style (index.upsert,
index.query), it will not work here. Use the functions in this file.
"""

import re
import time

from pinecone import DenseVectorQuery, Pinecone, TextQuery
from pinecone.errors import NotFoundError

from helpers import config
from helpers.shapes import Chunk

NAMESPACE = "chunks"
FIELDS = ["text", "source", "first_page", "last_page", "embed_model"]
_cache = {}


def _pinecone() -> Pinecone:
    if "pinecone" not in _cache:
        _cache["pinecone"] = Pinecone(api_key=config.PINECONE_API_KEY)
    return _cache["pinecone"]


def _documents():
    if "documents" not in _cache:
        _cache["documents"] = _pinecone().index(config.PINECONE_INDEX).documents
    return _cache["documents"]


def _to_chunk(doc) -> Chunk:
    # Pinecone sends whole numbers back as decimals (3.0), so turn them back.
    return Chunk(id=doc.id, source=doc["source"], first_page=int(doc["first_page"]), last_page=int(doc["last_page"]),
                 text=doc["text"], score=doc.score)


def index_exists() -> bool:
    return _pinecone().indexes.exists(config.PINECONE_INDEX)


def replace_index(chunks: list[Chunk], vectors: list[list[float]]) -> None:
    """Throw away the old index and build a new one from these chunks.

    Starting fresh every time means the index can never hold leftovers from
    documents you removed, or vectors from a different embedding model.
    """
    name, pc = config.PINECONE_INDEX, _pinecone()
    _cache.pop("documents", None)
    _cache.pop("all_chunks", None)

    if pc.indexes.exists(name):
        pc.indexes.delete(name)
        deadline = time.time() + 120
        while pc.indexes.exists(name):  # deleting takes a few seconds
            if time.time() > deadline:
                raise RuntimeError(f"Pinecone is still deleting the old index {name}. Wait a minute and run this again.")
            time.sleep(2)

    pc.indexes.create(
        name=name,
        schema={"fields": {
            # Searched by meaning: the vector for each chunk.
            "embedding": {"type": "dense_vector", "dimension": len(vectors[0]), "metric": "cosine"},
            # Searched by keyword. The chunk's text is stored here too.
            "text": {"type": "string", "full_text_search": {"language": "en"}},
        }},
        deployment={"deployment_type": "managed", "cloud": "aws", "region": "us-east-1"},
    )

    records = [
        {"_id": chunk.id, "embedding": vector, "text": chunk.text, "source": chunk.source,
         "first_page": chunk.first_page, "last_page": chunk.last_page, "embed_model": config.EMBED_MODEL}
        for chunk, vector in zip(chunks, vectors)
    ]
    result = _documents().batch_upsert(namespace=NAMESPACE, documents=records, show_progress=False)
    if result.failed_item_count:
        raise RuntimeError(f"Pinecone rejected {result.failed_item_count} of {len(records)} chunks: {result.errors[:1]}")

    # Uploads are applied in the background, so wait until every chunk can be read.
    deadline = time.time() + 180
    while True:
        visible = len(_documents().list(namespace=NAMESPACE).to_list())
        if visible >= len(records):
            return
        if time.time() > deadline:
            raise RuntimeError(f"Only {visible} of {len(records)} chunks are readable after 3 minutes. Run this again.")
        time.sleep(2)


def all_chunks() -> list[Chunk]:
    """Every chunk in the index, in a steady order. Read once, then remembered."""
    if "all_chunks" not in _cache:
        ids = sorted(entry.id for entry in _documents().list(namespace=NAMESPACE))
        chunks = []
        for start in range(0, len(ids), 100):
            fetched = _documents().fetch(namespace=NAMESPACE, ids=ids[start:start + 100], include_fields=FIELDS)
            chunks += [_to_chunk(fetched.documents[i]) for i in ids[start:start + 100] if i in fetched.documents]
        _cache["all_chunks"] = chunks
    return list(_cache["all_chunks"])


def _search(score_by, k: int, source: str | None) -> list[Chunk]:
    options = {"filter": {"source": {"$eq": source}}} if source else {}
    found = _documents().search(namespace=NAMESPACE, top_k=k, score_by=[score_by], include_fields=FIELDS, **options)
    return [_to_chunk(doc) for doc in found.matches]


def search_by_meaning(vector: list[float], k: int, source: str | None = None) -> list[Chunk]:
    """The k chunks whose vectors are closest to `vector`, best first.

    `vector` is the embedding of the question. Each chunk's score is its
    cosine similarity to that vector: higher means closer in meaning.
    """
    return _search(DenseVectorQuery(field="embedding", values=vector), k, source)


def search_by_keyword(text: str, k: int, source: str | None = None) -> list[Chunk]:
    """The k chunks that best match the words in `text`, best first.

    Rare words count for more than common ones. These scores are on a
    different scale from search_by_meaning, so the two can't be compared
    or added. Compare the order of the results instead.
    """
    # Keep letters, digits and a few joining characters, so "V-113" stays whole
    # and punctuation the search engine treats specially is dropped.
    words = " ".join(re.findall(r"[\w$.\-']+", text))
    if not words:
        return []
    return _search(TextQuery(query=words, fields=["text"]), k, source)


def index_embed_model() -> str | None:
    """The embedding model the index was built with, or None if there is no index yet."""
    try:
        if not index_exists():
            return None
        first = _documents().list(namespace=NAMESPACE, limit=1).to_list()
        if not first:
            return None
        fetched = _documents().fetch(namespace=NAMESPACE, ids=[first[0].id], include_fields=["embed_model"])
        return fetched.documents[first[0].id]["embed_model"]
    except NotFoundError:
        return None


def check_embed_model() -> str | None:
    """A message to show if the index and EMBED_MODEL don't match, or None if all is well."""
    built_with = index_embed_model()
    if built_with is None:
        return "There is no index yet. Run: python build_index.py"
    if built_with != config.EMBED_MODEL:
        return (f"The index was built with the embedding model {built_with}, but EMBED_MODEL is now "
                f"{config.EMBED_MODEL}. Vectors from two models can't be compared. Run: python build_index.py")
    return None

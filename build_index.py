"""Reads your documents and puts them in Pinecone, ready to search.

    python build_index.py

Run this the first time, and again whenever you change your documents,
pipeline/parse.py, pipeline/chunk.py, or the Milestone 1 settings.

The steps below are the first half of the pipeline, the part that is done
once: parse, chunk, embed, store.
"""

import time

from helpers import config, models
from helpers.reading import find_documents, read_pages
from pipeline import store
from pipeline.chunk import chunk_pages
from pipeline.embed import embed
from pipeline.parse import clean_pages, read_page_with_model


def main() -> None:
    config.require_setup()
    started = time.time()
    settings = config.settings
    folder = config.ROOT / settings.documents_folder

    # 1. Parse: get the text of every document, one page at a time, and clean it.
    documents = find_documents(folder)
    if not documents:
        raise SystemExit(f"❌ No documents found in the {settings.documents_folder} folder. "
                         "Add PDF, .txt or .md files, or check documents_folder in settings.toml.")
    pages = []
    for path in documents:
        for page in read_pages(path):
            if f"{page.source}#{page.page}" in settings.pages_to_read_with_model:
                page.text = read_page_with_model(path, page.page)
            pages.append(page)
    pages = clean_pages(pages)
    print(f"1. Parsed {len(documents)} documents, {len(pages)} pages, from {settings.documents_folder}/")

    # 2. Chunk: cut the pages into pieces.
    chunks = chunk_pages(pages)
    if not chunks:
        raise SystemExit("❌ chunk_pages returned no chunks. Check pipeline/chunk.py.")
    ids = [chunk.id for chunk in chunks]
    if len(set(ids)) != len(ids):
        raise SystemExit("❌ Two chunks have the same id. Every chunk needs its own.")
    longest = max(len(chunk.text) for chunk in chunks)
    print(f"2. Cut them into {len(chunks)} chunks (longest: {longest} characters)")

    # 3. Embed: turn each chunk into a vector.
    models.reset_usage()
    vectors = embed([chunk.text for chunk in chunks])
    print(f"3. Embedded them with {config.EMBED_MODEL} ({len(vectors[0])} numbers per chunk)")

    # 4. Store: replace what is in Pinecone with these chunks.
    store.replace_index(chunks, vectors)
    print(f"4. Stored them in the Pinecone index {config.PINECONE_INDEX}")

    print(f"✅ Done in {time.time() - started:.0f} seconds. Next: python run_eval.py --label \"describe this version\"")


if __name__ == "__main__":
    main()

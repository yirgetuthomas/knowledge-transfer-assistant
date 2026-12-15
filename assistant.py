"""The assistant: answers one question from your documents.

You don't need to change this file. The app and the tests both call
answer_question.

It is the second half of the pipeline, the part that runs for every
question: retrieve, then generate. The first half, which runs once, is in
build_index.py: parse, chunk, embed, store.
"""

from helpers import config
from helpers.shapes import Answer, Chunk
from pipeline.generate import generate_answer
from pipeline.retrieve import search


def answer_question(question: str) -> tuple[Answer, list[Chunk]]:
    """Answer one question. Returns the answer and the chunks it was given."""
    # 5. Retrieve: find the chunks most likely to hold the answer.
    chunks = search(question, config.settings.top_k)
    # 6. Generate: have the model write an answer from those chunks.
    answer = generate_answer(question, chunks)
    return answer, chunks

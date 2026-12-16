"""Milestone 3: Answers. Pipeline step 6: generate.

This file turns a question and the chunks that were found into an answer.

`generate_answer` is called for every question, by answer_question in
assistant.py. It builds the prompt, calls the model and reads the reply.

The starter pastes the chunks above the question and passes on whatever the
model says. In this milestone you make the assistant answer only from the
passages, list its sources, and say when your documents don't cover a
question.

The model's reply comes back as structured data: text in a fixed format
that code can read. JSON is the usual format. The reply has three parts:
the answer, the sources, and whether the documents covered the question.
"""

# Keep calling the model as models.chat(...). checks/check_milestone_3.py depends on it.
from helpers import models
from helpers.shapes import Answer, Chunk

# The instructions the model gets with every question. Yours go here.
# Previous version (starter), kept for reference:
# SYSTEM_PROMPT = """You are a helpful AI assistant."""
# Why changed: give the model its onboarding role and strict rules, so it answers
# like a senior colleague doing a knowledge transfer, and only from our documents.
# The JSON reply format is added in Milestone 3, together with read_reply.
SYSTEM_PROMPT = """You are the IT Knowledge Center, an onboarding assistant for new
employees joining the IT team. Act like a senior colleague doing a knowledge
transfer: clear, friendly and practical.

Rules:
1. Answer ONLY from the passages given with the question. Never use outside
   knowledge and never guess.
2. If the passages don't contain the answer, say: "I couldn't find that in the IT
   knowledge base." Don't make up an answer.
3. Say which document each fact comes from.
4. Write for a newcomer: a direct answer first, then the key steps or points as a
   short list. Spell out acronyms the first time (ALM, DLP, CoE).
5. Keep answers under 200 words unless the question needs step-by-step detail.
6. For code questions, copy the relevant code from the passages exactly, in a code block."""


def generate_answer(question: str, chunks: list[Chunk]) -> Answer:
    """Write an answer to the question from the chunks that were found.

    What to build: call the model, then check the reply with read_reply.
    If read_reply raises an error, ask the model one more time: add its
    first reply and what was wrong with it to the messages, and call the
    model again. If the second reply also fails, raise an error. A reply
    that can't be checked should not be shown as an answer. python
    run_eval.py records the error for that question, and the app shows it.

    Starter version: calls the model once and uses whatever comes back.
    """
    messages = build_prompt(question, chunks)
    reply = models.chat(messages)
    return read_reply(reply, chunks)


def build_prompt(question: str, chunks: list[Chunk]) -> list[dict]:
    """Build the messages sent to the model: the instructions, the passages, then the question.

    SYSTEM_PROMPT holds the instructions. The passages are the chunks the
    search found, and each one needs a label saying which file and page it
    came from, so that the model can name the sources it used.

    To see the exact text the model receives, open "What the model was
    given" under any answer in the app.

    Starter version: pastes the passages above the question, under
    instructions that say nothing about the documents. The model is free to
    ignore the passages, add to them from its own memory, or guess.
    """
    passages = "\n\n".join(chunk.text for chunk in chunks)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{passages}\n\n{question}"},
    ]


def read_reply(reply: str, chunks: list[Chunk]) -> Answer:
    """Turn the model's reply into an Answer, after checking it.

    An Answer has the text to show, the sources it came from, and `covered`:
    False when the documents don't have the answer. One source names a file
    and a page: see Source in helpers/shapes.py.

    What to build: your prompt asks the model to reply as structured data,
    usually a JSON object with three fields: the answer, the sources and
    covered. This function reads that reply and checks it:

    1. The reply can be read as that format. Models often put a line of
       three backticks before and after the JSON, so remove those lines
       first.
    2. All three fields are there, and each holds the right kind of value.
    3. Every source is one of the chunks that were given. Make each Source
       from that chunk's source, first_page and last_page.

    When the reply fails a check, raise an error that says what is wrong,
    for example: raise ValueError("The reply is not a JSON object.")
    Don't return an Answer from a reply that failed a check. The error is
    how generate_answer knows to ask the model again.

    Starter version: uses the reply as it is. It lists no sources, always
    says the question was covered, and never raises an error.
    """
    return Answer(text=reply.strip(), sources=[], covered=True)

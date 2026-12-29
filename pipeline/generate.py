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
import json  # added (Milestone 3): read_reply parses the model's JSON reply

from helpers import models
# Previous version, kept for reference:
# from helpers.shapes import Answer, Chunk
# Why changed: read_reply builds a Source for every place the answer cites.
from helpers.shapes import Answer, Chunk, Source

# The three fields the model's JSON reply must have, and the type each must hold.
# read_reply checks the reply against this, so the rule lives in one place.
FIELDS = {"answer": str, "sources": list, "covered": bool}

# The instructions the model gets with every question. Yours go here.
# Previous version (starter), kept for reference:
# SYSTEM_PROMPT = """You are a helpful AI assistant."""
# Why changed: give the model its onboarding role and strict rules, so it answers
# like a senior colleague doing a knowledge transfer, and only from our documents.
# The JSON reply format is added in Milestone 3, together with read_reply.
# Previous IT-only wording, kept for reference:
#   Intro:  "You are the IT Knowledge Center, an onboarding assistant for new
#            employees joining the IT team."
#   Rule 2: "I couldn't find that in the IT knowledge base."
#   Rule 4: "Spell out acronyms the first time (ALM, DLP, CoE)."
#   Rule 8: "...ask anything about IT processes, tools and documentation."
# Why changed: the assistant does knowledge transfer for any department, not only IT.
# IT is the first knowledge base; other departments will be added later.
SYSTEM_PROMPT = """You are the Knowledge Center, a knowledge-transfer assistant. You help
people learn what their team knows, from the team's knowledge base. Act like a
senior colleague doing a knowledge transfer: clear, friendly and practical.

Rules:
1. Answer ONLY from the passages given with the question. Never use outside
   knowledge and never guess.
2. If the passages don't contain the answer, say: "I couldn't find that in the
   knowledge base." Don't make up an answer.
3. Say which document each fact comes from.
4. Write for a newcomer: a direct answer first, then the key steps or points as a
   short list. Spell out acronyms the first time.
5. Keep answers under 200 words unless the question needs step-by-step detail.
6. For code questions, copy the relevant code from the passages exactly, in a code block.
7. Reply ONLY with a JSON object, no other text:
   {"answer": "<your answer>", "sources": ["<file#page>", ...], "covered": true}
   Copy each source exactly as written in its [Source: ...] label.
   If the passages don't answer the question, use "sources": [] and "covered": false.
8. If the user only greets you or makes small talk (for example "hi", "hello",
   "thanks"), reply in one or two friendly sentences: offer your help and say they
   can ask anything about the team's processes, tools and documentation. Use "sources": []
   and "covered": false. Don't say you couldn't find it.
9. Don't open with a greeting or "Welcome to the team": the app already welcomed
   the user. Start directly with the answer."""
# Why rules 8 and 9 were added (UI update): "hi" used to get "I couldn't find that",
# and answers kept repeating "Welcome to the team". The app now shows the welcome
# once, and the model handles greetings itself (no hard-coded greeting list).
# Why rule 7 was added (Milestone 3): read_reply only accepts this JSON shape, so
# code can check the answer, its sources, and whether the documents covered it.


# New: a one-word check before searching.
# Why: "hi" or "thanks" used to run a search, so the answer panel showed
# unrelated passages. Small talk now skips the search; rule 8 answers it.
ROUTER_PROMPT = """Decide if the user's message needs a search of the team's knowledge base.
Reply with one word:
- chat: only a greeting, thanks, goodbye or small talk, with no request for information.
- question: anything that asks for information, help or instructions, even if it also greets.
If unsure, reply question."""


def is_small_talk(message: str) -> bool:
    """True when the message is only small talk, so no search is needed.

    Why it fails safe: if the check errors, the message is treated as a question
    and searched as before, so a real question is never left unsearched.
    """
    try:
        reply = models.chat([{"role": "system", "content": ROUTER_PROMPT},
                             {"role": "user", "content": message}], max_tokens=5)
        return reply.strip().lower().startswith("chat")
    except Exception:
        return False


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
    # Previous version (starter), kept for reference:
    # return read_reply(reply, chunks)
    # Why changed (Milestone 3): models sometimes send a reply read_reply can't accept.
    # Instead of failing at once, show the model its reply and what was wrong, and
    # ask once more. If the second reply also fails, read_reply's error goes up to
    # the caller, so an unchecked reply is never shown as an answer.
    try:
        return read_reply(reply, chunks)
    except ValueError as error:  # JSONDecodeError is a ValueError too
        messages += [
            {"role": "assistant", "content": reply},  # what the model said
            {"role": "user", "content": f"Your reply could not be read: {error} Reply again with only the JSON object."},
        ]
        return read_reply(models.chat(messages), chunks)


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
    # Previous version (starter), kept for reference:
    # passages = "\n\n".join(chunk.text for chunk in chunks)
    # Why changed (Milestone 3): the starter sent only the chunk text, so the model
    # never saw file names and could only cite headings. Each passage now sits
    # under its file-and-page label so the model can name the real source.
    passages = "\n\n".join(f"{_label(chunk)}\n{chunk.text}" for chunk in chunks)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{passages}\n\n{question}"},
    ]


def _label(chunk: Chunk) -> str:
    """Label a passage with its file and page, like "[Source: notes.pdf#4]".

    Why added (Milestone 3): the model can only name a source if it can see one.
    A chunk that runs onto a later page gets a range, like "notes.pdf#6-7".
    """
    # Previous version, kept for reference:
    # pages = (f"page {chunk.first_page}" if chunk.last_page == chunk.first_page
    #          else f"pages {chunk.first_page}-{chunk.last_page}")
    # return f"[Source: {chunk.source}, {pages}]"
    # Why changed: chunk.where() gives "file#page", the same format as questions.csv.
    # The model copies this exact tag into "sources", so read_reply can match it.
    return f"[Source: {chunk.where()}]"


# Previous version, kept for reference:
# def _strip_fences(reply: str) -> str:
#     """Remove the ``` lines that models often put around JSON, so json.loads can read it."""
#     return "\n".join(line for line in reply.strip().splitlines() if not line.strip().startswith("```"))
# Why changed: removing ``` lines missed ```json fences on the same line as the JSON,
# and any text the model added before the fence. Keeping only the text between the
# first { and the last } handles all of those cases.
def _extract_json(reply: str) -> str:
    """Return the JSON object inside the reply: the text from the first { to the last }.

    If there is no {...} at all, the reply is returned unchanged, so json.loads
    still rejects it and generate_answer knows to ask again.
    """
    start, end = reply.find("{"), reply.rfind("}")
    return reply[start:end + 1] if start != -1 and end > start else reply


def _clean_source(source):
    """Turn "[Source: notes.pdf#4]" into "notes.pdf#4"; anything else is returned as it was.

    Why added (q05 fix): the model sometimes copies the whole passage label into
    "sources" instead of just file#page. Removing the wrapper lets it match the
    passage. A made-up source still won't match, so it is still rejected.
    """
    if not isinstance(source, str):
        return source  # not text: left as it is, so check 3 rejects it
    return source.strip().strip("[]").removeprefix("Source:").strip()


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
    # Previous version (starter), kept for reference:
    # return Answer(text=reply.strip(), sources=[], covered=True)
    # Why changed (Milestone 3): the starter trusted any reply. Now each reply is
    # checked, and a bad one raises an error so generate_answer can ask again.

    # Check 1: the reply is JSON (json.loads raises a ValueError if it isn't).
    # data = json.loads(_strip_fences(reply))   # previous version
    data = json.loads(_extract_json(reply))
    # Check 2: it is a JSON object with all three fields, each of the right type.
    if not isinstance(data, dict) or any(not isinstance(data.get(k), t) for k, t in FIELDS.items()):
        raise ValueError('The reply must be a JSON object with "answer" (text), "sources" (list) and "covered" (true/false).')
    # Check 3: every source names one of the passages the model was given.
    given = {chunk.where(): chunk for chunk in chunks}
    # Previous version, kept for reference:
    # unknown = [s for s in data["sources"] if not isinstance(s, str) or s not in given]
    # Why changed (q05 fix): clean each source first, so "[Source: x.pdf#1]" matches "x.pdf#1".
    cited = [_clean_source(s) for s in data["sources"]]
    unknown = [s for s in cited if not isinstance(s, str) or s not in given]
    if unknown:
        raise ValueError(f"These sources were not among the passages given: {unknown}")
    # Turn each cited source into a Source; dict.fromkeys drops any listed twice.
    # Previous version, kept for reference:
    # sources = [Source(given[s].source, given[s].first_page, given[s].last_page) for s in dict.fromkeys(data["sources"])]
    sources = [Source(given[s].source, given[s].first_page, given[s].last_page) for s in dict.fromkeys(cited)]
    return Answer(text=data["answer"], sources=sources, covered=data["covered"])

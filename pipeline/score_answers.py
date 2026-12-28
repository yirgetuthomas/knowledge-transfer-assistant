"""Milestone 4: Evaluation. Scoring the answers.

This file scores one answer. `python run_eval.py` calls both functions here
for every question in your questions file and averages the results into one
line of results.csv.

The starter has one check: does the answer contain the expected phrase? In
this milestone you add checks that code can do exactly, and a second AI
model that scores the things that need judgment.
"""

import json  # added (Milestone 4): the judge replies with a JSON object

from helpers import models  # added (Milestone 4): judge_chat sends messages to the judge model
from helpers.questions import Question
from helpers.shapes import Answer, Chunk
from pipeline.generate import _extract_json, _label  # added (Milestone 4): reuse, see judge()

# The two scores the judge gives. _read_verdict checks that each one is true or false.
VERDICTS = ("supported", "answers_question")

# Why added (Milestone 4): the judge's instructions. The two strict rules (numbers
# must match; a decline does not answer) come from the docstring of judge(): without
# them, made-up amounts pass and an assistant that always declines scores well.
# "reason" comes first so the model explains itself before it commits to a verdict.
JUDGE_PROMPT = """You are a strict grader. You check one answer from a document assistant
against the passages the assistant was given. Use only the passages, never your own knowledge.

Decide two things:

1. supported: true only if every claim in the answer is stated in the passages.
   A number, amount, date or name that is missing from the passages, or differs from
   them, makes the answer NOT supported. Example: the passage says $3, the answer says $5: false.
2. answers_question: true only if the answer gives the information the question asks for.
   - A reply that only says the documents don't cover the question, or declines,
     does NOT answer the question: false.
   - If the question asks for several things (for example all the steps) and the
     passages have them, an answer that leaves some out does NOT answer it: false.

Reply with only a JSON object, the reason first:
{"reason": "<one or two sentences explaining both decisions>", "supported": true or false, "answers_question": true or false}"""


def code_checks(question: Question, answer: Answer, chunks: list[Chunk]) -> dict[str, bool]:
    """Checks that code can do exactly. Return a name and True or False for each.

    A check belongs here when there is one right answer that code can work
    out, with no judgment: comparing text, comparing file names and page
    numbers, counting.

    `question` is one line of your questions file: see Question in
    helpers/questions.py. `chunks` are the passages the search returned.

    `phrase_match` must stay in the result: the results table has a column
    for it. The checks you add are shown for each question in the `checks`
    column of the runs file. They have no column in results.csv.

    Starter version: one check. The answer must contain the expected phrase
    exactly as written in your questions file (capital letters don't matter).
    An answer that says "five minutes" fails a phrase of "5 minutes".
    """
    # # Previous version (starter): phrase_match only
    # return {
    #     "phrase_match": bool(question.expected_phrase)
    #     and question.expected_phrase.lower() in answer.text.lower(),
    # }

    # Every (file, page) the search actually returned
    retrieved = {(c.source, p) for c in chunks for p in range(c.first_page, c.last_page + 1)}
    # Every (file, page) the answer says it used
    cited = {(s.source, s.first_page) for s in answer.sources}

    return {
        # Starter check: the answer contains the expected phrase
        "phrase_match": bool(question.expected_phrase)
        and question.expected_phrase.lower() in answer.text.lower(),
        # New: every source the answer cites was really retrieved (no made-up sources)
        "sources_retrieved": cited <= retrieved,
        # New: the answer says "not covered" only when the question really has no answer in the documents
        "covered_correctly": answer.covered == question.answerable,
    }


def judge(question: str, answer: Answer, chunks: list[Chunk]) -> dict | None:
    """Ask a second AI model to score the answer the way you would.

    Return a dictionary like this, or None to skip the judge:

        {"supported": True, "answers_question": False, "reason": "..."}

    supported: everything in the answer is supported by the passages.
    answers_question: the answer responds to what was asked.

    `question` is the question as text. `chunks` are the passages the
    assistant was given.

    Two things the judge must get right:

    - An answer with a number, amount or name that the passages don't have
      is not supported.
    - A reply that only says the documents don't cover the question does
      not answer the question. Without this rule, an assistant that
      declines every question would score well.

    The reason is shown in the runs file, so have the judge write down why
    it decided what it did. Ask for the reason first and the verdict after
    it, in a format your code can read. If a reply from the judge can't be
    read, use None for that score and say so in the reason.

    models.judge_chat in helpers/models.py sends messages to the model
    named JUDGE_MODEL in .env, or to your chat model when that is blank.
    A reason and a verdict can be longer than a chat answer, so pass a
    larger limit: models.judge_chat(messages, max_tokens=2000)

    Starter version: returns None, which leaves both columns of the results
    table blank.
    """
    # Previous version (starter), kept for reference:
    # return None
    # Why changed (Milestone 4): a second model now scores each answer.
    # Passages are labeled with the assistant's own _label, so the judge sees them
    # exactly as the assistant did.
    passages = "\n\n".join(f"{_label(chunk)}\n{chunk.text}" for chunk in chunks)
    messages = [
        {"role": "system", "content": JUDGE_PROMPT},
        {"role": "user", "content": f"PASSAGES:\n{passages}\n\nQUESTION:\n{question}\n\nANSWER:\n{answer.text}"},
    ]
    # temperature=0: the same answer should get the same verdict on every run
    reply = models.judge_chat(messages, max_tokens=2000, temperature=0)
    return _read_verdict(reply)


def _read_verdict(reply: str) -> dict:
    """Turn the judge's reply into {"supported", "answers_question", "reason"}.

    Why added (Milestone 4): if the reply can't be read, both scores are None and
    the reason says why, so one bad reply leaves a blank score instead of crashing the run.
    """
    try:
        verdict = json.loads(_extract_json(reply))  # reuse: strips ```json fences and extra text
        if not isinstance(verdict, dict) or not all(isinstance(verdict.get(k), bool) for k in VERDICTS):
            raise ValueError("supported and answers_question must both be true or false")
    except ValueError as error:  # json.JSONDecodeError is a ValueError too
        return {**dict.fromkeys(VERDICTS), "reason": f"Judge reply could not be read ({error}): {reply[:200]}"}
    return {**{k: verdict[k] for k in VERDICTS}, "reason": str(verdict.get("reason", ""))}

"""Milestone 4: Evaluation. Scoring the answers.

This file scores one answer. `python run_eval.py` calls both functions here
for every question in your questions file and averages the results into one
line of results.csv.

The starter has one check: does the answer contain the expected phrase? In
this milestone you add checks that code can do exactly, and a second AI
model that scores the things that need judgment.
"""

from helpers.questions import Question
from helpers.shapes import Answer, Chunk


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
    return {
        "phrase_match": bool(question.expected_phrase)
        and question.expected_phrase.lower() in answer.text.lower(),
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
    return None

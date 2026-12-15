"""Runs every test question through the assistant and records what happened.

You don't need to change this file. `python run_eval.py` uses it.

For each question it asks your assistant, then calls your scoring functions
in pipeline/score_search.py and pipeline/score_answers.py. It writes two things:

    runs/<time>-<label>.csv   one line per question, with everything you
                              need to see why an answer was right or wrong
    results.csv               one new line that sums up the whole run
"""

import csv
import re
import time
from datetime import datetime
from pathlib import Path

from assistant import answer_question
from pipeline.score_answers import code_checks, judge
from pipeline.score_search import retrieval_scores
from helpers import config, models
from helpers.questions import Question

RESULT_COLUMNS = ["when", "label", "questions", "recall", "precision", "phrase_match", "declined_correctly",
                  "supported", "answers_question", "seconds", "tokens", "est_cost", "settings"]
DETAIL_COLUMNS = ["id", "question", "expected_answer", "answer", "said_covered", "cited", "expected_sources",
                  "retrieved", "recall", "precision", "checks", "judge", "seconds", "error"]


def average(values) -> str:
    """The average of the values that exist, as text. Blank when there are none."""
    numbers = [float(value) for value in values if value is not None]
    return f"{sum(numbers) / len(numbers):.2f}" if numbers else ""


def run_one(question: Question) -> dict:
    """Ask one question and score the result."""
    started = time.time()
    row = {"id": question.id, "question": question.question, "expected_answer": question.expected_answer,
           "expected_sources": "; ".join(s.where() for s in question.sources), "_answerable": question.answerable}
    try:
        answer, chunks = answer_question(question.question)
        recall = precision = None
        if question.answerable:
            recall, precision = retrieval_scores(chunks, question.sources)
        checks = code_checks(question, answer, chunks) or {}
        verdict = judge(question.question, answer, chunks)  # None until Milestone 4
    except Exception as error:  # one failed question should not stop the whole run
        row.update(error=f"{type(error).__name__}: {error}", seconds=f"{time.time() - started:.1f}")
        return row

    row.update(
        answer=answer.text, said_covered=answer.covered,
        cited="; ".join(source.where() for source in answer.sources),
        retrieved="; ".join(chunk.where() for chunk in chunks),
        recall=recall, precision=precision,
        checks="; ".join(f"{name}={'pass' if passed else 'fail'}" for name, passed in checks.items()),
        judge="" if verdict is None else "; ".join(f"{name}={value}" for name, value in verdict.items()),
        seconds=f"{time.time() - started:.1f}",
        _checks=checks, _verdict=verdict, _covered=answer.covered,
    )
    return row


def run_all(questions: list[Question], label: str, root: Path = config.ROOT) -> dict:
    models.reset_usage()
    started = time.time()
    rows = []
    for number, question in enumerate(questions, start=1):
        print(f"  {number:>2}/{len(questions)}  {question.question[:70]}")
        rows.append(run_one(question))

    answered = [row for row in rows if "error" not in row]
    answerable = [row for row in answered if row["_answerable"]]
    unanswerable = [row for row in answered if not row["_answerable"]]
    used = models.usage
    summary = {
        "when": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "label": label,
        "questions": len(questions),
        "recall": average(row["recall"] for row in answerable),
        "precision": average(row["precision"] for row in answerable),
        # Share of answerable questions whose answer contains the expected phrase.
        "phrase_match": average(row["_checks"].get("phrase_match") for row in answerable),
        # Share of unanswerable questions where the assistant said the documents don't cover it.
        "declined_correctly": average(not row["_covered"] for row in unanswerable),
        "supported": average(row["_verdict"].get("supported") for row in answered if row["_verdict"]),
        # Answerable questions only: a correct "the documents don't cover this" doesn't answer the question.
        "answers_question": average(row["_verdict"].get("answers_question") for row in answerable if row["_verdict"]),
        "seconds": f"{time.time() - started:.0f}",
        "tokens": sum(used.values()),
        "est_cost": f"{models.estimate_cost():.4f}",
        "settings": config.settings_summary(),
    }

    runs = root / "runs"
    runs.mkdir(exist_ok=True)
    safe_label = re.sub(r"[^A-Za-z0-9]+", "-", label).strip("-").lower() or "run"
    detail_path = runs / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{safe_label}.csv"
    with open(detail_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=DETAIL_COLUMNS, quoting=csv.QUOTE_ALL, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: ("" if value is None else value) for key, value in row.items()})

    results_path = root / "results.csv"
    is_new = not results_path.exists() or results_path.stat().st_size == 0
    with open(results_path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=RESULT_COLUMNS, quoting=csv.QUOTE_ALL)
        if is_new:
            writer.writeheader()
        writer.writerow(summary)

    summary["_requests"] = dict(models.requests)
    summary["_costs"] = models.costs()
    summary["_detail_path"] = detail_path
    summary["_errors"] = [row for row in rows if "error" in row]
    return summary

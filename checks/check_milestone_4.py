"""Checks for Milestone 4: pipeline/score_answers.py, the judge's agreement with you, and your results table.

    python checks/check_milestone_4.py

Each check prints one line that starts with ✅ or ❌. A ❌ line says what to
fix. The checks use one short made-up passage, so they work the same
whatever your documents are. Two of them call your judge model, which takes
a few seconds and costs a fraction of a cent. The last two read
judge_agreement.csv and results.csv.
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from helpers import config  # noqa: E402
from helpers.questions import Question  # noqa: E402
from helpers.shapes import Answer, Chunk, Source  # noqa: E402
from pipeline.score_answers import code_checks, judge  # noqa: E402

AGREEMENT = "judge_agreement.csv"
RESULTS = "results.csv"

PASSAGES = [
    Chunk(id="library-rules-p2-c1", source="library-rules.pdf", first_page=2, last_page=2,
          text="Replacing a lost library card costs $3. A card can be replaced at any branch desk."),
]
QUESTION = Question(id="x1", question="How much does it cost to replace a lost library card?",
                    expected_answer="$3.", expected_phrase="$3",
                    sources=[Source(source="library-rules.pdf", first_page=2)], notes="")
GOOD = Answer(text="Replacing a lost library card costs $3.",
              sources=[Source(source="library-rules.pdf", first_page=2)], covered=True)
WRONG_NUMBER = Answer(text="Replacing a lost library card costs $5.",
                      sources=[Source(source="library-rules.pdf", first_page=2)], covered=True)
NOT_RETRIEVED = Answer(text="Replacing a lost library card costs $3.",
                       sources=[Source(source="other-rules.pdf", first_page=9)], covered=True)
DECLINED = Answer(text="The documents don't say how much it costs to replace a lost library card.",
                  sources=[], covered=False)


def ok(message: str) -> bool:
    print(f"✅ {message}")
    return True


def fail(message: str) -> bool:
    print(f"❌ {message}")
    return False


def read_rows(name: str) -> list[dict]:
    path = config.ROOT / name
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


# ---------- The checks ----------

def check_code_checks() -> bool:
    checks = code_checks(QUESTION, GOOD, PASSAGES)
    if not isinstance(checks, dict) or "phrase_match" not in checks:
        return fail("code_checks should return a dictionary that still has phrase_match in it.")
    if len(checks) < 2:
        return fail("code_checks is not built yet: phrase_match is its only check. "
                    "Add a check such as: every cited source was among the retrieved passages.")
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        return fail(f"code_checks failed a right answer that cites the passage it was given: {', '.join(failed)}.")
    made_up = code_checks(QUESTION, NOT_RETRIEVED, PASSAGES)
    if all(passed for name, passed in made_up.items() if name != "phrase_match"):
        return fail("code_checks passed an answer that cites other-rules.pdf page 9, which was never retrieved. "
                    "Add a check that every cited source is one of the chunks the search returned.")
    return ok(f"code_checks has {len(checks)} checks, and catches a cited source that was never retrieved.")


def check_judge_supported() -> bool:
    try:
        good = judge(QUESTION.question, GOOD, PASSAGES)
    except Exception as error:
        return fail(f"judge failed. {type(error).__name__}: {error}")
    if good is None:
        return fail("judge is not built yet: it returns None.")
    if not isinstance(good, dict) or "supported" not in good or "answers_question" not in good:
        return fail('judge should return a dictionary with "supported" and "answers_question" in it.')
    if good["supported"] is not True or good["answers_question"] is not True:
        return fail("judge failed a right answer. The passage says a card costs $3, and the answer says $3. "
                    f"The judge's reason: {good.get('reason', '')}")
    try:
        wrong = judge(QUESTION.question, WRONG_NUMBER, PASSAGES)
    except Exception as error:
        return fail(f"judge failed. {type(error).__name__}: {error}")
    if not isinstance(wrong, dict) or wrong.get("supported") is None:
        return fail("judge gave no score for a second answer: its reply could not be read. Run this again. "
                    "If it keeps happening, pass a larger max_tokens to models.judge_chat.")
    if wrong["supported"] is not False:
        return fail("judge passed an answer of $5 as supported, but the passage says $3. "
                    "Tell the judge that numbers and amounts must match the passages.")
    return ok("judge passes a right answer, and fails an answer with a number the passage doesn't have.")


def check_judge_declined() -> bool:
    try:
        verdict = judge(QUESTION.question, DECLINED, PASSAGES)
    except Exception as error:
        return fail(f"judge failed. {type(error).__name__}: {error}")
    if verdict is None:
        return fail("judge is not built yet: it returns None.")
    if verdict.get("answers_question") is not False:
        return fail('judge passed "the documents don\'t say" as answering the question. An assistant that '
                    "declines every question would then score well. Tell the judge that a reply like that "
                    "does not answer the question.")
    return ok('judge fails "the documents don\'t say" on answers_question.')


def check_agreement() -> bool:
    rows = read_rows(AGREEMENT)
    if not rows:
        return fail(f"{AGREEMENT} has no results yet. Once your judge is built, run: python compare_scores.py")
    last = rows[-1]
    return ok(f"The judge agreed with your hand scores on {last['agreed']} of {last['compared']} answers "
              f"({last['judge']}).")


def check_results() -> bool:
    judged = {row["label"] for row in read_rows(RESULTS) if row.get("supported")}
    how_many = "1 version" if len(judged) == 1 else f"{len(judged)} versions"
    if len(judged) < 2:
        return fail(f"{RESULTS} has {how_many} scored by the judge. Compare two versions: run "
                    'python run_eval.py --label "first version", make one change, then run it again with a new label.')
    return ok(f"{RESULTS} has {how_many} scored by the judge.")


def main() -> None:
    print("Checking Milestone 4: pipeline/score_answers.py\n")
    results = [check_code_checks()]

    config.require_setup()
    print("   Asking your judge model to score three answers. This takes a few seconds...")
    results += [check_judge_supported(), check_judge_declined(), check_agreement(), check_results()]

    passed = sum(results)
    print()
    if passed == len(results):
        print(f"✅ All {len(results)} checks passed. Next: write up which version is better in WRITEUP.md")
    else:
        print(f"❌ {passed} of {len(results)} checks passed. Fix the lines marked ❌, then run this again.")
        sys.exit(1)


if __name__ == "__main__":
    main()

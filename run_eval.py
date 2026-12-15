"""Runs your test questions and adds one line to results.csv.

    python run_eval.py --label "starter"

The label is your name for this version of the assistant, like
"paragraph chunks" or "search by meaning". Run this after every change, so
your results table shows what each change did.
"""

import argparse

from helpers import config, pinecone_calls
from helpers.eval_run import run_all
from helpers.questions import load_questions
from helpers.reading import find_documents


def show(name: str, value: str, note: str = "") -> None:
    print(f"   {name:<20} {value if value != '' else 'not measured yet':<18} {note}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the test questions and record the scores.")
    parser.add_argument("--label", required=True, help='your name for this version, like "starter"')
    label = parser.parse_args().label

    config.require_setup()
    settings = config.settings
    problem = pinecone_calls.check_embed_model()
    if problem:
        raise SystemExit(f"❌ {problem}")

    documents = {path.name for path in find_documents(config.ROOT / settings.documents_folder)}
    questions = load_questions(config.ROOT / settings.questions_file, known_files=documents)
    unanswerable = sum(1 for question in questions if not question.answerable)
    print(f"Running {len(questions)} questions from {settings.questions_file} "
          f"({unanswerable} that the documents can't answer)")

    summary = run_all(questions, label)

    print(f'\nResults for "{label}"')
    show("recall", summary["recall"], "the search found the right place")
    show("precision", summary["precision"], "what the search returned was relevant")
    show("phrase_match", summary["phrase_match"], "the answer contains the expected phrase")
    show("declined_correctly", summary["declined_correctly"], "it said so when the documents don't cover it")
    show("supported", summary["supported"], "judge: the passages back up the answer")
    show("answers_question", summary["answers_question"], "judge: it responds to what was asked")
    print(f"   {summary['seconds']} seconds, {summary['tokens']} tokens, estimated cost ${summary['est_cost']}")

    # Each question sends several requests to models, and each one costs money.
    print("\n   Requests to models, and their estimated cost:")
    for kind, count in summary["_requests"].items():
        print(f"   {kind:<10} {count:>4} requests  {count / len(questions):>4.1f} per question  "
              f"${summary['_costs'][kind]:.4f}")
    for row in summary["_errors"]:
        print(f"   ❌ {row['id']} failed: {row['error']}")
    print(f"\n✅ Added a line to results.csv. Every answer is in {summary['_detail_path'].relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()

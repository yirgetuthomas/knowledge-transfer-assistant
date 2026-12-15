"""Compares the judge's scores with your hand scores, and records how often they agree.

    python compare_scores.py

You don't need to change this file. Run it after the judge in
pipeline/score_answers.py is built and you have scored answers by hand in
hand_scores.csv.

For each answer you scored, it takes the question and the answer from the
runs file you scored, finds the passages again with your search, and asks
your judge. The judge counts an answer as correct when it passes both
scores: supported and answers_question. Then it compares that with your
`correct` column.

It prints every answer where you and the judge disagree, with the judge's
reasons, and adds one line to judge_agreement.csv.

Only questions your documents can answer are compared. For the others, the
right reply is "the documents don't cover this", and the judge is meant to
fail that reply on answers_question.
"""

import csv
from datetime import datetime

from helpers import config, pinecone_calls
from helpers.questions import load_questions
from helpers.reading import find_documents
from helpers.shapes import Answer
from pipeline.retrieve import search
from pipeline.score_answers import judge

HAND_SCORES = config.ROOT / "hand_scores.csv"
AGREEMENT = config.ROOT / "judge_agreement.csv"
AGREEMENT_COLUMNS = ["when", "run", "judge", "compared", "agreed", "agreement"]


def read_csv(path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def main() -> None:
    config.require_setup()
    settings = config.settings
    problem = pinecone_calls.check_embed_model()
    if problem:
        raise SystemExit(f"❌ {problem}")

    scores = [row for row in read_csv(HAND_SCORES) if row.get("id", "").strip()] if HAND_SCORES.exists() else []
    if not scores:
        raise SystemExit("❌ hand_scores.csv has no scores yet. Score at least ten answers by hand first.\n"
                         '   The section "Scoring answers by hand" in project_2_instructions.md says how.')

    documents = {path.name for path in find_documents(config.ROOT / settings.documents_folder)}
    questions = {q.id: q for q in load_questions(config.ROOT / settings.questions_file, known_files=documents)}

    runs = {}
    for name in sorted({row["run"].strip() for row in scores}):
        path = config.ROOT / "runs" / name
        if not path.exists():
            raise SystemExit(f'❌ hand_scores.csv names the run "{name}", but there is no such file in the runs folder.\n'
                             "   Fix the run column so it matches a file name in the runs folder.")
        runs[name] = {row["id"]: row for row in read_csv(path)}

    compared = agreed = skipped = 0
    passages_changed = []
    disagreements = []
    for row in scores:
        question = questions.get(row["id"].strip())
        answered = runs[row["run"].strip()].get(row["id"].strip())
        if question is None or answered is None or answered.get("error"):
            print(f"   Skipped {row['id']}: it is not in your questions file, or not answered in {row['run']}.")
            continue
        if not question.answerable:
            skipped += 1
            continue

        print(f"  {row['id']}  {question.question[:70]}")
        chunks = search(question.question, settings.top_k)
        if "; ".join(chunk.where() for chunk in chunks) != answered["retrieved"]:
            passages_changed.append(row["id"])
        answer = Answer(text=answered["answer"], covered=answered["said_covered"] == "True")
        verdict = judge(question.question, answer, chunks)
        if verdict is None:
            raise SystemExit("❌ judge in pipeline/score_answers.py is not built yet: it returns None.\n"
                             "   Build it first, then run: python compare_scores.py")
        if verdict["supported"] is None or verdict["answers_question"] is None:
            print(f"   ❌ {row['id']}: the judge's reply could not be read, so it is left out.")
            continue

        judge_says = verdict["supported"] and verdict["answers_question"]
        you_say = row["correct"].strip().lower() == "yes"
        compared += 1
        if judge_says == you_say:
            agreed += 1
        else:
            disagreements.append((row["id"], you_say, judge_says, verdict["reason"]))

    if compared == 0:
        raise SystemExit("❌ None of your hand scores could be compared. Check the id and run columns of hand_scores.csv.\n"
                         "   If you changed questions_file in settings.toml since those runs, set it back to the file they used.")

    print()
    for question_id, you_say, judge_says, reason in disagreements:
        print(f"{question_id}: you said {'correct' if you_say else 'wrong'}, "
              f"the judge said {'correct' if judge_says else 'wrong'}.\n   {reason}\n")
    if skipped:
        print(f"Left out {skipped} questions your documents can't answer.")
    if passages_changed:
        print(f"⚠️  The search found different passages this time for {', '.join(passages_changed)}.\n"
              "   The judge saw these passages, not the ones the answer was written from. If you changed\n"
              "   search_mode or top_k since that run, set them back to what the run used (see its line in\n"
              "   results.csv) and run this again.")

    is_new = not AGREEMENT.exists() or AGREEMENT.stat().st_size == 0
    with open(AGREEMENT, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=AGREEMENT_COLUMNS, quoting=csv.QUOTE_ALL)
        if is_new:
            writer.writeheader()
        writer.writerow({"when": datetime.now().strftime("%Y-%m-%d %H:%M"),
                         "run": "; ".join(sorted(runs)), "judge": config.JUDGE_MODEL,
                         "compared": compared, "agreed": agreed, "agreement": f"{agreed / compared:.2f}"})

    print(f"✅ The judge agreed with you on {agreed} of {compared} answers ({agreed / compared:.0%}). "
          "Added a line to judge_agreement.csv.")


if __name__ == "__main__":
    main()

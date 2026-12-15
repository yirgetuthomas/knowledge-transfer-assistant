"""Checks for Milestone 3: pipeline/generate.py, and your hand scores.

    python checks/check_milestone_3.py

Each check prints one line that starts with ✅ or ❌. A ❌ line says what to
fix. The checks use two short made-up passages, so they work the same
whatever your documents are. Two of them call your chat model, which takes
a few seconds and costs a fraction of a cent. The last check reads
hand_scores.csv.
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from helpers import config, models  # noqa: E402
from helpers.shapes import Answer, Chunk  # noqa: E402
from pipeline.generate import build_prompt, generate_answer, read_reply  # noqa: E402

SCORES_NEEDED = 10
HAND_SCORES = "hand_scores.csv"

PASSAGES = [
    Chunk(id="library-rules-p2-c1", source="library-rules.pdf", first_page=2, last_page=2,
          text="Replacing a lost library card costs $3. A card can be replaced at any branch desk."),
    Chunk(id="garden-guide-p5-c1", source="garden-guide.pdf", first_page=5, last_page=5,
          text="Tomato plants need at least six hours of direct sun each day."),
]
QUESTION = "How much does it cost to replace a lost library card?"
OTHER_QUESTION = "What is the speed limit on Harbor Road?"
NOT_A_REPLY = "Hello! I am not sure what you would like me to do."

real_chat = models.chat
real_replies = []  # what the model sent back during these checks


def recording_chat(messages, *args, **options):
    reply = real_chat(messages, *args, **options)
    real_replies.append(reply)
    return reply


def ok(message: str) -> bool:
    print(f"✅ {message}")
    return True


def fail(message: str) -> bool:
    print(f"❌ {message}")
    return False


def given(source) -> bool:
    """Is this source one of the made-up passages?"""
    return any(source.source == chunk.source and source.first_page == chunk.first_page for chunk in PASSAGES)


# ---------- The checks ----------

def check_build_prompt() -> bool:
    messages = build_prompt(QUESTION, PASSAGES)
    if (not isinstance(messages, list) or not messages
            or not all(isinstance(m, dict) and "role" in m and "content" in m for m in messages)):
        return fail('build_prompt should return a list of messages, each like {"role": ..., "content": ...}.')
    everything = "\n".join(str(message["content"]) for message in messages)
    if QUESTION not in everything:
        return fail("build_prompt left the question out of the messages.")
    for chunk in PASSAGES:
        if chunk.text not in everything:
            return fail("build_prompt left out the text of a passage. Every chunk it is given should be in the messages.")
    if not all(chunk.source in everything for chunk in PASSAGES):
        return fail("build_prompt is not built yet: the passages are not labeled with their file and page, "
                    "so the model can't say where an answer came from.")
    return ok("build_prompt gives the model the question and every passage, each labeled with its file.")


def check_read_reply() -> bool:
    try:
        result = read_reply(NOT_A_REPLY, PASSAGES)
    except Exception:  # any error counts as refusing; ValueError is the usual choice
        return ok("read_reply refuses a reply that is not structured data.")
    if isinstance(result, Answer) and result.text == NOT_A_REPLY:
        return fail("read_reply is not built yet: it passes on any reply as the answer.")
    return fail("read_reply accepted a reply that is not structured data. It should raise an error, like a ValueError.")


def check_answer_with_sources() -> bool:
    real_replies.clear()
    models.chat = recording_chat
    try:
        answer = generate_answer(QUESTION, PASSAGES)
    except Exception as error:
        return fail(f"generate_answer failed on a question the passages answer. {type(error).__name__}: {error}")
    finally:
        models.chat = real_chat
    if not isinstance(answer, Answer):
        return fail("generate_answer should return an Answer.")
    if not answer.sources:
        return fail("generate_answer is not built yet: the answer lists no sources. "
                    f'The question was "{QUESTION}" and the answer was "{answer.text[:100]}".')
    if not all(given(source) for source in answer.sources):
        listed = ", ".join(source.where() for source in answer.sources)
        return fail(f"The answer lists a source that was not one of the passages given ({listed}). "
                    "read_reply should refuse a reply like that.")
    if not answer.covered:
        return fail("The passages answer the question, but the answer came back with covered = False.")
    if "$3" not in answer.text:
        return fail(f'The passage says the card costs $3, but the answer was "{answer.text[:100]}".')
    return ok("generate_answer answers from the passages and lists a source that was given.")


def check_declines() -> bool:
    try:
        answer = generate_answer(OTHER_QUESTION, PASSAGES)
    except Exception as error:
        return fail(f"generate_answer failed on a question the passages don't answer. {type(error).__name__}: {error}")
    if answer.covered:
        return fail("generate_answer is not built yet for questions the documents don't cover: it was asked "
                    f'"{OTHER_QUESTION}" with passages about a library and a garden, and came back with '
                    "covered = True. Your prompt should tell the model to say so, and covered should be False.")
    return ok("generate_answer says so when the passages don't cover the question (covered = False).")


def check_retry() -> bool:
    """The model's first reply is replaced with one that can't be read. A second call should follow."""
    if not real_replies:
        return fail("The retry can't be checked until generate_answer returns an answer with sources.\n"
                    "   If the check for sources passed, generate.py is calling the model some other way than "
                    "models.chat(...). Change it back: this check depends on it.")
    good_reply = real_replies[-1]
    replies = [NOT_A_REPLY, good_reply, good_reply]
    calls = []

    def pretend_chat(messages, *args, **options):
        calls.append(messages)
        return replies[len(calls) - 1]

    models.chat = pretend_chat
    try:
        answer = generate_answer(QUESTION, PASSAGES)
    except Exception as error:
        return fail("generate_answer got one reply it could not read and stopped, without asking again. "
                    f"({type(error).__name__}: {error})")
    finally:
        models.chat = real_chat
    if len(calls) < 2 or answer.text == NOT_A_REPLY:
        return fail("generate_answer is not built yet: when a reply can't be read, it should ask the model once more.")
    return ok("generate_answer asks once more when the first reply can't be read.")


def check_hand_scores() -> bool:
    path = config.ROOT / HAND_SCORES
    if not path.exists():
        return fail(f"{HAND_SCORES} is missing. It holds your scores for at least {SCORES_NEEDED} answers.")
    with open(path, newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    if len(rows) < SCORES_NEEDED:
        return fail(f"{HAND_SCORES} has {len(rows)} answers scored. Score at least {SCORES_NEEDED}: "
                    "the section on scoring answers by hand in project_2_instructions.md says how.")
    for line, row in enumerate(rows, start=2):
        correct = (row.get("correct") or "").strip().lower()
        went_wrong = (row.get("went_wrong") or "").strip().lower()
        if correct not in ("yes", "no"):
            return fail(f'{HAND_SCORES} line {line}: "correct" should be yes or no.')
        if correct == "no" and went_wrong not in ("search", "answer"):
            return fail(f'{HAND_SCORES} line {line}: the answer is marked wrong, so "went_wrong" should be '
                        "search (the right passage was not found) or answer (it was found, and the answer is still wrong).")
        if not (config.ROOT / "runs" / (row.get("run") or "").strip()).is_file():
            return fail(f'{HAND_SCORES} line {line}: "run" should be the name of the file in the runs folder '
                        "that the answer is in.")
    wrong = sum(1 for row in rows if row["correct"].strip().lower() == "no")
    return ok(f"{HAND_SCORES} has {len(rows)} answers scored by hand: {len(rows) - wrong} correct, {wrong} wrong.")


def main() -> None:
    print("Checking Milestone 3: pipeline/generate.py\n")
    results = [check_build_prompt(), check_read_reply()]

    config.require_setup()
    print("   Asking your chat model two questions. This takes a few seconds...")
    results += [check_answer_with_sources(), check_declines(), check_retry(), check_hand_scores()]

    passed = sum(results)
    print()
    if passed == len(results):
        print(f"✅ All {len(results)} checks passed. Next: streamlit run streamlit_app.py")
    else:
        print(f"❌ {passed} of {len(results)} checks passed. Fix the lines marked ❌, then run this again.")
        sys.exit(1)


if __name__ == "__main__":
    main()

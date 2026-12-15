"""Checks for Milestone 2: pipeline/retrieve.py, pipeline/score_search.py and your questions file.

    python checks/check_milestone_2.py

Each check prints one line that starts with ✅ or ❌. A ❌ line says what to
fix. The first check uses made-up chunks, so it needs no services. The two
search checks use your index in Pinecone: they take one chunk's own text
and search for it, so that chunk should come back near the top. Each
search costs a fraction of a cent. The last two checks read search_mode in
settings.toml and your questions file.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from helpers import config, pinecone_calls  # noqa: E402
from helpers.questions import load_questions  # noqa: E402
from helpers.reading import find_documents  # noqa: E402
from helpers.shapes import Chunk, Source  # noqa: E402
from pipeline.retrieve import search_by_meaning, search_improved  # noqa: E402
from pipeline.score_search import retrieval_scores  # noqa: E402

K = config.settings.top_k
MARKED_NEEDED = 10


def ok(message: str) -> bool:
    print(f"✅ {message}")
    return True


def fail(message: str) -> bool:
    print(f"❌ {message}")
    return False


def made_up_chunk(chunk_id: str, source: str, first_page: int, last_page: int) -> Chunk:
    return Chunk(id=chunk_id, source=source, first_page=first_page, last_page=last_page, text="Some text.")


# ---------- The checks ----------

def check_retrieval_scores() -> bool:
    # The answer is on rules.pdf page 3 and on notes.pdf page 1.
    expected = [Source("rules.pdf", 3), Source("notes.pdf", 1)]
    found = [
        made_up_chunk("a", "rules.pdf", 2, 3),  # runs from page 2 onto page 3: relevant
        made_up_chunk("b", "rules.pdf", 4, 4),  # right file, wrong page
        made_up_chunk("c", "notes.pdf", 2, 2),  # right file, wrong page
        made_up_chunk("d", "other.pdf", 3, 3),  # right page, wrong file
    ]
    result = retrieval_scores(found, expected)
    if result == (None, None):
        return fail("retrieval_scores is not built yet: it returns (None, None).")
    try:
        recall, precision = result
    except (TypeError, ValueError):
        return fail(f"retrieval_scores should return two numbers, (recall, precision). It returned {result!r}.")

    problems = []
    if recall is None or abs(recall - 0.5) > 0.001:
        problems.append(f"recall should be 0.5 (one of the two expected places was found), not {recall}")
    if precision is None or abs(precision - 0.25) > 0.001:
        problems.append(f"precision should be 0.25 (one of the four chunks was relevant), not {precision}. "
                        "A chunk is relevant when its file matches and the expected page is between "
                        "its first_page and its last_page")
    both = retrieval_scores(found + [made_up_chunk("e", "notes.pdf", 1, 1)], expected)
    if both != (1.0, 0.4):
        problems.append(f"with a fifth chunk from notes.pdf page 1 added, the scores should be (1.0, 0.4), not {both}")
    if problems:
        return fail("retrieval_scores: " + "; ".join(problems) + ".")
    return ok("retrieval_scores gives the right recall and precision on made-up chunks.")


def pick_test_chunks() -> list[Chunk]:
    """Three chunks from your index, from the start, middle and end, each with enough text to search for."""
    chunks = [chunk for chunk in pinecone_calls.all_chunks() if len(chunk.text) >= 100]
    if not chunks:
        return []
    return [chunks[0], chunks[len(chunks) // 2], chunks[-1]]


def check_one_search(name: str, search, test_chunks: list[Chunk]) -> bool:
    """Search for each test chunk's own text. That chunk should come back in the top K."""
    for target in test_chunks:
        try:
            found = search(target.text, K)
        except NotImplementedError:
            return fail(f"{name} is not built yet.")
        except SystemExit as stop:
            return fail(f"{name} stopped: {str(stop).removeprefix('❌ ')}")
        if not isinstance(found, list) or not all(isinstance(chunk, Chunk) for chunk in found):
            return fail(f"{name} should return a list of chunks.")
        if len(found) != K:
            return fail(f"{name} returned {len(found)} chunks. It should return k ({K}, top_k in settings.toml).")
        ids = [chunk.id for chunk in found]
        if len(set(ids)) != len(ids):
            return fail(f"{name} returned the same chunk twice. When you merge lists, keep each chunk once.")
        scores = [chunk.score for chunk in found]
        if None in scores or scores != sorted(scores, reverse=True):
            return fail(f"{name} should give every chunk a score and put the best first. The scores were {scores}.")
        if target.id not in ids:
            return fail(f"{name} searched for the exact text of chunk {target.id}, and that chunk was not "
                        f"in the top {K}. Check that you search with the question you were given.")
    return ok(f"{name} returns {K} chunks, best first, and finds a chunk from its own text.")


def check_search_mode(searches_built: bool) -> bool:
    """The app and python run_eval.py use the one search named by search_mode in settings.toml."""
    mode = config.settings.search_mode
    if mode != "shared_words":
        return ok(f'search_mode in settings.toml is "{mode}", so that is the search the app and '
                  "python run_eval.py use.")
    if not searches_built:
        return fail('search_mode in settings.toml is "shared_words", the starter search. Once '
                    'search_by_meaning works, change that line to "meaning" and run: '
                    'python run_eval.py --label "meaning"')
    return fail('You built the search, but search_mode in settings.toml is still "shared_words", so the app '
                "and python run_eval.py are still using the starter search.\n"
                '   Fix: change that line to "meaning" or "improved", then run: '
                'python run_eval.py --label "meaning"')


def check_your_questions() -> bool:
    folder = config.ROOT / config.settings.documents_folder
    documents = {path.name for path in find_documents(folder)} if folder.is_dir() else set()
    try:
        questions = load_questions(config.ROOT / config.settings.questions_file, known_files=documents)
    except SystemExit as stop:
        return fail(str(stop).removeprefix("❌ "))
    marked = [question for question in questions if question.sources]
    if len(marked) < MARKED_NEEDED:
        return fail(f"{len(marked)} of your questions in {config.settings.questions_file} say where the answer "
                    f"is found. Fill in the sources column for at least {MARKED_NEEDED}, "
                    'like "file-name.pdf#3".')
    return ok(f"{len(marked)} of your {len(questions)} questions in {config.settings.questions_file} "
              "say where the answer is found.")


def main() -> None:
    print("Checking Milestone 2: pipeline/retrieve.py and pipeline/score_search.py\n")
    results = [check_retrieval_scores()]

    config.require_setup()
    searches_built = False
    problem = pinecone_calls.check_embed_model()
    if problem:
        results += [fail(problem)]
    else:
        test_chunks = pick_test_chunks()
        if not test_chunks:
            results += [fail("Your index has no chunks with text to search for. Run: python build_index.py")]
        else:
            searches = [check_one_search("search_by_meaning", search_by_meaning, test_chunks),
                        check_one_search("search_improved", search_improved, test_chunks)]
            searches_built = all(searches)
            results += searches
    results += [check_search_mode(searches_built), check_your_questions()]

    passed = sum(results)
    print()
    if passed == len(results):
        print(f"✅ All {len(results)} checks passed. Next: python run_eval.py --label \"your name for this version\"")
    else:
        print(f"❌ {passed} of {len(results)} checks passed. Fix the lines marked ❌, then run this again.")
        sys.exit(1)


if __name__ == "__main__":
    main()

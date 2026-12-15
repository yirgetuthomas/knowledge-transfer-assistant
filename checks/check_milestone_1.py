"""Checks for Milestone 1: pipeline/parse.py and pipeline/chunk.py.

    python checks/check_milestone_1.py

Each check prints one line that starts with ✅ or ❌. A ❌ line says what to
fix. The first two checks use small made-up pages, so they work the same
whatever your documents are. The third sends one page of a sample document
to your chat model, which takes about 10 seconds and costs a fraction of a
cent. The fourth reads pages_to_read_with_model in settings.toml. The last
line tries cleaning and chunking on your own documents.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from helpers import config  # noqa: E402
from helpers.reading import find_documents, read_pages  # noqa: E402
from helpers.shapes import Page  # noqa: E402
from pipeline.chunk import chunk_pages  # noqa: E402
from pipeline.parse import clean_pages, read_page_with_model  # noqa: E402

SIZE = config.settings.chunk_size


def ok(message: str) -> bool:
    print(f"✅ {message}")
    return True


def fail(message: str) -> bool:
    print(f"❌ {message}")
    return False


# ---------- Made-up pages for the checks ----------

CONTENT = [
    ["The board met in January to review the budget.", "Members asked for a new pump at the north station.",
     "The pump was ordered in February."],
    ["Rainfall was lower than usual in the spring.", "Customers were asked to water gardens in the evening.",
     "Use fell by a tenth over the summer."],
    ["Two pipes burst during the cold week in December.", "Crews repaired both within a day.",
     "No customer was without water overnight."],
    ["Next year the board will replace old meters.", "Each household will get a letter first.",
     "Questions can be sent to the main office."],
]


def made_up_report() -> list[Page]:
    """Four pages with a header, a page number, and a seal on page 1."""
    pages = []
    for number in range(1, 5):
        lines = ["Acme Water Board", "Annual Report 2025"]
        if number == 1:
            lines += list("WATERBOARDSEAL")  # one letter per line, like text printed around a seal
        lines += CONTENT[number - 1]
        if number in (2, 3):
            lines.insert(4, "Decision: approved")  # real content that appears on two pages
        lines += [f"Page {number} of 4"]
        pages.append(Page(source="acme-report.pdf", page=number, text="\n".join(lines)))
    return pages


def made_up_rules() -> list[Page]:
    """Two pages of paragraphs and a Markdown table that runs from page 1 onto page 2."""
    sentence = "Each sentence in this paragraph is plain and ends with a full stop."
    paragraph = " ".join([sentence] * max(2, SIZE // 200))
    header = "| Rule | Code | Fine |\n| --- | --- | --- |"
    rows = [f"| Rule number {n} | R-{n} | ${n * 10} |" for n in range(1, 9)]
    page_1 = "\n\n".join([f"1. {paragraph}", f"2. {paragraph}", f"3. {paragraph}",
                          header + "\n" + "\n".join(rows[:4])])
    page_2 = "\n\n".join(["\n".join(rows[4:]), f"4. {paragraph}", f"5. {paragraph}"])
    return [Page(source="rules.pdf", page=1, text=page_1), Page(source="rules.pdf", page=2, text=page_2)]


# ---------- The checks ----------

def check_clean_pages() -> bool:
    before = made_up_report()
    originals = [page.text for page in before]
    after = clean_pages(made_up_report())

    if not isinstance(after, list) or len(after) != len(before):
        return fail(f"clean_pages should return the same number of pages it was given ({len(before)}). "
                    "Return the list of pages, with each page's text cleaned.")
    if [page.text for page in after] == originals:
        return fail("clean_pages is not built yet: it returns the pages unchanged.")
    if [(p.source, p.page) for p in after] != [(p.source, p.page) for p in before]:
        return fail("clean_pages changed the order of the pages or their source and page number. "
                    "Change only each page's text.")

    text = "\n".join(page.text for page in after)
    problems = []
    if "Acme Water Board" in text or "Annual Report 2025" in text:
        problems.append("the header that is at the top of every page is still there")
    if "of 4" in text:
        problems.append('the "Page 1 of 4" page numbers are still there')
    one_letter_lines = [line for line in after[0].text.splitlines() if len(line.strip()) == 1]
    if len(one_letter_lines) >= 5:
        problems.append("the run of one-letter lines on page 1 is still there")
    removed = [line for lines in CONTENT for line in lines if line not in text]
    if removed:
        problems.append(f'real content was removed, such as "{removed[0]}"')
    if text.count("Decision: approved") < 2:
        problems.append('"Decision: approved" was removed. It appears on two of the four pages, '
                        "in the middle of the page: that is content, not a header")
    if problems:
        return fail("clean_pages: " + "; ".join(problems) + ".")
    return ok("clean_pages removes headers, page numbers and one-letter lines, and keeps the content.")


def check_chunk_pages() -> bool:
    pages = made_up_rules()
    chunks = chunk_pages(pages)
    if not chunks:
        return fail("chunk_pages returned no chunks.")

    starter = [pages[0].text[start:start + SIZE] for start in range(0, len(pages[0].text), SIZE)]
    if [chunk.text for chunk in chunks[:len(starter)]] == starter:
        return fail(f"chunk_pages is not built yet: it still cuts every {SIZE} characters, "
                    "through the middle of sentences and tables.")

    problems = []
    ids = [chunk.id for chunk in chunks]
    if len(set(ids)) != len(ids):
        problems.append("two chunks have the same id")
    for chunk in chunks:
        if chunk.source != "rules.pdf" or not 1 <= chunk.first_page <= chunk.last_page <= 2:
            problems.append(f"chunk {chunk.id} has a wrong source, first_page or last_page "
                            f"({chunk.source}, {chunk.first_page}, {chunk.last_page})")
            break
    for chunk in chunks:
        if "|" not in chunk.text and len(chunk.text) > SIZE * 1.5:
            problems.append(f"chunk {chunk.id} has {len(chunk.text)} characters, far more than "
                            f"chunk_size ({SIZE}), and no table in it")
            break
    for chunk in chunks:
        end = chunk.text.strip()[-1:]
        if end not in (".", "|"):
            problems.append(f'chunk {chunk.id} ends in the middle of a sentence: "...{chunk.text.strip()[-30:]}"')
            break

    # The table: every row must be in a chunk that also has the header row, so
    # each row can be read. Keeping the whole table in one chunk does that.
    for number in range(1, 9):
        row = f"| Rule number {number} |"
        holding = [chunk for chunk in chunks if row in chunk.text]
        if not holding:
            problems.append(f'the table row "{row}" is missing, or was cut in two')
            break
        if not any("| Rule | Code | Fine |" in chunk.text for chunk in holding):
            problems.append(f'the table row "{row}" on page 2 ended up in a chunk without the table\'s header '
                            "row. Keep a table that runs onto the next page in one chunk, or repeat its header")
            break
    table_chunks = [chunk for chunk in chunks if "| Rule | Code | Fine |" in chunk.text]
    if table_chunks and not any(chunk.last_page == 2 for chunk in table_chunks) and len(table_chunks) == 1:
        problems.append("the chunk with the table runs onto page 2, so its last_page should be 2")

    if problems:
        return fail("chunk_pages: " + "; ".join(problems) + ".")
    return ok(f"chunk_pages keeps sentences and tables whole, and a table across two pages stays readable "
              f"({len(chunks)} chunks from 2 made-up pages).")


def check_read_page_with_model() -> bool:
    config.require_setup()
    pdf = config.ROOT / "sample_documents" / "parking-permit-regulations.pdf"
    print(f"   Sending page 1 of {pdf.name} to {config.LLM_MODEL}. This takes about 10 seconds...")
    try:
        text = read_page_with_model(pdf, 1)
    except NotImplementedError:
        return fail("read_page_with_model is not built yet.")
    except SystemExit as stop:
        return fail(f"read_page_with_model stopped: {str(stop).removeprefix('❌ ')}")
    except Exception as error:
        return fail(f"read_page_with_model failed. {type(error).__name__}: {error}\n"
                    "   If the error says the model does not accept pictures, choose a model that does: "
                    "python setup_check.py --switch")
    if not isinstance(text, str) or not text.strip():
        return fail("read_page_with_model returned no text. It should return the page's text as a string.")
    # That page has a fee table. Read well, one table row holds the resident permit's code and its fee.
    table_row = [line for line in text.splitlines() if line.strip().startswith("|") and "RP-1" in line and "$40" in line]
    if not table_row:
        return fail("read_page_with_model returned text, but the fee table on that page did not come back as a "
                    'Markdown table with "RP-1" and "$40" in the same row. Check your prompt asks for tables '
                    "as Markdown tables.\n"
                    "   If it does, the reply may have been cut short (pass a larger max_tokens to models.chat), "
                    "or the wrong page was read (page_number 1 is the first page).")
    return ok(f"read_page_with_model read the fee table as a Markdown table ({len(text)} characters).")


def check_pages_to_read_with_model() -> bool:
    """The pages listed in settings.toml are the ones build_index.py reads with the model."""
    listed = [str(entry) for entry in config.settings.pages_to_read_with_model]
    if not listed:
        return fail("pages_to_read_with_model in settings.toml is empty, so python build_index.py reads every "
                    "page of your documents as plain text and never uses read_page_with_model.\n"
                    '   Fix: add the page with your worst table, written as "file-name.pdf#page-number", '
                    "then run: python build_index.py")

    folder = config.ROOT / config.settings.documents_folder
    names = {path.name for path in find_documents(folder)} if folder.is_dir() else set()
    wrong = []
    for entry in listed:
        name, _, number = entry.partition("#")
        if name not in names or not number.isdigit() or int(number) < 1:
            wrong.append(entry)
    if wrong:
        what = "this page" if len(wrong) == 1 else "these pages"
        return fail(f"pages_to_read_with_model in settings.toml names {what}, which python build_index.py cannot "
                    f"find in {config.settings.documents_folder}/ and will skip: {', '.join(wrong)}.\n"
                    '   Fix: write each page as "file-name.pdf#page-number", with the file name spelled exactly '
                    "as it is in the folder.")

    how_many = "1 page" if len(listed) == 1 else f"{len(listed)} pages"
    return ok(f"pages_to_read_with_model lists {how_many}, and python build_index.py reads "
              f"{'it' if len(listed) == 1 else 'them'} with {config.LLM_MODEL}.")


def check_your_documents() -> bool:
    folder = config.ROOT / config.settings.documents_folder
    documents = find_documents(folder) if folder.is_dir() else []
    if not documents:
        return fail(f"No documents found in {config.settings.documents_folder}/. "
                    "Add PDF, .txt or .md files, or check documents_folder in settings.toml.")
    pages = []
    for path in documents:
        pages += read_pages(path)
    page_counts = {}
    for page in pages:
        page_counts[page.source] = max(page_counts.get(page.source, 0), page.page)
    try:
        chunks = chunk_pages(clean_pages(pages))
    except Exception as error:
        return fail(f"Cleaning and chunking your documents failed: {type(error).__name__}: {error}")
    for chunk in chunks:
        if chunk.source not in page_counts or not 1 <= chunk.first_page <= chunk.last_page <= page_counts[chunk.source]:
            return fail(f"Chunk {chunk.id} from your documents points at a page that doesn't exist "
                        f"({chunk.source}, page {chunk.first_page} to {chunk.last_page}).")
    if not chunks:
        return fail("chunk_pages made no chunks from your documents.")
    sizes = sorted(len(chunk.text) for chunk in chunks)
    middle = sizes[len(sizes) // 2]
    return ok(f"Your documents ({config.settings.documents_folder}/): {len(pages)} pages, {len(chunks)} chunks, "
              f"typical chunk {middle} characters, longest {sizes[-1]}. (Read as plain text, without the model.)")


def main() -> None:
    print("Checking Milestone 1: pipeline/parse.py and pipeline/chunk.py\n")
    results = [check_clean_pages(), check_chunk_pages(), check_read_page_with_model(),
               check_pages_to_read_with_model(), check_your_documents()]
    passed = sum(results)
    print()
    if passed == len(results):
        print(f"✅ All {len(results)} checks passed. Next: python build_index.py")
    else:
        print(f"❌ {passed} of {len(results)} checks passed. Fix the lines marked ❌, then run this again.")
        sys.exit(1)


if __name__ == "__main__":
    main()

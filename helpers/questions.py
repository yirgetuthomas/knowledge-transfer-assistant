"""Loads your test questions and checks that the file is filled in correctly.

You don't need to change this file.
"""

import csv
import sys
from dataclasses import dataclass
from pathlib import Path

from helpers.shapes import Source

COLUMNS = ["id", "question", "expected_answer", "expected_phrase", "sources", "notes"]


@dataclass
class Question:
    id: str
    question: str
    expected_answer: str
    expected_phrase: str    # text a right answer must contain, exactly as written
    sources: list[Source]   # where the answer is found; empty when the documents can't answer
    notes: str

    @property
    def answerable(self) -> bool:
        return bool(self.sources)


def parse_sources(text: str, line: int) -> list[Source]:
    """Turn "rules.pdf#3; minutes.pdf#2" into a list of sources."""
    sources = []
    for part in filter(None, (piece.strip() for piece in text.split(";"))):
        name, _, page = part.rpartition("#")
        if not name or not page.isdigit():
            stop(line, f'the source "{part}" should look like "file-name.pdf#3" (the file name, a #, the page number)')
        sources.append(Source(source=name, first_page=int(page)))
    return sources


def stop(line: int, problem: str) -> None:
    sys.exit(f"❌ Problem in your questions file on line {line}: {problem}.\n"
             '   Every value goes inside "double quotes", with commas between them.\n'
             '   To put a quotation mark inside a value, write it twice: "She said ""yes""."')


def load_questions(path: Path, known_files: set[str] | None = None) -> list[Question]:
    if not path.exists():
        sys.exit(f"❌ Can't find the questions file {path.name}. Check questions_file in settings.toml.")
    questions, seen = [], set()
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.reader(file)
        header = next(reader, None)
        if header != COLUMNS:
            sys.exit(f"❌ The first line of {path.name} should be exactly:\n   " + ",".join(f'"{c}"' for c in COLUMNS))
        for row in reader:
            line = reader.line_num
            if not any(cell.strip() for cell in row):
                continue  # a blank line
            if len(row) != len(COLUMNS):
                stop(line, f"it has {len(row)} values and should have {len(COLUMNS)}")
            id_, question, expected_answer, phrase, sources, notes = (cell.strip() for cell in row)
            if not id_ or not question:
                stop(line, "the id and the question can't be empty")
            if id_ in seen:
                stop(line, f'the id "{id_}" is used twice')
            seen.add(id_)
            parsed = parse_sources(sources, line)
            if parsed and not phrase:
                stop(line, "expected_phrase is empty. Give a few words a right answer must contain")
            for source in parsed:
                if known_files is not None and source.source not in known_files:
                    stop(line, f'there is no document named "{source.source}" in your documents folder')
            questions.append(Question(id_, question, expected_answer, phrase, parsed, notes))
    if not questions:
        sys.exit(f"❌ {path.name} has no questions yet. Add some below the first line.")
    return questions

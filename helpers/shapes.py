"""The kinds of data that pass between the parts of the assistant: a page, a
chunk, a source and an answer.

You don't need to change this file. Read it once so the names make sense.
"""

from dataclasses import dataclass, field


@dataclass
class Page:
    """One page of one document, as text."""

    source: str  # the file name, like "parking-permit-regulations.pdf"
    page: int    # 1 for the first page
    text: str


@dataclass
class Chunk:
    """A piece of a document, small enough to search and to give to the model."""

    id: str         # a unique name, like "parking-permit-regulations-p2-c3"
    source: str     # the file it came from
    first_page: int  # the page it starts on
    last_page: int   # the page it ends on (the same as first_page for most chunks)
    text: str
    score: float | None = None  # how well it matched a search, when it came from one

    def where(self) -> str:
        """Where this chunk is from, like "rules.pdf#2", or "rules.pdf#2-3" when it covers two pages."""
        if self.last_page > self.first_page:
            return f"{self.source}#{self.first_page}-{self.last_page}"
        return f"{self.source}#{self.first_page}"


@dataclass
class Source:
    """One place an answer says it came from."""

    source: str
    first_page: int
    last_page: int | None = None  # only set when the place runs onto a later page

    def where(self) -> str:
        if self.last_page and self.last_page > self.first_page:
            return f"{self.source}#{self.first_page}-{self.last_page}"
        return f"{self.source}#{self.first_page}"


@dataclass
class Answer:
    """What the assistant sends back for one question."""

    text: str                                             # the answer the user reads
    sources: list[Source] = field(default_factory=list)   # where it says the answer came from
    covered: bool = True                                  # False when the documents don't have the answer

"""One row of the coreference view: a position and the word it takes up.

It knows nothing of the rest of the corpus, so that the token model can hold rows.
"""
from __future__ import annotations

from dataclasses import dataclass

FIELDS = ("coord", "word", "target", "name")
ROLES = ("speaker", "addressee")
NAME_SEPARATOR = "; "

# Targets that are no position. They stand alone, but for `OTHERS`, which goes with another.
SELF, UNKNOWN, CLAUSE = "(self)", "(unknown)", "(clause)"
ANYONE, ANYWHERE, OTHERS = "(anyone)", "(anywhere)", "(others)"


@dataclass(frozen=True)
class Row:
    coord: str              # `13.7`, `7.2:subj`, `59.2:0`, `speaker:5:88`
    word: str               # the word there; for a quote, its first
    target: str             # see `docs/TOKEN_STORAGE.md`; several are separated by a space
    name: str = ""          # who it is, where a name is known and `entity` does not give it here

    @property
    def targets(self) -> tuple[str, ...]:
        return tuple(self.target.split())

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(filter(None, self.name.split(NAME_SEPARATOR)))


def split_coord(coord: str) -> tuple[tuple[int, int] | None, str]:
    """`7.2:subj` -> `(7, 2), "subj"`. The party of a quote has no place of its own: `None, coord`."""
    if coord.partition(":")[0] in ROLES:
        return None, coord
    place, colon, part = coord.partition(":")
    line, dot, token = place.partition(".")
    if not (dot and line.isdecimal() and token.isdecimal()) or bool(colon) != bool(part):
        raise ValueError(f"Invalid coreference position {coord!r}")
    return (int(line), int(token)), part


def order_key(coord: str) -> tuple:
    """The order of the rows of one token: the parties of the quote it opens, then its own."""
    role = coord.partition(":")[0]
    return (0, ROLES.index(role), coord) if role in ROLES else (1, 0, split_coord(coord)[1])

"""Reusable exact-form proposals. No corpus paths, language rules or accepted labels."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Generic, Hashable, Iterable, Sequence, TypeVar

Reading = TypeVar("Reading", bound=Hashable)


@dataclass(frozen=True)
class Proposal(Generic[Reading]):
    """Keep all alternatives even when the evidence selects a preferred reading."""

    options: tuple[tuple[Reading, int], ...]
    preferred: Reading | None
    basis: str


class Lexicon(Generic[Reading]):
    """Learn from complete sequences and query without updating the training data."""

    def __init__(self, sequences: Iterable[Iterable[tuple[str, Reading]]]):
        self._forms = defaultdict(Counter)
        self._neighbors = defaultdict(Counter)
        for sequence in sequences:
            pairs = list(sequence)
            words = [word for word, _ in pairs]
            for i, (word, reading) in enumerate(pairs):
                self._forms[word][reading] += 1
                for key in self._keys(words, i):
                    self._neighbors[key][reading] += 1

    @staticmethod
    def _keys(words, i):
        if i:
            yield ("left", words[i - 1], words[i])
        if i + 1 < len(words):
            yield ("right", words[i], words[i + 1])

    def propose(self, words: Sequence[str]) -> list[Proposal[Reading]]:
        result = []
        for i, word in enumerate(words):
            counts = self._forms.get(word, Counter())
            options = tuple(counts.most_common())
            if not options:
                result.append(Proposal((), None, "unseen"))
            elif len(options) == 1:
                result.append(Proposal(options, options[0][0], "unique"))
            else:
                # Repeated, unanimous contexts can break a tie. Conflicting sides abstain.
                votes = set()
                for key in self._keys(words, i):
                    matches = self._neighbors.get(key)
                    if matches and len(matches) == 1 and matches.total() >= 2:
                        votes.update(matches)
                if len(votes) == 1:
                    result.append(Proposal(options, next(iter(votes)), "neighbor"))
                else:
                    result.append(Proposal(options, None, "ambiguous"))
        return result

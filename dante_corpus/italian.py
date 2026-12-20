"""Italian proposal rules for normalized text and reviewed token readings."""

from __future__ import annotations

from collections import Counter, defaultdict

from . import case, dep, morph, np
from .preannotation import Lexicon

FEATURES = morph.COLUMNS[1:-1]


def reading(row):
    return tuple(getattr(row, field) for field in FEATURES)


def case_key(row):
    return row.word, row.lemma, row.pos


def nominal_spans(rows, edges):
    """Propose bare nominal heads and contiguous, line-local modifier spans."""
    children = defaultdict(list)
    for edge in edges:
        if edge.head_line == edge.line and edge.deprel in {
            "amod", "det", "det:poss", "nummod", "flat", "compound", "nmod"
        }:
            children[edge.head_token].append(edge.token)
    result = set()
    for token, row in enumerate(rows, 1):
        if row.pos not in {"noun", "proper noun", "pronoun", "relative pronoun"}:
            continue
        result.add((token, token, token))
        members = set()
        stack = [token]
        while stack:
            child = stack.pop()
            if child not in members:
                members.add(child)
                stack.extend(children[child])
        if max(members) - min(members) + 1 == len(members):
            result.add((min(members), max(members), token))
    return result


def _pattern(forms, i):
    return (forms[i - 1].pos if i else None, forms[i].pos,
            forms[i + 1].pos if i + 1 < len(forms) else None)


class ItalianRules:
    """Learn lexical alternatives and conservative adjacent attachment patterns."""

    def __init__(self, training):
        self.cases = defaultdict(Counter)
        self._edges = defaultdict(Counter)

        def sequences():
            for forms, cases, edges in training:
                if len(forms) != len(edges):
                    raise ValueError("Unaligned training line")
                for row in cases:
                    self.cases[case_key(forms[row.token - 1])][row.case] += 1
                for i, edge in enumerate(edges):
                    if (edge.token, edge.word) != (i + 1, forms[i].word):
                        raise ValueError("Misaligned dependency")
                    # Retain contrary observations, including nonlocal attachments.
                    offset = edge.head_token - edge.token
                    local = edge.head_line == edge.line and abs(offset) == 1
                    outcome = (edge.deprel, offset) if local else None
                    self._edges[_pattern(forms, i)][outcome] += 1
                yield [(row.word, reading(row)) for row in forms]

        self.lexicon = Lexicon(sequences())

    def edge(self, no, forms, i):
        """Only propose an adjacent modifier seen consistently at least twice."""
        counts = self._edges.get(_pattern(forms, i))
        if not counts or len(counts) != 1 or counts.total() < 2:
            return None
        outcome = next(iter(counts))
        if not outcome or outcome[0] not in {"case", "det", "det:poss", "amod", "nummod"}:
            return None
        label, offset = outcome
        return dep.DepRow(no, i + 1, forms[i].word, label, no, i + 1 + offset)

    def case_options(self, form):
        return self.cases.get(case_key(form), Counter()).most_common()

    def draft(self, text, decisions=None):
        """Annotate source lines. Only explicit decisions feed downstream proposals."""
        decisions = dict(decisions or {})
        output = []
        for no, line in enumerate(text.splitlines(), 1):
            offsets = np.token_spans(line)
            words = [word for word, _, _ in offsets]
            proposals = self.lexicon.propose(words)
            items, forms = [], []
            for i, ((word, start, end), proposal) in enumerate(zip(offsets, proposals), 1):
                item = dict(token=i, word=word, start=start, end=end, basis=proposal.basis,
                            options=[dict(features=dict(zip(FEATURES, value)), count=count)
                                     for value, count in proposal.options],
                            preferred=dict(zip(FEATURES, proposal.preferred)) if proposal.preferred else None)
                key = f"{no}.{i}"
                if key in decisions:
                    value = decisions.pop(key)
                    if (not isinstance(value, dict) or value.keys() - set(morph.COLUMNS)
                            or not all(isinstance(v, str) for v in value.values())
                            or value.get("word") != word or not value.get("lemma") or not value.get("pos")):
                        raise ValueError(f"Invalid decision at {key}")
                    form = morph.MorphRow(**value)
                    violations = morph.validate_line(no, word, [form])
                    if violations:
                        raise ValueError(f"Invalid decision at {key}: {violations}")
                    forms.append(form)
                    item["accepted"] = form.to_dict()
                    slots = case.scope_slots(form.pos)
                    if slots:
                        item["case_slots"] = slots
                        item["case_options"] = self.case_options(form)
                items.append(item)
            if len(forms) == len(words) and forms:
                violations = morph.validate_line(no, line, forms)
                if violations:
                    raise ValueError(f"Line {no}: {violations}")
                for i, item in enumerate(items):
                    edge = self.edge(no, forms, i)
                    if edge:
                        item["edge_proposal"] = edge.to_dict()
                for mention in np.clitic_mentions(no, words, forms):
                    items[mention.head - 1].setdefault("clitics", []).append(mention.text)
            output.append(dict(line=no, text=line, tokens=items))
        if decisions:
            raise ValueError(f"Unknown token coordinates: {sorted(decisions)}")
        return output

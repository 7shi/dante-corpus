"""Serve-time phrase bracketing: nested constituents derived from dependencies.

No artifact is stored and no model is called. Every constituent is read off the dependency tree
of a sentence unit, with morphology consulted only to tell a verbal head from a nominal
one. The bracketing stays syntactic: it groups what the tree groups and interprets nothing.

Rules (by the dependent's `deprel` and whether its head is a clause head):

- **Clause head** (a verb, a clausal relation such as `advcl`/`ccomp`/`acl:relcl`, or a head
  carrying a subject, object, auxiliary or copula): every dependent becomes its own constituent,
  even a single word (`(mi)`), except bare function words (`mark`, `cc`, …), which stay inside the
  clause's bracket unbracketed. The head plus its `aux`/`aux:pass`/`cop`/`expl:pass` dependents
  form one *verbal* constituent (`(era smarrita)`).
- **Nominal head**: `case`/`det`/`det:poss`/… and single-word modifiers (`amod`, `nummod`,
  `advmod` without dependents of their own) stay unbracketed (`per una selva oscura`); every
  other dependent (`nmod`, `acl:relcl`, `conj`, `appos`, a modifier with dependents) is a nested
  constituent.
- The root's own subtree (the whole sentence unit) is not bracketed.

A dependent's constituent is its whole subtree, so where Dante's word order interleaves two
subtrees (`ch'i' fui al piè d'un colle giunto`) a constituent is discontinuous: it is served as
several contiguous `pieces`. In the bracketed text a piece that continues later ends with a local
label `{n}` before its `)`, and the next piece opens with the same `{n}` after its `(`, like an
assembler local label: `(foo {0}) (bar) ({0} baz)` reads as `(foo baz) (bar)`. A label is the
smallest number not held by another pending continuation, so it only grows past 0 while gaps
overlap.

Like `dep.py`, this module stays free of `api` (which imports it).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .dep import DepRow
from .morph import MorphRow
from .tokenizer import has_alpha, tokenize

Pos = tuple[int, int]  # (line, token), token 1-based as in Line.tokens
# The source's own parentheses (Purg. 14:108, 16:144, 32:14-15) would read as constituents.
_SOURCE_PARENS = str.maketrans("()", "[]")

# Function words: no bracket of their own, under any head.
FUNCTION_RELS = frozenset({"case", "det", "det:poss", "mark", "cc", "fixed", "flat", "compound"})
# Fused with a clause head into its verbal constituent.
VERBAL_RELS = frozenset({"aux", "aux:pass", "cop", "expl:pass"})
# Left bare inside a nominal phrase when they have no dependents of their own.
LEAF_MODIFIER_RELS = frozenset({"amod", "nummod", "advmod"})
# A token in one of these relations heads a clause.
CLAUSAL_RELS = frozenset(
    {"root", "advcl", "ccomp", "xcomp", "csubj", "acl", "acl:relcl", "parataxis"}
)
# A dependent in one of these relations makes its head a clause head.
CLAUSE_MARKING_RELS = frozenset(
    {"nsubj", "nsubj:pass", "csubj", "obj", "iobj", "expl", "obl", "obl:agent", "xcomp",
     "ccomp", "advcl"}
) | VERBAL_RELS


@dataclass(frozen=True)
class Phrase:
    """One constituent. `kind` is `"verbal"` (a clause head with its auxiliaries/copula) or
    `"dependent"` (a dependent's whole subtree); `deprel`/`head` are those of its head token.
    `pieces` lists the contiguous runs as (first, last) positions, more than one when the
    constituent is discontinuous."""

    kind: str
    deprel: str
    head: Pos
    tokens: tuple[Pos, ...]
    pieces: tuple[tuple[Pos, Pos], ...]

    @property
    def discontinuous(self) -> bool:
        return len(self.pieces) > 1

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "deprel": self.deprel,
            "head": list(self.head),
            "tokens": [list(p) for p in self.tokens],
            "pieces": [[list(a), list(b)] for a, b in self.pieces],
        }


def _is_verb(pos: Pos, morph: dict[int, tuple[MorphRow, ...]] | None) -> bool:
    if morph is None:
        return False
    rows = morph.get(pos[0], ())
    return 0 < pos[1] <= len(rows) and rows[pos[1] - 1].pos.startswith("verb")


def phrases(
    dep: dict[int, tuple[DepRow, ...]],
    morph: dict[int, tuple[MorphRow, ...]] | None = None,
) -> tuple[Phrase, ...]:
    """All constituents of a canto, ordered by (first position, size descending)."""
    rows: dict[Pos, DepRow] = {(r.line, r.token): r for rs in dep.values() for r in rs}
    kids: dict[Pos, list[Pos]] = defaultdict(list)
    for p, r in rows.items():
        if r.head_line:
            kids[(r.head_line, r.head_token)].append(p)
    for v in kids.values():
        v.sort()
    order = {p: i for i, p in enumerate(sorted(rows))}

    def subtree(p: Pos) -> list[Pos]:
        out, stack = [], [p]
        while stack:
            q = stack.pop()
            out.append(q)
            stack.extend(kids.get(q, ()))
        return out

    def is_clause(p: Pos) -> bool:
        rel = rows[p].deprel
        if rel in VERBAL_RELS:
            return False
        if rel in CLAUSAL_RELS or _is_verb(p, morph):
            return True
        return any(rows[d].deprel in CLAUSE_MARKING_RELS for d in kids.get(p, ()))

    found: list[tuple[str, str, Pos, frozenset[Pos]]] = []

    def walk(p: Pos) -> None:
        clause = is_clause(p)
        for d in kids.get(p, ()):
            rel = rows[d].deprel
            leaf = not kids.get(d)
            if clause and rel in VERBAL_RELS:
                walk(d)
                continue
            if rel in FUNCTION_RELS or (not clause and rel in VERBAL_RELS):
                walk(d)
                continue
            if not clause and leaf and rel in LEAF_MODIFIER_RELS:
                continue
            found.append(("dependent", rel, d, frozenset(subtree(d))))
            walk(d)
        if clause:
            group = [p] + [d for d in kids.get(p, ()) if rows[d].deprel in VERBAL_RELS]
            found.append(("verbal", rows[p].deprel, p, frozenset(group)))

    for p, r in sorted(rows.items()):
        if not r.head_line:
            walk(p)

    out: dict[frozenset[Pos], Phrase] = {}
    for kind, rel, head, toks in found:
        if toks in out:  # a one-word clause: its subtree and verbal group coincide
            continue
        ordered = sorted(toks, key=order.__getitem__)
        pieces: list[tuple[Pos, Pos]] = []
        start = prev = ordered[0]
        for q in ordered[1:]:
            if order[q] != order[prev] + 1:
                pieces.append((start, prev))
                start = q
            prev = q
        pieces.append((start, prev))
        out[toks] = Phrase(kind, rel, head, tuple(ordered), tuple(pieces))
    return tuple(sorted(out.values(), key=lambda ph: (order[ph.tokens[0]], -len(ph.tokens))))


def bracket(
    lines: dict[int, str],
    phrase_list: tuple[Phrase, ...],
) -> dict[int, str]:
    """Render each line (line-number -> text) with the constituents as parentheses and local
    labels `{n}` joining the pieces of a discontinuous constituent. Labels are allocated over the
    given lines. Pass complete parse units, as `Canto.bracketed(start, end)` does, to keep every
    bracket closed. The source's own parentheses are shown as `[` `]`."""
    positions = sorted({p for ph in phrase_list for p in ph.tokens})
    order = {p: i for i, p in enumerate(positions)}
    size = {id(ph): len(ph.tokens) for ph in phrase_list}
    opens: dict[Pos, list[tuple[int, int, int, Phrase]]] = defaultdict(list)
    closes: dict[Pos, list[tuple[int, int, int, Phrase]]] = defaultdict(list)
    for ph in phrase_list:
        for k, (a, b) in enumerate(ph.pieces):
            # Outer first at an opening: the farther end, then the larger phrase.
            opens[a].append((-order[b], -size[id(ph)], k, ph))
            # Inner first at a closing: the nearer start, then the smaller phrase.
            closes[b].append((-order[a], size[id(ph)], k, ph))

    pending: dict[int, int] = {}  # id(phrase) -> label held until its next piece opens
    held: set[int] = set()
    out: dict[int, str] = {}
    for no in sorted(lines):
        parts: list[str] = []
        ti = 0
        for tok in tokenize(lines[no]):
            if not has_alpha(tok):
                parts.append(tok.translate(_SOURCE_PARENS))
                continue
            ti += 1
            p = (no, ti)
            pre = []
            for *_, k, ph in sorted(opens.get(p, ()), key=lambda e: e[:3]):
                if k:
                    label = pending.pop(id(ph))
                    held.discard(label)
                    pre.append(f"({{{label}}} ")
                else:
                    pre.append("(")
            post = []
            for *_, k, ph in sorted(closes.get(p, ()), key=lambda e: e[:3]):
                if k < len(ph.pieces) - 1:
                    label = 0
                    while label in held:
                        label += 1
                    held.add(label)
                    pending[id(ph)] = label
                    post.append(f" {{{label}}})")
                else:
                    post.append(")")
            parts.append("".join(pre) + tok + "".join(post))
        out[no] = "".join(parts)
    return out

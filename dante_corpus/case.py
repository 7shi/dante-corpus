"""Ordered case slots on pronoun-bearing tokens.

The morphology view determines the number of slots via `scope_slots`.
The reading determines the case of each slot. A fused token can carry
multiple values. The sparse API view omits lines without pronouns.
See docs/rules/ANNOTATION.md for decisions about clitic arguments.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from ._paths import tsv_path as artifact_path
from .morph import (
    FINITE_MOODS,
    NON_PERSONAL_CASES,
    MorphRow,
    Violation,
    clitic_features,
    is_verbal,
    pos_parts,
    read_table,
)
from .tokenizer import has_alpha, tokenize

if TYPE_CHECKING:
    from .dep import DepRow
    from .skel import SkelTuple

# --- Closed vocabulary -------------------------------------------------------------

# Frozen from the pilot's own answer census (570 calls, `google:gemma-4-31b-it`,
# 2026-07-30) rather than from a grammar book — the same measure-then-freeze order every
# other layer used. See `docs/history/case/CORRECTIONS.md`: accusative 276, dative 252, ablative 28,
# nominative 7, genitive 5, locative 2, with no unmapped values. `ablative` is the model's
# own word for the partitive/locative oblique class (`ne`, `ci`/`vi`); `docs/history/case/README.md`
# anticipated `oblique`, and the census overruled it.
#
# Two values are **not** in that census and were added deliberately, both for the same
# structural reason — the pilot sampled only disputed and control *clitic argument*
# positions, so a pronoun that fills no argument slot could not appear in it at all:
#
# - `vocative`: direct address (`O tu che ...`), pervasive in the poem once the scope is
#   every pronoun rather than the clitic subset.
# - `reflexive`: the clitic that refers back to the subject or belongs to the verb itself
#   (`mi volsi`, `si mosse`, impersonal/passive `si`). 1411 of the 13113 in-scope tokens
#   (10.8%) are tagged `expl` by the dependency analysis, and the inferno-1 smoke test split them
#   accusative 6 / nominative 2 — an unstable answer to a question the vocabulary gave no
#   home. The name is the corpus's own: the morphology view's `note` column already reads `reflexive`
#   on 1271 pronoun tokens (plus `impersonal` on 174).
CASES = ("nominative", "accusative", "dative", "genitive", "ablative", "locative",
         "vocative", "reflexive")

# A token that is *entirely* one pronoun carries one case; a fused token carries one per
# pronoun component (`gliel'` = `pronoun+pronoun`), joined the way morphology already joins the
# lemmas of a contraction (`Nel` -> `in+il`).
SLOT_SEP = "+"

_CASE_ALIASES = {
    "acc": "accusative",
    "accusativo": "accusative",
    "dat": "dative",
    "dativo": "dative",
    "nom": "nominative",
    "nominativo": "nominative",
    "gen": "genitive",
    "genitivo": "genitive",
    "abl": "ablative",
    "ablativo": "ablative",
    "loc": "locative",
    "locativo": "locative",
    "voc": "vocative",
    "vocativo": "vocative",
    "refl": "reflexive",
    "riflessivo": "reflexive",
    "expletive": "reflexive",
    "impersonal": "reflexive",
    "reciprocal": "reflexive",
    # The pilot's own boundary wobble: the partitive/locative class was answered as
    # `ablative` far more often than anything else, so the near-synonyms map onto it.
    # `instrumental` is a *rejected value*, not an unmeasured one: the pilot produced it
    # zero times out of 570 in positions that could have yielded it, and Italian inherits
    # no instrumental form (Latin merged it into the ablative). The archaic comitative
    # forms `meco`/`teco`/`seco` are ablative. Kept here only to absorb model drift.
    "oblique": "ablative",
    "partitive": "ablative",
    "comitative": "ablative",
    "instrumental": "ablative",
}


def canon_case(value: str) -> str:
    """Normalize one case cell to the closed vocabulary; unknown values pass through so
    `validate_line` can report them rather than silently absorbing model drift."""
    cell = value.strip().strip("*").strip().lower().rstrip(".")
    return _CASE_ALIASES.get(cell, cell)


def canon_cell(value: str) -> str:
    """Normalize a whole `case` cell, which may hold one value per pronoun slot."""
    parts = [canon_case(p) for p in value.split(SLOT_SEP)]
    return SLOT_SEP.join(p for p in parts if p)


# --- Scope -------------------------------------------------------------------------


def scope_slots(pos: str) -> int:
    """How many case values a token with this morphology `pos` carries — 0 if out of scope.

    Scope is every pronoun-POS token, read off the morphology view's own column: `pronoun`,
    `relative pronoun`, and the fused tokens whose `pos` names a pronoun among its parts
    (`verb+pronoun` for an enclitic, `pronoun+pronoun` for a clitic cluster). Counting the
    parts is what makes the fused cases checkable instead of ambiguous.
    """
    parts = [p.strip() for p in pos.replace(" + ", "+").split(SLOT_SEP)]
    return sum(1 for p in parts if p.lower().endswith("pronoun"))


@dataclass(frozen=True)
class Target:
    """One in-scope position: where it is, what the word is, how many cases it needs."""

    line: int
    token: int  # 1-based over the alpha-only tokens of the line (source numbering)
    word: str
    slots: int


def targets(line_no: int, rows: list[MorphRow] | tuple[MorphRow, ...]) -> list[Target]:
    """The in-scope positions of one line, in token order, from its frozen morphology.

    Rows are 1:1 with the line's alpha tokens (the morphology view's own hard check), so the row index
    is the token index.
    """
    out: list[Target] = []
    for index, row in enumerate(rows, start=1):
        slots = scope_slots(row.pos)
        if slots:
            out.append(Target(line_no, index, row.word, slots))
    return out


def unit_targets(
    nos: list[int], morph_rows: dict[int, tuple[MorphRow, ...]]
) -> list[Target]:
    """Every in-scope position of a parse unit, in reading order."""
    out: list[Target] = []
    for no in nos:
        out.extend(targets(no, list(morph_rows.get(no, ()))))
    return out


# --- CaseRow -----------------------------------------------------------------------

COLUMNS = ("line", "token", "word", "case")


@dataclass(frozen=True)
class CaseRow:
    line: int
    token: int
    word: str
    case: str

    def cases(self) -> tuple[str, ...]:
        return tuple(p for p in self.case.split(SLOT_SEP) if p)

    def to_dict(self) -> dict[str, object]:
        return {"line": self.line, "token": self.token, "word": self.word, "case": self.case}


# --- Decomposed slots --------------------------------------------------------------

_ADVERBIAL_LEMMAS = frozenset({"ci", "vi", "ne"})
_AUXILIARY_RELS = frozenset({"aux", "aux:pass", "cop"})


@dataclass(frozen=True)
class CaseSlot:
    """One pronoun component with one case value. Derived at serve time, never stored.

    `slot_idx` counts from zero within the token, as in `CaseRow.cases()`. `lemma` is that of the
    component and `pos` that of the whole token, so a `+` in `pos` marks a fused form. A standalone
    pronoun has the features of its morphology row. A component of a fused form has the lexical
    features of its clitic (`morph.clitic_features`), as the row describes the host.
    """

    line: int
    token: int
    slot_idx: int
    word: str
    lemma: str
    pos: str
    case: str
    person: str = ""
    number: str = ""
    gender: str = ""
    is_relative: bool = False
    antecedent: tuple[int, int] | None = None
    is_pleonastic: bool = False
    is_adverbial: bool = False

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        if self.antecedent is not None:
            data["antecedent"] = {"line": self.antecedent[0], "token": self.antecedent[1]}
        return data


def _relative_antecedent(pos, dep_idx, children_idx, morph_idx) -> tuple[int, int] | None:
    """The head of the `acl:relcl` clause around a relative pronoun, or None.

    The pronoun can sit in a complement or a non-finite adjunct of that clause (`ne' quai
    mirando`, paradiso 14:132). A finite adverbial clause has a relative of its own (`quando e
    cui li piace`, purgatorio 2:95), so the search stops there.
    """
    seen = set()
    while pos in dep_idx and pos not in seen:
        seen.add(pos)
        row = dep_idx[pos]
        if row.deprel == "acl:relcl":
            return (row.head_line, row.head_token)
        if row.deprel == "advcl":
            clause = [pos, *((k.line, k.token) for k in children_idx.get(pos, ())
                             if k.deprel in _AUXILIARY_RELS)]
            if any(morph_idx[p].mood in FINITE_MOODS for p in clause):
                return None
        pos = (row.head_line, row.head_token)
    return None


def _cited_as_argument(pos, slot_idx, values, fused_host, dep_idx, citations) -> bool:
    """Whether the skeleton cites this slot, rather than its token, as an object or oblique.

    A clitic fused into a verb shares the verb's address. Only the verb itself, or the predicate
    it serves as auxiliary, can cite the clitic there: any other predicate cites the clause. When
    a token has several slots, a citation belongs to the slot whose case supports its role, and
    what remains is the reflexive's.
    """
    from .skel.derive import _case_supports_role

    row = dep_idx.get(pos)
    hosts = {pos}
    if row is not None and row.deprel in _AUXILIARY_RELS:
        hosts.add((row.head_line, row.head_token))
    roles = [role for pred, role in citations.get(pos, ())
             if (role in ("obj", "iobj") or role.startswith("obl"))
             and (not fused_host or pred in hosts)]
    for i, value in enumerate(values):
        if i != slot_idx:
            match = next((r for r in roles if _case_supports_role(value, r)), None)
            if match is not None:
                roles.remove(match)
    return bool(roles)


def case_slots(
    morph: dict[int, tuple[MorphRow, ...]],
    case: dict[int, tuple[CaseRow, ...]],
    dep: dict[int, tuple["DepRow", ...]],
    skel: tuple["SkelTuple", ...],
) -> tuple[CaseSlot, ...]:
    """Split every `CaseRow` into its slots, in reading order.

    `is_relative` marks a relative pronoun, with its syntactic `antecedent` when an `acl:relcl`
    clause provides one. `is_pleonastic` marks a clitic that fills no argument slot: passive or
    impersonal `si`, or a reflexive the skeleton does not cite as an object or oblique.
    `is_adverbial` marks `ci`, `vi` or `ne` meaning *there*, *thence* or *of it*.
    """
    morph_idx = {(no, i): row for no, rows in morph.items() for i, row in enumerate(rows, 1)}
    dep_idx = {(r.line, r.token): r for rows in dep.values() for r in rows}
    children_idx: dict[tuple[int, int], list] = {}
    for r in dep_idx.values():
        children_idx.setdefault((r.head_line, r.head_token), []).append(r)
    citations: dict[tuple[int, int], list] = {}
    for t in skel:
        for a in t.args:
            citations.setdefault((a.line, a.token), []).append(((t.line, t.token), a.role))

    out: list[CaseSlot] = []
    for no in sorted(case):
        for row in case[no]:
            pos = (row.line, row.token)
            form = morph_idx[pos]
            parts, lemmas = pos_parts(form.pos), pos_parts(form.lemma)
            fused = len(parts) > 1
            components = ([lemma for part, lemma in zip(parts, lemmas) if part.endswith("pronoun")]
                          if fused else [form.lemma])
            values = row.cases()
            if len(components) != len(values):
                raise ValueError(f"{row.word!r} at {row.line}.{row.token} has {len(values)} "
                                 f"case(s) for {len(components)} pronoun(s)")
            edge = dep_idx.get(pos)
            relation = edge.deprel if edge is not None else ""
            notes = {f.strip() for f in form.note.split(",")}
            relative = form.pos == "relative pronoun"
            for i, (lemma, value) in enumerate(zip(components, values)):
                person, number, gender = (clitic_features(lemma, value) if fused else
                                          (form.person, form.number, form.gender))
                non_argument_si = lemma == "si" and (
                    relation in ("expl:pass", "expl:impers") or bool(notes & {"passive", "impersonal"}))
                pleonastic = non_argument_si or (value == "reflexive" and not _cited_as_argument(
                    pos, i, values, is_verbal(form.pos), dep_idx, citations))
                out.append(CaseSlot(
                    row.line, row.token, i, row.word, lemma, form.pos, value,
                    person, number, gender,
                    is_relative=relative,
                    antecedent=(_relative_antecedent(pos, dep_idx, children_idx, morph_idx)
                                if relative else None),
                    is_pleonastic=pleonastic,
                    is_adverbial=lemma in _ADVERBIAL_LEMMAS and value in NON_PERSONAL_CASES,
                ))
    return tuple(out)


# --- Table parsing / alignment -----------------------------------------------------

_HEADER_ALIASES = {
    "line": "line",
    "no": "line",
    "word": "word",
    "pronoun": "word",
    "case": "case",
    "grammatical case": "case",
}


def canon_header(header: str) -> str | None:
    return _HEADER_ALIASES.get(header.strip().lower())


def _match(word: str, token: str) -> bool:
    """Whether an LLM `Word` cell names the same token, tolerating the emphasis and the
    trailing punctuation the model copies along with it.

    A fused token is also matched by the **clitic it ends in**: asked for the case of the
    pronoun in `parlami` or `vedervi`, the model often answers with a `Word` of `mi` / `vi`,
    which is the part the question is actually about. Reading that as the position it names
    is safe because alignment is a forward walk — a row consumed by the wrong position
    leaves a later one empty, which `validate_line` reports rather than absorbs.
    """
    left = word.strip().strip("*").strip()
    if left == token:
        return True
    right = token.strip()
    left, right = left.rstrip(".,;:!?»«\"").lower(), right.rstrip(".,;:!?»«\"").lower()
    if left == right:
        return True
    return len(left) < len(right) and right.endswith(left) and len(left) >= 2


def align_unit(expected: list[Target], table_text: str) -> list[CaseRow]:
    """Align a `| Line | Word | Case |` table to the unit's in-scope positions.

    Unlike the morphology view's aligner, the expected sequence is already known exactly, so alignment
    is a forward walk: each expected position consumes the next table row whose Word names
    it, and rows that name nothing expected are dropped. A position no row reaches gets an
    empty case, which `validate_line` reports as a hard violation — so a truncated table
    fails loudly and the chunk is re-requested rather than frozen half-filled.

    Raises ValueError if no table can be parsed at all.
    """
    table = read_table(table_text)
    if table is None:
        raise ValueError("no parseable case table found")
    keys = [canon_header(cell) for cell in table[0]]
    if "word" not in keys or "case" not in keys:
        raise ValueError(f"case table lacks Word/Case columns: {table[0]}")

    body: list[dict[str, str]] = []
    for raw in table[2:]:
        cells = {key: raw[i] for i, key in enumerate(keys) if key and i < len(raw)}
        if cells.get("word", "").strip():
            body.append(cells)

    out: list[CaseRow] = []
    cursor = 0
    for target in expected:
        found = None
        for offset in range(cursor, len(body)):
            if _match(body[offset].get("word", ""), target.word):
                found = offset
                break
        if found is None:
            out.append(CaseRow(target.line, target.token, target.word, ""))
            continue
        cursor = found + 1
        out.append(
            CaseRow(target.line, target.token, target.word,
                    canon_cell(body[found].get("case", "")))
        )
    return out


# --- Validation --------------------------------------------------------------------


def validate_line(
    line_no: int,
    source_text: str,
    morph_rows: list[MorphRow] | tuple[MorphRow, ...],
    rows: list[CaseRow] | tuple[CaseRow, ...],
) -> list[Violation]:
    """Check one line's case rows against the tokenizer's tokens and the morphology view's `pos`.

    There is no deterministic ground truth for case (`docs/history/case/README.md`, *There is no
    deterministic checker for case*), so every check here is formal:

    - `count` — exactly one row per in-scope token, in token order, and none anywhere else;
    - `word`  — the row's word is the verbatim source token at its index;
    - `slot`  — one case value per pronoun component of the morphology `pos`;
    - `vocab` — every value is in the closed vocabulary, and non-empty.
    """
    tokens = [t for t in tokenize(source_text) if has_alpha(t)]
    expected = targets(line_no, list(morph_rows))
    violations: list[Violation] = []

    if len(rows) != len(expected):
        violations.append(
            Violation(line_no, "count",
                      f"{len(rows)} rows vs {len(expected)} pronoun token(s)")
        )
    by_token = {t.token: t for t in expected}
    seen: set[int] = set()
    for row in rows:
        if row.token in seen:
            violations.append(Violation(line_no, "count", f"token {row.token} listed twice"))
        seen.add(row.token)
        target = by_token.get(row.token)
        if target is None:
            violations.append(
                Violation(line_no, "count",
                          f"token {row.token} ({row.word!r}) is not a pronoun-POS token")
            )
            continue
        if not (1 <= row.token <= len(tokens)) or row.word != tokens[row.token - 1]:
            actual = tokens[row.token - 1] if 1 <= row.token <= len(tokens) else None
            violations.append(
                Violation(line_no, "word", f"{row.word!r} != token {row.token} {actual!r}")
            )
        values = row.cases()
        if len(values) != target.slots:
            violations.append(
                Violation(line_no, "slot",
                          f"{row.word!r} has {len(values)} case(s) for {target.slots} "
                          f"pronoun slot(s): {row.case!r}")
            )
        for value in values:
            if value not in CASES:
                violations.append(
                    Violation(line_no, "vocab", f"case={value!r} for {row.word!r}")
                )
        if not values:
            violations.append(Violation(line_no, "vocab", f"empty case for {row.word!r}"))
    if list(rows) != sorted(rows, key=lambda r: r.token):
        violations.append(Violation(line_no, "count", "rows are not in token order"))
    return violations


# --- Artifact I/O ------------------------------------------------------------------

_TSV_HEADER = COLUMNS


def write_case(canticle: str, number: int, lines: list[tuple[int, list[CaseRow]]], *, base_dir: Path) -> Path:
    path = artifact_path(canticle, number, base_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = ["\t".join(_TSV_HEADER)]
    for no, rows in lines:
        for row in rows:
            out.append("\t".join((str(no), str(row.token), row.word, row.case)))
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path


def has_case(canticle: str, number: int, *, base_dir: Path) -> bool:
    return artifact_path(canticle, number, base_dir).exists()


def load_case(canticle: str, number: int, *, base_dir: Path) -> dict[int, tuple[CaseRow, ...]]:
    """Load a frozen case artifact: line-number -> CaseRows (no model call).

    The artifact is sparse — a line with no pronoun has no rows and so no key.
    """
    path = artifact_path(canticle, number, base_dir)
    if not path.exists():
        raise FileNotFoundError(path)
    grouped: dict[int, list[CaseRow]] = {}
    for lineno, text in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if lineno == 0 or not text:  # header / blank
            continue
        cells = text.split("\t")
        cells += [""] * (len(_TSV_HEADER) - len(cells))
        no = int(cells[0])
        grouped.setdefault(no, []).append(
            CaseRow(no, int(cells[1]), cells[2], cells[3])
        )
    return {no: tuple(rows) for no, rows in grouped.items()}


def case_index(data: dict[int, tuple[CaseRow, ...]]) -> dict[tuple[int, int], str]:
    """Index ordered case values by token address for predicate checks."""
    return {(row.line, row.token): row.case for rows in data.values() for row in rows}

"""File serialization/deserialization and serve-time helpers for the predicate analysis."""

from __future__ import annotations

from pathlib import Path

from .._paths import tsv_path as artifact_path

from ..case import SLOT_SEP
from ..coref.rows import split_coord
from ..dep import DepRow
from ..entity import EntityMention, mention_exits, mention_tokens
from ..morph import FINITE_MOODS, MorphRow, is_verbal, read_table, strip_word_punct
from ..np import NPSpan
from ..tokenizer import has_alpha, tokenize
from .derive import _AUX_DEPRELS, _case_supports_role, is_verb_pos
from .models import (
    SkelArg,
    SkelRow,
    SkelTuple,
    _row_sort_key,
    canon_header,
)
from .props import proposition


def coref_subjects(rows) -> dict[tuple[int, int], tuple[str, ...]]:
    """Predicate -> the targets of the subject it leaves out, from the rows of the coreference view."""
    return {split_coord(row.coord)[0]: row.targets for row in rows if row.coord.endswith(":subj")}


def _alpha_tokens(text: str) -> list[str]:
    return [t for t in tokenize(text) if has_alpha(t)]


def _words_match(word: str, token: str) -> bool:
    return word == token or strip_word_punct(word, token) is not None


def _parse_int(value: str | None) -> int | None:
    if not value:
        return None
    digits = "".join(ch for ch in value if ch.isdigit())
    return int(digits) if digits else None


def resolve_chunk(
    nos: list[int], texts: list[str], table_text: str
) -> tuple[dict[int, list[SkelRow]], list[str]]:
    """Parse a skeleton table and resolve it into `SkelRow`s keyed by predicate line.

    Returns (rows-by-line, arg-word mismatch descriptions). Raises `ValueError` if no table
    can be parsed.
    """
    table = read_table(table_text)
    if table is None:
        raise ValueError("no parseable skeleton table found")
    keys = [canon_header(h) for h in table[0]]
    token_lists = {no: _alpha_tokens(t) for no, t in zip(nos, texts)}

    result: dict[int, list[SkelRow]] = {no: [] for no in nos}
    mismatches: list[str] = []
    for raw in table[2:]:  # skip header + separator
        cells = dict(zip(keys, raw))
        line = _parse_int(cells.get("line"))
        token = _parse_int(cells.get("token"))
        word = (cells.get("word") or "").strip()
        if line is None or token is None or not word or line not in result:
            continue
        role_cell = (cells.get("role") or "").strip()
        role = "" if role_cell in ("-", "", "n/a", "N/A") else role_cell
        arg_line = _parse_int(cells.get("arg_line")) or 0
        arg_token = _parse_int(cells.get("arg_token")) or 0
        if role == "":
            arg_line = arg_token = 0
        arg_word = (cells.get("arg_word") or "").strip()

        result[line].append(SkelRow(line=line, token=token, word=word, role=role,
                                     arg_line=arg_line, arg_token=arg_token))

        if arg_line and arg_token:
            arg_tokens = token_lists.get(arg_line)
            if arg_tokens is not None and 1 <= arg_token <= len(arg_tokens):
                expected = arg_tokens[arg_token - 1]
                if arg_word and not _words_match(arg_word, expected):
                    mismatches.append(
                        f"{line}.{token} cites arg {arg_line}.{arg_token} as {arg_word!r}, "
                        f"actual {expected!r}"
                    )

    for rows in result.values():
        rows.sort(key=_row_sort_key)
    return result, mismatches


# --- Serve-time joins (spans, dependencies, mentions and predicates) --------------------


def _iter_np(spans: tuple[NPSpan, ...]):
    for span in spans:
        yield span
        yield from _iter_np(span.children)


def np_head_index(spans: tuple[NPSpan, ...]) -> dict[tuple[int, int], NPSpan]:
    """(line, head) -> the widest NP headed there, over the whole nested forest."""
    idx: dict[tuple[int, int], NPSpan] = {}
    for span in _iter_np(spans):
        key = (span.line, span.head)
        current = idx.get(key)
        if current is None or (span.end - span.start) > (current.end - current.start):
            idx[key] = span
    return idx


def np_head_spans(spans: tuple[NPSpan, ...]) -> dict[tuple[int, int], tuple[NPSpan, ...]]:
    """(line, head) -> all NPs headed there, in traversal order."""
    grouped: dict[tuple[int, int], list[NPSpan]] = {}
    for span in _iter_np(spans):
        grouped.setdefault((span.line, span.head), []).append(span)
    return {key: tuple(items) for key, items in grouped.items()}


def morph_index(data: dict[int, tuple[MorphRow, ...]]) -> dict[tuple[int, int], MorphRow]:
    return {(no, i + 1): row for no, rows in data.items() for i, row in enumerate(rows)}


def _matching_component_span(
    role: str,
    morph: MorphRow,
    case_value: str,
    plus_spans: list[NPSpan],
) -> NPSpan | None:
    """Select the unique `+component` span whose ordered morphology and case slot supports `role`."""
    pos_parts = [p.strip() for p in morph.pos.split("+")]
    lemma_parts = [l.strip() for l in morph.lemma.split("+")]
    case_slots = [c.strip() for c in case_value.split(SLOT_SEP) if c.strip()]
    if len(pos_parts) != len(lemma_parts):
        return None
    pronoun_lemmas = [l for p, l in zip(pos_parts, lemma_parts) if "pronoun" in p.lower()]
    if len(pronoun_lemmas) != len(case_slots):
        return None
    matched_lemmas = [
        lemma for lemma, slot in zip(pronoun_lemmas, case_slots)
        if _case_supports_role(slot, role)
    ]
    if len(matched_lemmas) != 1:
        return None
    target = matched_lemmas[0].lower()
    candidates = [span for span in plus_spans if span.text[1:].lower() == target]
    return candidates[0] if len(candidates) == 1 else None


def arg_np(
    arg: SkelArg,
    idx: dict[tuple[int, int], NPSpan] | dict[tuple[int, int], tuple[NPSpan, ...]],
    morph_idx: dict[tuple[int, int], MorphRow] | None = None,
    case_idx: dict[tuple[int, int], str] | None = None,
) -> NPSpan | None:
    """The NP headed at `arg`'s position, or None. Derived, never stored.

    When `idx` holds all spans per head (`np_head_spans`) and a fused token carries `+component`
    spans, choose the unique component span supported by `arg.role` and the ordered morphology
    and case slots, falling back to None (a token-level reference) when the evidence is
    ambiguous or inapplicable.
    """
    entry = idx.get((arg.line, arg.token))
    if entry is None:
        return None
    spans: tuple[NPSpan, ...] = (entry,) if isinstance(entry, NPSpan) else entry
    if not spans:
        return None

    max_width = max(s.end - s.start for s in spans)
    widest = [s for s in spans if (s.end - s.start) == max_width]
    plus_spans = [
        s for s in spans
        if s.start == arg.token and s.end == arg.token and s.text.startswith("+")
    ]
    if not plus_spans:
        return widest[0]

    morph = morph_idx.get((arg.line, arg.token)) if morph_idx is not None else None
    if morph is None:
        return widest[0] if len(widest) == 1 else None
    if "+" not in morph.pos:
        return widest[0]

    case_value = case_idx.get((arg.line, arg.token), "") if case_idx is not None else ""
    if max_width > 0:
        if is_verb_pos(morph.pos):
            matched = _matching_component_span(arg.role, morph, case_value, plus_spans)
            if matched is not None:
                return matched
        return widest[0]

    return _matching_component_span(arg.role, morph, case_value, plus_spans)


def antecedent(pred: SkelTuple, idx: dict[tuple[int, int], DepRow]) -> tuple[int, int] | None:
    """A relative-clause predicate's antecedent: the `acl:relcl` head position, or None."""
    row = idx.get((pred.line, pred.token))
    if row is not None and row.deprel == "cop":
        row = idx.get((row.head_line, row.head_token))
    if row is not None and row.deprel == "acl:relcl":
        return (row.head_line, row.head_token)
    return None


# Dependency relations of a mention's modifiers: a token attached outside the mention by one of
# these is not the mention's head (e.g. `quel`/`det` when the dependency analysis hangs it on the verb).
_ENTITY_MODIFIER_DEPRELS = frozenset({
    "det", "det:poss", "amod", "advmod", "mark", "case", "cc", "punct", "aux", "aux:pass", "cop",
})


def entity_head_index(
    mentions: tuple[EntityMention, ...] | list[EntityMention],
    dep_data: dict[int, tuple[DepRow, ...]],
) -> dict[tuple[int, int], EntityMention]:
    """(line, token) -> the widest entity mention headed there.

    A mention's head is a token of its span that the dependency analysis attaches outside the span; modifiers
    (`_ENTITY_MODIFIER_DEPRELS`) are skipped unless no other token leaves the span. Nested
    mentions sharing a head (`Nuovo Iasón` / `Iasón`) resolve to the widest, like
    `np_head_index`. Tokens inside a mention that are not its head (`rifiuto` in `colui che
    fece per viltade il gran rifiuto`) are not indexed, so their own arguments stay unlinked.
    """
    lengths = {no: len(line_rows) for no, line_rows in dep_data.items()}
    idx: dict[tuple[int, int], EntityMention] = {}
    width: dict[tuple[int, int], int] = {}
    for mention in mentions:
        size = len(mention_tokens(mention, lengths))
        exits = mention_exits(mention, dep_data)
        heads = [r for r in exits if r.deprel not in _ENTITY_MODIFIER_DEPRELS] or exits
        for row in heads:
            pos = (row.line, row.token)
            if size > width.get(pos, 0):
                idx[pos] = mention
                width[pos] = size
    return idx


def arg_entity(
    arg: SkelArg, idx: dict[tuple[int, int], EntityMention]
) -> EntityMention | None:
    """The entity mention headed at `arg`'s position, or None. Derived, never stored."""
    return idx.get((arg.line, arg.token))


def arg_conjuncts(
    arg: SkelArg,
    children_idx: dict[tuple[int, int], list[DepRow]],
    morph_idx: "dict[tuple[int, int], MorphRow] | None" = None,
    pred: "tuple[int, int] | None" = None,
) -> tuple[tuple[int, int], ...]:
    """The other members of the coordination `arg` heads, in text order. Derived, never stored.

    The skeleton cites a coordinated argument by its head only (rule N1, CORRECTIONS.md §28); the
    conjuncts are the dependency view's `conj` dependents of that head, walked transitively. A verb conjunct
    of a nominal head is not a member (rule CD): the dependency analysis has promoted it to a clause of its own. An argument fused into its own predicate's
    token (`pred`, a clitic as in "rendili", paradiso 18:83) has none: that token's `conj`
    dependents coordinate the verb, not the clitic.
    """
    if (arg.line, arg.token) == (0, 0) or (arg.line, arg.token) == pred:
        return ()

    def is_verb(pos: tuple[int, int]) -> bool:
        row = morph_idx.get(pos) if morph_idx is not None else None
        return row is not None and "verb" in row.pos.lower() and "adverb" not in row.pos.lower()

    head_is_verb = is_verb((arg.line, arg.token))
    found: list[tuple[int, int]] = []
    frontier = [(arg.line, arg.token)]
    while frontier:
        for c in children_idx.get(frontier.pop(), ()):
            pos = (c.line, c.token)
            if c.deprel != "conj" or pos in found or (is_verb(pos) and not head_is_verb):
                continue
            found.append(pos)
            frontier.append(pos)
    return tuple(sorted(found))


def children_index(data: dict[int, tuple[DepRow, ...]]) -> dict[tuple[int, int], list[DepRow]]:
    idx: dict[tuple[int, int], list[DepRow]] = {}
    for rows in data.values():
        for row in rows:
            if not (row.head_line == 0 and row.head_token == 0):
                idx.setdefault((row.head_line, row.head_token), []).append(row)
    return idx


def pro_drop_features(
    pred: SkelTuple,
    morph_idx: dict[tuple[int, int], MorphRow],
    children_idx: dict[tuple[int, int], list[DepRow]],
) -> str:
    """Person/number of a pro-drop ∅ subject, from the predicate's own morphology, its
    finite aux/cop child, or the finite clause it is coordinated with (`_conj_finite_donor`).
    Not stored — recoverable from morphology and dependencies at serve time.
    """
    own = morph_idx.get((pred.line, pred.token))
    if own and own.person:
        return " ".join(f for f in (own.person, own.number) if f)
    for child in children_idx.get((pred.line, pred.token), ()):
        if child.deprel in _AUX_DEPRELS:
            cm = morph_idx.get((child.line, child.token))
            if cm and cm.person:
                return " ".join(f for f in (cm.person, cm.number) if f)
    # Compound copula fallback (e.g. `fosse stato intero`, where `stato` is `cop` and `fosse` is `aux` on `intero`)
    for host, kids in children_idx.items():
        if any(k.deprel == "cop" and (k.line, k.token) == (pred.line, pred.token) for k in kids):
            for sib in kids:
                if sib.deprel in _AUX_DEPRELS:
                    cm = morph_idx.get((sib.line, sib.token))
                    if cm and cm.person:
                        return " ".join(f for f in (cm.person, cm.number) if f)
            break
    donor = _conj_finite_donor((pred.line, pred.token), morph_idx, children_idx)
    if donor is not None:
        dm = morph_idx[donor[1]]
        return " ".join(f for f in (dm.person, dm.number) if f)
    return ""


def _finite_carrier(
    pos: tuple[int, int],
    morph_idx: dict[tuple[int, int], MorphRow],
    children_idx: dict[tuple[int, int], list[DepRow]],
) -> tuple[int, int] | None:
    """The finite verb of the clause headed at `pos`: the head itself or its aux/cop child."""
    kids = [(k.line, k.token) for k in children_idx.get(pos, ()) if k.deprel in _AUX_DEPRELS]
    for p in (pos, *kids):
        row = morph_idx.get(p)
        if row is not None and is_verbal(row.pos) and row.mood in FINITE_MOODS:
            return p
    return None


def _conj_finite_donor(
    pos: tuple[int, int],
    morph_idx: dict[tuple[int, int], MorphRow],
    children_idx: dict[tuple[int, int], list[DepRow]],
) -> tuple[tuple[int, int], tuple[int, int]] | None:
    """(first conjunct, finite verb) whose person and number the conjunct at `pos` shares.

    Walks `conj` edges upward to the nearest finite clause: a shared auxiliary or copula
    (`semo perduti, e ... offesi`, inferno 4:41), or a finite head carrying the clause on
    (`china ... e non torcer`, 31:126, a negative imperative). A nominal conjunct is a separate
    participant and a conjunct with its own auxiliary has its own clause, so neither inherits.
    """
    own = morph_idx.get(pos)
    if own is None or any(p.endswith(("noun", "pronoun")) for p in own.pos.split("+")[:1]):
        return None
    if any(k.deprel in _AUX_DEPRELS for k in children_idx.get(pos, ())):
        return None
    parents = {(k.line, k.token): head for head, kids in children_idx.items()
               for k in kids if k.deprel == "conj"}
    seen = {pos}
    while (pos := parents.get(pos)) is not None and pos not in seen:
        seen.add(pos)
        carrier = _finite_carrier(pos, morph_idx, children_idx)
        if carrier is not None:
            return pos, carrier
    return None


def implicit_subject_kind(
    pred: SkelTuple,
    dep_idx: dict[tuple[int, int], DepRow],
    kids_idx: dict[tuple[int, int], list[DepRow]],
    morph_idx: dict[tuple[int, int], MorphRow],
    case_idx: dict[tuple[int, int], str] | None = None,
) -> str:
    """Why the stored subject of `pred` is `(0, 0)`. Derived, never stored.

    - `""` — the predicate has an explicit subject, or no subject row at all;
    - `"finite_pro_drop"` — a finite verb, its own or shared through `conj`, carries the person;
    - `"impersonal"` — the finite clause has no subject to recover (`Per me si va`, inferno 3:1);
    - `"nonfinite"` — an infinitive, gerund or participle clause;
    - `"verbless_head"` — no verb in the clause (`E io a lui:`, 1:130), where the head may itself
      be the participant.
    """
    if not any(a.role == "subj" and (a.line, a.token) == (0, 0) for a in pred.args):
        return ""
    prop = proposition(pred, dep_idx, kids_idx, morph_idx, case_idx)
    if prop.mood not in FINITE_MOODS:
        donor = _conj_finite_donor((pred.line, pred.token), morph_idx, kids_idx)
        if donor is None:
            return "nonfinite" if prop.mood else "verbless_head"
        prop = proposition(donor[0], dep_idx, kids_idx, morph_idx, case_idx)
    return "impersonal" if prop.voice == "impersonal" else "finite_pro_drop"


# --- Artifact I/O --------------------------------------------------------------------

_TSV_HEADER = ("line", "token", "word", "role", "arg_line", "arg_token")


def write_skel(canticle: str, number: int, lines: list[tuple[int, list[SkelRow]]], *, base_dir: Path) -> Path:
    path = artifact_path(canticle, number, base_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = ["\t".join(_TSV_HEADER)]
    for no, rows in lines:
        if not rows:
            out.append("\t".join((str(no), "0", "", "", "0", "0")))
            continue
        for row in sorted(rows, key=_row_sort_key):
            out.append(
                "\t".join((str(no), str(row.token), row.word, row.role,
                           str(row.arg_line), str(row.arg_token)))
            )
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path


def has_skel(canticle: str, number: int, base_dir: Path) -> bool:
    return artifact_path(canticle, number, base_dir).exists()


def load_skel(
    canticle: str, number: int, base_dir: Path
) -> dict[int, tuple[SkelRow, ...]]:
    """Load a frozen skeleton artifact: line-number -> SkelRows (no model call). A `token == 0`
    row is the sentinel (processed, no predicates) and is not returned as data.

    Supply the directory containing the exported canticle folders.
    """
    path = artifact_path(canticle, number, base_dir)
    if not path.exists():
        raise FileNotFoundError(path)
    grouped: dict[int, list[SkelRow]] = {}
    for lineno, text in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if lineno == 0 or not text:  # header / blank
            continue
        cells = text.split("\t")
        cells += [""] * (len(_TSV_HEADER) - len(cells))  # tolerate dropped trailing blanks
        no = int(cells[0])
        token = int(cells[1])
        bucket = grouped.setdefault(no, [])
        if token == 0:  # sentinel: processed, no predicates
            continue
        bucket.append(
            SkelRow(line=no, token=token, word=cells[2], role=cells[3],
                    arg_line=int(cells[4]), arg_token=int(cells[5]))
        )
    return {no: tuple(rows) for no, rows in grouped.items()}


def stray_sentinels(
    canticle: str, number: int, base_dir: Path
) -> list[int]:
    """Line numbers whose artifact carries a `token == 0` sentinel row *and* predicate rows.

    `load_skel` drops sentinels as it reads, so `validate_unit` never sees this conflict on a
    loaded artifact; this check reads the external file directly. A stale sentinel
    is left behind when a later sync adds a predicate to a once predicate-less line.
    """
    sentinel: set[int] = set()
    predicate: set[int] = set()
    path = artifact_path(canticle, number, base_dir)
    for lineno, text in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if lineno == 0 or not text:
            continue
        cells = text.split("\t")
        (sentinel if int(cells[1]) == 0 else predicate).add(int(cells[0]))
    return sorted(sentinel & predicate)


def tuples_canto(canticle: str, number: int, *, base_dir: Path) -> tuple[SkelTuple, ...]:
    """Serve a canto's skeleton as grouped, identified tuples, ordered by (line, token)."""
    return tuples_rows(load_skel(canticle, number, base_dir=base_dir))


def tuples_rows(data: dict[int, tuple[SkelRow, ...]]) -> tuple[SkelTuple, ...]:
    result: list[SkelTuple] = []
    for no in sorted(data):
        by_token: dict[int, list[SkelRow]] = {}
        for row in data[no]:
            by_token.setdefault(row.token, []).append(row)
        for i, token in enumerate(sorted(by_token), start=1):
            group = by_token[token]
            args = tuple(
                SkelArg(role=r.role, line=r.arg_line, token=r.arg_token)
                for r in sorted(group, key=_row_sort_key)
                if r.role
            )
            result.append(SkelTuple(line=no, token=token, word=group[0].word,
                                     skel_id=f"{no}.{i}", args=args))
    return tuple(result)

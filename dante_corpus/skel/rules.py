"""Divergence classification rules (Rules A–EI) and subject authority handlers."""

from __future__ import annotations

import re

from ..case import SLOT_SEP
from ..dep import DepRow, subject_agreement
from ..morph import MorphRow, Violation
from ..np import NPSpan
from .derive import (
    _SUBJ_DEPRELS,
    _accept_control_subjects,
    _aux_head,
    _case_supports_role,
    _collapse_coordination,
    _coordination_head,
    _donor_predicate_disagrees,
    _finite_head_of,
    _inherited_subject,
    _merge_np_head_citations,
    _prep_stack_nominal,
    is_verb_pos,
)
from .models import (
    SkelRow,
    _canonicalize_role,
)
from .registry import RULES, rule_active


def _predicate_positions_in(rows_by_line: dict[int, list[SkelRow]]) -> set[tuple[int, int]]:
    return {
        (row.line, row.token)
        for rows in rows_by_line.values()
        for row in rows
        if row.token > 0
    }


def _subj_arg(by_arg_map: dict[tuple[int, int], str]) -> tuple[int, int] | None:
    return next((arg for arg, role in by_arg_map.items() if role == "subj"), None)


def _disagrees(
    subj: tuple[int, int], pos: tuple[int, int],
    morph_rows: dict[int, list[MorphRow]] | None,
    children_by_pos: "dict[tuple[int, int], list[DepRow]] | None",
) -> bool:
    """Whether morphology says `subj` disagrees in person or number with the predicate at `pos`."""
    if subj is None or subj == (0, 0) or morph_rows is None or children_by_pos is None:
        return False
    return (subject_agreement(subj, _finite_head_of(pos, children_by_pos, morph_rows),
                                  morph_rows, children_by_pos)[0] == "disagree")


# A word that the dependency analysis attaches as one of these is a marker or modifier, not a nominal: a
# conjunction `che`, a comparative `tal`/`qual`, a determiner. It cannot be a pro-drop antecedent.
_NON_NOMINAL_DEPRELS = frozenset({"mark", "advmod", "cc", "case", "det", "det:poss", "aux",
                                  "aux:pass", "discourse", "punct"})


def _non_nominal(subj: tuple[int, int],
                 dep_index_by_pos: dict[tuple[int, int], DepRow]) -> bool:
    """Whether the dependency analysis attaches `subj` as a function word rather than as a nominal or a clause."""
    row = dep_index_by_pos.get(subj)
    return row is not None and row.deprel in _NON_NOMINAL_DEPRELS


def _named_by_coref(
    pos: tuple[int, int], inherited: tuple[int, int],
    coref_subjects: "dict[tuple[int, int], tuple[str, ...]] | None",
) -> bool:
    """Whether the coreference gives a predicate another subject than the one it would inherit:
    *l'uno e l'altro s'accoglie … e poi avviva*, where only *l'altro* gives life."""
    targets = (coref_subjects or {}).get(pos, ())
    return bool(targets) and f"{inherited[0]}.{inherited[1]}" not in targets


def _apply_subj_authority(
    g: dict[tuple[int, int], str], d: dict[tuple[int, int], str],
    pos: tuple[int, int], derived_by_pred: dict[tuple[int, int], list[SkelRow]],
    dep_index_by_pos: dict[tuple[int, int], DepRow],
    given_by_pred: "dict[tuple[int, int], list[SkelRow]] | None" = None,
    morph_rows: dict[int, list[MorphRow]] | None = None,
    children_by_pos: "dict[tuple[int, int], list[DepRow]] | None" = None,
    np_spans_by_line: "dict[int, list[NPSpan]] | None" = None,
    coref_subjects: "dict[tuple[int, int], tuple[str, ...]] | None" = None,
) -> None:
    """Mutate `g`/`d` in place: drop the subj arg where the subject rules make the slot
    LLM-authoritative (validated against a candidate set) rather than derive-authoritative (exact
    match, the default `by_arg` diff already handles).
    """
    d_subj = _subj_arg(d)
    if d_subj not in (None, (0, 0)) and g.get((0, 0)) == "subj" and g.get(d_subj) == "subj":
        g.pop((0, 0), None)
    if d_subj == (0, 0):
        # Rule S1: Pro-drop antecedent resolution (`∅` -> concrete in-unit subject).
        g_subj = _subj_arg(g)
        if g_subj == (0, 0):
            g.pop(g_subj, None)
            d.pop((0, 0), None)
        elif g_subj is not None:
            # A concrete subject that morphology says disagrees with the verb is not an antecedent.
            if (not _disagrees(g_subj, pos, morph_rows, children_by_pos)
                    and not _non_nominal(g_subj, dep_index_by_pos)
                    and rule_active("S1", pos)):
                g.pop(g_subj, None)
                d.pop((0, 0), None)
        else:
            d.pop((0, 0), None)
    elif d_subj is None:
        # Rules S2 & S3: non-finite control / adnominal participle subject resolution.
        _accept_control_subjects(g, pos, derived_by_pred, dep_index_by_pos, morph_rows,
                                 np_spans_by_line)
    elif (morph_rows is not None and children_by_pos is not None
          and _inherited_subject(pos, dep_index_by_pos)
          and (_disagrees(d_subj, pos, morph_rows, children_by_pos)
               or _donor_predicate_disagrees(pos, d_subj, dep_index_by_pos, children_by_pos,
                                             morph_rows))
          and rule_active("S4", pos)):
        # Rule S4: coordinate inherited subject clashes in person/number with target or donor verb.
        # The stored row may keep the same subject only where the target verb itself agrees (the
        # clash was the donor's: "io con lui volgemmo … senti' mi presso", purgatorio 17:67).
        d.pop(d_subj, None)
        if _subj_arg(g) == (0, 0):
            g.pop((0, 0), None)
        elif _subj_arg(g) == d_subj and not _disagrees(d_subj, pos, morph_rows, children_by_pos):
            g.pop(d_subj, None)
        elif not _disagrees(_subj_arg(g), pos, morph_rows, children_by_pos):
            _accept_control_subjects(g, pos, derived_by_pred, dep_index_by_pos, morph_rows,
                                     np_spans_by_line)
    elif given_by_pred is not None and _inherited_subject(pos, dep_index_by_pos):
        g_subj = _subj_arg(g)
        if g_subj == (0, 0) and _named_by_coref(pos, d_subj, coref_subjects):
            g.pop(g_subj, None)
            d.pop(d_subj, None)
            return
        if (g_subj is None or g_subj == d_subj
                or _disagrees(g_subj, pos, morph_rows, children_by_pos)):
            return
        head = _coordination_head(pos, dep_index_by_pos)
        head_given = next(
            ((r.arg_line, r.arg_token) for r in given_by_pred.get(head, ()) if r.role == "subj"),
            None,
        )
        if head_given == g_subj:
            g.pop(g_subj, None)
            d.pop(d_subj, None)
            return
        if children_by_pos is not None and g_subj is not None:
            for child in children_by_pos.get(pos, ()):
                if child.deprel != "conj":
                    continue
                conjunct = (child.line, child.token)
                if any(k.deprel in _SUBJ_DEPRELS and (k.line, k.token) == g_subj
                       for k in children_by_pos.get(conjunct, ())):
                    g.pop(g_subj, None)
                    d.pop(d_subj, None)
                    return


def _hosts_child(
    pos: tuple[int, int], row: DepRow, dep_index_by_pos: dict[tuple[int, int], DepRow]
) -> bool:
    """Rule BP: whether `row` is a child of the predicate at `pos`, reading an `aux`/`cop` head
    through to its lexical word."""
    head = (row.head_line, row.head_token)
    return head == pos or _aux_head(head, dep_index_by_pos) == pos


_COMPLEMENT_ROLES = frozenset({"obj", "ccomp", "xcomp"})


def _marker_slot_argument(
    pos: tuple[int, int], arg: tuple[int, int], grole: str,
    dep_index_by_pos: dict[tuple[int, int], DepRow] | None,
    morph_pos_by_position: dict[tuple[int, int], str] | None,
) -> bool:
    """Rule BW: rule BM's mirror leg — an argument the dependency analysis parked in this predicate's `mark` slot."""
    if dep_index_by_pos is None or morph_pos_by_position is None or arg == (0, 0):
        return False
    row = dep_index_by_pos.get(arg)
    if row is None or row.deprel != "mark" or not _hosts_child(pos, row, dep_index_by_pos):
        return False
    tag = morph_pos_by_position.get(arg, "").lower()
    if not tag or "conjunction" in tag:
        return False
    return "pronoun" in tag or "adjective" in tag or "adverb" in tag


def _fused_clitic_dual_role(
    grole: str, drole: str, arg: tuple[int, int],
    morph_pos_by_position: dict[tuple[int, int], str] | None,
    case_by_position: "dict[tuple[int, int], str] | None" = None,
    morph_lemma_by_position: "dict[tuple[int, int], str] | None" = None,
) -> bool:
    """Rule V4: a multi-pronoun fused token that genuinely fills two roles at once."""
    if morph_pos_by_position is None or not RULES.is_enabled("V4"):
        return False
    tag = morph_pos_by_position.get(arg, "").lower()
    if tag.count("pronoun") < 2:
        return False
    cg, cd = (_canonicalize_role(r) for r in (grole, drole))
    if {cg, cd} <= {"obj", "iobj", "obl:a"} and "obj" in {cg, cd} and cg != cd and (case_by_position is None or arg not in case_by_position):
        RULES.record_hit("V4", arg)
        return True
    slots = [s for s in (case_by_position or {}).get(arg, "").split(SLOT_SEP) if s]
    if len(slots) < 2:
        return False

    parts = [p for p in (morph_lemma_by_position or {}).get(arg, "").lower().split(SLOT_SEP) if p]
    if is_verb_pos(tag) and len(parts) == len(slots) + 1:
        parts = parts[1:]
    by_slot = dict(zip(slots, parts)) if len(parts) == len(slots) else {}

    def supported(role: str) -> set[str]:
        marker = role.split(":", 1)[1] if role.startswith("obl:") else None
        return {s for s in slots
                if _case_supports_role(s, role)
                or (s == "reflexive" and role in ("obj", "iobj", "obl:a"))
                or (marker is not None and by_slot.get(s) == marker)}

    given_slots, derived_slots = supported(grole), supported(drole)
    if bool(given_slots) and bool(derived_slots) and given_slots != derived_slots:
        RULES.record_hit("V4", arg)
        return True
    return False


def _classify_divergence(
    given: dict[int, list[SkelRow]], derived: dict[int, list[SkelRow]],
    dep_index_by_pos: dict[tuple[int, int], DepRow] | None = None,
    morph_pos_by_position: dict[tuple[int, int], str] | None = None,
    case_by_position: dict[tuple[int, int], str] | None = None,
    morph_lemma_by_position: dict[tuple[int, int], str] | None = None,
    morph_rows: dict[int, list[MorphRow]] | None = None,
    np_rows: dict[int, list[NPSpan]] | None = None,
    coref_subjects: dict[tuple[int, int], tuple[str, ...]] | None = None,
) -> list[Violation]:
    violations: list[Violation] = []
    children_by_pos: dict[tuple[int, int], list[DepRow]] = {}
    for row in (dep_index_by_pos or {}).values():
        if not (row.head_line == 0 and row.head_token == 0):
            children_by_pos.setdefault((row.head_line, row.head_token), []).append(row)
    given_preds = _predicate_positions_in(given)
    derived_preds = _predicate_positions_in(derived)
    # Argumentless derived predicates are not stored (§18, §19).
    empty_derived = {
        (row.line, row.token)
        for rows in derived.values()
        for row in rows
        if row.token > 0 and not row.role
    }
    for line, token in sorted(derived_preds - given_preds):
        if (line, token) in empty_derived:
            continue
        violations.append(Violation(line, "tag", f"missing_tuple: predicate {line}.{token} not proposed",
                                     predicate=(line, token)))


    for line, token in sorted(given_preds - derived_preds):
        violations.append(Violation(line, "tag", f"extra_tuple: predicate {line}.{token} not derived",
                                     predicate=(line, token)))

    given_by_pred: dict[tuple[int, int], list[SkelRow]] = {}
    for rows in given.values():
        for row in rows:
            if row.token > 0:
                given_by_pred.setdefault((row.line, row.token), []).append(row)
    derived_by_pred: dict[tuple[int, int], list[SkelRow]] = {}
    for rows in derived.values():
        for row in rows:
            derived_by_pred.setdefault((row.line, row.token), []).append(row)

    for pos in sorted(given_preds & derived_preds):
        line, token = pos
        pos_tag = (morph_pos_by_position or {}).get(pos, "")
        allow_self_arg = is_verb_pos(pos_tag) and "pronoun" in pos_tag.lower()

        g_rows = [
            r for r in given_by_pred.get(pos, [])
            if r.role and ((r.arg_line, r.arg_token) != pos or allow_self_arg)
        ]
        d_rows = [
            r for r in derived_by_pred.get(pos, [])
            if r.role and ((r.arg_line, r.arg_token) != pos or allow_self_arg)
        ]

        # Pre-cancel exact (arg, canonical_role) pairs on multi-role arguments (e.g. faccel iobj+obj)
        g_counts: dict[tuple[int, int], int] = {}
        for r in g_rows:
            g_counts[(r.arg_line, r.arg_token)] = g_counts.get((r.arg_line, r.arg_token), 0) + 1
        d_counts: dict[tuple[int, int], int] = {}
        for r in d_rows:
            d_counts[(r.arg_line, r.arg_token)] = d_counts.get((r.arg_line, r.arg_token), 0) + 1
        multi_args = {a for a, c in g_counts.items() if c > 1} | {a for a, c in d_counts.items() if c > 1}
        if multi_args:
            d_pairs = {(r.arg_line, r.arg_token, _canonicalize_role(r.role)) for r in d_rows}
            g_pairs = {(r.arg_line, r.arg_token, _canonicalize_role(r.role)) for r in g_rows}
            shared_multi = {
                pair for pair in (g_pairs & d_pairs) if (pair[0], pair[1]) in multi_args
            }
            if shared_multi:
                g_rows = [r for r in g_rows if (r.arg_line, r.arg_token, _canonicalize_role(r.role)) not in shared_multi]
                d_rows = [r for r in d_rows if (r.arg_line, r.arg_token, _canonicalize_role(r.role)) not in shared_multi]

        def by_arg(rows: list[SkelRow]) -> dict[tuple[int, int], str]:
            return {
                (r.arg_line, r.arg_token): _canonicalize_role(r.role)
                for r in rows
                if r.role
            }

        g = by_arg(g_rows)
        d = by_arg(d_rows)
        if dep_index_by_pos is not None:
            _apply_subj_authority(g, d, pos, derived_by_pred, dep_index_by_pos, given_by_pred,
                                  morph_rows, children_by_pos, np_rows, coref_subjects)
            if RULES.is_enabled("N3"):
                merged_prep: dict[tuple[int, int], str] = {}
                for a, r in g.items():
                    na = _prep_stack_nominal(a, dep_index_by_pos) if a != (0, 0) else a
                    if na != a:
                        RULES.record_hit("N3", a)
                    merged_prep[na] = r
                g = merged_prep
            g = _collapse_coordination(g, pos, dep_index_by_pos, morph_pos_by_position)
            d = _collapse_coordination(d, pos, dep_index_by_pos, morph_pos_by_position)
            if np_rows is not None:
                _merge_np_head_citations(g, d, np_rows)
        for arg, drole in sorted(d.items()):
            grole = g.get(arg)
            if grole is None:
                violations.append(Violation(line, "tag", f"missing_arg: {line}.{token} {drole} {arg}",
                                             role=drole, arg=arg, predicate=pos))
            elif grole != drole:
                violations.append(
                    Violation(line, "tag", f"role_mismatch: {line}.{token} arg {arg} {grole!r} vs {drole!r}",
                              role=drole, given_role=grole, arg=arg, predicate=pos)
                )
        for arg, grole in sorted(g.items()):
            if arg not in d:
                violations.append(Violation(line, "tag", f"extra_arg: {line}.{token} {grole} {arg}",
                                             role=grole, arg=arg, predicate=pos))
    return violations

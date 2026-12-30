"""Validation engine for predicate arguments (hard and soft checks, divergence classification)."""

from __future__ import annotations

from ..case import CaseRow
from ..dep import DepRow, index as dep_index
from ..morph import MorphRow, Violation, strip_word_punct
from ..np import NPSpan
from .derive import ARG_DEPRELS, _aux_head, _coordination_head, derive_unit, is_verb_pos
from .io import _alpha_tokens
from .models import _REL_PRONOUN_WORDS, SkelRow, _role_valid
from .registry import RULES, rule_active
from .rules import (
    _classify_divergence,
    _fused_clitic_dual_role,
    _marker_slot_argument,
    _predicate_positions_in,
)


def _dual_role_violations(
    all_rows: list[SkelRow],
    morph_rows: dict[int, list[MorphRow]],
    case_rows: dict[int, list[CaseRow]] | None,
) -> list[Violation]:
    """**Rule V3 / V4**: one token filling two roles of one predicate unless licensed as a multi-slot fused clitic."""
    morph_pos_by_position = {
        (no, i + 1): row.pos for no, rows in morph_rows.items() for i, row in enumerate(rows)
    }
    case_by_position = (
        {(row.line, row.token): row.case for rows in case_rows.values() for row in rows}
        if case_rows is not None else None
    )
    morph_lemma_by_position = {
        (no, i + 1): row.lemma for no, rows in morph_rows.items() for i, row in enumerate(rows)
    }
    roles_by_pair: dict[tuple[tuple[int, int], tuple[int, int]], list[str]] = {}
    for row in all_rows:
        if row.token == 0 or not row.role:
            continue
        pos, arg = (row.line, row.token), (row.arg_line, row.arg_token)
        if arg == (0, 0):
            continue
        if arg == pos:
            pos_tag = morph_pos_by_position.get(pos, "")
            if not (is_verb_pos(pos_tag) and "pronoun" in pos_tag.lower()):
                continue
        roles = roles_by_pair.setdefault((pos, arg), [])
        if row.role not in roles:
            roles.append(row.role)

    violations: list[Violation] = []
    for (pos, arg), roles in sorted(roles_by_pair.items()):
        RULES.record_hit("V3", arg)
        if len(roles) < 2:
            continue
        if any(_fused_clitic_dual_role(a, b, arg, morph_pos_by_position, case_by_position,
                                       morph_lemma_by_position)
               for i, a in enumerate(roles) for b in roles[i + 1:]):
            continue
        listed = " and ".join(repr(r) for r in roles)
        violations.append(Violation(
            pos[0], "tag", f"dual_role: {pos[0]}.{pos[1]} arg {arg} listed as {listed}",
            role=roles[0], given_role=roles[1], arg=arg, predicate=pos,
        ))
    return violations


def _reflexive_subject_violations(
    all_rows: list[SkelRow],
    dep_rows: dict[int, list[DepRow]],
    case_rows: dict[int, list[CaseRow]] | None,
) -> list[Violation]:
    """**Rule V5**: an overt `subj` never cites a reflexive `expl` clitic (*si*, *mi*, *ti*)."""
    deprel_by_position = {(r.line, r.token): r.deprel for rows in dep_rows.values() for r in rows}
    word_by_position = {(r.line, r.token): r.word for rows in dep_rows.values() for r in rows}
    case_by_position = (
        {(r.line, r.token): r.case for rows in case_rows.values() for r in rows}
        if case_rows is not None else None
    )
    violations: list[Violation] = []
    for row in all_rows:
        if row.token == 0 or row.role != "subj":
            continue
        arg = (row.arg_line, row.arg_token)
        if arg == (0, 0):
            continue
        RULES.record_hit("V5", arg)
        if not deprel_by_position.get(arg, "").startswith("expl"):
            continue
        if case_by_position is not None and not case_by_position.get(arg, "").startswith("reflexive"):
            continue
        violations.append(Violation(
            row.line, "tag",
            f"subj on reflexive clitic: {row.line}.{row.token} {row.word} subj {arg} "
            f"{word_by_position.get(arg, '')}",
            role="subj", arg=arg, predicate=(row.line, row.token),
        ))
    return violations


def validate_unit(
    nos: list[int],
    texts: list[str],
    rows_by_line: dict[int, list[SkelRow]],
    morph_rows: dict[int, list[MorphRow]] | None = None,
    np_rows: dict[int, list[NPSpan]] | None = None,
    dep_rows: dict[int, list[DepRow]] | None = None,
    case_rows: dict[int, list[CaseRow]] | None = None,
    coref_subjects: dict[tuple[int, int], tuple[str, ...]] | None = None,
) -> list[Violation]:
    """Check `rows_by_line` for one parse unit. `coref_subjects` holds the targets of the subjects that
    predicates leave out, by predicate: one may replace the subject of the verb before."""
    violations: list[Violation] = []
    token_lists = {no: _alpha_tokens(t) for no, t in zip(nos, texts)}
    valid_positions = {(no, i + 1) for no in nos for i in range(len(token_lists[no]))}
    morph_pos_by_position = (
        {(no, i + 1): row.pos for no, rows in morph_rows.items() for i, row in enumerate(rows)}
        if morph_rows is not None else None
    )

    all_rows = [row for no in nos for row in rows_by_line.get(no, [])]
    predicate_positions = _predicate_positions_in(rows_by_line)

    if RULES.is_enabled("V1"):
        for pos in sorted(predicate_positions):
            RULES.record_hit("V1", pos)
        for no in nos:
            line_tokens = token_lists[no]
            rows = rows_by_line.get(no, [])
            for row in rows:
                if row.token == 0:
                    if any(r.token > 0 for r in rows):
                        violations.append(Violation(no, "sentinel", "sentinel row coexists with predicate rows"))
                    continue
                if 1 <= row.token <= len(line_tokens):
                    token = line_tokens[row.token - 1]
                    if row.word != token and strip_word_punct(row.word, token) is None:
                        violations.append(Violation(no, "word", f"{row.word!r} != token {token!r}"))
                else:
                    violations.append(Violation(no, "position", f"predicate token {row.token} out of range"))

        seen_rows: set[tuple[int, int, str, int, int]] = set()
        for row in all_rows:
            if row.token == 0:
                continue
            pos = (row.line, row.token)
            arg = (row.arg_line, row.arg_token)
            key = (row.line, row.token, row.role, row.arg_line, row.arg_token)
            if key in seen_rows:
                violations.append(Violation(row.line, "dup", f"duplicate row {key}"))
            seen_rows.add(key)
            if arg == pos:
                pos_tag = (morph_pos_by_position or {}).get(pos, "")
                if not (is_verb_pos(pos_tag) and "pronoun" in pos_tag.lower()):
                    violations.append(Violation(row.line, "dup", f"argument cites its own predicate {pos}"))
            if arg == (0, 0):
                if row.role not in ("subj", ""):
                    violations.append(Violation(row.line, "position", f"role {row.role!r} may not use (0,0)"))
            elif arg not in valid_positions:
                violations.append(Violation(row.line, "position", f"argument {arg} not in unit"))

        for row in all_rows:
            if row.token > 0 and row.role in ("ccomp", "xcomp"):
                arg = (row.arg_line, row.arg_token)
                if arg not in predicate_positions:
                    violations.append(
                        Violation(row.line, "clausal", f"{row.role} argument {arg} is not a predicate in this unit")
                    )

    for row in all_rows:
        if row.token > 0 and not _role_valid(row.role):
            violations.append(Violation(row.line, "vocab", f"role {row.role!r} not in frozen vocabulary"))

    if morph_rows is not None and np_rows is not None and RULES.is_enabled("V2"):
        pronoun_positions = {
            (no, i + 1)
            for no, rows in morph_rows.items()
            for i, r in enumerate(rows)
            if "pronoun" in r.pos.lower() or r.word.lower() in _REL_PRONOUN_WORDS
        }
        adverb_obl_positions = {
            (no, i + 1)
            for no, rows in morph_rows.items()
            for i, r in enumerate(rows)
            if "adverb" in r.pos.lower()
        }
        np_head_positions = {(no, s.head) for no, spans in np_rows.items() for s in spans}
        membership_morph_pos = morph_pos_by_position or {}
        dep_argument_positions = {
            (r.line, r.token)
            for rows in (dep_rows or {}).values() for r in rows
            if r.deprel in ARG_DEPRELS
        }
        index = dep_index(dep_rows) if dep_rows else {}
        for row in all_rows:
            if row.token == 0 or row.role in ("", "attr", "xcomp", "ccomp"):
                continue
            arg = (row.arg_line, row.arg_token)
            if arg == (0, 0):
                continue
            RULES.record_hit("V2", arg)
            if arg == (row.line, row.token):
                pos_tag = membership_morph_pos.get(arg, "")
                if is_verb_pos(pos_tag) and "pronoun" in pos_tag.lower():
                    continue
            if arg in np_head_positions or arg in pronoun_positions or arg in predicate_positions:
                continue
            if (row.role == "obl" or row.role.startswith("obl:")) and arg in adverb_obl_positions:
                continue
            if arg in dep_argument_positions:
                continue
            aux_head = _aux_head(arg, index)
            if aux_head != arg and (aux_head in np_head_positions or aux_head in pronoun_positions
                                    or aux_head in predicate_positions
                                    or aux_head in dep_argument_positions):
                continue
            coord_head = _coordination_head(arg, index) if index else arg
            if coord_head != arg and (coord_head in np_head_positions
                                      or coord_head in pronoun_positions
                                      or coord_head in predicate_positions
                                      or coord_head in dep_argument_positions):
                continue
            if _marker_slot_argument((row.line, row.token), arg, row.role, index,
                                     membership_morph_pos):
                continue
            violations.append(
                Violation(row.line, "tag", f"argument {arg} for role {row.role} heads no NP/pronoun/predicate")
            )

    if dep_rows is not None and RULES.is_enabled("V5"):
        violations.extend(_reflexive_subject_violations(all_rows, dep_rows, case_rows))

    if morph_rows is not None and RULES.is_enabled("V3"):
        violations.extend(_dual_role_violations(all_rows, morph_rows, case_rows))

    if dep_rows is not None and morph_rows is not None:
        derived = derive_unit(nos, dep_rows, morph_rows, case_rows)
        case_by_position = (
            {(row.line, row.token): row.case for rows in case_rows.values() for row in rows}
            if case_rows is not None else None
        )
        morph_lemma_by_position = {
            (no, i + 1): row.lemma for no, rows in morph_rows.items() for i, row in enumerate(rows)
        }
        violations.extend(_classify_divergence(
            rows_by_line, derived, dep_index(dep_rows), morph_pos_by_position or {}, case_by_position,
            morph_lemma_by_position, morph_rows, np_rows, coref_subjects,
        ))

    return violations

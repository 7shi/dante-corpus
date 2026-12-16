"""Layer 5 predicate-argument derivation engine."""

from __future__ import annotations

import re

from ..case import SLOT_SEP, CaseRow
from ..dep import DepRow, subject_agreement
from ..morph import MorphRow
from ..np import NPSpan
from .models import (
    _PREP_LEMMA_NORM,
    _RELATIVE_PRONOUNS,
    SkelRow,
    _normalize_prep_lemma,
    _role_rank,
    _row_sort_key,
)
from .registry import RULES, rule_active


_IMPERSONAL_LEMMAS = frozenset({"convenire", "bisognare", "occorrere"})


def is_verb_pos(pos: str) -> bool:
    """True when a Layer-2 `pos` names `verb` as one of its components.

    A plain substring test would match **`adverb`**: Layer 2's `pos` is a `+`-joined list of
    components (`verb`, `adverb`, `verb+pronoun`, `conjunction+pronoun+verb`), so the test has to
    be on component boundaries."""
    return "verb" in re.split(r"[^a-z]+", pos.lower())


# A token is a predicate if it is a clause head (rule 1) or a non-auxiliary verb that itself
# takes an argument-bearing dependent (rule 2) — see the module docstring and PLAN.md. Both
# rules are UD-deprel-driven so they cover the corpus's two frozen copular styles alike: a
# copula-as-root clause (`è` root, `cosa` attr) and a UD-style adjectival/nominal predicate
# (`amara` head, `è` cop child).
CLAUSE_HEAD_DEPRELS = frozenset({
    "root", "ccomp", "xcomp", "csubj", "csubj:pass",
    "advcl", "acl", "acl:relcl", "parataxis",
})
_SUBJ_DEPRELS = frozenset({"nsubj", "nsubj:pass", "csubj", "csubj:pass"})
_DIRECT_ROLE_MAP = {
    "obj": "obj", "iobj": "iobj", "attr": "attr", "xcomp": "xcomp", "ccomp": "ccomp",
}
ARG_DEPRELS = frozenset(_SUBJ_DEPRELS | set(_DIRECT_ROLE_MAP) | {"obl", "obl:agent"})
_AUX_DEPRELS = frozenset({"aux", "aux:pass", "cop"})


def _prep_lemma(row: MorphRow) -> str:
    return row.lemma.split("+")[0].strip().lower()


def _case_supports_role(case_value: str, role: str) -> bool:
    """Whether the `case/` annex's value for an argument position is compatible with a Layer-5
    role label. The mapping between the two frozen vocabularies is the obvious one and nothing
    external enters it — both were authored by a model reading the Italian alone (see PLAN.md's
    *Neutrality check*).

    `obl:a` is deliberately compatible with `dative` **and** with the locative/ablative values:
    Italian `a` marks both the indirect object and a place ("a Roma"), so the annex cannot
    adjudicate between two oblique flavors there. A fused value (`a+b`, `SLOT_SEP`-joined for a
    fused token like `gliel'`) matches nothing, so a fused position decides nothing."""
    if role == "subj":
        return case_value == "nominative"
    if role == "obj":
        return case_value == "accusative"
    if role == "iobj":
        return case_value == "dative"
    if role == "obl:a":
        return case_value in ("dative", "ablative", "locative")
    if role == "obl" or role.startswith("obl:"):
        return case_value in ("ablative", "locative")
    return False


def _clitic_case_roles(case_value: str) -> list[str]:
    """Map distinct-participant pronoun `case/` slots onto canonical Layer-5 roles.

    `reflexive` and `vocative` introduce no distinct argument participant (see `case/README.md`)
    and therefore yield no argument row.
    """
    roles: list[str] = []
    for slot in (case_value or "").split(SLOT_SEP):
        if slot == "accusative":
            roles.append("obj")
        elif slot == "dative":
            roles.append("iobj")
        elif slot in ("ablative", "locative"):
            roles.append("obl")
    return roles


def derive_unit(
    nos: list[int],
    dep_rows_by_line: dict[int, "list[DepRow] | tuple[DepRow, ...]"],
    morph_rows_by_line: dict[int, "list[MorphRow] | tuple[MorphRow, ...]"],
    case_rows_by_line: "dict[int, list[CaseRow] | tuple[CaseRow, ...]] | None" = None,
) -> dict[int, list[SkelRow]]:
    """Mechanically derive the canonical Layer-5 skeleton for one parse unit from Layers 2, 4, and `case/`."""
    all_rows = [row for no in nos for row in dep_rows_by_line.get(no, ())]
    index = {(row.line, row.token): row for row in all_rows}
    children: dict[tuple[int, int], list[DepRow]] = {}
    for row in all_rows:
        if not (row.head_line == 0 and row.head_token == 0):
            children.setdefault((row.head_line, row.head_token), []).append(row)

    def morph_at(line: int, token: int) -> MorphRow | None:
        rows = morph_rows_by_line.get(line)
        if rows and 1 <= token <= len(rows):
            return rows[token - 1]
        return None

    case_by_pos: dict[tuple[int, int], str] = {
        (row.line, row.token): row.case
        for rows in (case_rows_by_line or {}).values() for row in rows
    }

    # Rule D3: unify nominal/adjectival heads carrying a verbal `cop` child onto the copula verb.
    cop_redirect: dict[tuple[int, int], tuple[int, int]] = {}
    cop_host_of: dict[tuple[int, int], tuple[int, int]] = {}
    cops_by_host: dict[tuple[int, int], list[DepRow]] = {}
    if RULES.is_enabled("D3"):
        for row in all_rows:
            if row.deprel != "cop":
                continue
            cm = morph_at(row.line, row.token)
            hp = (row.head_line, row.head_token)
            hm = morph_at(*hp)
            if hp in index and cm is not None and is_verb_pos(cm.pos) and (hm is None or not is_verb_pos(hm.pos)):
                cops_by_host.setdefault(hp, []).append(row)
        for hp, cops in cops_by_host.items():
            cops.sort(key=lambda r: (r.line, r.token))
            cop_redirect[hp] = (cops[-1].line, cops[-1].token)
            for c in cops:
                cop_pos = (c.line, c.token)
                cop_host_of[cop_pos] = hp
                RULES.record_hit("D3", cop_pos)

    orphan_heads = {
        (row.head_line, row.head_token)
        for row in all_rows
        if row.deprel == "orphan" and (row.head_line, row.head_token) in index
    }
    predicate_positions: set[tuple[int, int]] = set()
    for row in all_rows:
        if row.deprel not in CLAUSE_HEAD_DEPRELS:
            continue
        pos = (row.line, row.token)
        morph = morph_at(row.line, row.token)
        if (morph is not None and "conjunction" in morph.pos.lower()
                and not any(c.deprel in ARG_DEPRELS for c in children.get(pos, ()))
                and rule_active("D5", pos)):
            continue
        if pos in orphan_heads and (morph is None or not is_verb_pos(morph.pos)) and rule_active("D5", pos):
            continue
        if (row.deprel == "xcomp" and (morph is None or not is_verb_pos(morph.pos))
                and not any(c.deprel in ARG_DEPRELS or c.deprel in _AUX_DEPRELS
                            for c in children.get(pos, ()))
                and rule_active("D4", pos)):
            continue
        if not rule_active("D1", pos):
            continue
        if pos in cops_by_host:
            for c in cops_by_host[pos]:
                predicate_positions.add((c.line, c.token))
        else:
            predicate_positions.add(pos)

    def conj_resolves(row: DepRow, seen: set[tuple[int, int]]) -> bool:
        seen.add((row.line, row.token))
        hp = (row.head_line, row.head_token)
        head = index.get(hp)
        if head is None:
            return False
        if hp in predicate_positions or hp in cop_redirect or head.deprel in CLAUSE_HEAD_DEPRELS:
            return True
        if head.deprel == "conj" and hp not in seen:
            return conj_resolves(head, seen)
        return False

    gapped_conjuncts = {
        (row.head_line, row.head_token)
        for row in all_rows
        if row.deprel == "orphan" and (row.head_line, row.head_token) in index
    }

    def promote_conjuncts(verbs_only: bool) -> None:
        if not RULES.is_enabled("D6"):
            return
        for row in all_rows:
            pos = (row.line, row.token)
            if row.deprel != "conj" or pos in predicate_positions or pos in cop_redirect:
                continue
            if not conj_resolves(row, set()):
                continue
            conj_morph = morph_at(row.line, row.token)
            if conj_morph is not None and "conjunction" in conj_morph.pos.lower():
                continue
            if verbs_only and (conj_morph is None or not is_verb_pos(conj_morph.pos)
                               or not conj_morph.person):
                continue
            if ((conj_morph is None or not is_verb_pos(conj_morph.pos))
                    and not any(c.deprel in ARG_DEPRELS or c.deprel in _AUX_DEPRELS
                                for c in children.get(pos, ()))):
                continue
            if pos in gapped_conjuncts:
                continue
            RULES.record_hit("D6", pos)
            if pos in cops_by_host:
                for c in cops_by_host[pos]:
                    predicate_positions.add((c.line, c.token))
            else:
                predicate_positions.add(pos)

    promote_conjuncts(verbs_only=False)

    # Rule D2: argument-bearing non-auxiliary verbs outside clause-head deprels.
    for row in all_rows:
        pos = (row.line, row.token)
        if pos in predicate_positions or pos in cop_host_of:
            continue
        morph = morph_at(row.line, row.token)
        if morph is None or not is_verb_pos(morph.pos) or row.deprel in _AUX_DEPRELS:
            continue
        if any(c.deprel in ARG_DEPRELS for c in children.get(pos, ())) and rule_active("D2", pos):
            predicate_positions.add(pos)

    promote_conjuncts(verbs_only=True)

    # Ensure any remaining D3 copula verbs (e.g. under adnominal or nominal slots) are promoted.
    for cops in cops_by_host.values():
        for c in cops:
            predicate_positions.add((c.line, c.token))

    def argument_children(pos: tuple[int, int]) -> tuple[list[DepRow], list[DepRow]]:
        """Return `(direct_and_stranded_children, inverted_nominal_cops)` for `pos`."""
        if pos in cop_host_of:
            hp = cop_host_of[pos]
            own = list(children.get(pos, ()))
            if cop_redirect.get(hp) == pos:
                taken_subj = any(c.deprel in _SUBJ_DEPRELS for c in own)
                for c in children.get(hp, ()):
                    if (c.line, c.token) == pos:
                        continue
                    if taken_subj and c.deprel in _SUBJ_DEPRELS:
                        continue
                    own.append(c)
            return own, []
        own = list(children.get(pos, ()))
        inverted_cops: list[DepRow] = []
        taken = {c.deprel for c in own}
        if RULES.is_enabled("D9"):
            for aux in children.get(pos, ()):
                if aux.deprel not in _AUX_DEPRELS:
                    continue
                am = morph_at(aux.line, aux.token)
                if aux.deprel == "cop" and am is not None and not is_verb_pos(am.pos):
                    inverted_cops.append(aux)
                    RULES.record_hit("D9", (aux.line, aux.token))
                    continue
                for stranded in children.get((aux.line, aux.token), ()):
                    if (stranded.deprel in ARG_DEPRELS and stranded.deprel not in _SUBJ_DEPRELS
                            and stranded.deprel not in taken):
                        own.append(stranded)
                        RULES.record_hit("D9", (stranded.line, stranded.token))
        return own, inverted_cops

    def _oblique_role_of(child: DepRow) -> str:
        """`obl:<preposition lemma>` for a token carrying a `case` child, else plain `obl`."""
        child_pos = (child.line, child.token)
        case_children = sorted(
            (c for c in children.get(child_pos, ()) if c.deprel == "case"),
            key=lambda c: c.token,
        )
        if case_children:
            first_case = case_children[0]
            if any(gc.deprel == "fixed" for gc in children.get((first_case.line, first_case.token), ())):
                rule_active("N3", (first_case.line, first_case.token))
            prep_morph = morph_at(first_case.line, first_case.token)
            raw_lemma = _prep_lemma(prep_morph) if prep_morph else ""
            if raw_lemma:
                norm_lemma = _normalize_prep_lemma(raw_lemma)
                if (raw_lemma in _PREP_LEMMA_NORM and norm_lemma != raw_lemma
                        or (prep_morph is not None and "+" in prep_morph.lemma)):
                    if RULES.is_enabled("N4"):
                        RULES.record_hit("N4", (first_case.line, first_case.token))
                    else:
                        norm_lemma = raw_lemma
                return f"obl:{norm_lemma}"
        return "obl"

    result: dict[int, list[SkelRow]] = {no: [] for no in nos}
    for line, token in sorted(predicate_positions):
        pos = (line, token)
        pred_row = index[pos]
        clause_pos = cop_host_of.get(pos, pos)
        clause_row = index[clause_pos]
        pred_args: list[SkelRow] = []
        has_subj = False

        if pos in cop_host_of:
            hp = cop_host_of[pos]
            pred_args.append(SkelRow(line, token, pred_row.word, "attr", hp[0], hp[1]))

        arg_kids, inverted_cops = argument_children(pos)
        for inv in inverted_cops:
            pred_args.append(SkelRow(line, token, pred_row.word, "attr", inv.line, inv.token))

        for child in arg_kids:
            cp = (child.line, child.token)
            target = (
                cop_redirect.get(cp, cp)
                if child.deprel in ("ccomp", "xcomp", "csubj", "csubj:pass")
                else cp
            )
            if child.deprel in _SUBJ_DEPRELS:
                if rule_active("D7", target):
                    pred_args.append(SkelRow(line, token, pred_row.word, "subj", target[0], target[1]))
                    has_subj = True
            elif child.deprel in _DIRECT_ROLE_MAP:
                if rule_active("D7", target):
                    role = _DIRECT_ROLE_MAP[child.deprel]
                    if role == "xcomp" and target not in predicate_positions:
                        role = "attr"
                    elif role == "ccomp" and target not in predicate_positions:
                        role = "obj"
                    if role in ("obj", "iobj") and cp in case_by_pos and SLOT_SEP not in case_by_pos[cp]:
                        croles = _clitic_case_roles(case_by_pos[cp])
                        if len(croles) == 1 and croles[0] in ("obj", "iobj") and croles[0] != role:
                            if rule_active("D12", cp):
                                role = croles[0]
                    pred_args.append(SkelRow(line, token, pred_row.word, role, target[0], target[1]))
            elif child.deprel in ("obl", "obl:agent"):
                if rule_active("D8", target):
                    role = _oblique_role_of(child)
                    pred_args.append(SkelRow(line, token, pred_row.word, role, target[0], target[1]))
            elif child.deprel == "expl" and cp in case_by_pos:
                croles = _clitic_case_roles(case_by_pos[cp])
                if croles and rule_active("D11", cp):
                    for cr in croles:
                        pred_args.append(SkelRow(line, token, pred_row.word, cr, cp[0], cp[1]))

        # Rule D10: fused enclitic pronouns on verb+pronoun tokens (e.g. Rispuosemi, dipartilla, faccel).
        own_morph = morph_at(line, token)
        if (own_morph is not None and is_verb_pos(own_morph.pos)
                and "pronoun" in own_morph.pos.lower() and pos in case_by_pos):
            croles = _clitic_case_roles(case_by_pos[pos])
            if croles and rule_active("D10", pos):
                for cr in croles:
                    pred_args.append(SkelRow(line, token, pred_row.word, cr, line, token))

        # Rule D13: coordinate shared-subject propagation across unsubordinated verbal conjuncts.
        own_is_verb = is_verb_pos((own_morph or MorphRow("")).pos)
        _subordinated = any(c.deprel == "mark" for c in children.get(clause_pos, ()))
        # An impersonal `si` (`expl:impers`, or `expl` flagged `impersonal` in Layer 2) makes the
        # conjunct subjectless: "Toscana sonò tutta; e ora ... sen pispiglia" (purgatorio 11:111).
        _impersonal = any(
            c.deprel == "expl:impers"
            or (c.deprel == "expl"
                and "impersonal" in {f.strip() for f in
                                     (morph_at(c.line, c.token) or MorphRow("")).note.split(",")})
            for c in children.get(clause_pos, ())
        )
        # An impersonal predicate whose subject is its own clause ("convien che ... si penta",
        # inferno 11:42) inherits no subject from an earlier conjunct.
        if (own_morph is not None and own_morph.lemma in _IMPERSONAL_LEMMAS
                and any(c.deprel in ("ccomp", "csubj") for c in children.get(clause_pos, ()))):
            _impersonal = True
        # An asyndetic verbal conjunct does not inherit from a nominal (copular) donor: "l'altra
        # era d'argento; ... con la gialla fece a la porta" (purgatorio 9:118-120) starts anew.
        _asyndetic = not any(c.deprel == "cc" for c in children.get(clause_pos, ()))
        if (not has_subj and clause_row.deprel == "conj" and own_is_verb
                and not _subordinated and not _impersonal and RULES.is_enabled("D13")):
            # Every conjunct attaches to the first one (dep/CORRECTIONS.md pattern 15), so the
            # donors are the earlier sibling conjuncts, nearest first, then the first conjunct;
            # a donor with a `mark` (a subordinated conjunct) ends the search. A nested
            # coordination continues from its first conjunct into the outer one.
            seen = {clause_pos, pos}
            child_pos = clause_pos
            cur = index.get((clause_row.head_line, clause_row.head_token))
            while cur is not None and (cur.line, cur.token) not in seen:
                cur_pos = (cur.line, cur.token)
                seen.add(cur_pos)
                donors = sorted(
                    (c for c in children.get(cur_pos, ())
                     if c.deprel == "conj" and (c.line, c.token) < child_pos),
                    key=lambda c: (c.line, c.token), reverse=True,
                ) + [cur]
                inherited = None
                stop = False
                for donor in donors:
                    donor_pos = (donor.line, donor.token)
                    donor_morph = morph_at(donor.line, donor.token)
                    if _asyndetic and (donor_morph is None or not is_verb_pos(donor_morph.pos)):
                        stop = True
                        break
                    inherited = next(
                        (c for c in children.get(donor_pos, ()) if c.deprel in _SUBJ_DEPRELS),
                        None,
                    )
                    if inherited is not None:
                        break
                    if any(c.deprel == "mark" for c in children.get(donor_pos, ())):
                        stop = True
                        break
                if inherited is not None:
                    inh_target = cop_redirect.get((inherited.line, inherited.token),
                                                  (inherited.line, inherited.token)) if inherited.deprel in ("csubj", "csubj:pass") else (inherited.line, inherited.token)
                    pred_args.append(
                        SkelRow(line, token, pred_row.word, "subj", inh_target[0], inh_target[1])
                    )
                    has_subj = True
                    RULES.record_hit("D13", pos)
                    break
                if stop or cur.deprel != "conj":
                    break
                child_pos = cur_pos
                cur = index.get((cur.head_line, cur.head_token))

        # Rule D14: finite pro-drop ∅ subject.
        if not has_subj and RULES.is_enabled("D14"):
            finite = bool(own_morph and own_morph.person)
            if not finite:
                check_nodes = [pos] + ([clause_pos] if clause_pos != pos else [])
                for cn in check_nodes:
                    for c in children.get(cn, ()):
                        if c.deprel in _AUX_DEPRELS:
                            cm = morph_at(c.line, c.token)
                            if cm and cm.person:
                                finite = True
                                break
                    if finite:
                        break
            if finite:
                pred_args.append(SkelRow(line, token, pred_row.word, "subj", 0, 0))
                RULES.record_hit("D14", pos)

        # Rule D15 & D16: remnants of gapped conjuncts fill matrix predicate slots.
        if RULES.is_enabled("D15"):
            gapped_sources = [c for c in children.get(clause_pos, ())
                              if c.deprel == "conj" and (c.line, c.token) in gapped_conjuncts]
            # Backward gapping: the gapped clause comes first and so heads the coordination
            # ("Elli 'l serpente e quei lui riguardava", inferno 25:91).
            clause_head = (clause_row.head_line, clause_row.head_token)
            if clause_row.deprel == "conj" and clause_head in gapped_conjuncts:
                gapped_sources.append(index[clause_head])
            # Anchored gapping: the gapped conjunct hangs on the argument it parallels
            # ("fé savorose ... le ghiande, / e nettare con sete ogne ruscello", purgatorio
            # 22:149-150), so it takes that argument's role and only its orphans are paired.
            anchored: dict[tuple[int, int], str] = {}
            for row_ in sorted(pred_args, key=_row_sort_key):
                if (not row_.role or (row_.arg_line, row_.arg_token) == (0, 0)
                        or (row_.arg_line, row_.arg_token) in predicate_positions):
                    continue
                for c in children.get((row_.arg_line, row_.arg_token), ()):
                    c_pos = (c.line, c.token)
                    if (c.deprel == "conj" and c_pos in gapped_conjuncts
                            and c_pos not in anchored and c_pos not in predicate_positions):
                        anchored[c_pos] = row_.role
                        gapped_sources.append(c)
            for conjunct in sorted(gapped_sources, key=lambda c: (c.line, c.token)):
                RULES.record_hit("D15", (conjunct.line, conjunct.token))
                slots: list[str] = []
                null_slots: list[str] = []
                for row_ in sorted(pred_args, key=_row_sort_key):
                    if not row_.role:
                        continue
                    bucket = (null_slots if (row_.arg_line, row_.arg_token) == (0, 0) else slots)
                    if row_.role not in slots and row_.role not in null_slots:
                        bucket.append(row_.role)
                slots += null_slots
                conjunct_pos = (conjunct.line, conjunct.token)
                if conjunct_pos in anchored:
                    slots = [s for s in slots if s != anchored[conjunct_pos]]
                remnants = [conjunct] + sorted(
                    (c for c in children.get((conjunct.line, conjunct.token), ())
                     if c.deprel == "orphan"),
                    key=lambda c: (c.line, c.token),
                )
                if any(c.deprel == "case" for c in children.get((conjunct.line, conjunct.token), ())):
                    slots = [s for s in slots if s != "subj"]
                assigned: list[tuple[str, DepRow]] = []
                if conjunct_pos in anchored:
                    remnants.remove(conjunct)
                    assigned.append((anchored[conjunct_pos], conjunct))
                for remnant in list(remnants):
                    if not any(c.deprel == "case"
                               for c in children.get((remnant.line, remnant.token), ())):
                        continue
                    label = _oblique_role_of(remnant)
                    if label in slots:
                        slots.remove(label)
                        remnants.remove(remnant)
                        assigned.append((label, remnant))
                    elif True:
                        # A prepositional remnant without a parallel slot is its own oblique.
                        remnants.remove(remnant)
                        assigned.append((label, remnant))
                if True:
                    for remnant in list(remnants):
                        rem_morph = morph_at(remnant.line, remnant.token)
                        rem_pos_tag = rem_morph.pos.lower() if rem_morph else ""
                        nominalized = any(c.deprel == "det"
                                          for c in children.get((remnant.line, remnant.token), ()))
                        if is_verb_pos(rem_pos_tag) and not nominalized:
                            # A verbal remnant pairs only with a clausal slot of its own mood
                            # ("lo vedere", with its article, is nominal).
                            remnants.remove(remnant)
                            for row_ in sorted(pred_args, key=_row_sort_key):
                                filler = morph_at(row_.arg_line, row_.arg_token)
                                if (row_.role in ("xcomp", "ccomp") and row_.role in slots
                                        and filler is not None and rem_morph is not None
                                        and filler.mood == rem_morph.mood):
                                    slots.remove(row_.role)
                                    assigned.append((row_.role, remnant))
                                    break
                        elif rem_pos_tag.startswith("adverb"):
                            remnants.remove(remnant)
                if RULES.is_enabled("D16"):
                    for remnant in list(remnants):
                        rem_pos = (remnant.line, remnant.token)
                        value = case_by_pos.get(rem_pos)
                        if not value or SLOT_SEP in value:
                            continue
                        claimed = [s for s in slots if s in ("subj", "obj", "iobj")
                                   and _case_supports_role(value, s)]
                        if len(claimed) == 1:
                            slots.remove(claimed[0])
                            remnants.remove(remnant)
                            assigned.append((claimed[0], remnant))
                            RULES.record_hit("D16", rem_pos)
                if conjunct_pos in anchored:
                    # The anchor fixes the alignment; a nominal orphan is not the subject
                    # unless its case/ value claimed it above.
                    slots = [s_ for s_ in slots if s_ != "subj"]
                assigned.extend(zip(slots, remnants))
                for role, remnant in assigned:
                    pred_args.append(
                        SkelRow(line, token, pred_row.word, role, remnant.line, remnant.token)
                    )

        if not pred_args:
            pred_args.append(SkelRow(line, token, pred_row.word, "", 0, 0))

        deduped: list[SkelRow] = []
        seen_keys: set[tuple[int, int, str, int, int]] = set()
        for r in sorted(pred_args, key=_row_sort_key):
            k = (r.line, r.token, r.role, r.arg_line, r.arg_token)
            if k not in seen_keys:
                seen_keys.add(k)
                deduped.append(r)
        result.setdefault(line, []).extend(deduped)

    for rows in result.values():
        rows.sort(key=_row_sort_key)
    return result


def canonicalize_unit(
    nos: list[int],
    texts: list[str],
    existing_rows_by_line: dict[int, "list[SkelRow] | tuple[SkelRow, ...]"],
    dep_rows_by_line: dict[int, "list[DepRow] | tuple[DepRow, ...]"],
    morph_rows_by_line: dict[int, "list[MorphRow] | tuple[MorphRow, ...]"],
    np_rows_by_line: "dict[int, list[NPSpan] | tuple[NPSpan, ...]] | None" = None,
    case_rows_by_line: "dict[int, list[CaseRow] | tuple[CaseRow, ...]] | None" = None,
) -> dict[int, list[SkelRow]]:
    """Build the canonical Layer-5 rows for one parse unit.

    Combines deterministic canonical derivation (`derive_unit`, including unified verb-headed
    copulas, complete `ccomp`/`xcomp` clausal complements, and `case/`-corroborated fused and
    expletive participant clitics) with validated concrete subject resolutions from
    `existing_rows_by_line`.
    """
    from .validate import validate_unit

    morph_list = {k: list(v) for k, v in morph_rows_by_line.items()}
    dep_list = {k: list(v) for k, v in dep_rows_by_line.items()}
    np_list = {k: list(v) for k, v in np_rows_by_line.items()} if np_rows_by_line is not None else None
    case_list = {k: list(v) for k, v in case_rows_by_line.items()} if case_rows_by_line is not None else None

    derived = derive_unit(nos, dep_list, morph_list, case_list)
    all_dep = [r for no in nos for r in dep_list.get(no, ())]
    dep_idx = {(r.line, r.token): r for r in all_dep}
    children_by_pos: dict[tuple[int, int], list[DepRow]] = {}
    for r in all_dep:
        if (r.head_line, r.head_token) != (0, 0):
            children_by_pos.setdefault((r.head_line, r.head_token), []).append(r)

    old_subjs: dict[tuple[int, int], tuple[int, int]] = {}
    for no in nos:
        for r in existing_rows_by_line.get(no, ()):
            if r.token > 0 and r.role == "subj":
                pos = (r.line, r.token)
                arg = (r.arg_line, r.arg_token)
                if pos not in old_subjs or old_subjs[pos] == (0, 0):
                    old_subjs[pos] = arg

    derived_by_pred: dict[tuple[int, int], list[SkelRow]] = {}
    for no in nos:
        for r in derived.get(no, ()):
            if r.token > 0:
                derived_by_pred.setdefault((r.line, r.token), []).append(r)

    # First resolve agreement-clashing coordinate inherited subjects (`S4`) in baseline
    candidate_by_pred: dict[tuple[int, int], list[SkelRow]] = {}
    for pos, rows in derived_by_pred.items():
        new_rows = list(rows)
        subj_rows = [r for r in new_rows if r.role == "subj"]
        if len(subj_rows) == 1:
            d_subj = (subj_rows[0].arg_line, subj_rows[0].arg_token)
            if (d_subj != (0, 0) and _inherited_subject(pos, dep_idx)
                    and (subject_agreement(d_subj, _finite_head_of(pos, children_by_pos, morph_list),
                                           morph_list, children_by_pos)[0] == "disagree"
                         or _donor_predicate_disagrees(pos, d_subj, dep_idx, children_by_pos, morph_list))):
                new_rows = [r for r in new_rows if not (r.role == "subj" and (r.arg_line, r.arg_token) == d_subj)]
                new_rows.append(SkelRow(pos[0], pos[1], rows[0].word, "subj", 0, 0))
        candidate_by_pred[pos] = new_rows

    def _assemble(by_pred: dict[tuple[int, int], list[SkelRow]]) -> dict[int, list[SkelRow]]:
        out: dict[int, list[SkelRow]] = {no: [] for no in nos}
        for pos, rows in sorted(by_pred.items()):
            out[pos[0]].extend(sorted(rows, key=_row_sort_key))
        for no in nos:
            out[no].sort(key=_row_sort_key)
        return out

    # Graft validated concrete subjects from existing TSV onto pro-drop or non-finite slots
    for pos, rows in list(candidate_by_pred.items()):
        dep_row = dep_idx.get(pos)
        lookup_keys = [pos]
        if dep_row is not None and dep_row.deprel == "cop":
            lookup_keys.append((dep_row.head_line, dep_row.head_token))
        old_subj = next((old_subjs[k] for k in lookup_keys if k in old_subjs), None)
        if old_subj is None:
            continue

        subj_rows = [r for r in rows if r.role == "subj"]
        non_subj_args = {(r.arg_line, r.arg_token) for r in rows if r.role and r.role != "subj"}
        if old_subj != (0, 0) and (old_subj == pos or old_subj in non_subj_args):
            continue

        trial_rows: list[SkelRow] | None = None
        if len(subj_rows) == 1 and (subj_rows[0].arg_line, subj_rows[0].arg_token) == (0, 0) and old_subj != (0, 0):
            trial_rows = [r for r in rows if r.role != "subj"] + [
                SkelRow(pos[0], pos[1], rows[0].word, "subj", old_subj[0], old_subj[1])
            ]
        elif not subj_rows:
            base = [r for r in rows if r.role != ""]
            trial_rows = base + [
                SkelRow(pos[0], pos[1], rows[0].word, "subj", old_subj[0], old_subj[1])
            ]

        if trial_rows is not None:
            prev = candidate_by_pred[pos]
            candidate_by_pred[pos] = trial_rows
            v = validate_unit(nos, texts, _assemble(candidate_by_pred), morph_list, np_list, dep_list, case_list)
            if v:
                candidate_by_pred[pos] = prev

    final_rows = _assemble(candidate_by_pred)
    for no in nos:
        if not final_rows[no]:
            final_rows[no] = [SkelRow(no, 0, "", "", 0, 0)]
    return final_rows


_CONTROL_CHAIN_LIMIT = 8


def _control_subject_candidates(
    pos: tuple[int, int], derived_by_pred: dict[tuple[int, int], list[SkelRow]],
    dep_index_by_pos: dict[tuple[int, int], DepRow],
    morph_rows: "dict[int, list[MorphRow]] | None" = None,
) -> tuple[set[tuple[int, int]], bool]:
    """Rule V: the subjects a **non-finite** predicate can inherit, walking its dep head chain.

    `derive_unit` only ever reads a predicate's own children, so a predicate with no `nsubj` of
    its own and no finite morphology gets no `subj` row at all — it is silent, not asserting
    that the predicate has no subject. Every such predicate does have one, and Italian fixes it
    structurally in exactly two ways this collects:

    - **Control / raising**: an `xcomp`/`ccomp`/`advcl`/`conj` chain of non-finite predicates
      takes its subject from an argument of the matrix predicate. Which argument is lexical
      (subject control "vuole partire", object control "fé molte genti viver grame", the
      causative's dative causee "ella mi fa tremar"), so all of `subj`/`obj`/`iobj` are
      candidates, at every link up to the first ancestor that has a subject of its own.
    - **Adnominal participle** (`acl`): the subject is the nominal the participle modifies —
      "le sue spalle *vestite* de' raggi", "io, *vinto* dal sonno", "prieghi *fatti* a Dio".

    Membership in this set is an acceptance, never an assertion: the derivation still says
    nothing, and a subject from outside the set stays flagged as a genuine disagreement.

    Returns `(candidates, unresolved)`. `unresolved` is true when the walk reaches a matrix
    predicate whose own subject derive_unit could only give as pro-drop ∅ ("chi ... *parea*
    fioco"): the controller is then a referent the derivation never resolved, so it cannot
    adjudicate the LLM's resolution of it either — exactly the case the pro-drop branch of
    `_apply_subj_authority` already treats as LLM-authoritative.
    """
    candidates: set[tuple[int, int]] = set()
    cur = dep_index_by_pos.get(pos)
    if cur is not None and cur.deprel == "cop":
        cur = dep_index_by_pos.get((cur.head_line, cur.head_token))
    seen = {pos}
    if cur is not None:
        seen.add((cur.line, cur.token))
    for _ in range(_CONTROL_CHAIN_LIMIT):
        if cur is None:
            break
        head_pos = (cur.head_line, cur.head_token)
        if head_pos == (0, 0) or head_pos in seen:
            break
        seen.add(head_pos)
        if cur.deprel in ("acl", "acl:relcl"):
            candidates.add(head_pos)
            # Rule CE: the antecedent and the relative pronoun of its own relative clause are
            # one referent, so either of them names this participle's subject. "O superbi
            # cristian … **che**, de la vista de la mente **infermi**, fidanza avete"
            # (purgatorio 10:122): Layer 4 hangs both `infermi` and `avete` on `cristian` as
            # `acl:relcl`, and the LLM — reading a relative clause with a depictive inside it —
            # gives the depictive the clause's own subject, the relative `che`. Rule V's walk
            # reaches the antecedent and stops one edge short of the pronoun that stands for it.
            # This is the argument-identity route the Inferno 16-25 batches named and left
            # unopened; kept to the relative pronoun forms, so an ordinary nominal subject of
            # the relative clause (a different referent) stays flagged.
            candidates.update(
                (r.line, r.token)
                for r in dep_index_by_pos.values()
                if r.deprel in _SUBJ_DEPRELS
                and r.word.lower().rstrip("'") in _RELATIVE_PRONOUNS
                and (rel := dep_index_by_pos.get((r.head_line, r.head_token))) is not None
                and rel.deprel == "acl:relcl"
                and (rel.head_line, rel.head_token) == head_pos
            )
        # Rule CF: the controller a fused clitic hides. "anzi ad aprir ch'a **tenerla** serrata"
        # (purgatorio 9:128): the object controlling `serrata` is the `la` inside `tenerla`, and
        # Layer 1 gives it no position of its own — the only citation for it is the host token,
        # which is what the LLM writes and what rules AL and AS already read as two roles on one
        # position. Rule V collects the matrix predicate's derived `obj`, but a clitic fused into
        # the verb never becomes one, so object control across this edge had no candidate at all.
        # Censused at 66 `xcomp` edges under a fused verb+pronoun host.
        if morph_rows is not None:
            head_line_rows = morph_rows.get(head_pos[0])
            if (head_line_rows and 1 <= head_pos[1] <= len(head_line_rows)
                    and "+pronoun" in head_line_rows[head_pos[1] - 1].pos):
                candidates.add(head_pos)
        head_rows = derived_by_pred.get(head_pos, ())
        if not head_rows:
            # A copular host's tuple sits on its copula ("Noi **siam** di voglia a muoverci sì
            # pieni", purgatorio 18:115): read the matrix predicate there.
            cop = next((r for r in dep_index_by_pos.values()
                        if r.deprel == "cop" and (r.head_line, r.head_token) == head_pos), None)
            if cop is not None:
                head_rows = derived_by_pred.get((cop.line, cop.token), ())
        # Rule CJ: the controller Layer 4 labelled `obl`. The three core roles were the whole
        # candidate set, but Italian's controller is often a dative or a genitive that this
        # corpus's Layer 4 writes as an oblique: "s'avacci **lor** divenir **sante**"
        # (purgatorio 6:27), where the possessor of the nominalized infinitive is the subject of
        # its predicate adjective; "**detto n'**avea **beati**" (22:5), object control whose
        # object is the `ne` clitic Layer 4 marks `obl`; "dandole biasmo" (inferno 7:93). The
        # role name is Layer 4's notation for the edge, not a claim that an oblique cannot
        # control — and this set is an *acceptance*, never an assertion, so widening it accepts
        # a reading the tree leaves open rather than asserting one.
        candidates.update(
            (row.arg_line, row.arg_token)
            for row in head_rows
            if (row.role in ("subj", "obj", "iobj") or row.role.startswith("obl"))
            and (row.arg_line, row.arg_token) != (0, 0)
        )
        head_subj = [row for row in head_rows if row.role == "subj"]
        if any((row.arg_line, row.arg_token) == (0, 0) for row in head_subj):
            return candidates, True
        if head_subj:
            break
        cur = dep_index_by_pos.get(head_pos)
    return candidates, False


def _inherited_subject(
    pos: tuple[int, int], dep_index_by_pos: dict[tuple[int, int], DepRow]
) -> bool:
    """Whether `derive_unit` could only have given `pos` a subject by conj propagation (step 3):
    the predicate is a `conj` and has no subject child of its own."""
    row = dep_index_by_pos.get(pos)
    clause_pos = pos
    if row is not None and row.deprel == "cop":
        clause_pos = (row.head_line, row.head_token)
        row = dep_index_by_pos.get(clause_pos)
    if row is None or row.deprel != "conj":
        return False
    return not any(
        r.deprel in _SUBJ_DEPRELS and (r.head_line, r.head_token) in (pos, clause_pos)
        for r in dep_index_by_pos.values()
    )


def _finite_head_of(
    pos: tuple[int, int], children_by_pos: "dict[tuple[int, int], list[DepRow]]",
    morph_rows: dict[int, list[MorphRow]],
) -> tuple[int, int]:
    """The token that actually carries `pos`'s person/number: itself, or — for a non-finite
    predicate like `vedere` in "là i **potrai** vedere" — its `aux`/`cop` child. Mirrors the
    finiteness test `derive_unit`'s step 4 (pro-drop) already runs, so subject-agreement checks
    on a periphrastic predicate look at the token Layer 2 actually marked person/tense on."""
    own_morph = None
    line_rows = morph_rows.get(pos[0])
    if line_rows and 1 <= pos[1] <= len(line_rows):
        own_morph = line_rows[pos[1] - 1]
    if own_morph and own_morph.person:
        return pos
    for child in children_by_pos.get(pos, ()):
        if child.deprel in _AUX_DEPRELS:
            child_line_rows = morph_rows.get(child.line)
            if child_line_rows and 1 <= child.token <= len(child_line_rows):
                child_morph = child_line_rows[child.token - 1]
                if child_morph and child_morph.person:
                    return (child.line, child.token)
    return pos


def _donor_predicate_disagrees(
    pos: tuple[int, int], d_subj: tuple[int, int],
    dep_index_by_pos: dict[tuple[int, int], DepRow],
    children_by_pos: "dict[tuple[int, int], list[DepRow]]",
    morph_rows: "dict[int, list[MorphRow]] | None",
) -> bool:
    """Rule DO: rule AG's test, asked of the two *predicates* instead of the subject nominal.

    Rule AG drops a `conj`-inherited subject whose Layer-2 person/number contradicts the
    predicate it lands on. That catches nothing when the inherited nominal has no person of its
    own to contradict with — a third-person noun agrees with every third-person verb, and 461 of
    the 1370 candidates are undecidable for exactly this reason. But two finite verbs sharing one
    subject must agree *with each other*, and that is decidable whenever both carry person and
    number, whatever the nominal is: "Cunizza **fui** chiamata … a me medesma **indulgo** la
    cagion di mia sorte, e non mi **noia**" (paradiso 9:35), where step 3 walks a chain of 1sg
    verbs onto a 3sg one and hands `noia` the subject of "I was called". Whoever vexes is not
    whoever forgives, and no reading of Layer 2 makes it so.

    The donor is the predicate the inherited nominal is actually a child of, read through
    `_finite_head_of` at both ends so a periphrasis is compared on the word Layer 2 marked. Both
    ends must carry person *and* number — an unmarked form concludes nothing, exactly as
    "undecidable" does in `subject_agreement`.
    """
    if morph_rows is None:
        return False
    donor_row = dep_index_by_pos.get(d_subj)
    if donor_row is None:
        return False
    donor = (donor_row.head_line, donor_row.head_token)
    if donor == pos or donor == (0, 0):
        return False

    def features(p: tuple[int, int]) -> tuple[str, str] | None:
        head = _finite_head_of(p, children_by_pos, morph_rows)
        rows = morph_rows.get(head[0])
        if not rows or not 1 <= head[1] <= len(rows):
            return None
        m = rows[head[1] - 1]
        if not (m.person and m.number and "verb" in m.pos):
            return None
        return (m.person, m.number)

    a, b = features(donor), features(pos)
    return a is not None and b is not None and a != b


def _accept_control_subjects(
    g: dict[tuple[int, int], str], pos: tuple[int, int],
    derived_by_pred: dict[tuple[int, int], list[SkelRow]],
    dep_index_by_pos: dict[tuple[int, int], DepRow],
    morph_rows: dict[int, list[MorphRow]] | None,
    np_spans_by_line: "dict[int, list[NPSpan]] | None" = None,
) -> None:
    """Subject resolution for non-finite / subjectless predicates (`S2` control, `S3` adnominal participle)."""
    g_subjs = [a for a, role in g.items() if role == "subj"]
    if not g_subjs:
        return
    row = dep_index_by_pos.get(pos)
    if row is not None and row.deprel == "cop":
        row = dep_index_by_pos.get((row.head_line, row.head_token))
    is_adnominal = row is not None and row.deprel in ("acl", "acl:relcl")
    rule_id = "S3" if is_adnominal else "S2"
    if not RULES.is_enabled(rule_id):
        return
    reachable, unresolved = _control_subject_candidates(pos, derived_by_pred,
                                                        dep_index_by_pos, morph_rows)
    candidates = None if unresolved else {(0, 0)} | reachable
    for g_subj in g_subjs:
        direct_ok = candidates is None or g_subj in candidates
        coord_ok = (not direct_ok and RULES.is_enabled("N1")
                    and _coordination_head(g_subj, dep_index_by_pos) in (candidates or ()))
        np_ok = (not direct_ok and not coord_ok and np_spans_by_line is not None
                 and RULES.is_enabled("N2")
                 and any(_np_head_equivalent(g_subj, c, np_spans_by_line)
                         for c in (candidates or ())))
        if direct_ok or coord_ok or np_ok:
            if coord_ok:
                RULES.record_hit("N1", g_subj)
            if np_ok:
                RULES.record_hit("N2", g_subj)
            if g_subj != (0, 0):
                RULES.record_hit(rule_id, pos)
            g.pop(g_subj, None)


_ELIDED_COPULA_DEPRELS = frozenset({"conj", "appos", "attr"})

# Rule AY: the children that make an `amod` adjective an adjective *phrase* — one governing an
# argument of its own — rather than a bare attributive.
_ADJECTIVE_COMPLEMENT_DEPRELS = frozenset(
    {"obl", "obl:agent", "nmod", "obj", "iobj", "ccomp", "xcomp", "advcl", "nsubj"}
)

# Rule Z: the deprels that put a token in an argument or adjunct *slot* rather than at a clause
# head. A verb form sitting in one of these is a predicate no reading disputes — the derivation
# is silent about it only because `derive_unit`'s rule 1 keys on `CLAUSE_HEAD_DEPRELS` and its
# rule 2 needs the verb to carry an argument child of its own.
_NOMINAL_SLOT_DEPRELS = frozenset({"obl", "obl:agent", "nmod", "nsubj", "nsubj:pass", "obj",
                                   "iobj", "advmod"})

_CONJ_WALK_LIMIT = 8


def _coordination_head(
    pos: tuple[int, int], dep_index_by_pos: dict[tuple[int, int], DepRow],
    morph_pos_by_position: "dict[tuple[int, int], str] | None" = None,
) -> tuple[int, int]:
    """Rule C: the head of `pos`'s coordination, walking `conj` edges up (bounded).

    Rule AP walks `appos` with them. An apposition is the same argument named a second time —
    "onde omicide e ciascun che mal fiere, guastatori e predon, **tutti** tormenta lo giron
    primo" (inferno 11:38), where `tutti` sums up the coordination it is appositive to. Layer 4
    records the second naming as `appos` off the first, exactly as it records a conjunct as
    `conj`, and neither is a second argument of the verb; the LLM cites whichever of the two
    reads as the argument. Collapsing them together is the same notation normalization rule C
    already makes for coordination, and it preserves roles, so a genuine role disagreement on
    the merged position still surfaces.

    Rule BE walks `flat` with them, on the same reasoning one relation further in: a multiword
    name is one nominal spread over several tokens ("son Vanni Fucci", inferno 24:125, where the
    LLM gives the predicate an `attr` on each half and the tree only ever attaches the first).
    `flat` is UD's *headless* multiword relation, so its members are not modifiers of the opening
    word — they are the same nominal, and citing any of them cites it.

    **Rule CD** stops the walk where the coordination stops being one of arguments. UD promotes a
    conjunct to the *clause* head when it reads the coordination as clausal, so a `conj` step
    from a nominal onto a verb leaves the argument's own coordination and enters the predicates':
    "sen venne suso; e **io** per le sue orme" (purgatorio 9:60) walks `io` → `venne` → `tolse` →
    `rimase` and rewrites a subject citation into a citation of a predicate three lines up, which
    no reading of the line asserts. Rule CC accepts such a conjunct in the slot the LLM gives it,
    and can only see it if the collapse has left it alone.
    """
    seen = {pos}
    cur = pos
    for _ in range(_CONJ_WALK_LIMIT):
        row = dep_index_by_pos.get(cur)
        if row is None or row.deprel not in ("conj", "appos", "flat", "compound"):
            break
        head = (row.head_line, row.head_token)
        if head in seen or head not in dep_index_by_pos:
            break
        if row.deprel == "conj" and morph_pos_by_position is not None:
            head_row = dep_index_by_pos[head]
            cur_pos, head_pos = morph_pos_by_position.get(cur, ""), morph_pos_by_position.get(head, "")
            if (cur_pos and head_pos and not is_verb_pos(cur_pos) and is_verb_pos(head_pos)
                    and head_row.deprel not in ARG_DEPRELS):
                break
        seen.add(head)
        cur = head
    return cur


def _collapse_coordination(
    by_arg: dict[tuple[int, int], str], pos: tuple[int, int],
    dep_index_by_pos: dict[tuple[int, int], DepRow],
    morph_pos_by_position: "dict[tuple[int, int], str] | None" = None,
) -> dict[tuple[int, int], str]:
    """Rule C: map every argument citation onto its coordination head, de-duplicating.

    "si ciberà di terra e di sapïenza" — the LLM lists both conjuncts as `obj`, `derive_unit`
    reads only the predicate's direct children and so sees the first only. Enumerating conjuncts
    on the derived side instead was measured net-zero (PLAN.md Rule A): the LLM's own enumeration
    is inconsistent, so the divergence is a notation mismatch and normalization is the
    instrument. Roles are preserved, so a genuine role disagreement still surfaces.

    **Rule DE** decides *whose* role survives when the head is cited too. Coordination in this
    corpus is not always of like with like: a conjunct carries its own `case` marker as readily as
    it shares the head's, and 98 `conj` nominals corpus-wide have one whose lemma differs — "la
    flagellò **dal capo** infin **le piante**" (purgatorio 32:156), where Layer 4 hangs `piante`
    off `capo` as a `conj` with `infin` as its own `case`. The LLM names both, correctly, with
    two different prepositions; the collapse then had to pick one by role rank and picked the
    conjunct's, so the position the derivation reports with the *head's* preposition came back a
    `role_mismatch`. The head's own citation is the one that names the head, and a conjunct's role
    is only riding along on it — so a collapsed role never displaces an uncollapsed one. Rank
    still decides between two collapsed conjuncts, which is the case rule C was written for.

    The gate is the conjunct's **own** `case` marker, not the collapse alone: without it the rule
    also fires on an apposition whose head is the emptier of the two words ("che **l'uno** a
    l'altro raggio non ingombra", purgatorio 3:30, where the LLM's role for the `appos` is the
    right one), and rank is the better answer there.
    """
    if not RULES.is_enabled("N1"):
        return dict(by_arg)
    out: dict[tuple[int, int], str] = {}
    from_head: dict[tuple[int, int], bool] = {}
    for arg, role in by_arg.items():
        key = arg
        if arg != (0, 0):
            head = _coordination_head(arg, dep_index_by_pos, morph_pos_by_position)
            if head != pos:  # never collapse an argument onto its own predicate
                key = head
        uncollapsed = key == arg
        if not uncollapsed:
            RULES.record_hit("N1", arg)
        if key not in out:
            out[key], from_head[key] = role, uncollapsed
            continue
        separately_marked = _distinctly_marked_conjunct(arg, key, dep_index_by_pos)
        if uncollapsed and not from_head[key] and separately_marked:
            out[key], from_head[key] = role, True  # rule DE: the head names its own role
        elif (uncollapsed == from_head[key] or not separately_marked) and (
                (_role_rank(role), role) < (_role_rank(out[key]), out[key])):
            out[key] = role  # rule C's rank tie-break, between citations of one provenance
    return out


def _distinctly_marked_conjunct(
    arg: tuple[int, int], head: tuple[int, int],
    dep_index_by_pos: dict[tuple[int, int], DepRow],
) -> bool:
    """Rule DE's gate: `arg` collapses onto `head` but carries a `case` marker of its own whose
    word differs from the head's, so the two are separately-marked obliques rather than one
    phrase named twice. Censused at 98 `conj` nominals corpus-wide."""
    if arg == head or arg == (0, 0):
        return False

    def marker(p: tuple[int, int]) -> str | None:
        for r in dep_index_by_pos.values():
            if r.deprel == "case" and (r.head_line, r.head_token) == p:
                return r.word.lower().rstrip("'")
        return None

    own = marker(arg)
    return own is not None and own != marker(head)


def _conj_shared_argument(
    pos: tuple[int, int], arg: tuple[int, int], grole: str,
    dep_index_by_pos: dict[tuple[int, int], DepRow],
    derived_by_pred: dict[tuple[int, int], list[SkelRow]],
    d: dict[tuple[int, int], str],
) -> bool:
    """Rule AJ: an argument gapped from the coordination head onto this conjunct.

    `derive_unit`'s step 3 propagates a shared **subject** across a coordination and nothing else,
    but Italian gaps objects and datives just as freely — "li rami *schianta*, *abbatte* e *porta*
    fori" (inferno 9:70), "m'hai sicurtà *renduta* e *tratto* d'alto periglio" (8:98), "lo spirito
    lasso *conforta* e *ciba*" (8:107). The LLM restates the shared argument under each conjunct,
    which is the correct reading; the derivation, reading only each predicate's own children,
    sees it once and reports the restatements as extra arguments.

    Accepted whatever role the conjunct assigns it: gapping genuinely changes the role, as in
    "ha *tolto* loro, e *posti* a questa zuffa" (7:59), where `loro` is the head's `iobj` and the
    conjunct's `obj`. The gate that keeps this from absorbing real disagreements is on the *slot*,
    not the role — the conjunct must have no derived filler of that role of its own. `subj` is
    excluded throughout: step 3 and the authority model (rules AC, AG, AH) already own it.
    """
    if grole == "subj" or arg == (0, 0) or grole in d.values():
        return False
    cluster: set[tuple[int, int]] = set()
    frontier = [pos]
    while frontier and len(cluster) < _CONJ_WALK_LIMIT * 2:
        cur = frontier.pop()
        if cur in cluster:
            continue
        cluster.add(cur)
        row = dep_index_by_pos.get(cur)
        if row is not None and row.deprel == "conj":
            head = (row.head_line, row.head_token)
            if head in dep_index_by_pos:
                frontier.append(head)
        for other in dep_index_by_pos.values():
            if other.deprel == "conj" and (other.head_line, other.head_token) == cur:
                frontier.append((other.line, other.token))
    cluster.discard(pos)
    return any(
        (r.arg_line, r.arg_token) == arg and r.role not in ("", "subj")
        for member in cluster
        for r in derived_by_pred.get(member, ())
    )


def _np_head_equivalent(
    a: tuple[int, int], b: tuple[int, int], np_spans_by_line: dict[int, list[NPSpan]]
) -> bool:
    """Rule AI: whether two argument citations are the same Layer-3 noun phrase named twice.

    Layer 3's `head` and Layer 4's attachment point are computed independently and do not always
    land on the same token of one NP. `SYSTEM_PROMPT` tells the model to "prefer a noun phrase's
    head token", so the LLM cites Layer 3's head and `derive_unit` cites whatever Layer 4 hung the
    argument edge on — "Qui con **più di mille** giaccio" (inferno 10:118), where the NP
    `[più di mille]` has `head=più` and Layer 4 attaches `mille`. One argument then costs two
    violations, a `missing_arg` and an `extra_arg`, without either side having read the line
    differently.

    True only when both positions lie inside a single NP span **and** one of them is that span's
    head: two tokens that merely share a line, or two nominals inside one span neither of which is
    its head, are not each other's alternative name.
    """
    if a == (0, 0) or b == (0, 0) or a == b or a[0] != b[0]:
        return False
    for span in np_spans_by_line.get(a[0], ()):
        if span.start <= a[1] <= span.end and span.start <= b[1] <= span.end:
            if span.head in (a[1], b[1]):
                return True
    return False


def _merge_auxiliary_citations(
    by_arg: dict[tuple[int, int], str], pos: tuple[int, int],
    dep_index_by_pos: dict[tuple[int, int], DepRow],
    keep_positions: "set[tuple[int, int]] | frozenset[tuple[int, int]]" = frozenset(),
) -> dict[tuple[int, int], str]:
    """Map an argument citation landing on an `aux`/`cop` onto its lexical head unless already matched."""
    out: dict[tuple[int, int], str] = {}
    for arg, role in by_arg.items():
        key = arg
        if arg != (0, 0) and arg not in keep_positions:
            row = dep_index_by_pos.get(arg)
            if row is not None and row.deprel in _AUX_DEPRELS:
                head = _aux_head(arg, dep_index_by_pos)
                if head != pos and head != arg:
                    key = head
        prev = out.get(key)
        if prev is None or (_role_rank(role), role) < (_role_rank(prev), prev):
            out[key] = role
    return out


def _nested_in_named_phrase(
    arg: tuple[int, int], g: dict[tuple[int, int], str], d: dict[tuple[int, int], str],
    np_spans_by_line: "dict[int, list[NPSpan]] | None",
) -> bool:
    """Rule BR: a derived argument buried inside a Layer-3 noun phrase whose head is another
    derived argument of the same predicate, and the LLM named that head."""
    if np_spans_by_line is None or arg == (0, 0):
        return False
    for span in np_spans_by_line.get(arg[0], ()):
        if not (span.start <= arg[1] <= span.end) or span.head == arg[1]:
            continue
        outer = (arg[0], span.head)
        if outer in d and outer in g:
            return True
    return False


def _conjunct_named_by_phrase_head(
    arg: tuple[int, int], grole: str, d: dict[tuple[int, int], str],
    dep_index_by_pos: dict[tuple[int, int], DepRow] | None,
    morph_pos_by_position: dict[tuple[int, int], str] | None,
    np_spans_by_line: "dict[int, list[NPSpan]] | None",
) -> bool:
    """Rule DZ: rule AI's NP-head equivalence read **through** rule C's coordination collapse."""
    if np_spans_by_line is None or arg == (0, 0):
        return False
    for span in np_spans_by_line.get(arg[0], ()):
        if span.head != arg[1]:
            continue
        for tok in range(span.start, span.end + 1):
            member = (arg[0], tok)
            if member == arg:
                continue
            head = _coordination_head(member, dep_index_by_pos, morph_pos_by_position)
            if head != member and d.get(head) == grole:
                return True
    return False


def _merge_np_head_citations(
    g: dict[tuple[int, int], str], d: dict[tuple[int, int], str],
    np_spans_by_line: dict[int, list[NPSpan]],
) -> None:
    """Rule N2: re-key a given citation onto the derived one when `_np_head_equivalent` says the
    two name one NP in the same role. Mutates `g` in place."""
    if not RULES.is_enabled("N2"):
        return
    roles = {role for arg, role in d.items() if arg not in g}
    for role in sorted(roles):
        unmatched_d = sorted(a for a, r in d.items() if r == role and a not in g)
        unmatched_g = sorted(a for a, r in g.items() if r == role and a not in d)
        for a_d in unmatched_d:
            match = next((a for a in unmatched_g if _np_head_equivalent(a, a_d, np_spans_by_line)),
                         None)
            if match is None:
                continue
            RULES.record_hit("N2", match)
            unmatched_g.remove(match)
            del g[match]
            g[a_d] = role


_FLOATING_QUANTIFIERS = frozenset({
    "tutto", "quanto", "ambedue", "amendue", "entrambi", "ciascuno", "ognuno",
})
_ADNOMINAL_DEPRELS = frozenset({"amod", "nmod", "det", "det:poss", "nummod"})
_QUANTIFIER_POS = frozenset({"adjective", "numeral", "pronoun"})


def _floating_quantifier_of(
    arg: tuple[int, int], target: tuple[int, int],
    dep_index_by_pos: dict[tuple[int, int], DepRow] | None,
    morph_lemma_by_position: dict[tuple[int, int], str] | None,
    morph_pos_by_position: dict[tuple[int, int], str] | None,
) -> bool:
    """Rule EI: whether `arg` is a **floating quantifier** of the nominal at `target`."""
    if (arg == (0, 0) or target == (0, 0) or arg == target
            or dep_index_by_pos is None or morph_lemma_by_position is None):
        return False
    if morph_lemma_by_position.get(arg, "").lower() not in _FLOATING_QUANTIFIERS:
        return False
    if morph_pos_by_position is None:
        return False
    if morph_pos_by_position.get(arg, "").strip().lower() not in _QUANTIFIER_POS:
        return False
    row = dep_index_by_pos.get(arg)
    if row is None or row.deprel not in _ADNOMINAL_DEPRELS:
        return False
    head = (row.head_line, row.head_token)
    if head == target:
        return True
    return _coordination_head(head, dep_index_by_pos, morph_pos_by_position) == target


def _merge_floating_quantifier_citations(
    g: dict[tuple[int, int], str], d: dict[tuple[int, int], str],
    dep_index_by_pos: dict[tuple[int, int], DepRow] | None,
    morph_lemma_by_position: dict[tuple[int, int], str] | None,
    morph_pos_by_position: dict[tuple[int, int], str] | None,
) -> None:
    """Rule EI: re-key a given citation onto the derived one when `_floating_quantifier_of` says
    the first is a floating quantifier of the second in the same role. Mutates `g` in place."""
    roles = {role for arg, role in d.items() if arg not in g}
    for role in sorted(roles):
        unmatched_d = sorted(a for a, r in d.items() if r == role and a not in g)
        unmatched_g = sorted(a for a, r in g.items() if r == role and a not in d)
        for a_d in unmatched_d:
            match = next(
                (a for a in unmatched_g
                 if _floating_quantifier_of(a, a_d, dep_index_by_pos, morph_lemma_by_position,
                                            morph_pos_by_position)),
                None)
            if match is None:
                continue
            unmatched_g.remove(match)
            del g[match]
            g[a_d] = role


def _adverb_cluster_head(
    arg: tuple[int, int],
    dep_index_by_pos: dict[tuple[int, int], DepRow] | None,
    children_by_pos: dict[tuple[int, int], list[DepRow]] | None,
    morph_pos_by_position: dict[tuple[int, int], str] | None,
) -> tuple[int, int] | None:
    """The head of the adverb-preposition cluster `arg` belongs to, or None — see rule BJ."""
    if dep_index_by_pos is None or children_by_pos is None or morph_pos_by_position is None:
        return None
    row = dep_index_by_pos.get(arg)
    if row is None:
        return None
    head = (row.head_line, row.head_token)
    host = dep_index_by_pos.get(head)
    if host is None:
        return None
    if host.deprel not in ("advmod", "obl") and not (host.deprel.startswith("obl:") and bool(re.fullmatch(r"obl:[a-zàèéìòù']+", host.deprel))):
        return None
    if "adverb" not in morph_pos_by_position.get(head, "").lower():
        return None
    if row.deprel in ("nmod", "obl") or (row.deprel.startswith("obl:") and bool(re.fullmatch(r"obl:[a-zàèéìòù']+", row.deprel))):
        kids = children_by_pos.get(arg, ())
        if any(k.deprel == "case" for k in kids):
            return head
        if not any(k.deprel == "mark" for k in kids):
            return head
    if row.deprel == "advmod" and "adverb" in morph_pos_by_position.get(arg, "").lower():
        return head
    return None


def _merge_adverb_cluster_citations(
    g: dict[tuple[int, int], str], pos: tuple[int, int],
    dep_index_by_pos: dict[tuple[int, int], DepRow],
    children_by_pos: dict[tuple[int, int], list[DepRow]] | None,
    morph_pos_by_position: dict[tuple[int, int], str] | None,
) -> dict[tuple[int, int], str]:
    """Rule BJ: the adverb-preposition cluster names one oblique, from either of its two words."""
    if children_by_pos is None or morph_pos_by_position is None:
        return g

    def cluster_head(arg: tuple[int, int]) -> tuple[int, int]:
        head = _adverb_cluster_head(arg, dep_index_by_pos, children_by_pos, morph_pos_by_position)
        if head is None or head == pos:
            return arg
        host = dep_index_by_pos[head]
        return head if (host.head_line, host.head_token) == pos else arg

    out: dict[tuple[int, int], str] = {}
    for arg, role in g.items():
        key = arg
        if arg != (0, 0) and (role == "obl" or role.startswith("obl:")):
            key = cluster_head(arg)
        prev = out.get(key)
        if prev is None or (_role_rank(role), role) < (_role_rank(prev), prev):
            out[key] = role
    return out


def _aux_head(
    pos: tuple[int, int], dep_index_by_pos: dict[tuple[int, int], DepRow]
) -> tuple[int, int]:
    """Rule I: the lexical head an `aux`/`aux:pass`/`cop` token attaches to (bounded walk)."""
    seen = {pos}
    cur = pos
    for _ in range(_CONJ_WALK_LIMIT):
        row = dep_index_by_pos.get(cur)
        if row is None or row.deprel not in _AUX_DEPRELS:
            break
        head = (row.head_line, row.head_token)
        if head in seen or head not in dep_index_by_pos:
            break
        seen.add(head)
        cur = head
    return cur


def _prep_stack_nominal(
    arg: tuple[int, int], dep_index_by_pos: dict[tuple[int, int], DepRow]
) -> tuple[int, int]:
    """Rule BV: the nominal a multiword preposition's own words belong to (bounded walk)."""
    row = dep_index_by_pos.get(arg) or DepRow(0, 0, "", "", 0, 0)
    if row.deprel == "case":
        if not any(r.deprel == "fixed" and (r.head_line, r.head_token) == arg
                   for r in dep_index_by_pos.values()):
            return arg
    elif row.deprel != "fixed":
        return arg
    seen = {arg}
    cur = arg
    for _ in range(_CONJ_WALK_LIMIT):
        row = dep_index_by_pos.get(cur)
        if row is None or row.deprel not in ("fixed", "case"):
            break
        head = (row.head_line, row.head_token)
        if head in seen or head not in dep_index_by_pos:
            break
        seen.add(head)
        cur = head
    return cur

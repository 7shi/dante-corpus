"""Verification tests for canonicalized Layer 5 (`skel`) and `RULES.md` / `RULES-ja.md`."""

from __future__ import annotations

import re
from pathlib import Path

from dante_corpus import api, case, dep, morph, np, skel
from dante_corpus.skel import RULES

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_every_registered_rule_is_wired_in_skel_source():
    """Zero unwired ('dormant') rules may exist in `dante_corpus/skel/registry.py`."""
    source_text = "\n".join(
        p.read_text(encoding="utf-8")
        for p in sorted((REPO_ROOT / "dante_corpus" / "skel").glob("*.py"))
        if p.name != "registry.py"
    )
    # Match direct literals `"D1"` as well as dynamic `rule_id = "S3" if ... else "S2"`
    referenced_ids = set(re.findall(r'"([DSNV]\d+)"', source_text))
    registered_ids = {r.id for r in RULES.all_rules()}
    unwired = registered_ids - referenced_ids
    assert not unwired, f"Unwired rules in registry: {sorted(unwired)}"


def test_rules_md_and_rules_ja_md_citations_are_authentic():
    """Every quoted verse line in `skel/RULES.md` and `skel/RULES-ja.md` must match `src/` verbatim."""
    en_re = re.compile(r"\*(Inferno|Purgatorio|Paradiso)\*\s+(\d+):(\d+)\s+`([^`]+)`")
    ja_re = re.compile(r"\*[^*]*\((Inferno|Purgatorio|Paradiso)\)\*\s+(\d+):(\d+)\s+`([^`]+)`")

    for doc_name, pattern in (("RULES.md", en_re), ("RULES-ja.md", ja_re)):
        doc_path = REPO_ROOT / "skel" / doc_name
        text = doc_path.read_text(encoding="utf-8")
        matches = pattern.findall(text)
        assert len(matches) >= len(RULES.all_rules()), (
            f"{doc_name}: expected at least {len(RULES.all_rules())} verified citations, found {len(matches)}"
        )
        for cant_title, canto_str, line_str, quoted_line in matches:
            actual = api.canto(cant_title.lower(), int(canto_str)).line(int(line_str)).text
            assert quoted_line == actual, (
                f"{doc_name} citation mismatch at {cant_title} {canto_str}:{line_str}: "
                f"{quoted_line!r} != {actual!r}"
            )


def test_inferno_1_canonical_copulas_clitics_and_complements():
    """Verify that Inferno 1 serves unified verb-headed copulas, fused enclitics, and clausal complements."""
    c = api.canto("inferno", 1)
    by_pred = {(t.line, t.token): t for t in c.skel()}

    # Line 4: `dir` has `ccomp -> era (4,6)`; `è (4,7)` is sole predicate for `è cosa dura` (no duplicate `cosa` 4.8)
    assert any(a.role == "ccomp" and (a.line, a.token) == (4, 6) for a in by_pred[(4, 4)].args)
    assert (4, 7) in by_pred and (4, 8) not in by_pred

    # Line 63: `parea fioco` has sole predicate `parea (63,5)` with `attr -> (63,6)` (no duplicate `fioco` 63.6)
    assert (63, 5) in by_pred and (63, 6) not in by_pred
    assert any(a.role == "attr" and (a.line, a.token) == (63, 6) for a in by_pred[(63, 5)].args)

    # Line 67: `Rispuosemi` carries both `iobj -> (67,1)` (+mi) and `ccomp -> (67,6)` (fui)
    risp_args = {(a.role, a.line, a.token) for a in by_pred[(67, 1)].args}
    assert ("iobj", 67, 1) in risp_args
    assert ("ccomp", 67, 6) in risp_args

    # Line 73: `Poeta fui` is unified with `omo già fui` onto copula verb `fui (73,2)` with `attr -> (73,1)`
    assert (73, 2) in by_pred and (73, 1) not in by_pred
    assert any(a.role == "attr" and (a.line, a.token) == (73, 1) for a in by_pred[(73, 2)].args)


def test_all_100_cantos_skel_zero_violations_and_no_duplicate_copula_pairs():
    """All 100 cantos validate with 0 hard / 0 soft violations and 0 duplicate copula+nominal tuples."""
    for canticle in api.canticles():
        for number in api.cantos(canticle):
            c = api.canto(canticle, number)
            lines = c.lines()
            nos_all = [line.no for line in lines]
            texts_all = [line.text for line in lines]
            text_by_no = {line.no: line.text for line in lines}
            m_map = {k: list(v) for k, v in morph.load_morph(canticle, number).items()}
            d_map = {k: list(v) for k, v in dep.load_dep(canticle, number).items()}
            np_map = {k: list(v) for k, v in np.load_np(canticle, number).items()}
            ca_map = {k: list(v) for k, v in case.load_case(canticle, number).items()}
            s_map = {k: list(v) for k, v in skel.load_skel(canticle, number).items()}

            for unit in dep.sentence_groups(nos_all, texts_all, dep.MAX_UNIT_LINES):
                u_texts = [text_by_no[n] for n in unit]
                u_rows = {n: s_map.get(n, []) for n in unit}
                u_morph = {n: m_map[n] for n in unit if n in m_map}
                u_np = {n: np_map[n] for n in unit if n in np_map}
                u_dep = {n: d_map[n] for n in unit if n in d_map}
                u_case = {n: ca_map[n] for n in unit if n in ca_map}
                violations = skel.validate_unit(unit, u_texts, u_rows, u_morph, u_np, u_dep, u_case)
                assert not violations, f"{canticle} {number} unit {unit}: {violations}"

            # Ensure 0 duplicate copula+nominal predicate pairs remain
            tuples = c.skel()
            pred_set = {(t.line, t.token) for t in tuples}
            for t in tuples:
                mr = m_map[t.line][t.token - 1]
                if skel.is_verb_pos(mr.pos):
                    for a in t.args:
                        if a.role == "attr" and (a.line, a.token) in pred_set:
                            amr = m_map[a.line][a.token - 1]
                            assert skel.is_verb_pos(amr.pos), (
                                f"Duplicate copula+nominal predicate pair at {canticle} {number} "
                                f"{t.line}.{t.token} -> {a.line}.{a.token}"
                            )


def test_paradiso_20_elliptical_subjects_of_uscir():
    # The two believers are the subjects. The feet belong inside their modifiers.
    rows = dep.load_dep("paradiso", 20)[105]
    assert [(r.word, r.deprel, r.head_line, r.head_token) for r in rows
            if r.token in (1, 4, 6, 9, 10)] == [
        ("quel", "nsubj", 103, 6),
        ("passuri", "nmod", 105, 1),
        ("quel", "conj", 105, 1),
        ("passi", "amod", 105, 10),
        ("piedi", "nmod", 105, 6),
    ]
    forms = morph.load_morph("paradiso", 20)[105]
    assert [(forms[i].lemma, forms[i].tense) for i in (3, 8)] == [
        ("patire", "future"), ("patire", "past"),
    ]
    args = skel.load_skel("paradiso", 20)[103]
    assert [(r.arg_line, r.arg_token) for r in args
            if r.token == 6 and r.role == "subj"] == [(105, 1)]

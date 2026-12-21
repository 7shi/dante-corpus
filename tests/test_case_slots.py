"""The decomposed pronoun slots (`Canto.case_slots`)."""

import pytest

from dante_corpus import canto, cantos, morph

CANTICLES = ["inferno", "purgatorio", "paradiso"]


def slots(canticle, number, line, token):
    return [s for s in canto(canticle, number).case_slots() if (s.line, s.token) == (line, token)]


@pytest.mark.parametrize("canticle", CANTICLES)
def test_slots_over_the_corpus(canticle):
    for number in cantos(canticle):
        c = canto(canticle, number)
        found = c.case_slots()
        rows = [r for rs in c.case().values() for r in rs]
        assert [(s.line, s.token, s.slot_idx, s.word, s.case) for s in found] == [
            (r.line, r.token, i, r.word, v) for r in rows for i, v in enumerate(r.cases())]
        forms, dep = c.morph(), c.dep()
        cited = {(a.line, a.token) for t in c.skel() for a in t.args
                 if a.role in ("obj", "iobj") or a.role.startswith("obl")}
        for s in found:
            where = (canticle, number, s.line, s.token)
            form = forms[s.line][s.token - 1]
            assert s.pos == form.pos
            if "+" in s.pos:
                assert s.lemma in form.lemma.split("+"), where
                assert (s.person, s.number, s.gender) == morph.clitic_features(s.lemma, s.case)
            else:
                assert (s.person, s.number, s.gender) == (form.person, form.number, form.gender)
            assert s.is_relative == (s.pos == "relative pronoun")
            assert s.is_adverbial == (s.lemma in ("ci", "vi", "ne")
                                      and s.case in ("locative", "ablative", "genitive")), where
            if s.antecedent is not None:
                line, token = s.antecedent
                assert s.is_relative and s.antecedent != (s.line, s.token)
                assert any(r.deprel == "acl:relcl" and (r.head_line, r.head_token) == (line, token)
                           for rs in dep.values() for r in rs), where
            if s.is_pleonastic:
                assert s.case == "reflexive", where
            elif s.case == "reflexive":
                assert (s.line, s.token) in cited, where


def test_fused_dative_and_reflexive_with_ablative():
    (mi,) = slots("inferno", 1, 67, 1)  # Rispuosemi
    assert (mi.lemma, mi.case, mi.person, mi.number, mi.is_pleonastic) == ("mi", "dative", "1", "sg.", False)
    si, ne = slots("inferno", 3, 118, 2)  # sen
    assert (si.lemma, si.case, si.is_pleonastic, si.is_adverbial) == ("si", "reflexive", True, False)
    assert (ne.lemma, ne.case, ne.is_pleonastic, ne.is_adverbial) == ("ne", "ablative", False, True)


def test_dative_le_is_singular():
    (le,) = slots("paradiso", 7, 11, 3)  # dille
    assert (le.lemma, le.case, le.number, le.gender) == ("le", "dative", "sg.", "f.")
    assert morph.clitic_features("le", "accusative") == ("3", "pl.", "f.")


@pytest.mark.parametrize("canticle, number, line, token, pleonastic", [
    ("inferno", 1, 2, 1, True),        # mi ritrovai
    ("inferno", 3, 1, 3, True),        # Per me si va
    ("purgatorio", 2, 76, 6, True),    # trarresi: the verb is cited, not its clitic
    ("inferno", 5, 61, 6, False),      # s'ancise: an object
    ("inferno", 10, 76, 2, False),     # sé
])
def test_pleonastic(canticle, number, line, token, pleonastic):
    assert [s.is_pleonastic for s in slots(canticle, number, line, token)] == [pleonastic]


def test_reflexive_beside_a_cited_dative():
    mi, si = slots("inferno", 5, 26, 2)  # farmisi
    assert (mi.case, mi.is_pleonastic, si.case, si.is_pleonastic) == ("dative", False, "reflexive", True)


@pytest.mark.parametrize("canticle, number, line, token, antecedent", [
    ("inferno", 1, 6, 1, (5, 2)),       # selva ... che
    ("inferno", 18, 81, 2, (79, 6)),    # the second of two coordinated clauses
    ("paradiso", 14, 132, 2, (131, 6)),  # ne' quai mirando
    ("purgatorio", 2, 95, 7, None),     # quando e cui li piace: a free relative
    ("paradiso", 16, 36, 5, None),      # not the noun of the outer clause
])
def test_antecedent(canticle, number, line, token, antecedent):
    (slot,) = slots(canticle, number, line, token)
    assert slot.is_relative and slot.antecedent == antecedent


def test_slot_serializes():
    data = slots("inferno", 1, 6, 1)[0].to_dict()
    assert data["antecedent"] == {"line": 5, "token": 2}

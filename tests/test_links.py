"""Links made by syntax, and the phrases a mention could refer to."""

import pytest

from dante_corpus import Mention, canto, cantos
from dante_corpus.links import DEFAULT, FIXED

CANTICLES = ["inferno", "purgatorio", "paradiso"]


def link(canticle, number, source, rule):
    return next((x for x in canto(canticle, number).links()
                 if str(x.source) == source and x.rule == rule), None)


@pytest.mark.parametrize("place, target, rule, status", [
    (("inferno", 1, "102.2"), "101.8", "relative", FIXED),                 # veltro... che
    (("inferno", 6, "13.2"), "13.1", "apposition", FIXED),                 # Cerbero, fiera
    (("inferno", 1, "113.9"), "113.6", "predicate noun", FIXED),           # io sarò tua guida
    (("purgatorio", 14, "81.6"), "81.4", "predicate noun", FIXED),         # ch'io fui Guido del Duca
    (("inferno", 9, "78.7"), "78.6", "reflexive", FIXED),                  # ciascuna s'abbica
    (("inferno", 7, "94.3"), "94.2", "reflexive", FIXED),                  # ella s'è beata
    (("paradiso", 8, "140.3"), "139.4", "reflexive", DEFAULT),             # discorde a sé
    (("inferno", 6, "18.1:subj"), "16.3:subj", "shared subject", DEFAULT),  # ha... graffia
])
def test_rules(place, target, rule, status):
    found = link(*place, rule)
    assert (str(found.target), found.status) == (target, status)


@pytest.mark.parametrize("place, rule", [
    (("inferno", 1, "79.5"), "predicate noun"),            # Or se' tu quel Virgilio...?
    (("inferno", 18, "117.6"), "predicate noun"),          # s'era laico o cherco
    (("paradiso", 13, "95.6"), "predicate noun"),          # ben veder ch'el fu re
    (("inferno", 13, "108.1"), "apposition"),              # i nostri corpi, ciascuno
    (("paradiso", 30, "66.2"), "apposition"),              # faville, quasi rubin
    (("paradiso", 10, "80.3"), "reflexive"),               # donne... ma che s'arrestin
    (("paradiso", 29, "17.8:subj"), "shared subject"),     # come i piacque
])
def test_what_is_not_linked(place, rule):
    assert link(*place, rule) is None


@pytest.mark.parametrize("canticle", CANTICLES)
def test_links_over_the_corpus(canticle):
    for number in cantos(canticle):
        c = canto(canticle, number)
        found = c.links()
        assert all(x.source != x.target for x in found)
        assert len({(x.source, x.rule) for x in found}) == len(found)
        assert all((x.status == DEFAULT) == (x.rule == "shared subject")
                   for x in found if x.rule != "reflexive")
        for m in c.open_mentions():
            options = [x.mention for x in c.candidates(m)]
            assert options == sorted(set(options)) and m not in options


def test_candidates_show_disagreement_and_keep_the_phrase():
    c = canto("inferno", 1)
    found = {str(x.mention): x for x in c.candidates(Mention(51, 4, "subj"))}  # molte genti fé
    wolf = found["49.3"]
    assert (wolf.kind, wolf.text, wolf.distance) == ("noun", "una lupa", 2)
    assert wolf.agreement == {"gender": None, "number": True, "person": True}
    assert found["49.7"].agreement["number"] is False                      # tutte brame
    assert found["51.3"].roles == (("obj", (51, 4)),)
    assert found["52.1"].distance == -1                                    # later in the sentence
    assert "41.3" not in found


def test_a_coordination_can_be_taken_up_by_a_plural():
    c = canto("inferno", 4)
    found = next(x for m in c.open_mentions() for x in c.candidates(m)
                 if c._reference.conjuncts(x.mention.pos)
                 and c._reference.features(m)["number"] == "pl.")
    assert found.agreement["number"] is True and found.agreement["gender"] is None


def test_open_mentions_can_be_limited_to_verses():
    c = canto("inferno", 1)
    assert [str(m) for m in c.open_mentions(51, 52)] == ["51.4:subj", "52.1", "52.2", "52.4"]


@pytest.mark.parametrize("canticle, number, predicate, role, target", [
    ("inferno", 5, (63, 2), "subj", (63, 3)),       # poi è Cleopatràs
    ("inferno", 31, (64, 5), "subj", (64, 2)),      # tre Frison s'averien dato
    ("purgatorio", 24, (55, 4), "obj", (55, 9)),    # issa vegg' io il nodo
    ("paradiso", 29, (124, 3), "obj", (124, 5)),    # ingrassa il porco sant' Antonio
])
def test_arguments_once_read_as_appositions(canticle, number, predicate, role, target):
    pred = next(t for t in canto(canticle, number).skel() if (t.line, t.token) == predicate)
    assert [(a.line, a.token) for a in pred.args if a.role == role] == [target]


@pytest.mark.parametrize("canticle", CANTICLES)
def test_no_subject_is_lost_on_an_auxiliary(canticle):
    for number in cantos(canticle):
        c = canto(canticle, number)
        edges = {(r.line, r.token): r for rows in c.dep().values() for r in rows}
        subjects = {(a.line, a.token) for t in c.skel() for a in t.args if a.role == "subj"}
        for pos, row in edges.items():
            head = edges.get((row.head_line, row.head_token))
            if row.deprel.startswith("nsubj") and head and head.deprel.startswith("aux"):
                assert pos in subjects, (canticle, number, pos)

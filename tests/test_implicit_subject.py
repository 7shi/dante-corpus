"""Implicit-subject classification and features shared through coordination."""

import pytest

from dante_corpus import canto, cantos, case, dep, skel

CANTICLES = ["inferno", "purgatorio", "paradiso"]


def context(canticle, number):
    c = canto(canticle, number)
    edges = c.dep()
    return ({(t.line, t.token): t for t in c.skel()}, dep.index(edges), skel.children_index(edges),
            skel.morph_index(c.morph()), case.case_index(c.case()))


def kind(canticle, number, pos):
    preds, *idx = context(canticle, number)
    return skel.implicit_subject_kind(preds[pos], *idx)


@pytest.mark.parametrize("canticle", CANTICLES)
def test_kinds_over_the_corpus(canticle):
    for number in cantos(canticle):
        preds, dep_idx, kids, morph_idx, case_idx = context(canticle, number)
        for pos, pred in preds.items():
            where = (canticle, number, pos)
            found = skel.implicit_subject_kind(pred, dep_idx, kids, morph_idx, case_idx)
            implicit = any(a.role == "subj" and (a.line, a.token) == (0, 0) for a in pred.args)
            assert bool(found) == implicit, where
            features = skel.pro_drop_features(pred, morph_idx, kids)
            if found in ("finite_pro_drop", "impersonal"):
                assert features, where
            elif found == "nonfinite":
                assert not features, where
            elif found == "verbless_head":
                # Any features are the nominal's own.
                assert not features or morph_idx[pos].person, where


@pytest.mark.parametrize("canticle, number, pos, features", [
    ("inferno", 4, (41, 7), "1 pl."),      # semo perduti, e ... offesi
    ("inferno", 28, (80, 2), "3 pl."),     # saran gittati ... e mazzerati
    ("inferno", 29, (130, 2), "2 sg."),    # Tra'mene ... e tra'ne
    ("inferno", 31, (126, 6), "2 sg."),    # china ... e non torcer
    ("inferno", 32, (95, 6), "2 sg."),
    ("inferno", 32, (113, 3), "2 sg."),
    ("purgatorio", 9, (48, 2), "2 sg."),
    ("purgatorio", 11, (32, 6), "3 sg."),  # dire e far ... si puote
    ("purgatorio", 12, (70, 4), "2 pl."),
    ("purgatorio", 23, (54, 2), "2 sg."),
    ("purgatorio", 25, (110, 6), "3 sg."),
    ("purgatorio", 31, (113, 6), "3 pl."),
    ("paradiso", 21, (125, 5), "1 sg."),   # fui chiesto e tratto
    ("paradiso", 21, (139, 6), "3 pl."),
])
def test_conjuncts_share_the_finite_verb(canticle, number, pos, features):
    preds, dep_idx, kids, morph_idx, case_idx = context(canticle, number)
    assert skel.pro_drop_features(preds[pos], morph_idx, kids) == features
    assert skel.implicit_subject_kind(preds[pos], dep_idx, kids, morph_idx, case_idx) in (
        "finite_pro_drop", "impersonal")


@pytest.mark.parametrize("canticle, number, pos, expected", [
    ("inferno", 1, (2, 2), "finite_pro_drop"),   # ritrovai
    ("inferno", 1, (7, 2), "finite_pro_drop"),   # copula
    ("inferno", 3, (1, 4), "impersonal"),        # Per me si va
    ("inferno", 1, (8, 3), "nonfinite"),         # trattar
    ("inferno", 2, (110, 7), "nonfinite"),       # a conjunct of an infinitive
    ("inferno", 1, (130, 2), "verbless_head"),   # E io a lui
    ("inferno", 1, (65, 4), "finite_pro_drop"),
    ("inferno", 1, (130, 8), ""),                # io ti richeggio
])
def test_kind(canticle, number, pos, expected):
    assert kind(canticle, number, pos) == expected

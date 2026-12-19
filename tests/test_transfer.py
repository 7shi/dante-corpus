from collections import Counter
from dataclasses import replace

import pytest

from dante_corpus import case, dep, italian, morph, transfer
from dante_corpus.preannotation import Lexicon


def test_neighbor_evidence_and_abstentions():
    lexicon = Lexicon([[("a", 0), ("x", 1)], [("x", 2), ("b", 0)]] * 2
                      + [[("c", 0), ("x", 2)]])
    assert lexicon.propose(["a", "x"])[1].preferred == 1
    assert lexicon.propose(["x", "b"])[0].preferred == 2
    assert lexicon.propose(["c", "x"])[1].preferred is None
    conflict = lexicon.propose(["a", "x", "b"])[1]
    assert conflict.basis == "ambiguous" and conflict.preferred is None
    assert dict(conflict.options) == {1: 2, 2: 3}
    assert lexicon.propose(["X"])[0].basis == "unseen"


def test_draft_reviews_and_negative_evidence():
    forms = [morph.MorphRow("la", "il", "article", "f.", "sg."),
             morph.MorphRow("casa", "casa", "noun", "f.", "sg.")]
    edges = [dep.DepRow(1, 1, "la", "det", 1, 2), dep.DepRow(1, 2, "casa", "root", 0, 0)]
    example = forms, [], edges
    rules = italian.ItalianRules([example] * 2)
    text = "\nla casa."
    decisions = {"2.1": forms[0].to_dict()}
    first, second = rules.draft(text, decisions)[1]["tokens"]
    assert "edge_proposal" not in first and "accepted" not in second
    assert second["basis"] == "unique"
    assert (second["start"], second["end"]) == (3, 7)
    decisions["2.2"] = forms[1].to_dict()
    assert rules.draft(text, decisions)[1]["tokens"][0]["edge_proposal"]["head_token"] == 2
    contrary = forms, [], [replace(edges[0], head_line=2), edges[1]]
    assert italian.ItalianRules([example, example, contrary]).edge(1, forms, 0) is None


def test_partial_review_and_invalid_coordinates():
    form = morph.MorphRow("mi", "mi", "pronoun", number="sg.", person="1")
    rules = italian.ItalianRules([([form], [case.CaseRow(1, 1, "mi", "reflexive")],
                                   [dep.DepRow(1, 1, "mi", "obj", 2, 1)])])
    first, second = rules.draft("mi mi", {"1.1": form.to_dict()})[0]["tokens"]
    assert first["case_options"] == [("reflexive", 1)]
    assert "case_options" not in second
    for bad in ({"word": "ti"}, {"pos": "bad"}, {"extra": ""}):
        with pytest.raises(ValueError, match="Invalid decision"):
            rules.draft("mi mi", {"1.1": form.to_dict() | bad})
    with pytest.raises(ValueError, match="Unknown token"):
        rules.draft("mi", {"2.1": form.to_dict()})


def test_reconcile_preserves_order_and_multiplicity():
    row = dep.DepRow(1, 1, "mi", "obj", 2, 1)
    proposal = replace(row)
    scores = Counter()
    result = transfer._reconcile(scores, [proposal, replace(row, token=2)], [row, row])
    assert result[0] is proposal and result[1] is row
    assert scores == {"matched": 1, "stored_only": 1, "proposed_only": 1}


def test_reviewed_reconstruction():
    results = transfer.evaluate()
    assert set(results) == {"purgatorio", "paradiso"}
    for scores in results.values():
        assert scores["verified"] == {"cantos": 33, "files": 198}
        for layer in ("morph", "case", "dep"):
            counts = scores[layer]
            assert counts["total"] == counts["matched"] + counts["abstained"] + counts["conflict"]
        assert scores["morph_matches"].total() == scores["morph"]["matched"]
        assert scores["morph_basis"].total() == scores["morph"]["total"]

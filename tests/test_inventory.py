"""Inventory comparisons distinguish missing data, multiplicity, and row order."""

from collections import Counter

import pytest

from dante_corpus import inventory, np


SUBJECT = ("vidi", "subj", 0, 0)
OBJECT = ("vidi", "obj", 1, 2)
EMPTY = ("vidi", "", 0, 0)


@pytest.mark.parametrize(("stored", "derived", "kind"), [
    ([EMPTY], [], "stored_only"),
    ([], [EMPTY], "derived_only"),
    ([SUBJECT], [SUBJECT], "equal"),
    ([SUBJECT, OBJECT], [OBJECT, SUBJECT], "order_only"),
    ([SUBJECT, OBJECT], [OBJECT], "extra_stored_subject"),
    ([SUBJECT], [("vidi", "subj", 1, 3)], "subject_replaced"),
    ([SUBJECT], [EMPTY], "subject_vs_empty_role"),
    ([OBJECT, OBJECT], [OBJECT], "other_content"),
])
def test_predicate_difference(stored, derived, kind):
    assert inventory._difference(stored, derived) == kind


def test_clitic_comparison_keeps_duplicates_and_ignores_ordinary_spans():
    span = np.NPSpan(1, 2, 2, 2, "+io")
    ordinary = np.NPSpan(1, 2, 2, 2, "io")
    assert inventory._mentions([span, ordinary, span]) == {(2, 2, 2, "+io"): 2}


def test_incomplete_corpus_is_rejected(monkeypatch):
    monkeypatch.setattr(inventory.api, "cantos", lambda name: (1,))
    with pytest.raises(ValueError, match="inferno"):
        inventory.measure()


def test_inventory_detail_totals():
    report = inventory.measure(details=True)
    details = report["differences"]
    counts = Counter(row["layer"] for row in details)
    assert counts["morph"] == sum(s["proposed"] - s["all_equal"]
                                  for s in report["morphology"].values())
    assert counts["case"] == report["case_positions"]["differing_lines"]
    assert counts["np"] == report["clitics"]["differing_lines"]
    for key in ("extra", "missing"):
        assert sum(len(d[key]) for d in details if d["layer"] == "np") == report["clitics"][key]
    skeleton = report["skeleton"]
    assert counts["skel"] + skeleton["equal"] == skeleton["stored"] + skeleton["derived_only"]
    assert counts["skel"] + skeleton["equal"] == skeleton["derived"] + skeleton["stored_only"]

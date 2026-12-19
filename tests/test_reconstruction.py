"""Read-only reconstruction experiments and coverage of the review queue."""

from collections import Counter

from dante_corpus import dep, morph, reconstruction


def test_nominals_exclude_discontinuous_and_cross_line_modifiers():
    forms = [morph.MorphRow(word="la", pos="article"),
             morph.MorphRow(word="bella", pos="adjective"),
             morph.MorphRow(word="donna", pos="noun")]
    det = dep.DepRow(1, 1, "la", "det", 1, 3)
    adjective = dep.DepRow(1, 2, "bella", "amod", 1, 3)
    other_line = dep.DepRow(1, 2, "bella", "amod", 2, 3)
    assert reconstruction._nominals(forms, [det, adjective]) == {(1, 3, 3), (3, 3, 3)}
    assert reconstruction._nominals(forms, [det, other_line]) == {(3, 3, 3)}


def test_control_proposals_remain_reviewable():
    row = [("dir", "subj", 1, 2)]
    choices = {(1, 2)}
    def classify(unresolved):
        return reconstruction._subject_evidence((1, 3), row, [], {}, choices, unresolved, {})[0]

    assert classify(False) == "single_candidate"
    assert classify(True) == "unresolved_controller"
    choices.add((1, 4))
    assert classify(False) == "multiple_candidates"


def test_reconstruction_accounts_for_each_difference():
    report = reconstruction.measure(details=True)
    observed = Counter((d["layer"], d["kind"]) for d in report["differences"])
    counts = report["counts"]
    assert observed == Counter({(layer, kind): n for layer, groups in counts.items()
                                for kind, n in groups.items() if kind != "matched"})
    assert all(d["disposition"] in {"rule_gap", "source_review", "independent_decision",
                                     "unresolved"} for d in report["differences"])
    assert counts["np_boundaries"]["matched"] >= counts["ordinary_np"]["matched"]
    for side in ("stored_only", "proposed_only"):
        assert (counts["np_boundaries"]["matched"] + counts["np_boundaries"][side]
                == counts["ordinary_np"]["matched"] + counts["ordinary_np"][side])

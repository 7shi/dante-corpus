"""Audit the generator with a deliberately invalid one-unit corpus."""

from types import SimpleNamespace

import pytest

from dante_corpus import skel
from skel import generate_rules_doc as docs


def test_census_reports_actual_violations_and_removal_delta(monkeypatch):
    corpus = docs.CachedCorpus()
    corpus.units.append(("inferno", 1, [1], ["Nel"], {}, {}, {}, {}, {}))

    def validate(*args, **kwargs):
        if skel.RULES.is_enabled("V1"):
            skel.RULES.record_hit("V1", (1, 1))
            return [SimpleNamespace(kind="word")]
        return []

    monkeypatch.setattr(skel, "validate_unit", validate)
    report = docs.run_census(corpus)
    rows = {row["id"]: row for row in report.results}
    assert rows["V1"]["removal_delta"] == -1
    assert rows["D1"]["removal_delta"] == 0
    for row in report.results:
        row["samples"] = []
    output = docs.render_doc(report, docs.CantoLookupCache(), "en")
    assert "validation violations=1 (word=1)" in output
    assert f"{len(rows)} enabled, 1 observed, {len(rows) - 1} enabled without recorded hits" in output
    assert "0 hard" not in output
    report.results.pop()
    with pytest.raises(ValueError, match="taxonomy"):
        docs.render_doc(report, docs.CantoLookupCache(), "en")


def test_failed_census_restores_rule_switches(monkeypatch):
    corpus = docs.CachedCorpus()
    corpus.units.append(("inferno", 1, [1], ["Nel"], {}, {}, {}, {}, {}))

    def fail(*args, **kwargs):
        assert skel.RULES.is_enabled("D1")
        raise RuntimeError("validation failed")

    monkeypatch.setattr(skel, "validate_unit", fail)
    skel.RULES.disable("D1")
    try:
        with pytest.raises(RuntimeError, match="validation failed"):
            docs.run_census(corpus)
        assert not skel.RULES.is_enabled("D1")
    finally:
        skel.RULES.enable("D1")


def test_d12_corrects_a_single_conflicting_case_slot():
    """Exercise a registered branch absent from the accepted corpus."""
    from dante_corpus.case import CaseRow
    from dante_corpus.dep import DepRow
    from dante_corpus.morph import MorphRow

    deps = {1: [DepRow(1, 1, "mi", "obj", 1, 2), DepRow(1, 2, "dice", "root", 0, 0)]}
    morph = {1: [MorphRow("mi", "io", "pronoun"), MorphRow("dice", "dire", "verb")]}
    cases = {1: [CaseRow(1, 1, "mi", "dative")]}

    def roles():
        return [r.role for r in skel.derive_unit([1], deps, morph, cases)[1] if r.arg_token == 1]

    assert roles() == ["iobj"]
    skel.RULES.disable("D12")
    try:
        assert roles() == ["obj"]
    finally:
        skel.RULES.enable("D12")

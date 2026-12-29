"""Audit the generator with a deliberately invalid one-unit corpus."""

from types import SimpleNamespace

import pytest

from dante_corpus import skel
from tools.skel import generate_rules_doc as docs


def test_census_reports_actual_violations_and_removal_delta(monkeypatch):
    corpus = docs.CachedCorpus()
    corpus.units.append(("inferno", 1, [1], ["Nel"], {}, {}, {}, {}, {}, {}))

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
    assert "検証違反1件 (word=1)" in docs.render_doc(report, docs.CantoLookupCache(), "ja")
    report.results.pop()
    with pytest.raises(ValueError, match="taxonomy"):
        docs.render_doc(report, docs.CantoLookupCache(), "en")


def test_failed_census_restores_rule_switches(monkeypatch):
    corpus = docs.CachedCorpus()
    corpus.units.append(("inferno", 1, [1], ["Nel"], {}, {}, {}, {}, {}, {}))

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


def test_published_english_spec_matches_guide_and_registry():
    from pathlib import Path

    directory = Path(__file__).resolve().parents[1] / "docs/rules"
    published = (directory / "RULES.md").read_text(encoding="utf-8")
    assert (directory / "predicate_spec.md").read_text(encoding="utf-8") in published
    sections = published.split("#### Rule `")[1:]
    assert len(sections) == len(skel.RULES.all_rules())
    by_id = {section.split("`", 1)[0]: section for section in sections}
    for rule in skel.RULES.all_rules():
        assert f"**Formal Condition**: `{rule.ud_formulation}`" in by_id[rule.id]
        assert f"**Specification**: {rule.description}\n" in by_id[rule.id]


def test_japanese_spec_matches_registry_and_english_evidence():
    from pathlib import Path

    directory = Path(__file__).resolve().parents[1] / "docs/rules"
    ja = (directory / "RULES-ja.md").read_text(encoding="utf-8")
    en = (directory / "RULES.md").read_text(encoding="utf-8")
    assert (directory / "predicate_spec-ja.md").read_text(encoding="utf-8") in ja
    sections = ja.split("#### 規則 `")[1:]
    assert len(sections) == len(skel.RULES.all_rules())
    by_id = {section.split("`", 1)[0]: section for section in sections}
    for rule in skel.RULES.all_rules():
        assert f"**形式条件**: `{rule.ud_formulation}`" in by_id[rule.id]
        assert f"**仕様解説**: {rule.ja_description}\n" in by_id[rule.id]

    def evidence(text):
        # Both indices end with hits, removal delta, first sample and summary.
        rows = [line.split(" | ") for line in text.rsplit("| ID |", 1)[1].splitlines() if line.startswith("| `")]
        return [(row[0], *row[-4:-1]) for row in rows]

    assert len(evidence(en)) == len(skel.RULES.all_rules())
    assert evidence(ja) == evidence(en)
    assert [line for line in ja.splitlines() if line.startswith("  Token ")] == [
        line.replace("Served tuple", "正規出力タプル")
        for line in en.splitlines() if line.startswith("  Token ")
    ]


def test_check_mode_detects_drift_without_writing(tmp_path, monkeypatch):
    import sys

    monkeypatch.setattr(docs, "_SKEL_DIR", tmp_path)
    monkeypatch.setattr(docs.CachedCorpus, "load", lambda self: None)
    monkeypatch.setattr(docs, "render_doc", lambda census, cache, lang: lang)
    monkeypatch.setattr(sys, "argv", ["generate_rules_doc.py", "--check"])
    en = tmp_path / "RULES.md"
    ja = tmp_path / "RULES-ja.md"
    en.write_bytes(b"en")
    with pytest.raises(SystemExit, match="RULES-ja.md"):
        docs.main()
    assert not ja.exists()
    ja.write_bytes(b"stale")
    with pytest.raises(SystemExit, match="RULES-ja.md"):
        docs.main()
    assert ja.read_bytes() == b"stale"
    ja.write_bytes(b"ja")
    docs.main()

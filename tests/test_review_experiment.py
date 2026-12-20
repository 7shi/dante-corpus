"""Run the paired review protocol with no provider or annotation writes."""

import csv
import json
from dataclasses import replace
from pathlib import Path

import pytest

from dante_corpus.harness import RunConfig, StubGenerate
from tools.review.experiment import GUIDE, HOLDOUT_PROBES, PROBES, grade, run, trials

CONFIG = RunConfig(model="stub:test", use_statusline=False, temperature=0)
FINDING = json.dumps([dict(line=1, token=1, word="Ruppemi", reason="Check dative.")])
ROOT = Path(__file__).resolve().parents[1]


def test_blinding_and_matching(tmp_path):
    jobs = list(trials(CONFIG, tmp_path, 4))
    assert len(jobs) == 16
    for a, b in zip(jobs[::2], jobs[1::2]):
        p = a.probe
        assert a.arm != b.arm and a.seeded == b.seeded and a.probe == b.probe
        bodies = []
        for job in (a, b):
            unit, = job.load_canto(p.canticle, p.canto).units
            payload = unit.payload.copy()
            assert payload.pop("notes") == (GUIDE if job.arm == "guided" else "")
            assert set(payload) == {"canticle", "canto", "verses", "tokens"}
            assert not any(line in GUIDE for line in payload["verses"].values())
            row, = [r for r in payload["tokens"] if (r["line"], r["token"]) == (p.line, p.token)]
            field = row["dep"]["rel"] if p.field == "dep.rel" else row.get(p.field)
            assert field == (p.change if a.seeded else p.original)
            bodies.append(payload)
        assert bodies[0] == bodies[1]


def test_scoring_resumption_and_grading(tmp_path):
    path = ROOT / "annotations/inferno/04.jsonl"
    before = path.read_bytes()
    stub = StubGenerate([FINDING, "[]", FINDING, "[]"])
    result = run(CONFIG, tmp_path, 1, generate=stub)
    assert len(stub.calls) == 4
    base, guided = (result["summary"][key] for key in ("baseline", "guided"))
    assert base["control_units_flagged"] == base["misses"] == 1
    assert guided["misses"] == guided["extra_positions"] == 0
    assert guided["total_tokens"] is None
    report, = tmp_path.rglob("comparison-1-*.json")
    sheet = report.with_suffix(".tsv")
    with sheet.open() as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    hit = next(row["id"] for row in result["trials"] if row["hit"])
    with sheet.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, delimiter="\t", fieldnames=entries[0].keys())
        writer.writeheader()
        for entry in entries:
            writer.writerow(dict(entry, diagnosed=int(entry["id"] == hit),
                                 false_positives=int(entry["id"] != hit and entry["findings"] != "[]"),
                                 review_seconds=5))
    assert run(CONFIG, tmp_path, 1, generate=StubGenerate([])) == result
    assert grade(report)["baseline"]["false_positives"] == 1
    assert grade(report)["guided"]["review_seconds"] == 10
    assert path.read_bytes() == before
    with pytest.raises(ValueError, match="Missing"):
        run(replace(CONFIG, temperature=1), tmp_path, 1, score_only=True)


def test_offline_full_experiment(tmp_path):
    run(replace(CONFIG, dry_run=True), tmp_path, len(PROBES), generate=StubGenerate([]))
    assert not list(tmp_path.iterdir())
    result = run(CONFIG, tmp_path, len(PROBES), generate=StubGenerate(["[]"] * 16))
    assert all(r["misses"] == 4 for r in result["summary"].values())
    assert len({r["id"] for r in result["trials"]}) == 16


def test_retry_costs_and_incomplete_usage(tmp_path):
    stub = StubGenerate(["invalid", "[]", "[]", "[]", "[]"])
    result = run(CONFIG, tmp_path, 1, generate=stub)
    for row in result["trials"]:
        log = Path(row["artifact"]).with_suffix(".log")
        response = dict(record="llm_response", input_tokens=20, output_tokens=5, total_tokens=25)
        with log.open("a") as stream:
            for _ in range(row["turns"]):
                stream.write(json.dumps(response) + "\n")
    rescored = run(CONFIG, tmp_path, 1, score_only=True)
    assert rescored["summary"]["baseline"]["total_tokens"] == 75
    assert rescored["summary"]["guided"]["total_tokens"] == 50
    assert rescored["summary"]["guided"]["thought_tokens"] is None
    assert len(stub.calls) == 5


def test_holdout_suite_blinding_and_offline_run(tmp_path):
    pilot_cantos = {(p.canticle, p.canto) for p in PROBES}
    holdout_cantos = {(p.canticle, p.canto) for p in HOLDOUT_PROBES}
    assert len(holdout_cantos) == 4
    assert pilot_cantos.isdisjoint(holdout_cantos)

    jobs = list(trials(CONFIG, tmp_path, len(HOLDOUT_PROBES), suite="holdout"))
    assert len(jobs) == 16
    for job in jobs:
        p = job.probe
        unit, = job.load_canto(p.canticle, p.canto).units
        row, = [r for r in unit.payload["tokens"] if (r["line"], r["token"]) == (p.line, p.token)]
        field = row["dep"]["rel"] if p.field == "dep.rel" else row.get(p.field)
        assert field == (p.change if job.seeded else p.original)

    result = run(CONFIG, tmp_path, len(HOLDOUT_PROBES), generate=StubGenerate(["[]"] * 16), suite="holdout")
    assert result["suite"] == "holdout"
    assert all(r["misses"] == 4 for r in result["summary"].values())

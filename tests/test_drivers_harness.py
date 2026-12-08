"""Deterministic harness integration tests for all migrated layer drivers.

Verifies that `case`, `morph`, `np`, `dep`, `skel`, and `proper_noun` drivers
all plug into `dante_corpus.harness.CorpusRunner` cleanly, exercise their real
parsers and validators against frozen Inferno 1 data via `StubGenerate`, write
complete JSONL logs, and never touch a model, network, or committed TSV files.
"""

from __future__ import annotations

import importlib.util
import io
import sys
from pathlib import Path

from dante_corpus import case, dep, morph, np, skel
from dante_corpus.harness import CorpusRunner, RunConfig, StubGenerate, is_log_complete

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_driver(name: str, rel_path: str):
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_case_driver_adapter_runs_through_harness(monkeypatch, tmp_path):
    drv = _load_driver("case_driver_test", "case/case.py")
    frozen = case.load_case("inferno", 1)
    written = []
    monkeypatch.setattr(case, "write_case", lambda *a, **k: written.append(a))
    monkeypatch.setattr(case, "has_case", lambda c, n: False)

    adapter = drv.CaseAdapter(chunk_size=12, max_units=1)
    ctx = adapter.load_canto("inferno", 1, force=True)
    first_nos = set(ctx.units[0].payload["nos"])
    rows_lines = [
        f"| {row.line} | {row.word} | {row.case} |"
        for no in sorted(first_nos)
        for row in frozen.get(no, ())
    ]
    reply = "\n".join(["| Line | Word | Case |", "|---|---|---|", *rows_lines])
    log_path = tmp_path / "case.log"
    stub = StubGenerate(["not a table", reply])
    report = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter,
        config=RunConfig(model="stub:test", max_turns=2, log_path=log_path, use_statusline=False),
        generate=stub,
        stream=io.StringIO(),
    )
    assert report.gate_passed is True
    assert report.units == 1
    assert len(stub.calls) == 2
    assert len(written) == 1
    assert is_log_complete(log_path)


def test_morph_driver_adapter_runs_through_harness(monkeypatch, tmp_path):
    drv = _load_driver("morph_driver_test", "morph/morph.py")
    written = []
    monkeypatch.setattr(morph, "write_morph", lambda *a, **k: written.append(a))
    monkeypatch.setattr(morph, "has_morph", lambda c, n: False)

    # Line 1 of Inferno 1: "Nel mezzo del cammin di nostra vita"
    reply = "\n".join([
        "| Word | Lemma | Part of Speech | Gender | Number | Person | Tense | Mood | Note |",
        "|---|---|---|---|---|---|---|---|---|",
        "| Nel | in+il | preposition+article | m. | sg. | | | | contraction |",
        "| mezzo | mezzo | noun | m. | sg. | | | | |",
        "| del | di+il | preposition+article | m. | sg. | | | | contraction |",
        "| cammin | cammino | noun | m. | sg. | | | | apocope |",
        "| di | di | preposition | | | | | | |",
        "| nostra | nostro | adjective | f. | sg. | | | | |",
        "| vita | vita | noun | f. | sg. | | | | |",
    ])
    log_path = tmp_path / "morph.log"
    adapter = drv.MorphAdapter(chunk_size=1, max_units=1)
    stub = StubGenerate([reply])
    report = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter,
        config=RunConfig(model="stub:test", max_turns=2, log_path=log_path, use_statusline=False),
        generate=stub,
        stream=io.StringIO(),
    )
    assert report.gate_passed is True
    assert len(written) == 1
    assert is_log_complete(log_path)


def test_np_driver_adapter_runs_through_harness(monkeypatch, tmp_path):
    drv = _load_driver("np_driver_test", "np/np.py")
    written = []
    monkeypatch.setattr(np, "write_np", lambda *a, **k: written.append(a))
    monkeypatch.setattr(np, "has_np", lambda c, n: False)

    reply = "\n".join([
        "| Line | Noun Phrase | Head |",
        "|---|---|---|",
        "| 1 | mezzo del cammin di nostra vita | mezzo |",
        "| 1 | cammin di nostra vita | cammin |",
        "| 1 | nostra vita | vita |",
    ])
    log_path = tmp_path / "np.log"
    adapter = drv.NpAdapter(chunk_size=1, max_units=1)
    stub = StubGenerate([reply])
    report = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter,
        config=RunConfig(model="stub:test", max_turns=2, log_path=log_path, use_statusline=False),
        generate=stub,
        stream=io.StringIO(),
    )
    assert report.gate_passed is True
    assert len(written) == 1
    assert is_log_complete(log_path)


def test_dep_driver_adapter_runs_through_harness(monkeypatch, tmp_path):
    drv = _load_driver("dep_driver_test", "dep/dep.py")
    written = []
    monkeypatch.setattr(dep, "write_dep", lambda *a, **k: written.append(a))
    monkeypatch.setattr(dep, "has_dep", lambda c, n: False)

    # First sentence unit of Inferno 1 (lines 1-3)
    reply = "\n".join([
        "| Line | Token | Word | Deprel | Head Line | Head Token | Head Word |",
        "|---|---|---|---|---|---|---|",
        "| 1 | 1 | Nel | case | 1 | 2 | mezzo |",
        "| 1 | 2 | mezzo | obl | 2 | 2 | ritrovai |",
        "| 1 | 3 | del | case | 1 | 4 | cammin |",
        "| 1 | 4 | cammin | nmod | 1 | 2 | mezzo |",
        "| 1 | 5 | di | case | 1 | 7 | vita |",
        "| 1 | 6 | nostra | det:poss | 1 | 7 | vita |",
        "| 1 | 7 | vita | nmod | 1 | 4 | cammin |",
        "| 2 | 1 | mi | expl | 2 | 2 | ritrovai |",
        "| 2 | 2 | ritrovai | root | 0 | 0 | - |",
        "| 2 | 3 | per | case | 2 | 5 | selva |",
        "| 2 | 4 | una | det | 2 | 5 | selva |",
        "| 2 | 5 | selva | obl | 2 | 2 | ritrovai |",
        "| 2 | 6 | oscura | amod | 2 | 5 | selva |",
        "| 3 | 1 | ché | mark | 3 | 6 | smarrita |",
        "| 3 | 2 | la | det | 3 | 4 | via |",
        "| 3 | 3 | diritta | amod | 3 | 4 | via |",
        "| 3 | 4 | via | nsubj | 3 | 6 | smarrita |",
        "| 3 | 5 | era | aux | 3 | 6 | smarrita |",
        "| 3 | 6 | smarrita | advcl | 2 | 2 | ritrovai |",
    ])
    log_path = tmp_path / "dep.log"
    adapter = drv.DepAdapter(max_units=1)
    stub = StubGenerate([reply])
    report = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter,
        config=RunConfig(model="stub:test", max_turns=2, log_path=log_path, use_statusline=False),
        generate=stub,
        stream=io.StringIO(),
    )
    assert report.gate_passed is True
    assert len(written) == 1
    assert is_log_complete(log_path)


def test_skel_driver_adapter_runs_through_harness(monkeypatch, tmp_path):
    drv = _load_driver("skel_driver_test", "skel/skel.py")
    written = []
    monkeypatch.setattr(skel, "write_skel", lambda *a, **k: written.append(a))
    monkeypatch.setattr(skel, "has_skel", lambda c, n: False)

    # First sentence unit of Inferno 1 (lines 1-3)
    reply = "\n".join([
        "| Pred Line | Pred Token | Pred Word | Role | Arg Line | Arg Token | Arg Word |",
        "|---|---|---|---|---|---|---|",
        "| 2 | 2 | ritrovai | subj | 0 | 0 | ∅ |",
        "| 2 | 2 | ritrovai | obl:in | 1 | 2 | mezzo |",
        "| 2 | 2 | ritrovai | obl:per | 2 | 5 | selva |",
        "| 3 | 6 | smarrita | subj | 3 | 4 | via |",
    ])
    log_path = tmp_path / "skel.log"
    adapter = drv.SkelAdapter(max_units=1)
    stub = StubGenerate([reply])
    report = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter,
        config=RunConfig(model="stub:test", max_turns=1, log_path=log_path, use_statusline=False),
        generate=stub,
        stream=io.StringIO(),
    )
    assert report.gate_passed is True
    assert len(written) == 1
    assert is_log_complete(log_path)


def test_proper_noun_driver_adapter_runs_through_harness(tmp_path):
    drv = _load_driver("proper_noun_driver_test", "proper_noun/proper_noun.py")
    log_path = tmp_path / "proper_noun.log"
    adapter = drv.ProperNounAdapter(block_size=3, base_dir=tmp_path, max_units=1)
    # Turn 1 fails validation (wrong line numbers), turn 2 succeeds.
    stub = StubGenerate(["99\tFake", "1\n2\n3"])
    report = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter,
        config=RunConfig(model="stub:test", max_turns=2, log_path=log_path, use_statusline=False),
        generate=stub,
        stream=io.StringIO(),
    )
    assert report.gate_passed is True
    assert len(stub.calls) == 2
    assert (tmp_path / "inferno" / "01.tsv").read_text("utf-8") == "1\n2\n3\n"
    assert is_log_complete(log_path)

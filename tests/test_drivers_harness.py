"""Offline integration test for the independent proper-noun seed driver."""

from __future__ import annotations

import importlib.util
import io
import sys
from pathlib import Path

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

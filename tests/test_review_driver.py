"""Exercise the new review command through the real harness, entirely offline."""

import io
import json

import pytest

from dante_corpus.annotations import AnnotationStore
from dante_corpus.harness import CorpusRunner, RunConfig, StubGenerate, load_log
from tools.review.driver import PROMPTS, ReviewAdapter

ADDRESS = ("paradiso", 20)
FINDING = dict(line=105, token=1, word="quel", reason="Check the coordinated subject.")


def review(directory, replies, *, notes="Check ellipsis.", force=False, dry_run=False):
    adapter = ReviewAdapter(105, notes, directory, "stub:test")
    config = RunConfig(model="stub:test", log_path=directory / "run.log", max_turns=3,
                       use_statusline=False, force=force, dry_run=dry_run)
    stub = StubGenerate(replies)
    report = CorpusRunner().run([ADDRESS], adapter=adapter, config=config,
                                generate=stub, stream=io.StringIO())
    return report, stub.calls


def test_retry_and_resume(tmp_path):
    source = AnnotationStore().path(*ADDRESS)
    before = source.read_bytes()
    wrong = dict(FINDING, word="piedi")
    report, calls = review(tmp_path, ["invalid", json.dumps([wrong]), json.dumps([FINDING])])
    assert report.gate_passed and len(calls) == 3
    assert calls[0][0]["content"] == PROMPTS["System Prompt"]
    prompt = calls[0][1]["content"]
    assert "Check ellipsis." in prompt and "uscir" in prompt
    assert "<verdict>" in calls[1][-1]["content"]
    assert "citation" in calls[2][-1]["content"]
    log = load_log(tmp_path / "run.log")
    assert log[-1]["prompt_digest"] == PROMPTS.digest()
    path, = tmp_path.rglob("*.json")
    saved = json.loads(path.read_bytes())
    assert saved["identity"]["unit"] == "paradiso:20:103-105"
    assert saved["findings"] == [FINDING]
    (tmp_path / "run.log").rename(tmp_path / "old.log")
    assert review(tmp_path, [])[1] == []
    assert source.read_bytes() == before


def test_empty_result_and_changed_inputs(tmp_path):
    assert review(tmp_path, ["[]"])[0].gate_passed
    assert review(tmp_path, [])[1] == []
    assert len(review(tmp_path, ["[]"], notes="Check coordination.")[1]) == 1
    assert len(list(tmp_path.rglob("*.json"))) == 2
    assert len(review(tmp_path, ["[]"], force=True)[1]) == 1


def test_failed_and_dry_runs_do_not_settle(tmp_path):
    assert review(tmp_path, [], dry_run=True)[1] == []
    assert not list(tmp_path.iterdir())
    report, calls = review(tmp_path, ["{}", "null", json.dumps([dict(FINDING, line=99)])])
    assert not report.gate_passed and len(calls) == 3
    assert not list(tmp_path.rglob("*.json"))
    assert len(review(tmp_path, ["[]"])[1]) == 1
    path, = tmp_path.rglob("*.json")
    data = json.loads(path.read_bytes())
    data["findings"] = [dict(FINDING, token=True)]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Invalid saved review"):
        review(tmp_path, [])

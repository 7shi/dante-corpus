from argparse import Namespace
import json

import pytest

from experiments import refine as r


@pytest.fixture
def draft(tmp_path):
    model = r.analysis.load("inferno", 1)
    source = tmp_path / "input.jsonl"
    source.write_bytes(r.token_storage.encode(model))
    return Namespace(source=source, out=tmp_path / "replay", action="run", units=1,
                     model="test", max_calls=2, attempts=2)


def offline(*args):
    pytest.fail("Unexpected model request")


def test_plan_retry_resume_and_scoring(draft, monkeypatch):
    draft.action = "plan"
    with monkeypatch.context() as m:
        m.setattr(r.analysis, "load", offline)
        assert r.execute(draft, offline)["new_calls"] == 0
        draft.action = "run"
        replies = iter(['[{"id":[1,2],"lemma":"wrong"}]', '[]', '[]'])
        messages = []

        def respond(model, message):
            messages.append(message)
            return next(replies), {"input_tokens": 10, "output_tokens": 2}

        result = r.execute(draft, respond)
        assert result["completed"] == {"structure": [1], "entity": []}
        assert "Feedback:" in messages[-1]
        assert r.execute(draft, respond)["new_calls"] == 1
        assert r.execute(draft, offline)["new_calls"] == 0
    draft.action = "score"
    result = r.execute(draft, offline)
    assert result["input_tokens"] == 30
    assert result["scores"]["structure"]["np"]["before"] == result["scores"]["structure"]["np"]["after"]
    assert not (draft.out / "refined.jsonl").exists()
    draft.model = "other"
    with pytest.raises(ValueError, match="Changed model"):
        r.execute(draft, offline)


def test_patch_preserves_other_owners_and_rejects_bad_targets():
    unit = r.analysis.load("inferno", 1).unit(1)
    original = unit.lines[0].spans.copy()
    changed, error = r.validate(unit, "structure", '[{"id":[1,2],"np":[[2,2]]}]')
    assert not error
    assert unit.lines[0].spans == original
    assert changed.lines[0].spans[0].text == "mezzo"
    assert changed.lines[0].spans[1:] == original[1:]
    for patch in [
        [{"id": [1, 2], "np": []}],
        [{"id": [1, 2], "np": [[4, 5]]}],
        [{"id": [1, 2], "entities": []}],
        [{"id": [2, 2], "predicate": [{"role": "subj", "target": [400, 2]}]}],
        [{"id": [1, 2], "np": []}] * 2,
    ]:
        assert r.validate(unit, "structure", json.dumps(patch))[1]
    result, error = r.validate(unit, "entity", json.dumps([dict(id=[2, 5], entities=[
        dict(end=[2, 6], type="periphrasis", category="PLACE", canonical="Selva oscura")])]))
    assert not error
    assert result.lines[1].mentions[0].text == "selva oscura"


def test_no_changes_full_replay(draft):
    draft.max_calls = 100
    draft.units = None
    result = r.execute(draft, lambda *_: ("[]", {}))
    assert result["new_calls"] == 2 * result["total"]
    assert (draft.out / "refined.jsonl").read_bytes() == draft.source.read_bytes()


def test_identity_is_scoped_to_unit_and_does_not_imply_correct_span():
    original = r.analysis.load("inferno", 1)
    units = r.deepcopy(original.units)
    line = units[1].lines[1]
    mention = line.mentions[0]
    from dataclasses import replace
    line.mentions[:] = [replace(mention, start_token=1), replace(mention, end_token=3)]
    scores = r.evaluate(original, units, {"structure": [], "entity": [2]})["entity"]
    assert scores["identity"]["after"]["matched"] == 1
    assert scores["identity"]["after"]["generated"] == 2
    assert scores["span"]["after"]["matched"] == 0
    assert scores["entity"]["before"]["matched"] == 1
    assert scores["entity"]["after"]["matched"] == 0

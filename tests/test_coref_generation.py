"""From the grammar of a draft to its coreference, with prepared replies and no model."""
from __future__ import annotations

import io
import json
import random
import re

import pytest

from dante_corpus import analysis, api, cli, editing
from dante_corpus.annotations import AnnotationStore, Conflict
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.layer import check
from dante_corpus.harness import StubGenerate
from experiments import generate
from experiments.coref.drafting import draft
from experiments.coref.questions import Questions, Reply, persons


def reply_to(messages):
    """The first option, or a name, with the first line allowed: a valid answer to any question."""
    text = messages[-1]["content"]
    first = re.search(r"(?:one of the verses|from) (\d+)(?:–| to )\d+", text)[1]
    return f"Answer: {'A' if '<letter' in text else 'Virgilio'}\nLine: {first}"


@pytest.fixture
def drafts(tmp_path):
    """A working folder with the grammar of a canto, and the way to go on from there."""
    store = AnnotationStore(tmp_path / "annotations")
    calls = []

    def seed(number):
        store.write(analysis.load("inferno", number).without_coref(), expected=None)

    def run(action, number, budget=1000, stage="coref", reply=reply_to):
        stub = StubGenerate(reply)
        result = generate.execute(tmp_path, "inferno", number, action, "stub", budget=budget, stage=stage,
                                  generate=stub, stream=io.StringIO())
        calls[:] = stub.calls
        return result["coref"]

    seed(3)
    run.store, run.seed, run.calls = store, seed, calls
    run.answers = tmp_path / "checkpoints/inferno/03/coref.jsonl"
    return run


def test_run_resume_and_replay(drafts):
    planned = drafts("plan", 3)
    assert planned["questions"] > 0 and planned["answered"] == 0 and not drafts.answers.exists()
    part = drafts("run", 3, budget=5)
    assert part["calls"] == part["answered"] == 5 and "draft" not in part
    assert not drafts.store.read("inferno", 3).model.has_coref
    done = drafts("run", 3)
    assert done["answered"] == done["questions"] == done["calls"] + 5 and done["rows"]
    model = drafts.store.read("inferno", 3).model
    assert model.has_coref and not editing.validate(model)
    assert model.without_coref().export() == analysis.load("inferno", 3).without_coref().export()

    path = drafts.store.path("inferno", 3)
    data = path.read_bytes()
    assert drafts("replay", 3)["calls"] == 0 and not drafts.calls and path.read_bytes() == data
    drafts.store.path("inferno", 3).unlink()
    drafts.seed(3)
    drafts("replay", 3)
    assert path.read_bytes() == data
    assert cli.main(["--annotation-root", str(drafts.store.root), "check", "inferno", "-c", "3"]) == 0
    assert {json.loads(x)["model"] for x in drafts.answers.read_text().splitlines()[1:]} == {"stub"}


def test_corrected_coreference_is_not_overwritten(drafts):
    drafts("run", 3)
    session = editing.EditSession("inferno", 3, annotation_root=drafts.store.root)
    row = next(r for r in session.model.coref_rows() if r.target != "narrator" and not r.name)
    session.model.set_coref(row.coord, "narrator")
    session.save(session.preview())
    with pytest.raises(Conflict, match="corrections"):
        drafts("replay", 3)


def test_questions_follow_the_grammar_of_the_draft(drafts):
    drafts("run", 3)
    before = len(drafts.calls)
    drafts.store.path("inferno", 3).unlink()
    drafts.seed(3)
    session = editing.EditSession("inferno", 3, annotation_root=drafts.store.root)
    for line in (x for u in session.model.units for x in u.lines):
        for m in line.mentions:
            if m.canonical == "Caronte":
                line.mentions[line.mentions.index(m)] = type(m)(**{**m.__dict__, "canonical": "Barcaiolo"})
    session.save(session.preview())
    again = drafts("run", 3)
    assert 0 < again["calls"] < before                      # only what reads differently now
    assert any("Barcaiolo" in c[-1]["content"] for c in drafts.calls)


def test_the_canto_before_is_taken_from_the_same_folder(drafts):
    drafts.seed(4)
    assert drafts("plan", 4)["canto_before"] and not drafts("plan", 3)["canto_before"]
    drafts("run", 3, budget=1)
    drafts.seed(2)                                          # too late: the questions were built without it
    assert not drafts("run", 3)["canto_before"]
    assert json.loads(drafts.answers.read_text().split("\n", 1)[0])["before"] is None
    assert "Beatrice" in persons(api.canto("inferno", 2))


def test_the_stages_need_each_other(drafts, tmp_path):
    with pytest.raises(ValueError, match="No draft of the grammar"):
        drafts("run", 9)
    result = generate.execute(tmp_path, "inferno", 9, "plan")
    assert result["coref"] == "waits for the grammar" and not generate.complete(result)


def test_a_reply_that_is_refused_goes_back(drafts):
    refused = []

    def reply(messages):
        if not refused:
            refused.append(messages)
            return "Answer: A\nLine: 999"
        return reply_to(messages)

    result = drafts("run", 3, budget=1, reply=reply)
    assert (result["calls"], result["answered"]) == (2, 1)
    assert "999 is not among the verses" in drafts.calls[1][-1]["content"]


@pytest.mark.parametrize("canticle,number", [
    ("inferno", 13), ("inferno", 28), ("purgatorio", 14), ("purgatorio", 21), ("paradiso", 11), ("paradiso", 30)])
def test_no_answer_on_offer_fails_the_check(canticle, number):
    """Whatever is chosen, the draft has no error: what cannot be right is not on the list."""
    chance = random.Random(f"{canticle} {number}")
    questions = Questions(CantoIndex(canticle, number), before=persons(api.canto(canticle, number - 1)))
    names = [e.canonical for e in questions.adapter.entities if e.category in ("PERSON", "DEITY")]
    for q in questions.ask():
        choice = chance.choice([*names, "unknown", "una figura"] if q.kind == "Identity" else
                               [o.node for o in q.options] + ["Inferno"] * (q.kind == "Place"))
        questions.answer(q, Reply(choice, q.at[0]))
        prompt = q.prompt()
        assert re.search(rf"{q.lines[0]}(–| to ){q.lines[1]}", prompt.rpartition("Reply in this form")[2])
        assert ("give a single name" in prompt) == ("single" in q.values)
        assert ("not to a place" in prompt) == ("person" in q.values)
    assert not questions.frame.conflicts
    assert check(draft(questions), questions.frame)[0] == []

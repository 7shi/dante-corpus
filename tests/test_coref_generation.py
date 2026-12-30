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
from experiments.coref.possessives import Possessives, without_possessives
from experiments.coref.subjects import Subjects, positions, without_subjects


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
        return result[stage]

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


# --- Subjects of infinitives and gerunds ---------------------------------------------------

def test_subjects_follow_the_coreference(drafts):
    with pytest.raises(ValueError, match="No coreference yet"):
        drafts("run", 3, stage="subjects")
    drafts("run", 3)
    before = drafts.store.read("inferno", 3).model.coref_rows()
    part = drafts("run", 3, budget=2, stage="subjects")
    assert part["answered"] == 2 < part["questions"] and "draft" not in part
    done = drafts("run", 3, stage="subjects")
    assert done["rows"] == done["questions"] == done["calls"] + 2
    model = drafts.store.read("inferno", 3).model
    assert len(model.coref_rows()) == len(before) + done["rows"] and not editing.validate(model)
    assert without_subjects(model).coref_rows() == before
    path = drafts.store.path("inferno", 3)
    data = path.read_bytes()
    assert drafts("replay", 3, stage="subjects")["calls"] == 0 and path.read_bytes() == data
    assert drafts("replay", 3)["draft"] and path.read_bytes() == data       # the stage before leaves them alone

    session = editing.EditSession("inferno", 3, annotation_root=drafts.store.root)
    row = next(r for r in session.model.coref_rows() if r.coord in positions(api.canto(
        "inferno", 3, annotation_root=drafts.store.root)) and r.target != "(anyone)")
    session.model.set_coref(row.coord, "(anyone)")
    session.save(session.preview())
    with pytest.raises(Conflict, match="corrections"):
        drafts("replay", 3, stage="subjects")


def test_the_question_about_a_subject():
    questions = {q.id: q for q in Subjects(api.canto("inferno", 5)).ask()}
    trembling = questions["doer:117.2:subj"]                # a lagrimar mi fanno tristo e pio
    text = trembling.prompt()
    assert "«lagrimar»" in text and "[[lagrimar]]" in text and "object Dante" in text
    assert any("Francesca da Rimini + Paolo Malatesta" in o.text for o in trembling.options)
    assert any(o.text.endswith("Dante, who tells the story") for o in trembling.options)
    assert "doer:62.4:subj" not in questions                # only infinitives and gerunds


@pytest.mark.parametrize("canticle,number", [("inferno", 24), ("purgatorio", 3), ("paradiso", 7)])
def test_no_subject_on_offer_fails_the_check(canticle, number):
    chance, model = random.Random(number), analysis.load(canticle, number)
    subjects = Subjects(api.canto(canticle, number))
    for q in subjects.ask():
        assert len({o.node for o in q.options}) == len({o.text for o in q.options}) == len(q.options)
        subjects.answer(q, Reply(chance.choice(q.options).node, q.at[0]))
    for coord, target in subjects.rows():
        model.set_coref(coord, target)
    assert subjects.rows() and not editing.validate(model)


# --- Whose suo, loro, nostro and vostro are -------------------------------------------------

def test_possessives_go_on_from_the_rest(drafts):
    with pytest.raises(ValueError, match="No coreference yet"):
        drafts("run", 3, stage="possessives")
    drafts("run", 3)
    before = drafts.store.read("inferno", 3).model.coref_rows()
    done = drafts("run", 3, stage="possessives")
    assert done["rows"] == done["questions"] == done["calls"]
    model = drafts.store.read("inferno", 3).model
    assert len(model.coref_rows()) == len(before) + done["rows"] and not editing.validate(model)
    assert without_possessives(model).coref_rows() == before
    path = drafts.store.path("inferno", 3)
    data = path.read_bytes()
    drafts("run", 3, stage="subjects")                      # neither stage is in the way of the other
    assert without_subjects(drafts.store.read("inferno", 3).model).coref_rows() == model.coref_rows()
    assert drafts("replay", 3)["draft"] and drafts("replay", 3, stage="possessives")["calls"] == 0

    path.write_bytes(data)
    session = editing.EditSession("inferno", 3, annotation_root=drafts.store.root)
    coord = next(r.coord for r in session.model.coref_rows() if r not in before)
    session.model.set_coref(coord, "narrator")
    session.save(session.preview())
    with pytest.raises(Conflict, match="other possessives"):
        drafts("replay", 3, stage="possessives")


def test_the_question_about_an_owner():
    canto = Possessives(api.canto("inferno", 30))
    brother = next(q for q in canto.ask() if q.id == "owner:77.8")      # di Guido o d'Alessandro o di lor frate
    assert "[[lor]]" in brother.prompt() and "What is owned: «frate» (77)." in brother.prompt()
    assert "77.2 77.5" in [o.node for o in brother.options] and "77.9" not in [o.node for o in brother.options]
    assert canto.same("77.2 77.5", "77.5 77.2") and not canto.same("77.2", "77.5")


def test_the_question_about_those_among_whom_the_speaker_is():
    canto = Possessives(api.canto("inferno", 10))
    questions = {q.id[6:]: q for q in canto.ask()}
    temple = [o.node for o in questions["87.6"].options]    # tal orazion fa far nel nostro tempio
    assert temple[:3] == ["speaker:10:85 addressee:10:85", "speaker:10:85", "speaker:10:85 (others)"]
    assert temple[-2:] == ["(anyone)", "(none)"]
    assert [o.node for o in questions["94.5"].options][:2] == ["addressee:10:94", "addressee:10:94 (others)"]
    assert canto.same("speaker:10:85", "narrator") and not canto.same("speaker:10:85", "speaker:10:85 (others)")


@pytest.mark.parametrize("canticle,number", [("inferno", 14), ("purgatorio", 28), ("paradiso", 11), ("paradiso", 3)])
def test_no_owner_on_offer_fails_the_check(canticle, number):
    chance, model = random.Random(number), without_possessives(analysis.load(canticle, number))
    owners = Possessives(api.Canto(canticle, number, model.source.lines(), model))
    for q in owners.ask():
        assert len({o.node for o in q.options}) == len({o.text for o in q.options}) == len(q.options)
        owners.answer(q, Reply(chance.choice(q.options).node, q.at[0]))
    for coord, target in owners.rows():
        model.set_coref(coord, target)
    assert owners.rows() and not editing.validate(model)


def test_several_cantos_share_the_limit_of_calls(monkeypatch, capsys, tmp_path):
    seen = []

    def execute(root, canticle, number, action, model, limit, attempts, budget, *, stage):
        seen.append((number, budget))
        if number == 5:
            raise ValueError("no draft")
        return {"possessives": {"calls": 4, "draft": "x"}}

    monkeypatch.setattr(generate, "execute", execute)
    run = ["run", "inferno", "4-6,14", "--out", str(tmp_path), "--model", "stub", "--max-calls", "6"]
    assert generate.main(run) == 1                          # one of them failed, the others were made
    assert seen == [(4, 6), (5, 2), (6, 2), (14, 0)]
    out = capsys.readouterr()
    assert out.err == "inferno 5: no draft\n" and out.out.count('"canto"') == 3
    with pytest.raises(SystemExit):
        generate.main(["plan", "inferno", "4,x", "--out", str(tmp_path)])

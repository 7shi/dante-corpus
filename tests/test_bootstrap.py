from dataclasses import replace
import io
import json

import pytest

from experiments import bootstrap as pilot


def simulated_reply(unit):
    rows = []
    for line in unit.lines:
        for i, token in enumerate(line.tokens, 1):
            edge = token.edge
            row = dict(id=[edge.line, i], note=token.form.note, rel=edge.deprel, head=[edge.head_line, edge.head_token],
                       **dict(zip(pilot.italian.FEATURES, pilot.italian.reading(token.form))))
            if token.pronoun:
                row["case"] = token.pronoun.case.split("+")
            row["np"] = [[s.start, s.end] for s in line.spans if s.head == i and not s.text.startswith("+")]
            row["entities"] = [dict(end=[m.end_line, m.end_token], type=m.mention_type,
                                    category=m.category, canonical=m.canonical)
                               for m in line.mentions if m.start_token == i]
            rows.append(row)
    return pilot.dump(rows)


def test_checkpoint_feedback_and_score(tmp_path):
    reply = simulated_reply(pilot.analysis.load("inferno", 1).units[0])
    messages = []

    def fake(model, message):
        messages.append(message)
        return ("[]" if len(messages) == 1 else reply), dict(input_tokens=3, output_tokens=4)

    def run(mode):
        return pilot.execute(tmp_path, mode, "fake", 1, 2, 1, fake)

    assert run("A")["validated"] == 0
    assert run("A")["validated"] == 1
    assert "Validation feedback" in messages[-1]
    assert run("A")["calls"] == 0
    assert run("B")["validated"] == 1
    assert '"options"' not in messages[0] and '"options"' in messages[-1]
    report = pilot.score(tmp_path)
    assert report["A"]["usage"]["input_tokens"] == 6
    assert report["A"]["correction_calls"] == 1
    assert report["paired"]["units"] == [1]
    assert report["paired"]["A"]["morph"]["matched"] > 0
    with pytest.raises(ValueError, match="Changed model"):
        pilot.execute(tmp_path, "A", "different", 1, 1, 1, fake)


def test_plan_is_isolated(tmp_path, monkeypatch):
    def unexpected(*args):
        pytest.fail("Read target annotations or sent a request")

    monkeypatch.setattr(pilot.analysis, "load", unexpected)
    load = pilot.api.canto
    seen = []

    def recorded(name, number):
        assert name == "inferno" and number != 1
        seen.append(number)
        return load(name, number)

    monkeypatch.setattr(pilot.api, "canto", recorded)
    for mode in "AB":
        pilot.execute(tmp_path, mode, None, None, 1, 1, unexpected, plan=True)
        if mode == "A":
            assert not seen
    assert seen == list(range(2, 35))


def test_full_offline_replay(tmp_path):
    reference = pilot.analysis.load("inferno", 1)
    replies = iter(simulated_reply(unit) for unit in reference.units)
    result = pilot.execute(tmp_path, "A", "fake", None, 1, len(reference.units),
                           lambda *_: (next(replies), {}))
    assert result["validated"] == len(reference.units)
    data = (tmp_path / "A/candidate.jsonl").read_bytes()
    candidate = pilot.token_storage.decode(reference.source, data)
    assert candidate.export()["dep"] == reference.export()["dep"]
    assert pilot.score(tmp_path)["A"]["usage"]["input_tokens"] is None
    from experiments.review_bootstrap import review
    edits = tmp_path / "A/review-edits.json"
    edits.write_text('{"1.1":{"note":"reviewed"}}')
    updated = review(tmp_path, "A")
    assert updated.unit(1).token(1, 1).form.note == "reviewed"
    assert (tmp_path / "A/candidate.jsonl").read_bytes() == data
    edits.write_text('{"999.1":{"note":"invalid"}}')
    with pytest.raises(ValueError, match="Unused edits"):
        review(tmp_path, "A")


def test_normalize_explicit_line_and_unambiguous_mood():
    row = dict(id=[3, 4], np=[[3, 2, 4], [3, 4, 3, 6]], pos="verb", tense="past")
    pilot.normalize(row)
    assert row["np"] == [[2, 4], [4, 6]]
    assert row["mood"] == "participle"
    ambiguous = dict(id=[2, 2], pos="verb", tense="present")
    pilot.normalize(ambiguous)
    assert "mood" not in ambiguous
    for span in ([3, 2, 4, 1], [2, 1, 4]):
        with pytest.raises(ValueError, match="np at 3.4"):
            pilot.normalize(dict(id=[3, 4], np=[span]))


@pytest.mark.parametrize("mood", ["infinitive", "gerund"])
def test_repeated_tenseless_mood(mood):
    row = dict(id=[1, 1], pos="verb+pronoun", mood=mood, tense=mood)
    pilot.normalize(row)
    assert row["mood"] == mood and "tense" not in row
    row["tense"] = "past"
    pilot.normalize(row)
    assert row["tense"] == "past"


def test_integrated_generation(tmp_path, monkeypatch, capsys):
    from dante_corpus import cli
    from dante_corpus.annotations import AnnotationStore, Conflict
    from experiments import generate

    from test_coref_generation import reply_to
    from dante_corpus.harness import StubGenerate

    reference = pilot.analysis.load("inferno", 1).without_coref()
    replies = iter(simulated_reply(unit) for unit in reference.units)
    monkeypatch.setattr(pilot.analysis, "load", lambda *_: pytest.fail("TSV read"))
    store = AnnotationStore(tmp_path / "annotations")
    path = store.path("inferno", 1)

    def run(action, **kwargs):
        return generate.execute(tmp_path, "inferno", 1, action, "fake",
                                send=lambda *_: (next(replies), {}), generate=StubGenerate(reply_to),
                                stream=io.StringIO(), **kwargs)

    assert run("run", budget=1)["validated"] == 1
    assert run("replay")["coref"] == "waits for the grammar"
    assert not path.exists()
    # The budget is for the whole run. What the grammar leaves of it goes to the questions.
    result = run("run", budget=50)
    assert result["calls"] == len(reference.units) - 1
    assert 0 < result["coref"]["calls"] == 50 - result["calls"] and not generate.complete(result)
    result = run("run", budget=1000)
    assert result["calls"] == 0 < result["coref"]["calls"] and generate.complete(result)
    assert run("replay")["coref"]["calls"] == 0
    args = ["--annotation-root", str(store.root), "check", "inferno", "-c"]
    assert cli.main(args + ["1"]) == 0
    assert cli.main(args + ["1-2"]) == 1
    assert "inferno 2" in capsys.readouterr().err
    snapshot = store.read("inferno", 1)
    token = snapshot.model.unit(1).token(1, 1)
    token.form = replace(token.form, note="Reviewed")
    snapshot = replace(snapshot, model=snapshot.model.without_coref())
    edited = store.write(snapshot.model, expected=snapshot.data)
    with pytest.raises(Conflict):
        run("replay")
    assert path.read_bytes() == edited.data
    edits = tmp_path / "checkpoints/inferno/01/review-edits.json"
    edits.write_text('{"1.1":{"note":"Reviewed"}}')
    assert run("replay")["calls"] == 0 and store.read("inferno", 1).model.has_coref
    with pytest.raises(ValueError, match="review edits"):
        run("run")


def test_other_canto_checkpoint(tmp_path):
    from experiments import generate

    reply = simulated_reply(pilot.analysis.load("paradiso", 20).units[0])
    result = generate.execute(tmp_path, "paradiso", 20, "run", "fake", limit=1,
                              send=lambda *_: (reply, {}))
    assert result["validated"] == 1
    config = tmp_path / "checkpoints/paradiso/20/config.json"
    assert json.loads(config.read_text())["number"] == 20
    config.write_text(config.read_text().replace("paradiso", "inferno"))
    with pytest.raises(ValueError, match="Changed model"):
        generate.execute(tmp_path, "paradiso", 20, "replay")

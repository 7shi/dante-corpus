"""Compatibility and editing tests for the Stage 3 in-memory adapters."""

from dataclasses import replace

import pytest

from dante_corpus import analysis, api, case, dep, entity, hashes, morph, np, skel


LAYERS = {"morph": morph, "case": case, "dep": dep, "np": np, "skel": skel, "entity": entity}


def _views(canto):
    return (canto.morph(), canto.case(), canto.dep(), canto.np(), canto.skel(),
            canto.entities(), canto.phrases(), canto.bracketed(), canto.hashes())


def test_all_cantos_round_trip(tmp_path, monkeypatch):
    count = units = 0
    for name in api.canticles():
        for number in api.cantos(name):
            model = analysis.load(name, number)
            count += 1
            units += len(model.units)
            assert [line.source for unit in model.units for line in unit.lines] == list(model.source.lines())
            output = model.export()
            assert output.keys() == LAYERS.keys()
            for layer, data in output.items():
                path = tmp_path / layer / name / f"{number:02d}.tsv"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            before = _views(model.source)
            with monkeypatch.context() as mp:
                for layer, module in LAYERS.items():
                    mp.setattr(module, layer.upper() + "_DIR", tmp_path / layer)
                restored = analysis.load_tsv(name, number)
                assert restored.export() == output
                assert _views(restored.source) == before, (name, number)
    assert count == 100
    assert units >= count


def test_pending_edits_are_shared_but_separate_from_accepted_skeleton():
    model = analysis.load("paradiso", 20)
    original = model.export()
    unit = model.unit(105)
    assert unit is model.unit(103)
    first = unit.token(105, 1)
    assert first.pronoun.case == "nominative"
    assert first.form.lemma == "quello"
    assert first.edge.head_line == 103
    assert any(r.role == "subj" and r.arg_token == 1 for r in unit.derive()[103])
    first.attach("conj", (105, 6))
    unit.token(105, 6).attach("nsubj", (103, 6))
    first.set_case(None)
    assert model.unit(103).token(105, 1).pronoun is None
    assert any(r.role == "subj" and r.arg_token == 6 for r in unit.derive()[103])
    changed = model.export()
    assert {k for k in original if original[k] != changed[k]} == {"case", "dep"}
    assert model.source.case()[105][0].case == "nominative"
    first.set_case("nominative")
    assert model.export()["case"] == original["case"]
    with pytest.raises(KeyError):
        unit.token(105, 0)
    with pytest.raises(KeyError):
        unit.token(1, 1)


def test_short_morphology_row_expands_only_when_needed():
    model = analysis.load("inferno", 2)
    before = model.export()["morph"]
    item = model.unit(4).token(4, 2)
    original = item.form
    item.form = replace(original, note="reviewed")
    after = model.export()["morph"]
    assert after != before
    assert after.replace(b"\treviewed\n", b"\n") == before
    item.form = original
    assert model.export()["morph"] == before
    item.form = replace(original, note="bad\tcell")
    with pytest.raises(ValueError, match="TSV"):
        model.export()


def test_mentions_owned_by_start_line_and_visible_across_units():
    model = analysis.load("inferno", 1)
    first = model.unit(1).lines[-1]
    end = first.source.no + 1
    assert model.unit(end) is not model.unit(1)
    mention = entity.EntityMention(first.source.no, 1, end, 1, "example", "proper", "PLACE")
    first.mentions.append(mention)
    assert mention in model.mentions_at(end)
    assert model.export()["entity"].count(b"\texample\t") == 1


def test_lossy_import_rejected(tmp_path, monkeypatch):
    for layer, data in analysis.load("inferno", 1).export().items():
        path = tmp_path / layer / "inferno/01.tsv"
        path.parent.mkdir(parents=True)
        path.write_bytes(data + (b"\n" if layer == "np" else b""))
        monkeypatch.setattr(LAYERS[layer], layer.upper() + "_DIR", tmp_path / layer)
    with pytest.raises(ValueError, match="Lossy np"):
        analysis.load_tsv("inferno", 1)

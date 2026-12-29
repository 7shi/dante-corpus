"""Coreference as a view of the annotations: storage, hashes, editing and the corpus check."""

import json
from copy import deepcopy
from dataclasses import replace

import pytest

from dante_corpus import analysis, api, cli, editing, hashes, token_storage
from dante_corpus.annotations import AnnotationStore
from dante_corpus.coref.rows import Row, order_key, split_coord
from experiments.coref.subjects import without_subjects


def without_coref(model):
    model = deepcopy(model)
    for row in model.coref_rows():
        model.set_coref(row.coord, None)
    return model


@pytest.fixture
def store(tmp_path):
    result = AnnotationStore(tmp_path)
    result.write(analysis.load("inferno", 5), expected=None)
    return result


def test_coordinates():
    assert split_coord("7.2:subj") == ((7, 2), "subj") and split_coord("13.7") == ((13, 7), "")
    assert split_coord("speaker:5:88") == (None, "speaker:5:88")
    for bad in ("7", "7.", "7.x", "7.2:", "(self)"):
        with pytest.raises(ValueError):
            split_coord(bad)
    coords = ["7.2:subj", "7.2", "addressee:5:88", "speaker:5:88"]
    assert sorted(coords, key=order_key) == coords[::-1]


def test_rows_belong_to_their_tokens():
    model = analysis.load("inferno", 5)
    records = {(r["line"], r["token"]): r for r in map(json.loads, token_storage.encode(model).splitlines())}
    # The quote opens with the word that also has a subject of its own.
    assert records[19, 1]["coref"] == [
        {"role": "speaker", "quote": "5:19", "target": ["17.2"]},
        {"role": "addressee", "quote": "5:19", "target": ["17.4"]},
        {"slot": "subj", "target": ["addressee:5:19"]}]
    rows = api.canto("inferno", 5).coref()
    assert rows == model.coref_rows()
    assert Row("19.1:subj", "guarda", "addressee:5:19") in rows
    assert model.export()["coref"].startswith(b"coord\tword\ttarget\tname\n")


def test_misplaced_rows_are_refused():
    model = analysis.load("inferno", 5)
    token = model.unit(7).token(7, 1)
    good = token.coref
    for bad in (replace(good[0], coord="7.2:subj"), replace(good[0], word="Dica")):
        token.coref = (bad,)
        with pytest.raises(ValueError, match="Misaligned"):
            token_storage.encode(model)


def test_the_hash_is_the_last_layer_and_moves_no_other():
    assert hashes.LAYERS[-1] == "coref"
    model = analysis.load("inferno", 5)
    before = hashes.from_exports("inferno", 5, model.export())
    after = hashes.from_exports("inferno", 5, without_coref(model).export())
    assert [name for name in before if before[name] != after[name]] == ["coref"]


def test_a_grammar_edit_names_the_rows_that_no_longer_fit(store):
    session = editing.EditSession("inferno", 5, annotation_root=store.root)
    # A hypothetical reading: the shades show, so the verb has no unexpressed subject any more.
    session.model.unit(68).token(68, 1).attach("nsubj", (68, 2))
    plan = session.preview()
    assert plan == session.preview(full=True)
    assert plan.violations == ("coref 68.2:subj: no such position", "coref 68.4:subj: no such position")
    with pytest.raises(ValueError, match="68.2:subj"):
        session.save(plan)
    for coord in ("68.2:subj", "68.4:subj"):
        session.model.set_coref(coord, None)
    plan = session.preview()
    assert not plan.violations and plan.changed == ("dep", "skel", "coref")
    session.save(plan)
    assert not {"68.2:subj", "68.4:subj"} & {r.coord for r in store.read("inferno", 5).model.coref_rows()}


def test_a_row_can_be_corrected(store):
    session = editing.EditSession("inferno", 5, annotation_root=store.root)
    session.model.set_coref("addressee:5:19", "narrator")
    plan = session.preview()
    assert plan.changed == ("coref",) and not plan.violations
    session.save(plan)
    assert Row("addressee:5:19", "guarda", "narrator") in store.read("inferno", 5).model.coref_rows()

    session.model.set_coref("7.1:subj", "9.99")
    assert session.preview().violations == ("coref 7.1:subj: no such target: 9.99",)
    session.model.set_coref("7.1:subj", None)
    assert session.preview().violations == ("coref 7.1:subj: no row",)
    with pytest.raises(KeyError):
        session.model.set_coref("speaker:5:20", "narrator")


def test_accepted_rows_cannot_be_dropped_as_a_whole(store):
    session = editing.EditSession("inferno", 5, annotation_root=store.root)
    session.model = without_coref(session.model)
    assert session.preview().violations


def test_the_subjects_of_infinitives_and_gerunds_are_needed(store, monkeypatch, capsys):
    snapshot = store.read("inferno", 5)
    session = editing.EditSession("inferno", 5, annotation_root=store.root)
    session.model.set_coref("117.2:subj", None)
    assert session.preview().violations == ("coref 117.2:subj: no row",)
    store.write(without_subjects(snapshot.model), expected=snapshot.data)       # a draft gets them last
    assert cli.main(["--annotation-root", str(store.root), "check", "inferno", "-c", "5"]) == 0
    monkeypatch.setattr("dante_corpus._paths.ANNOTATIONS_DIR", store.root)
    assert cli.main(["check", "inferno", "-c", "5"]) == 1
    assert "no subjects of infinitives and gerunds" in capsys.readouterr().err


def test_only_a_draft_may_be_without_coreference(store, monkeypatch, capsys):
    snapshot = store.read("inferno", 5)
    store.write(without_coref(snapshot.model), expected=snapshot.data)
    assert not api.canto("inferno", 5, annotation_root=store.root).has_layer("coref")
    assert api.canto("inferno", 5).has_layer("coref")
    assert cli.main(["--annotation-root", str(store.root), "check", "inferno", "-c", "5"]) == 0
    assert "Coreference: not yet in 1 cantos" in capsys.readouterr().out
    monkeypatch.setattr("dante_corpus._paths.ANNOTATIONS_DIR", store.root)
    assert cli.main(["check", "inferno", "-c", "5"]) == 1
    assert "inferno 5: coref: no rows" in capsys.readouterr().err

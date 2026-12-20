from dataclasses import replace

import pytest

from dante_corpus import _paths, _transaction, analysis, api
from dante_corpus.annotations import AnnotationStore, Conflict


def test_store_path_and_missing_data(tmp_path, monkeypatch):
    monkeypatch.setattr(_paths, "ANNOTATIONS_DIR", tmp_path)
    store = AnnotationStore()
    assert store.path("inferno", 1) == tmp_path / "inferno/01.jsonl"
    assert store.path("inferno", 34).name == "34.jsonl"
    for name, number in [("../inferno", 1), ("inferno", True), ("inferno", 0),
                         ("purgatorio", 34), ("paradiso", 34)]:
        with pytest.raises(ValueError):
            store.path(name, number)
    with pytest.raises(FileNotFoundError):
        store.read("inferno", 1)


def test_snapshot_conflict_and_noop(tmp_path, monkeypatch):
    store = AnnotationStore(tmp_path)
    model = analysis.load("inferno", 1)
    snapshot = store.write(model, expected=None)
    with pytest.raises(Conflict):
        store.write(model, expected=None)
    edited = store.read("inferno", 1)
    token = edited.model.unit(1).token(1, 1)
    token.form = replace(token.form, note="reviewed")
    updated = store.write(edited.model, expected=edited.data)
    assert updated.data != snapshot.data
    with pytest.raises(Conflict):
        store.write(snapshot.model, expected=snapshot.data)
    assert store.read("inferno", 1).data == updated.data
    monkeypatch.setattr(_transaction, "_replace", lambda *_: pytest.fail("Unnecessary rewrite"))
    assert store.write(updated.model, expected=updated.data).data == updated.data


def test_source_change_and_failed_replace(tmp_path, monkeypatch):
    store = AnnotationStore(tmp_path)
    model = analysis.load("paradiso", 20)
    snapshot = store.write(model, expected=None)
    path = store.path("paradiso", 20)
    with monkeypatch.context() as mp:
        mp.setattr(api, "source_canto", lambda *_: replace(model.source, _lines=model.source.lines(1, 3)))
        with pytest.raises(Conflict, match="Source"):
            store.write(model, expected=snapshot.data)
    first = model.unit(1).token(1, 1)
    first.form = replace(first.form, note="pending")

    def fail(*_):
        raise OSError("replacement failed")

    monkeypatch.setattr(_transaction.os, "replace", fail)
    with pytest.raises(OSError, match="replacement failed"):
        store.write(model, expected=snapshot.data)
    assert path.read_bytes() == snapshot.data
    assert list(path.parent.iterdir()) == [path]

"""Integration checks for isolated single-file editing and recovery."""

from dataclasses import replace

import pytest

from dante_corpus import _transaction, analysis, api, editing, hashes
from dante_corpus.annotations import AnnotationStore


def stage(tmp_path, name="paradiso", number=20):
    store = AnnotationStore(tmp_path)
    store.write(analysis.load(name, number), expected=None)
    return store


def swap(session):
    unit = session.model.unit(105)
    unit.token(105, 1).attach("conj", (105, 6))
    unit.token(105, 6).attach("nsubj", (103, 6))


def test_cross_line_preview_and_save(tmp_path, monkeypatch):
    stage(tmp_path)
    baseline = editing.EditSession("paradiso", 20)
    before = baseline.model.source.hashes()
    swap(baseline)
    expected = baseline.preview()

    def no_tsv(*args):
        pytest.fail("Accessed annotation TSV")

    for layer in hashes._ARTIFACT_PATH:
        monkeypatch.setitem(hashes._ARTIFACT_PATH, layer, no_tsv)
    session = editing.EditSession("paradiso", 20, annotation_root=tmp_path)
    swap(session)
    assert session.preview() == session.preview(full=True) == expected
    session.save(expected)
    current = api.canto("paradiso", 20, annotation_root=tmp_path)
    assert session.model.source.hashes() == current.hashes()
    after = current.hashes()
    assert {k for k in before if before[k] != after[k]} == {"dep", "skel"}
    assert current.dep()[105][5].deprel == "nsubj"
    assert not session.preview().changed
    monkeypatch.setattr(_transaction, "_replace", lambda *_: pytest.fail("Redundant write"))
    session.save(session.preview())


def test_jsonl_protected_arguments(tmp_path):
    stage(tmp_path)
    session = editing.EditSession("paradiso", 20, annotation_root=tmp_path)
    swap(session)
    line = next(l for l in session.model.unit(103).lines if l.source.no == 103)
    line.predicates[1], line.predicates[2] = line.predicates[2], line.predicates[1]
    plan = session.preview()
    assert plan.reviews
    with pytest.raises(editing.Conflict):
        session.save(plan)
    session.save(plan, keep=plan.reviews)
    saved = next(l for l in session.model.unit(103).lines if l.source.no == 103)
    assert saved.predicates[0].arg_token == 1


def test_jsonl_clitics_stale_preview_and_concurrency(tmp_path):
    store = stage(tmp_path, "inferno", 1)
    session = editing.EditSession("inferno", 1, annotation_root=tmp_path)
    stale = editing.EditSession("inferno", 1, annotation_root=tmp_path)
    token = session.model.unit(67).token(67, 1)
    token.form = replace(token.form, lemma="rispondere+ti")
    plan = session.preview()
    assert "+67\t1\t1\t1\t+ti" in plan.diff
    original = token.pronoun
    token.set_case(None)
    with pytest.raises(editing.Conflict):
        session.save(plan)
    with pytest.raises(ValueError):
        session.save(session.preview())
    token.pronoun = original
    session.save(plan)
    saved = store.read("inferno", 1).data
    with pytest.raises(editing.Conflict, match="changed since import"):
        stale.save(stale.preview())
    assert store.read("inferno", 1).data == saved


@pytest.mark.parametrize("interrupt", [False, True])
def test_interrupted_jsonl_save(tmp_path, monkeypatch, interrupt):
    store = stage(tmp_path)
    address = ("paradiso", 20)
    path = store.path(*address)
    original = store.read(*address)
    session = editing.EditSession(*address, annotation_root=tmp_path)
    swap(session)
    replace_file = _transaction._replace
    failed = False

    def inject(target, data):
        nonlocal failed
        if failed and interrupt:
            raise OSError("rollback failed")
        replace_file(target, data)
        if target == path and not failed:
            failed = True
            raise OSError("after replacement")

    with monkeypatch.context() as mp:
        mp.setattr(_transaction, "_replace", inject)
        with pytest.raises(OSError):
            session.save(session.preview())
    if interrupt:
        with pytest.raises(editing.Conflict):
            editing.EditSession(*address, annotation_root=tmp_path)
        with pytest.raises(editing.Conflict):
            api.canto(*address, annotation_root=tmp_path)
        changed = path.read_bytes()
        with pytest.raises(editing.Conflict):
            store.write(original.model, expected=changed)
        path.write_bytes(b"external edit")
        with pytest.raises(editing.Conflict):
            editing.recover(*address, annotation_root=tmp_path)
        assert path.read_bytes() == b"external edit"
        path.write_bytes(changed)
        assert editing.recover(*address, annotation_root=tmp_path)
    assert not editing.recover(*address, annotation_root=tmp_path)
    assert store.read(*address).data == original.data

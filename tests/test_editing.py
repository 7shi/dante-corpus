"""Stage 4 integration tests. Every writable artifact lives under tmp_path."""

from dataclasses import replace

import pytest

from dante_corpus import _paths, _transaction, api, editing


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    for name, number in (("inferno", 1), ("paradiso", 20)):
        target = tmp_path / name / f"{number:02d}.jsonl"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((_paths.ANNOTATIONS_DIR / name / target.name).read_bytes())
    monkeypatch.setattr(_paths, "ANNOTATIONS_DIR", tmp_path)
    return tmp_path


def _edit():
    session = editing.EditSession("paradiso", 20)
    unit = session.model.unit(105)
    unit.token(105, 1).attach("conj", (105, 6))
    unit.token(105, 6).attach("nsubj", (103, 6))
    return session


def test_save_cross_line_subject_and_repeat(checkout):
    session = _edit()
    original = session.model.source.hashes()
    plan = session.preview()
    assert plan == session.preview(full=True)
    assert not plan.reviews and not plan.violations
    assert plan.changed == ("dep", "skel")
    assert plan.diff.startswith("--- a/annotations/paradiso/20.jsonl\n+++ b/annotations/paradiso/20.jsonl\n")
    assert '"role":"subj","target":[105,6]' in plan.diff
    assert ".tsv" not in plan.diff
    assert session.model.source.hashes() == original
    session.save(plan)
    new = session.model.source.hashes()
    assert {key for key in new if original[key] != new[key]} == {"dep", "skel"}
    assert session.model.unit(105).token(105, 6).edge.deprel == "nsubj"
    assert not session.preview().diff
    session.save(session.preview())
    assert session.model.source.hashes() == new
    assert not editing.recover("paradiso", 20)


def test_clitic_refresh_and_invalid_case(checkout):
    session = editing.EditSession("inferno", 1)
    token = session.model.unit(67).token(67, 1)
    token.form = replace(token.form, lemma="rispondere+ti")
    plan = session.preview()
    assert plan == session.preview(full=True)
    assert '"text":"+ti"' in plan.diff
    assert not plan.violations
    token.set_case(None)
    with pytest.raises(editing.Conflict):
        session.save(plan)
    invalid = session.preview()
    assert any(v.startswith("case 67") for v in invalid.violations)
    with pytest.raises(ValueError):
        session.save(invalid)


def test_soft_and_hard_violations_block_writes(checkout):
    session = editing.EditSession("inferno", 1)
    before = session.model.source.hashes()
    token = session.model.unit(1).token(1, 2)
    for relation, head, expected in [("attr", (2, 2), "tag"), ("obl", (1, 2), "cycle")]:
        token.attach(relation, head)
        plan = session.preview()
        assert any(f"[{expected}]" in v for v in plan.violations)
        with pytest.raises(ValueError):
            session.save(plan)
    assert before == session.model.source.hashes()


def test_protected_arguments_are_never_overwritten(checkout):
    session = _edit()
    # The stored analysis can name either member of a coordination.
    # Exercise the protection path on a whole predicate, including its obliques.
    line = next(line for line in session.model.unit(103).lines if line.source.no == 103)
    line.predicates[1], line.predicates[2] = line.predicates[2], line.predicates[1]
    plan = session.preview()
    assert [(r.layer, r.line, r.token) for r in plan.reviews] == [("skel", 103, 6)]
    assert not plan.violations
    with pytest.raises(editing.Conflict):
        session.save(plan)
    session.save(plan, keep=plan.reviews)
    assert next(l for l in session.model.unit(103).lines if l.source.no == 103).predicates[0].arg_token == 1


def test_unrelated_concurrent_edit_blocks_save(checkout):
    session = _edit()
    plan = session.preview()
    path = checkout / "paradiso/20.jsonl"
    modified = path.read_bytes() + b"\n"
    path.write_bytes(modified)
    with pytest.raises(editing.Conflict, match="changed since import"):
        session.save(plan)
    assert path.read_bytes() == modified
    assert session.model.source.dep()[105][0].deprel == "nsubj"


@pytest.mark.parametrize("interrupt_rollback", [False, True])
def test_interrupted_save(checkout, monkeypatch, interrupt_rollback):
    session = _edit()
    plan = session.preview()
    before = session.model.source.hashes()
    replace_file = _transaction._replace
    failed = False

    def inject(path, data):
        nonlocal failed
        if not failed and path == checkout / "paradiso/20.jsonl":
            replace_file(path, data)
            failed = True
            raise OSError("write failed")
        if failed and interrupt_rollback:
            raise OSError("rollback failed")
        replace_file(path, data)

    with monkeypatch.context() as patch:
        patch.setattr(_transaction, "_replace", inject)
        with pytest.raises(OSError, match="failed"):
            session.save(plan)
    if interrupt_rollback:
        with pytest.raises(editing.Conflict, match="Unfinished"):
            editing.EditSession("paradiso", 20)
        path = checkout / "paradiso/20.jsonl"
        changed = path.read_bytes()
        path.write_bytes(b"external edit")
        with pytest.raises(editing.Conflict, match="Unexpected contents"):
            editing.recover("paradiso", 20)
        assert path.read_bytes() == b"external edit"
        path.write_bytes(changed)
        assert editing.recover("paradiso", 20)
    assert not editing.recover("paradiso", 20)
    assert before == session.model.source.hashes()

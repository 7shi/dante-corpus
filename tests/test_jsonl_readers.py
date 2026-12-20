from dataclasses import replace

import pytest

from dante_corpus import _paths, analysis, api, case, cli, dep, entity, hashes, morph, np, skel
from dante_corpus.annotations import AnnotationStore
from tools.migration.read_parity import VIEWS, compare, render


@pytest.fixture
def store(tmp_path):
    result = AnnotationStore(tmp_path)
    result.write(analysis.load("paradiso", 20), expected=None)
    return result


def test_cli_and_api_parity(store):
    from tools.migration.migrate import write_new

    root = store.root / "export"
    for layer, data in store.read("paradiso", 20).model.export().items():
        write_new(root / layer / "paradiso/20.tsv", data)
    compare(store.root, "paradiso", 20, root)


def test_jsonl_has_no_tsv_dependency(store, monkeypatch):
    options = ["text", "skel", "paradiso", "20:103-105", "--format", "json"]
    expected = render(options)
    before = api.canto("paradiso", 20)
    views = {name: getattr(before, name)() for name in VIEWS}

    for module in (morph, case, np, dep, skel, entity):
        monkeypatch.setattr(module, "artifact_path", lambda *a, **kw: pytest.fail("TSV read"))
    canto = api.canto("paradiso", 20, annotation_root=store.root)
    assert {name: getattr(canto, name)() for name in VIEWS} == views
    assert render(["--annotation-root", str(store.root), *options]) == expected


def test_snapshot_and_layer_hashes(store):
    address = ("paradiso", 20)
    original = api.canto(*address, annotation_root=store.root)
    previous = original.hashes()
    snapshot = store.read(*address)
    token = snapshot.model.unit(105).token(105, 1)
    token.form = replace(token.form, note="changed in staging")
    store.write(snapshot.model, expected=snapshot.data)
    current = api.canto(*address, annotation_root=store.root)
    assert current.morph()[105][0].note == "changed in staging"
    assert current.morph() != original.morph()
    assert original.hashes() == previous == api.canto(*address).hashes()
    updated = current.hashes()
    assert [k for k in previous if previous[k] != updated[k]] == ["morph"]
    assert hashes.artifact_hash("morph", *address, annotation_root=store.root) == updated["morph"]
    assert hashes.artifact_bytes("morph", *address, annotation_root=store.root) == snapshot.model.export()["morph"]


def test_missing_jsonl_does_not_fall_back(tmp_path, capsys):
    with pytest.raises(FileNotFoundError):
        api.canto("inferno", 1, annotation_root=tmp_path)
    assert cli.main(["--annotation-root", str(tmp_path), "hash", "inferno", "1"]) == 1
    assert "01.jsonl" in capsys.readouterr().err


def test_default_tree_is_authoritative(store, monkeypatch, capsys):
    address = "paradiso", 20
    snapshot = store.read(*address)
    token = snapshot.model.unit(1).token(1, 1)
    token.form = replace(token.form, note="Independent JSONL edit")
    store.write(snapshot.model, expected=snapshot.data)
    assert store.read(*address).model.source.morph()[1][0] == token.form
    monkeypatch.setattr(_paths, "ANNOTATIONS_DIR", store.root)
    assert api.canto(*address).morph()[1][0] == token.form
    assert analysis.load(*address).unit(1).token(1, 1).form == token.form
    assert hashes.canto_hashes(*address) == api.canto(*address).hashes()
    assert cli.main(["check", "paradiso", "-c", "20"]) == 0
    with pytest.raises(FileNotFoundError):
        api.canto("inferno", 1)
    assert cli.main(["check", "inferno", "-c", "1"]) == 1
    assert "01.jsonl" in capsys.readouterr().err
    assert api.ref("inferno 1:1")[0].text.startswith("Nel mezzo")


def test_exchange_helpers_have_no_default_tree():
    from inspect import Parameter, signature

    for module, name in ((morph, "morph"), (case, "case"), (np, "np"),
                         (dep, "dep"), (skel, "skel"), (entity, "entities")):
        for prefix in ("load", "write", "has"):
            helper = getattr(module, f"{prefix}_{name}")
            assert signature(helper).parameters["base_dir"].default is Parameter.empty

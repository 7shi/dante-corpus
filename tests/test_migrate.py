import pytest

from dante_corpus import analysis
from tools.migration import migrate


@pytest.fixture
def snapshot(tmp_path, monkeypatch):
    monkeypatch.setattr(migrate, "addresses", lambda: [("inferno", 1), ("paradiso", 20)])
    baseline = tmp_path / "baseline"
    migrate.export_tsv(baseline)
    folder = tmp_path / "stage"
    result = migrate.convert(folder, baseline)
    assert result["cantos"] == 2 and result["tsvs"] == 12
    return folder, result, baseline


def test_restore_and_repeat(snapshot, tmp_path, monkeypatch):
    folder, result, baseline = snapshot
    repeat = tmp_path / "repeat"
    assert migrate.convert(repeat, baseline) == result
    assert (repeat / "manifest.json").read_bytes() == (folder / "manifest.json").read_bytes()

    def no_tsv_loader(*args):
        pytest.fail("Verifier attempted to reconstruct the model from TSVs")

    monkeypatch.setattr(migrate, "load_tsv", no_tsv_loader)
    target = tmp_path / "restored"
    assert migrate.verify(folder, baseline, export=target) == result
    for name, number in migrate.addresses():
        for layer in migrate.LAYERS:
            path = target / layer / name / f"{number:02d}.tsv"
            assert path.read_bytes() == (baseline / layer / name / f"{number:02d}.tsv").read_bytes()
    with pytest.raises(FileExistsError):
        migrate.verify(folder, baseline, export=target)
    with pytest.raises(FileExistsError):
        migrate.convert(folder, baseline)


def test_reject_changed_annotation(snapshot):
    folder, _, baseline = snapshot
    path = folder / "annotations/inferno/01.jsonl"
    data = path.read_bytes()
    path.write_bytes(data.replace(b'"lemma":"in+il"', b'"lemma":"other"', 1))
    with pytest.raises(ValueError, match="mismatch.*morph"):
        migrate.verify(folder, baseline)
    path.write_bytes(data[:-10])
    with pytest.raises(ValueError, match="inferno/01"):
        migrate.verify(folder, baseline)


def test_reject_wrong_manifest_and_incomplete_tree(snapshot):
    folder, _, baseline = snapshot
    (folder / "manifest.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="manifest"):
        migrate.verify(folder, baseline)
    (folder / "annotations/inferno/01.jsonl").rename(folder / "annotations/inferno/99.jsonl")
    with pytest.raises(ValueError, match="Unexpected file set"):
        migrate.verify(folder, baseline)


def test_export_current_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(migrate, "addresses", lambda: [("inferno", 1)])
    monkeypatch.setattr(migrate, "load_tsv", lambda *_: pytest.fail("Legacy read"))
    target = tmp_path / "exports"
    assert migrate.export_tsv(target)["tsvs"] == 6
    for layer, data in analysis.load("inferno", 1).export().items():
        assert (target / layer / "inferno/01.tsv").read_bytes() == data
    with pytest.raises(FileExistsError):
        migrate.export_tsv(target)

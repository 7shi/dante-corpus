from dataclasses import replace

import pytest

from dante_corpus import analysis, storage


def test_candidate_recovers_layers_without_annotation_files(monkeypatch):
    model = analysis.load("paradiso", 20)
    data = storage.encode(model)
    expected = model.export()

    def unexpected(*args, **kwargs):
        pytest.fail("Reading the TSVs would invalidate the test")

    monkeypatch.setattr(analysis, "load", unexpected)
    monkeypatch.setattr(storage.hashes, "artifact_bytes", unexpected)
    decoded = storage.decode(model.source, data)
    del expected["coref"]           # canto-v1 was an experiment with the six layers of its time
    assert {k: v for k, v in decoded.export().items() if k != "coref"} == expected
    assert decoded.unit(105).derive() == model.unit(105).derive()
    assert storage.encode(decoded) == data


def test_candidate_rejects_misalignment():
    model = analysis.load("inferno", 1)
    data = storage.encode(model)
    with pytest.raises(ValueError, match="source"):
        storage.decode(replace(model.source, number=2), data)
    with pytest.raises(ValueError):
        storage.decode(model.source, data.rsplit(b"\n", 2)[0])
    with pytest.raises(ValueError, match="Unexpected word"):
        storage.decode(model.source, data.replace(b'"Nel"', b'"Del"', 1))
    token = model.unit(1).token(1, 1)
    token.edge = replace(token.edge, token=2)
    with pytest.raises(ValueError, match="Misaligned"):
        storage.encode(model)


def test_change_counts_only_replaced_files_and_modified_lines():
    before = {"a": b"abc\nx\n", "b": b"same\n"}
    after = dict(before, a=b"abc\nyy\n")
    assert storage._change(before, after) == dict(files=1, replacement_bytes=7,
                                                  diff_lines=2, diff_bytes=5)

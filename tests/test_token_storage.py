import json
from dataclasses import replace

import pytest

from dante_corpus import analysis, storage, token_storage
from experiments import token_benchmark


def test_token_round_trip_preserves_empty_and_nonempty_arguments():
    model = analysis.load("inferno", 27)
    raw = token_storage.encode(model)
    records = [json.loads(line) for line in raw.splitlines()]
    assert len(records) == sum(len(line.tokens) for line in model.source.lines())
    row = next(r for r in records if (r["line"], r["token"]) == (118, 2))
    assert row["predicate"] == [{"role": "", "target": [0, 0]},
                                {"role": "subj", "target": [118, 6]}]
    restored = token_storage.decode(model.source, raw)
    assert restored.export() == model.export()


def test_ownership_and_source_binding():
    model = analysis.load("inferno", 1)
    raw = token_storage.encode(model)
    rows = raw.splitlines(True)
    mention = next(r for r in map(json.loads, rows) if (r["line"], r["token"]) == (17, 6))
    assert mention["entities"][0]["end"] == [18, 7]
    restored = token_storage.decode(model.source, raw)
    assert restored.mentions_at(18) == model.mentions_at(18)
    assert restored.export() == model.export()
    with pytest.raises(ValueError):
        token_storage.decode(replace(model.source, number=2), raw)
    for bad in [b"".join(rows[:-1]), raw + rows[-1], rows[1] + rows[0] + b"".join(rows[2:]),
                raw.replace(b'"Nel"', b'"Del"', 1), raw.replace(b'"dep"', b'"bad"', 1)]:
        with pytest.raises(ValueError):
            token_storage.decode(model.source, bad)


def test_order_and_case_survive_multiple_owners():
    model = analysis.load("paradiso", 20)
    line = next(line for line in model.unit(105).lines if line.source.no == 105)
    line.spans.reverse()
    data = token_storage.encode(model)
    row = next(json.loads(raw) for raw in data.splitlines() if raw.startswith(b'{"line":105,"token":1,'))
    assert row["case"] == ["nominative"]
    assert row["dep"] == {"head": [103, 6], "rel": "nsubj"}
    assert len(row["np"]) == 3
    assert token_storage.decode(model.source, data).export() == model.export()
    row["np"][0]["order"] = row["np"][1]["order"]
    with pytest.raises(ValueError):
        token_storage.decode(model.source, b"".join(
            (storage._json(row) + "\n").encode() if raw.startswith(b'{"line":105,"token":1,')
            else raw for raw in data.splitlines(True)))


def test_historical_edit_propagates_across_verses():
    result = token_benchmark.replay()
    assert result["replayed"]
    assert result["tsv"]["change"]["files"] == 5
    assert result["token"]["change"]["files"] == 1

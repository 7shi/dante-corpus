import json

from experiments.petrarch import benchmark, evaluate


def test_petrarch_reports():
    for name, run in [("results.json", evaluate.evaluate), ("results02.json", benchmark.benchmark)]:
        expected = (evaluate.ROOT / name).read_text(encoding="utf-8")
        assert json.dumps(run(), indent=2, ensure_ascii=False, sort_keys=True) + "\n" == expected


def test_neighbor_can_conflict_and_propose_an_extra_feature():
    target = dict.fromkeys(benchmark.italian.FEATURES, "")
    target.update(lemma="e", pos="conjunction")
    proposal = dict(preferred=target | {"number": "sg."}, basis="neighbor",
                    options=[dict(features=target)], word="e")
    pairs = [("1.1", proposal, target)]
    assert benchmark.score(pairs, False)["actions"] == {"select": 1}
    result = benchmark.score(pairs, True)
    assert result["actions"] == {"correct": 1}
    assert result["fields"]["number"] == dict(eligible=0, covered=0, proposed=1, matched=0)
    assert result["fields"]["lemma"]["matched"] == 1

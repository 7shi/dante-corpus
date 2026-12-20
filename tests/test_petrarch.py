import csv
import json
from pathlib import Path

import pytest

from dante_corpus import italian
from dante_corpus.harness import RunConfig, StubGenerate
from experiments.petrarch import benchmark, evaluate, timing_study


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


class _MiniRules:
    """Fast offline stand-in for `transfer.train()` in unit tests."""

    def draft(self, source: str):
        lines = []
        for lno, text in enumerate(source.splitlines(), start=1):
            words = [w.strip(".,;:") for w in text.split() if w.strip(".,;:")]
            tokens = []
            for tno, w in enumerate(words, start=1):
                if w == "e":
                    feat = dict(lemma="e", pos="conjunction", gender="", number="", person="", tense="", mood="")
                    tokens.append(dict(token=tno, word=w, basis="unique", preferred=feat, options=[dict(features=feat)]))
                else:
                    feat = dict(lemma=w.lower(), pos="noun", gender="m.", number="sg.", person="", tense="", mood="")
                    tokens.append(dict(token=tno, word=w, basis="neighbor", preferred=feat, options=[dict(features=feat)]))
            lines.append(dict(line=lno, text=text, tokens=tokens))
        return lines


def _rows_json(rows: list[dict]) -> str:
    return json.dumps(rows, ensure_ascii=False)


def test_timing_study_retry_resume_and_blind_adjudication(tmp_path: Path):
    p1 = tmp_path / "rvf03.txt"
    p1.write_text("amor e foco\n", encoding="utf-8")
    out = tmp_path / "out"

    base_rows = [
        {"line": 1, "token": 1, "word": "amor", "lemma": "amore", "pos": "noun",
         "gender": "m.", "number": "sg.", "person": "", "tense": "", "mood": "", "note": "apocope"},
        {"line": 1, "token": 2, "word": "e", "lemma": "e", "pos": "conjunction",
         "gender": "", "number": "", "person": "", "tense": "", "mood": "", "note": ""},
        {"line": 1, "token": 3, "word": "foco,", "lemma": "fuoco", "pos": "noun",
         "gender": "m.", "number": "sg.", "person": "", "tense": "", "mood": "", "note": ""},
    ]
    alt_rows = [
        dict(base_rows[0], pos="proper noun"),
        base_rows[1],
        base_rows[2],
    ]

    # Trial 1 (`unique`): turn 1 malformed -> self-correction retry -> turn 2 succeeds.
    # Trial 2 (`combined`): turn 1 succeeds with a disagreement on token 1.1 (`amor`).
    stub = StubGenerate(["not json", _rows_json(base_rows), _rows_json(alt_rows)])
    cfg = RunConfig(model="stub:test", max_turns=2, use_statusline=False)
    report = timing_study.run(
        cfg, [p1], out, generate=stub, rules=_MiniRules(),
        input_rate_per_1m=1.0, output_rate_per_1m=2.0,
    )
    assert report is not None
    assert len(stub.calls) == 3
    # Neither policy name leaks into the user payload.
    for call in stub.calls:
        user_msg = call[-1]["content"]
        assert '"unique"' not in user_msg and '"combined"' not in user_msg

    # Second run resumes from saved artifacts with zero model calls.
    stub2 = StubGenerate([])
    timing_study.run(cfg, [p1], out, generate=stub2, rules=_MiniRules())
    assert stub2.calls == []

    # Blind adjudication sheet lists only the single disagreement (`1.1 amor`) without policy labels.
    sheet_path = Path(report["adjudication_sheet"])
    report_path = sheet_path.with_suffix(".json")
    with sheet_path.open(encoding="utf-8", newline="") as stream:
        sheet_rows = list(csv.DictReader(stream, delimiter="\t"))
    assert len(sheet_rows) == 1
    row = sheet_rows[0]
    assert (row["passage"], row["key"], row["word"]) == ("rvf03", "1.1", "amor")
    assert "unique" not in row["option_a"] and "combined" not in row["option_a"]

    # Choose whichever blind option corresponds to `proper noun` (i.e. `combined`).
    chosen = "a" if json.loads(row["option_a"])["pos"] == "proper noun" else "b"
    row["chosen"] = chosen
    row["adjudication_seconds"] = "12"
    with sheet_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row.keys()), delimiter="\t")
        writer.writeheader()
        writer.writerow(row)

    scored = timing_study.adjudicate(report_path, input_rate_per_1m=1.0, output_rate_per_1m=2.0)
    assert scored["adjudicated_items"] == 1
    assert scored["adjudication_seconds"] == 12
    assert scored["summary"]["combined"]["matched_tokens"] == 3
    assert scored["summary"]["combined"]["agreement"] == 1.0
    assert scored["summary"]["combined"]["corrections"] == 0
    assert scored["summary"]["unique"]["matched_tokens"] == 2
    assert scored["summary"]["unique"]["corrections"] == 1
    assert scored["summary"]["unique"]["corrections_per_1k_tokens"] == round(1000.0 / 3, 2)

    # Tampering with an exported option must be rejected.
    row["option_a"] = "{}"
    with sheet_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row.keys()), delimiter="\t")
        writer.writeheader()
        writer.writerow(row)
    with pytest.raises(ValueError, match="modified after export"):
        timing_study.adjudicate(report_path)

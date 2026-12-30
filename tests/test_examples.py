"""The examples through the real harness, without a model."""
import io
import json

import dante_corpus as dc
from dante_corpus.harness import CorpusRunner, RunConfig, StubGenerate
from examples.scenes.common import names
from examples.scenes.digest import Digest
from examples.scenes.titles import Titles

SCENES = len(dc.canto("inferno", 2).scenes())
TITLES = "title_en: A\n**title_ja:** B\nsummary_en: C: d\nsummary_ja: E"


def ask(adapter, directory, replies):
    stub = StubGenerate(replies)
    config = RunConfig(model="stub:test", max_turns=2, use_statusline=False)
    report = CorpusRunner().run([("inferno", 2)], adapter=adapter("x", directory, "stub:test"), config=config, generate=stub, stream=io.StringIO())
    return report, stub.calls


def test_titles_are_kept_by_scene_and_not_asked_again(tmp_path):
    report, calls = ask(Titles, tmp_path, [TITLES] * SCENES)
    assert report.gate_passed and len(calls) == SCENES == 2
    rows = json.loads((tmp_path / "inferno/02.json").read_text())
    assert [r["lines"] for r in rows] == [[1, 140], [141, 142]] and rows[0]["summary_en"] == "C: d"
    assert "## 1–140" in (tmp_path / "inferno/02.md").read_text()
    assert ask(Titles, tmp_path, [])[1] == []


def test_a_name_in_other_letters_is_sent_back(tmp_path):
    report, calls = ask(Titles, tmp_path, [TITLES.replace("A", "Dante").replace("B", "ダンテ"), TITLES.replace("A", "Dante").replace("B", "Dante"), TITLES])
    assert report.gate_passed and len(calls) == 3 and "`title_ja:`" in calls[1][-1]["content"]


def test_a_name_from_elsewhere_and_a_missing_line_are_sent_back(tmp_path):
    good = "en: [Virgilio] speaks.\nja: [Virgilio]が語る。"
    report, calls = ask(Digest, tmp_path, [good.replace("[Virgilio] speaks", "[Ulisse] speaks"), good, "en: [Dante] goes.", good])
    assert report.gate_passed and len(calls) == 4
    assert "[Ulisse]" in calls[1][-1]["content"] and "`ja:`" in calls[3][-1]["content"]


def test_the_names_of_a_scene():
    scene = next(s for s in dc.canto("inferno", 8).scenes() if s.first == 31)
    found = names(scene)
    assert {"Dante", "Virgilio", "Filippo Argenti", "Stige", "Bella degli Abati"} <= set(found)
    assert not any("«" in n or "company" in n for n in found)

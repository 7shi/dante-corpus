"""The rows of the coreference layer: drafting from answers, reading, and checks."""
from __future__ import annotations

from dataclasses import replace

import pytest

import dante_corpus as dc
from dante_corpus.coref.frame import parse_mention
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.layer import Figures, Places, Row, check, frame_of
from dante_corpus.coref.rows import FIELDS
from dante_corpus.coref.tables import guide, noun_kinds
from experiments.coref.answer_key import AnswerKey
from experiments.coref.drafting import draft
from experiments.coref.questions import Questions, Reply
from experiments.coref.scoring import Scorer, key_reply
from tools.migration.tsv import load_coref


@pytest.fixture(scope="module")
def five():
    """Inferno 5 as the answer key would have it."""
    questions, scorer = Questions(CantoIndex("inferno", 5)), Scorer(AnswerKey("inferno", 5))
    for q in questions.ask():
        questions.answer(q, key_reply(q, scorer))
    return draft(questions), frame_of("inferno", 5)


def node_of(coord):
    return parse_mention(coord) if coord[0].isdigit() else coord


def changed(rows, coord, **values):
    return [replace(r, **values) if r.coord == coord else r for r in rows]


def test_draft_has_every_position_and_no_error(five):
    rows, frame = five
    assert check(rows, frame)[0] == []
    assert {str(n) for n in Places(frame).required} <= {r.coord for r in rows}


def test_targets(five):
    rows, frame = five
    at = {r.coord: r for r in rows}
    figures = Figures(rows, frame)
    assert at["7.1:subj"].target == "narrator"
    assert at["speaker:5:88"].target == "one:74.4"              # one of the two souls
    assert at["speaker:5:88"].name == "Francesca da Rimini"
    assert at["19.7"].target == "addressee:5:19"                # tu
    assert figures.describe("21.3") == "Virgilio"               # 'l duca mio, a name the verse does not give
    assert figures.describe("speaker:5:21") == "Virgilio"
    assert at["77.4"].targets == ("speaker:5:76", "addressee:5:76")


def test_nothing_answered():
    questions = Questions(CantoIndex("inferno", 1))
    list(questions.ask())
    rows, frame = draft(questions), frame_of("inferno", 1)
    assert check(rows, frame)[0] == []
    assert any(r.target == "(unknown)" for r in rows)


def test_a_word_known_to_be_dante_points_to_the_narrator():
    """*O Tosco*: an answer names him, and the row says it as the others do."""
    questions = Questions(CantoIndex("inferno", 10))
    for q in questions.ask():
        if q.id == "who:22.2":
            questions.answer(q, Reply("Dante", 25))
    at = {r.coord: r for r in draft(questions)}
    assert (at["22.2"].target, at["22.2"].name) == ("narrator", "")
    assert at["25.4"].target == "addressee:10:22"


def test_errors(five):
    rows, frame = five

    def errors(changed_rows):
        return " | ".join(check(changed_rows, frame)[0])

    assert "19.7: no row" in errors([r for r in rows if r.coord != "19.7"])
    assert "117.2:subj: no such position" not in errors([*rows, Row("117.2:subj", "lagrimar", "narrator")])
    assert "124.4:subj: no row" in errors([*rows, Row("117.2:subj", "lagrimar", "narrator")])     # all of them or none
    assert "more than one row" in errors([*rows, rows[0]])
    assert "no such position" in errors([*rows, Row("999.1", "x", "(self)")])
    assert "the word there is" in errors(changed(rows, "19.7", word="lui"))
    assert "no such target" in errors(changed(rows, "19.7", target="999.1"))
    assert "write (self)" in errors(changed(rows, "19.7", target="19.7"))
    assert "must stand alone" in errors(changed(rows, "19.7", target="narrator (anyone)"))
    assert "a name belongs to" in errors(changed(rows, "19.7", name="Dante"))
    assert "a circle" in errors(changed(changed(rows, "33.4", target="34.2:subj"), "34.2:subj", target="33.4"))
    assert "reading order" in errors([*rows[1:], rows[0]])


def test_two_names_in_one_group(five):
    rows, frame = five
    joined = changed(rows, "50.5", target="(self)", name="Beatrice")
    joined = changed(joined, "21.3", target="50.5", name="")
    assert check(joined, frame)[0] == []                        # the name moves with the row
    # *Dido* (85) has a name of its own in `entity`.
    place = next(m for m in frame.phrases if m.line == 85 and frame.canto.line(85).tokens[m.token - 1] == "Dido")
    places = Places(frame)
    joined.append(Row(str(place), "Dido", "50.5"))
    joined.sort(key=lambda r: places.order(node_of(r.coord)))
    assert any("two names, Beatrice and Didone" in e for e in check(joined, frame)[0])


def test_what_should_be_read(five):
    rows, frame = five
    notes = " | ".join(check(changed(rows, "speaker:5:88", name="Francesca"), frame, {"Francesca da Rimini"})[1])
    assert "the name Francesca is not used elsewhere" in notes
    notes = " | ".join(check(changed(rows, "19.7", target="(unknown)"), frame)[1])
    assert "19.7 tu: not known" in notes


def test_importing_a_table(five, tmp_path):
    rows, _ = five
    (tmp_path / "05.tsv").write_text("".join("\t".join(x) + "\n" for x in (
        FIELDS, *((r.coord, r.word, r.target, r.name) for r in rows))), encoding="utf-8")
    assert load_coref(tmp_path / "05.tsv") == rows
    (tmp_path / "06.tsv").write_text("coord\tword\n1.1\tx\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_coref(tmp_path / "06.tsv")


@pytest.mark.parametrize("canticle,number", [(c, n) for c in dc.canticles() for n in dc.cantos(c)])
def test_accepted_rows_have_no_errors(canticle, number):
    assert check(dc.canto(canticle, number).coref(), frame_of(canticle, number))[0] == []


def test_stored_figures_agree_with_the_key():
    """Francesca, Paolo and the guide in Inferno 5; the two wasters in 13."""
    five = Figures(dc.canto("inferno", 5).coref(), frame_of("inferno", 5))
    assert five.describe("speaker:5:88") == "Francesca da Rimini"
    assert five.describe("104.4") == "Paolo Malatesta"
    assert five.describe("111.4") == "Virgilio"
    thirteen = Figures(dc.canto("inferno", 13).coref(), frame_of("inferno", 13))
    assert thirteen.describe("75.3") == "Federico II"
    assert thirteen.describe("speaker:13:118") == "Lano"
    assert thirteen.describe("128.2") == "Iacopo da Santo Andrea"
    assert thirteen.describe("speaker:13:139") == "«cespuglio che piangea» (131)"


def test_the_two_souls_of_inferno_ten():
    ten = Figures(dc.canto("inferno", 10).coref(), frame_of("inferno", 10))
    assert ten.describe("speaker:10:22") == ten.describe("speaker:10:118") == "Farinata degli Uberti"
    assert ten.describe("speaker:10:58") == ten.describe("113.2") == "Cavalcante Cavalcanti"
    assert ten.describe("25.4") == "narrator"


def test_possessives_say_whose():
    """*sua figlia* points to the father, and no agreement is asked for. A draft has all of these rows or none."""
    frame, rows = frame_of("purgatorio", 16), list(dc.canto("purgatorio", 16).coref())
    assert next(r.target for r in rows if r.coord == "140.6") == "138.5"        # sua figlia, del buon Gherardo
    errors, notes = check(rows, frame)
    assert errors == [] and not [n for n in notes if n.startswith("140.6")]
    assert check([r for r in rows if r.coord != "140.6"], frame)[0] == ["140.6: no row"]
    whose = {str(n) for n in Places(frame).possessives}
    assert check([r for r in rows if r.coord not in whose], frame)[0] == []
    assert str(dc.canto("inferno", 4).referent("56.3")) == "Adamo"


def test_tables():
    assert set(noun_kinds().values()) == {"person", "creature", "either"}
    assert [guide(*x) for x in (("inferno", 1), ("purgatorio", 30), ("purgatorio", 31), ("paradiso", 1),
                                ("paradiso", 32))] == [
        "Virgilio", "Virgilio", "Beatrice", "Beatrice", "Bernardo di Chiaravalle"]

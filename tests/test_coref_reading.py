"""Who is meant, who speaks and to whom, read through the API and the command line."""

import json

import pytest

import dante_corpus as dc
from dante_corpus import analysis, api, cli
from dante_corpus.annotations import AnnotationStore


@pytest.fixture(scope="module")
def cantos():
    return {n: dc.canto("inferno", n) for n in (1, 5, 13)}


def said(canto, quote):
    speaker, addressee = canto.parties(quote)
    return str(speaker), str(addressee)


@pytest.mark.parametrize("number,quote,speaker,addressee", [
    (1, "1:65", "Dante", "Virgilio"), (1, "1:67", "Virgilio", "Dante"), (1, "1:130", "Dante", "Virgilio"),
    (5, "5:16", "Minosse", "Dante"), (5, "5:21", "Virgilio", "Minosse"),
    (5, "5:80", "Dante", "Francesca da Rimini + Paolo Malatesta"), (5, "5:88", "Francesca da Rimini", "Dante"),
    (13, "13:33", "Pier della Vigna", "Dante"), (13, "13:55", "Pier della Vigna", "Virgilio"),
    (13, "13:120", "Iacopo da Santo Andrea", "Lano"),
    (13, "13:139", "«cespuglio che piangea» (131)", "Dante and his company")])
def test_speakers_and_addressees(cantos, number, quote, speaker, addressee):
    assert said(cantos[number], quote) == (speaker, addressee)


@pytest.mark.parametrize("number,position,who", [
    (1, "89.1:subj", "Virgilio"),                           # aiutami
    (5, "21.3", "Virgilio"),                                # 'l duca mio
    (5, "104.4", "Paolo Malatesta"), (5, "106.3", "Francesca da Rimini + Paolo Malatesta"),
    (5, "7.1:subj", "Dante"), (5, "109.5", "Francesca da Rimini + Paolo Malatesta"), (5, "139.5", "Francesca da Rimini"),
    (13, "75.3", "Federico II"), (13, "139.4", "Dante and his company")])
def test_positions(cantos, number, position, who):
    canto = cantos[number]
    assert str(canto.referent(position)) == who
    line, token = map(int, position.partition(":")[0].split("."))
    part = position.partition(":")[2]
    assert canto.referent((line, token, part)) == canto.referent(dc.Mention(line, token, part))


def test_every_position_is_read(cantos):
    for canto in cantos.values():
        figures = {f.id: f for f in canto.figures()}
        for row in canto.coref():
            referent = canto.referent(row.coord)
            assert bool(referent.figures) != bool(referent.status), row
            kind, _, quote = row.coord.partition(":")
            for figure in referent.figures:
                assert figures[figure.id] is figure
                assert (quote in figure.speaks if kind == "speaker" else quote in figure.addressed if kind == "addressee"
                        else row.coord in map(str, figure.mentions)), (row, figure.id)


def test_figures(cantos):
    five = cantos[5]
    francesca = five.figure("Francesca da Rimini")
    assert francesca.speaks == ("5:88", "5:121") and francesca.addressed == ("5:80", "5:116")
    assert dc.Mention(106, 3) in francesca.mentions and dc.Mention(106, 3) in five.figure("Paolo Malatesta").mentions
    assert five.figure("Dante") is five.figure("narrator")
    assert list(francesca.mentions) == sorted(francesca.mentions)
    assert "Virgilio" in {f.name for f in five.figures()}      # the verse does not name him
    with pytest.raises(KeyError):
        five.figure("Beatrice")
    bush = cantos[13].figure("131.4")
    assert not bush.name and "13:139" in bush.speaks


def test_words_without_a_row(cantos):
    five = cantos[5]
    words = {(line.no, i): w for line in five.lines() for i, w in enumerate(line.tokens, 1)}
    at = {w: p for p, w in reversed(list(words.items()))}
    relative = next(s for s in five.case_slots() if s.is_relative and s.antecedent)
    assert five.referent((relative.line, relative.token)) == five.referent(relative.antecedent)
    assert five.referent(at["orribilmente"]) is None
    assert str(five.referent(at["Minòs"])) == "Minosse"
    assert five.referent("1.2:0") is None
    for bad, error in (((999, 1), ValueError), ((1, 99), IndexError), ((1, 0), IndexError), ("speaker:5:20", KeyError)):
        with pytest.raises(error):
            five.referent(bad)


def test_arguments(cantos):
    five = cantos[5]

    def of(skel_id):
        predicate = next(t for t in five.skel() if t.skel_id == skel_id)
        return {arg.role: who and str(who) for arg, who in five.arguments(predicate)}

    assert of("106.1") == {"subj": "Amore", "obj": "Francesca da Rimini + Paolo Malatesta", "obl:a": "«una morte» (106)"}
    assert of("105.1")["subj"] == "Dante"                                       # left out by the verb
    assert of("107.2")["subj"] == of("107.1")["obj"] == "Gianciotto Malatesta"      # chi
    assert of("111.1")["ccomp"] is None                                         # a clause is nobody
    for canto in cantos.values():
        for predicate in canto.skel():
            assert [arg for arg, _ in canto.arguments(predicate)] == list(predicate.args)


def test_a_pronoun_fused_into_its_verb(cantos):
    """*mostrommi*: the shades are shown to Dante, by Virgil."""
    predicate = next(t for t in cantos[5].skel() if (t.line, t.token) == (68, 2))
    assert {a.role: str(w) for a, w in cantos[5].arguments(predicate) if a.role in ("subj", "iobj")} == {
        "subj": "Virgilio", "iobj": "Dante"}


def test_nobody_in_particular():
    canto = dc.canto("inferno", 1)
    states = {canto.referent(r.coord).status: canto.referent(r.coord) for r in canto.coref()}
    assert states["clause"].figures == () and str(states["clause"]) == "(clause)"


def test_a_voice_that_no_word_names():
    canto = dc.canto("purgatorio", 13)
    assert str(canto.parties("13:32").speaker) == "the voice of 13:32"
    assert "one of Agnel, Buoso, Puccio Sciancato" in str(dc.canto("inferno", 25).parties("25:43").addressee)


def test_a_draft_without_coreference(tmp_path):
    store = AnnotationStore(tmp_path)
    store.write(analysis.load("inferno", 5).without_coref(), expected=None)
    with pytest.raises(ValueError, match="no coreference yet"):
        api.canto("inferno", 5, annotation_root=tmp_path).figures()
    assert cli.main(["--annotation-root", str(tmp_path), "text", "figures", "inferno", "5"]) == 1


def test_commands(capsys):
    def out(*args):
        assert cli.main(["text", *args]) == 0
        return capsys.readouterr().out

    assert "    104.4            costui         Paolo Malatesta\n" in out("coref", "inferno", "5:104")
    assert out("speech", "inferno", "5:88-90") == "5:88  88-107  Francesca da Rimini -> Dante\n"
    assert out("figures", "inferno", "5:104", "--name", "Paolo Malatesta") == "Paolo Malatesta\n    mentions   104.4\n"
    assert "obj      [noi] (106.2) = Francesca da Rimini + Paolo Malatesta" in out("skel", "inferno", "5:106", "--figures")
    assert "=" not in out("skel", "inferno", "5:106")
    rows = json.loads(out("coref", "inferno", "5:104", "--format", "json"))[0]["rows"]
    assert rows[1]["referent"] == {"figures": [{"id": "Paolo Malatesta", "label": "Paolo Malatesta"}]}
    data = json.loads(out("skel", "inferno", "5:106", "--figures", "--format", "json"))
    assert [len(a["referent"]["figures"]) for a in data[0]["args"]] == [1, 2, 1]
    assert json.loads(out("speech", "inferno", "5:88", "--format", "json"))[0]["speaker"]["figures"][0]["id"] == "Francesca da Rimini"
    assert json.loads(out("figures", "inferno", "5:88-90", "--format", "json"))
    assert cli.main(["text", "figures", "inferno", "5", "--name", "Beatrice"]) == 1

import importlib.util
import json
from collections import defaultdict
from pathlib import Path

import pytest

from dante_corpus.cli import main
from dante_corpus.declension import (
    CLOSED, Analyzer, analyze, attested_lemmas, decided, noun_genders, paradigm, select, word_class)

ROOT = Path(__file__).resolve().parents[1]


def forms(lemma, pos, gender="", number="", modern=True, degree=""):
    return {form for r, form in select(lemma, pos, gender=gender or None, number=number or None, degree=degree)
            if not (modern and r.marks)}


@pytest.mark.parametrize("lemma, gender, singular, plural, old", [
    ("lupo", "m.", "lupo", "lupi", set()),
    ("bosco", "m.", "bosco", "boschi", set()),
    ("amico", "m.", "amico", "amici", {"amichi"}),
    ("figlio", "m.", "figlio", "figli", {"figlii"}),
    ("selva", "f.", "selva", "selve", set()),
    ("piaga", "f.", "piaga", "piaghe", {"piage"}),
    ("faccia", "f.", "faccia", "facce", {"faccie"}),
    ("poeta", "m.", "poeta", "poeti", set()),
    ("eresiarca", "m.", "eresiarca", "eresiarchi", {"eresiarche"}),
    ("gente", "f.", "gente", "genti", {"gente"}),
    ("animale", "m.", "animale", "animali", {"animai"}),
    ("raggio", "m.", "raggio", "raggi", {"rai"}),
    ("città", "f.", "città", "città", {"cittadi", "cittati"}),
])
def test_noun_classes(lemma, gender, singular, plural, old):
    assert forms(lemma, "noun", gender, "sg.") == {singular}
    assert forms(lemma, "noun", gender, "pl.") == {plural}
    assert old <= forms(lemma, "noun", gender, "pl.", modern=False)


def test_nouns_that_change_gender_in_the_plural():
    assert forms("braccio", "noun", "f.", "pl.") == {"braccia"}
    assert not forms("braccio", "noun", "f.", "sg.")
    assert "ramora" in forms("ramo", "noun", "f.", "pl.", modern=False)


def test_noun_gender_comes_from_the_ending_or_a_list():
    assert [noun_genders(x) for x in ("selva", "virtù", "poeta", "mano", "fiume", "fonte")] == list("ffmfm") + ["mf"]


def test_a_variant_may_have_a_gender_of_its_own():
    assert "orecchia" in forms("orecchio", "noun", "f.", "sg.", modern=False)
    assert "orecchia" not in forms("orecchio", "noun", "m.", modern=False)


@pytest.mark.parametrize("lemma, expected", [
    ("altissimo", ("alto", "superlative")), ("velocissime", ("veloce", "superlative")),
    ("ricchissime", ("ricco", "superlative")), ("maggior", ("maggiore", "comparative")),
    ("novissimo", ("novissimo", "")),
])
def test_degree_belongs_to_the_adjective(lemma, expected):
    assert expected in {(r.lemma, r.degree) for r in analyze(lemma) if r.pos == "adjective"}


def test_adjectives():
    assert forms("alto", "adjective") == {"alto", "alta", "alti", "alte"}
    assert forms("forte", "adjective") == {"forte", "forti"}
    assert "triste" in forms("triste", "adjective", "f.", "pl.", modern=False)
    assert "triste" not in forms("triste", "adjective", "m.", "pl.", modern=False)
    assert forms("bello", "adjective", "m.", "sg.") == {"bello", "bel", "bell'"}


def test_contractions_may_have_several_readings():
    assert {(r.lemma, r.pos) for r in analyze("nel")} == {
        ("in+il", "preposition+article"), ("ne+lo", "pronoun+pronoun")}
    assert [(r.lemma, r.features) for r in analyze("meco")] == [("me+con", ("", "sg.", "1"))]


def test_stored_tags_map_to_their_class():
    assert word_class("relative pronoun") == "pronoun" and word_class("proper noun") == "noun"
    assert paradigm("quale", "relative pronoun") == paradigm("quale", "pronoun")
    with pytest.raises(ValueError):
        select("cantare", "verb")


@pytest.mark.parametrize("lemma, pos", [("bello", "adjective"), ("braccio", "noun"), ("quello", "pronoun")])
def test_both_directions_agree(lemma, pos):
    analyzer = Analyzer([(lemma, pos)])
    for form, readings in paradigm(lemma, pos).items():
        assert set(readings) <= set(analyzer.analyze(form))


def test_only_what_the_form_decides_is_filled():
    empty = {"gender": "", "number": "", "person": ""}
    assert decided("mille", "mille", "numeral", empty) == {"number": "pl."}
    assert decided("lui", "lui", "pronoun", empty | {"number": "sg."}) == {"gender": "m.", "person": "3"}
    assert decided("forte", "forte", "adjective", empty) == {}      # sg., or f. pl. in -e
    assert decided("vi", "vi", "pronoun", empty) == {}
    assert decided("cantare", "cantare", "verb", empty) == {}


def test_commands(capsys):
    assert main(["nominal", "forms", "braccio", "--number", "pl", "--gender", "f"]) == 0
    assert capsys.readouterr().out.split("\t")[:4] == ["braccia", "braccio", "noun", "f. pl."]
    assert main(["nominal", "analyze", "altissima", "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out) == [
        {"form": "altissima", "lemma": "alto", "pos": "adjective", "gender": "f.", "number": "sg.",
         "degree": "superlative", "marks": []}]
    assert main(["nominal", "analyze", "zzz"]) == 1


@pytest.fixture(scope="module")
def corpus():
    spec = importlib.util.spec_from_file_location("check_nominals", ROOT / "tools/morph/check_nominals.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool, list(tool.cantos())


def test_annotations_agree_with_the_paradigms(corpus):
    tool, cantos = corpus
    tokens = [t for rows, _ in cantos for t in rows.values()]
    assert sum(tool.readings(t) is not None for t in tokens) > 49000
    # a plural in -e of a masculine adjective, in rhyme
    assert {(t.ref, t.word) for t in tokens if tool.check_form(t)} == {("Par. 17:93.6", "presente")}
    assert not [t for t in tokens if tool.check_tag(t)]


def test_modifiers_agree_with_their_nouns(corpus):
    tool, cantos = corpus
    found = {m.ref for rows, edges in cantos for m, _, _ in tool.check_agreement(rows, edges)}
    assert found == {"Inf. 1:52.4", "Inf. 25:77.1", "Inf. 25:77.3", "Purg. 12:89.1", "Purg. 13:43.9",
                     "Par. 12:24.4", "Par. 25:33.1", "Par. 29:49.4"}


def test_tables_name_only_words_of_the_corpus():
    from dante_corpus import declension_data as data
    known = defaultdict(set)
    for lemma, pos in attested_lemmas():
        known[pos].add(lemma)
    assert not set(data.NOUN_VARIANTS) - known["noun"]
    assert not set(data.ADJECTIVE_VARIANTS) - known["adjective"]
    assert all(pos in ("pronoun", "article", "numeral") for pos, _ in CLOSED)

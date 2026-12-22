import importlib.util
from pathlib import Path

import pytest

from dante_corpus.conjugation import Analyzer, generate, guess, normalize, paradigm

ROOT = Path(__file__).resolve().parents[1]


def forms(*args):
    return {form for form, _ in generate(*args)}


@pytest.mark.parametrize("infinitive, features, modern, old", [
    ("cantare", ("indicative", "remote past", "3", "pl."), "cantarono", {"cantaro", "cantar"}),
    ("cercare", ("subjunctive", "present", "3", "sg."), "cerchi", {"cerche"}),
    ("lasciare", ("indicative", "future", "3", "sg."), "lascerà", set()),
    ("tenere", ("indicative", "present", "1", "sg."), "tengo", {"tegno"}),
    ("tenere", ("subjunctive", "present", "1", "pl."), "teniamo", set()),
    ("avere", ("indicative", "imperfect", "3", "pl."), "avevano", {"avean", "avieno"}),
    ("volere", ("indicative", "present", "1", "sg."), "voglio", {"vogl'", "vo'"}),
    ("piangere", ("indicative", "present", "3", "sg."), "piange", {"piagne"}),
    ("fuggire", ("indicative", "remote past", "3", "pl."), "fuggirono", {"fuggiro"}),
    ("finire", ("indicative", "present", "3", "sg."), "finisce", set()),
    ("contenere", ("indicative", "remote past", "3", "sg."), "contenne", set()),
    ("rifare", ("indicative", "present", "3", "sg."), "rifà", set()),
    ("intendere", ("indicative", "remote past", "3", "sg."), "intese", {"'ntese"}),
])
def test_generation_gives_modern_and_old_forms(infinitive, features, modern, old):
    found = dict(generate(infinitive, *features))
    assert found[normalize(modern)] == frozenset()
    assert old <= found.keys()
    assert all(found[form] for form in old)


def test_leveled_forms_are_not_modern():
    marks = dict(generate("tenere", "indicative", "present", "3", "pl."))
    assert not marks["tengono"] and marks["tenono"]
    assert "tieniamo" not in forms("tenere", "indicative", "present", "1", "pl.")


def test_verbs_that_only_look_like_compounds_are_regular():
    assert "destai" in forms("destare", "indicative", "remote past", "1", "sg.")
    assert "destetti" not in paradigm("destare")


@pytest.mark.parametrize("infinitive", ["amare", "mangiare", "vedere", "porre", "essere", "udire"])
def test_both_directions_agree(infinitive):
    analyzer = Analyzer([infinitive])
    for form, readings in paradigm(infinitive).items():
        assert set(readings) <= set(analyzer.analyze(form, clitics=False))


@pytest.mark.parametrize("word, infinitive, clitics, tense", [
    ("Dirotti", "dire", ("ti",), "future"),
    ("vedrassi", "vedere", ("si",), "future"),
    ("tiemmi", "tenere", ("mi",), "present"),
    ("partinci", "partire", ("ci",), "remote past"),
    ("Rispuosemi", "rispondere", ("mi",), "remote past"),
])
def test_clitics_are_split_from_the_verb(word, infinitive, clitics, tense):
    assert any(r.clitics == clitics and r.tense == tense for r in Analyzer([infinitive]).analyze(word))


@pytest.mark.parametrize("word, infinitive", [
    ("gridò", "gridare"), ("volgea", "volgere"), ("contenne", "contenere"), ("cheggio", "chiedere"),
])
def test_an_unlisted_infinitive_is_guessed(word, infinitive):
    assert infinitive in {r.lemma for r in guess(word)}


def test_a_word_that_is_no_infinitive_is_refused():
    with pytest.raises(ValueError):
        paradigm("casa")


def test_annotations_agree_with_the_paradigms():
    spec = importlib.util.spec_from_file_location("check_verbs", ROOT / "tools/morph/check_verbs.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    items = list(tool.tokens())
    assert len(items) > 18000
    # Two Latin words, a fused negation, and raccogli for raccoglie + li.
    assert {token.word for token, _ in tool.disagreements(items)} == {
        "superillustrans", "esse", "nonpossa", "raccogli"}

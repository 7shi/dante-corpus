"""Lookup of the installed glossary by word, name and English description."""

import json

import pytest

from dante_corpus import Glossary, api, canto, glossary
from dante_corpus.cli import main


@pytest.fixture(scope="module")
def table():
    return Glossary()


def names(table, text):
    return {g.canonical for g in table.names(text)}


def test_a_word_is_found_by_lemma_and_by_form(table):
    assert list(table.words("selva")) == [("selva", "noun")]
    assert ("essere", "verb") in table.words("fu")
    assert ("rispondere", "verb") in table.words("Rispuosemi")
    keys = list(table.words("parte"))
    assert keys[0][0] == "parte" and ("partire", "verb") in keys
    assert table.words("Virgilio") == {} == table.words("zzz")


def test_accents_count_only_when_given(table):
    assert list(table.words("VIRTÙ")) == list(table.words("virtu")) == [("virtù", "noun")]
    assert ("dì", "noun") in table.words("di") and ("dì", "noun") in table.words("dì")
    assert not any(lemma == "selva" for lemma, _ in table.words("sélva"))


def test_names_match_italian_english_and_the_verse(table):
    assert "Virgilio" in names(table, "virgil") & names(table, "Virgilio")
    assert "Francesca da Rimini" in names(table, "francesca")
    assert names(table, "di") == names(table, "of") == set()


def test_places_agree_with_the_canto_views(table):
    for address in (("inferno", 1), ("purgatorio", 26), ("paradiso", 33)):
        c = canto(*address)
        expected = {}
        for no, forms in c.morph().items():
            for i, form in enumerate(forms, 1):
                for key in set(glossary.content_lemmas(form)):
                    expected.setdefault(key, []).append((no, i))
        for key, places in expected.items():
            found = table.places(table.lexicon[key][0])
            assert [(p.line, p.token) for p in found if p[:2] == address] == places
        mentions = {}
        for m in c.entities():
            mentions.setdefault((m.canonical, m.category), []).append((m.start_line, m.start_token))
        for key, places in mentions.items():
            found = table.places(table.entities[key])
            assert sorted((p.line, p.token) for p in found if p[:2] == address) == sorted(places)


def test_every_entry_has_a_place_in_reading_order(table):
    order = api.VALID_CANTICLES
    for entry in (*(s[0] for s in table.lexicon.values()), *table.entities.values(), *table.foreign):
        places = table.places(entry)
        assert places, entry
        keys = [(order.index(p.canticle), *p[1:]) for p in places]
        assert keys == sorted(keys)


def test_search_matches_whole_words_and_filters(table):
    found = table.search("wood")
    assert any(getattr(e, "lemma", "") == "selva" for e in found)
    assert all("wood" in str(e.to_dict()).lower() for e in found)
    verbs = table.search(pos="verb", flag="archaic")
    assert verbs and all(s.pos == "verb" and "archaic" in s.flags for s in verbs)
    assert {type(e).__name__ for e in table.search(category="PLACE")} == {"EntityGloss"}
    assert {g.lang for g in table.search(lang="pro")} == {"pro"}
    assert table.search(flag="false_friend")
    assert table.search(flag="false_friend", category="PLACE") == ()


@pytest.mark.parametrize("kwargs, message", [
    ({}, "text or a filter"),
    ({"text": " "}, "empty query"),
    ({"flag": "archiac"}, "unknown flag"),
    ({"pos": "pronoun"}, "unknown part of speech"),
    ({"category": "TOWN"}, "unknown category"),
])
def test_search_refuses_what_cannot_match(table, kwargs, message):
    with pytest.raises(ValueError, match=message):
        table.search(**kwargs)


def test_cli_lookup(capsys):
    assert main(["glossary", "lookup", "selva", "zzz", "--places"]) == 0
    out, err = capsys.readouterr()
    assert out.startswith("selva (noun)  1. ") and "    inferno 1:2, " in out
    assert err == "no entry: zzz\n"
    assert main(["glossary", "lookup", "Virgil", "--format", "json"]) == 0
    (data,) = json.loads(capsys.readouterr().out)
    assert set(data) == {"query", "words", "names", "foreign"}
    virgil = next(g for g in data["names"] if g["canonical"] == "Virgilio")
    assert virgil["count"] > 1 and "places" not in virgil
    assert main(["glossary", "lookup", "abellis"]) == 0
    assert "purgatorio 26:140" in capsys.readouterr().out
    assert main(["glossary", "lookup", "zzz"]) == 1


def test_cli_search(capsys):
    assert main(["glossary", "search", "--flag", "false_friend", "--format", "json", "--places"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["entities"] == data["foreign"] == []
    assert all(len(s["places"]) == s["count"] for s in data["lexicon"])
    assert main(["glossary", "search", "zzz"]) == 1
    assert main(["glossary", "search"]) == 1
    assert "text or a filter" in capsys.readouterr().err


def test_cli_text_glossary_by_flag(capsys):
    command = ["text", "glossary", "inferno", "1", "--flag", "false_friend"]
    assert main(command) == 0
    rows = [r for r in capsys.readouterr().out.splitlines() if r.startswith("    ")]
    assert rows and all("false_friend:" in r for r in rows)
    assert main([*command, "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["entities"] == data["foreign"] == []
    assert len(data["lexicon"]) == len(canto("inferno", 1).glossary().false_friends())
    assert main([*command[:-1], "archiac"]) == 1
    assert "unknown flag" in capsys.readouterr().err


def test_without_tables(tmp_path, capsys):
    with pytest.raises(FileNotFoundError):
        Glossary(root=tmp_path)
    assert main(["--glossary-root", str(tmp_path), "glossary", "lookup", "selva"]) == 1
    assert "no glossary tables" in capsys.readouterr().err

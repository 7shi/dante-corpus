"""The journey and its scenes, on places read in the verse, and the exceptions of the reader. No model."""
import json
from concurrent.futures import ProcessPoolExecutor

import pytest

import dante_corpus as dc
from dante_corpus import cli
from dante_corpus.scenes import Override, journey, region_at, regions, tables


def Journey(canticle, number, raw=False):
    return dc.canto(canticle, number).journey(raw=raw)


def views(canticle, number, everything=False):
    return dc.canto(canticle, number).scenes(everything=everything)


def starts(canticle, number):
    return [s.first for s in Journey(canticle, number).scenes]


INFERNO = {
    1: [1, 13, 28, 31, 37, 49, 61],
    2: [1, 141],
    3: [1, 19, 79, 82, 121],
    4: [1, 23, 82, 103, 106, 109, 148, 151],
    5: [1, 4, 25, 73],
    6: [1, 13, 37, 94, 112],
    7: [1, 16, 103, 130],
    8: [1, 13, 25, 31, 64, 76, 79, 82, 109, 115],
    9: [1, 34, 76, 106],
    10: [1, 22, 40, 52, 73, 124, 133],
    11: [1],
    12: [1, 28, 52, 100, 124],
    13: [1, 31, 115, 130],
    14: [1, 4, 43, 76],
    15: [1, 13, 22],
    16: [1, 91, 94, 127],
    17: [1, 31, 43, 64, 79, 91, 100, 127],
    18: [1, 19, 25, 40, 67, 73, 100, 112, 115],
    19: [1, 7, 40, 43, 124],
    20: [1],
    21: [1, 25, 46, 64, 76, 91, 136],
    22: [1, 31, 133, 151],
    23: [1, 34, 52, 76, 109],
    24: [1, 16, 37, 61, 67, 79, 97],
    25: [1, 16, 34, 79],
    26: [1, 13, 25, 76],
    27: [1, 133],
    28: [1, 22, 64, 91, 103, 112],
    29: [1, 40, 52, 73],
    30: [1, 22, 49, 91],
    31: [1, 7, 46, 82, 112, 142],
    32: [1, 16, 40, 52, 73, 103, 124],
    33: [1, 91, 109],
    34: [1, 10, 16, 70, 76, 85, 97, 133, 139],
}


PURGATORIO = {
    1: [1, 28, 112, 118, 121, 130],
    2: [1, 13, 43, 52, 76, 118],
    3: [1, 46, 55, 103],
    4: [1, 19, 31, 34, 52, 97, 103],
    5: [1, 22, 64, 85, 130],
    6: [1, 25, 58],
    7: [1, 70],
    8: [1, 22, 46, 94, 109],
    9: [1, 13, 34, 64, 73, 94],
    10: [1, 7, 13, 97],
    11: [1, 46, 73],
    12: [1, 10, 79, 115],
    13: [1, 28, 43, 94],
    14: [1, 130],
    15: [1, 28, 37, 82, 85, 115, 139],
    16: [1, 25],
    17: [1, 10, 13, 46, 64, 76],
    18: [1, 88, 139],
    19: [1, 34, 40, 52, 70, 79],
    20: [1, 16, 124],
    21: [1, 7],
    22: [1, 115, 130],
    23: [1, 10, 37],
    24: [1, 19, 70, 100, 112, 133],
    25: [1, 109, 121],
    26: [1, 16, 25, 52, 136],
    27: [1, 46, 55, 64, 94, 109, 124],
    28: [1, 22, 34],
    29: [1, 43],
    30: [1, 22, 49],
    31: [1, 91, 94, 97, 103, 112, 127],
    32: [1, 25, 37, 70, 109],
    33: [1, 13, 103],
}


PARADISO = {
    1: [1, 43, 76],
    2: [1, 22],
    3: [1, 10, 34],
    4: [1],
    5: [1, 88, 100, 115],
    6: [1],
    7: [1, 10],
    8: [1, 13, 16, 31],
    9: [1, 13, 67],
    10: [1, 28, 64, 82],
    11: [1],
    12: [1, 22],
    13: [1, 31],
    14: [1, 34, 67, 82, 91],
    15: [1, 13],
    16: [1],
    17: [1],
    18: [1, 52, 64, 73, 100],
    19: [1],
    20: [1],
    21: [1, 31, 43],
    22: [1, 25, 100, 106],
    23: [1, 16, 88, 121],
    24: [1, 19],
    25: [1, 13, 100],
    26: [1, 70],
    27: [1, 76, 97],
    28: [1, 13],
    29: [1],
    30: [1, 16, 34, 64, 124],
    31: [1, 58, 94, 118],
    32: [1, 88],
    33: [1, 55, 127],
}


def test_scenes_of_paradiso():
    with ProcessPoolExecutor(4) as pool:
        assert dict(zip(PARADISO, pool.map(starts, ["paradiso"] * 33, PARADISO))) == PARADISO


def test_scenes_of_purgatorio():
    with ProcessPoolExecutor(4) as pool:
        assert dict(zip(PURGATORIO, pool.map(starts, ["purgatorio"] * 33, PURGATORIO))) == PURGATORIO


def test_scenes_of_inferno():
    with ProcessPoolExecutor(4) as pool:
        assert dict(zip(INFERNO, pool.map(starts, ["inferno"] * 34, INFERNO))) == INFERNO


def test_scenes_cover_the_canto_by_whole_sentences():
    j = Journey("inferno", 8)
    assert [s.first for s in j.scenes[1:]] + [j.end + 1] == [s.last + 1 for s in j.scenes]
    assert all(j.start(s.first) == s.first for s in j.scenes)


def test_going_and_being_left():
    stays = {s.name: s for s in Journey("inferno", 8).stays}
    assert (stays["Filippo Argenti"].leave, stays["Filippo Argenti"].left_behind) == (64, True)     # Quivi il lasciammo
    assert (stays["Demoni"].leave, stays["Demoni"].left_behind) == (114, False)
    assert not stays["Flegias"].told


def test_a_canto_without_exceptions():
    j = Journey("inferno", 13)
    assert j.place(10) == "«un bosco» (2)"                          # ci mettemmo per un bosco
    assert j.place(50) == "«un bosco» (2)"                          # io lasciai la cima cadere is no place


def test_every_exception_fits():
    assert journey.check(workers=4) == []


@pytest.fixture
def fresh():
    """What is remembered of the cantos before must not come from, or go into, a changed table."""
    remembered = (journey._accepted, journey.place_at_end, journey.at_the_end)
    for f in remembered:
        f.cache_clear()
    yield
    for f in remembered:
        f.cache_clear()


def test_a_useless_or_stale_exception_is_reported(monkeypatch, fresh):
    rows = (Override(8, 100, 100, "place", "-", "Another verse", ""),)
    for module in (journey, tables):
        monkeypatch.setattr(module, "exceptions", lambda canticle: rows if canticle == "inferno" else ())
    assert [p.split(" -: ")[1][:15] for p in journey.check()] == ["the verse reads", "changes nothing"]


def test_who_goes_on_into_the_next_canto_does_not_appear_again():
    assert "Stazio" in Journey("purgatorio", 23).scenes[0].cast
    assert not any("Stazio appears" in r for s in Journey("purgatorio", 23).scenes for r in s.reasons)


def test_who_vanishes_is_gone_though_named_later():
    catone = next(s for s in Journey("purgatorio", 1).stays if s.name == "Catone")
    assert (catone.leave, catone.told) == (109, True)           # Così sparì


def test_eyes_and_thoughts_do_not_move_the_travellers():
    assert {m.place for m in Journey("paradiso", 25, raw=True).own_moves} <= {""}      # leväi li occhi a' monti; ne la fede ... intra' io


def test_a_scene_says_where_who_and_what():
    view = next(v for v in views("inferno", 8) if (v.first, v.last) == (31, 63))
    assert view.place == "Stige"
    assert view.cast == ("Flegias", "Filippo Argenti") and "Bella degli Abati" in view.mentioned
    embrace = next(h for h in view.happens if h["line"] == 43)
    assert embrace["args"][0] == {"role": "subj", "who": "Virgilio"}
    speech = next(h for h in view.happens if h.get("quote") == "8:44")
    assert (speech["speaker"], speech["addressee"], speech["last"]) == ("Virgilio", "Dante", 51)
    assert "contexts" not in speech["claims"][0]                    # that he says it is clear from the quote
    assert "43 Virgilio: cingere" in str(view)


def test_the_predicate_is_kept_and_disse_is_not_repeated():
    rows = [h for v in views("inferno", 8, everything=True) for h in v.happens]
    laden = next(h for h in rows if h["line"] == 27 and h.get("verb") == "parere")
    assert laden["args"][0]["who"] != "Virgilio" and {"role": "attr", "who": "carca"} in laden["args"]
    assert not any(h.get("verb") == "gridare" and h["line"] == 81 for h in rows)


def test_who_is_left_later_is_there_until_then():
    view = next(v for v in views("inferno", 32) if v.first == 103)
    assert "Bocca" in view.cast


def test_similes_are_ranges_and_not_events():
    view = next(v for v in views("inferno", 8) if (v.first, v.last) == (13, 24))
    assert view.similes == ((22, 23),)
    assert not any(h["line"] == 22 for h in view.happens)


def test_every_region_begins_with_a_scene():
    for canticle, scenes in (("inferno", INFERNO), ("purgatorio", PURGATORIO), ("paradiso", PARADISO)):
        found = [(r.canto, r.line) for r in regions(canticle)]
        assert found and found == sorted(found)
        assert all(line in scenes[canto] for canto, line in found)


def test_the_region_holds_until_the_next():
    def soul(*at):
        return region_at(*at).name, region_at(*at).cohort

    assert soul("inferno", 11, 50) == ("sesto cerchio", "eretici")
    assert soul("inferno", 22, 1)[1] == "barattieri"
    assert soul("purgatorio", 20, 50) == ("quinta cornice", "avari e prodighi")
    assert soul("paradiso", 16, 50) == ("cielo di Marte", "combattenti per la fede")
    assert region_at("paradiso", 1, 1) is None


def test_souls_pointed_out_are_there():
    stage = [n for v in views("inferno", 12) for n in (*v.cast, *v.others)]
    assert {"Attila", "Pirro"} <= set(stage)


def test_the_guide_is_there_until_he_is_gone():
    assert [v.company[1:] for v in views("purgatorio", 30)] == [("Virgilio",), ("Virgilio",), ()]
    assert [v.company[1:] for v in views("paradiso", 31)] == [("Beatrice",), ("Beatrice",), (), ()]


def test_figures_of_dreams_and_carvings_are_apart():
    assert "Sirena" in views("purgatorio", 19)[0].aside
    carved = next(v for v in views("purgatorio", 10) if v.first == 13)
    assert "Traiano" in carved.aside and "Traiano" not in carved.cast + carved.others + carved.mentioned


def test_stazio_goes_with_them_though_the_verse_is_silent():
    assert all("Stazio" in v.cast for v in views("purgatorio", 26))
    assert "Stazio" not in views("purgatorio", 21)[0].cast


def test_the_commands(capsys):
    assert cli.main(["text", "scenes", "inferno", "8:41-43"]) == 0
    assert capsys.readouterr().out.startswith("31-63  Stige")
    assert cli.main(["text", "journey", "inferno", "8", "--format", "json"]) == 0
    assert [s["lines"][0] for s in json.loads(capsys.readouterr().out)["scenes"]] == INFERNO[8]
    assert cli.main(["text", "journey", "inferno", "8:1-9"]) != 0

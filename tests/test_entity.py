"""Tests for the Entity Mention Layer (`dante_corpus/entity.py`, API, CLI, and 100-canto corpus)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from dante_corpus import EntityMention, api, dep, entity, morph
from dante_corpus.morph import MorphRow

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_expected_span_text_single_and_multiline():
    lines = {
        73: "Poeta fui, e cantai di quel giusto",
        74: "figliuol d'Anchise che venne di Troia,",
    }
    assert entity.expected_span_text(lines, 74, 3, 74, 3) == "Anchise"
    assert entity.expected_span_text(lines, 73, 6, 74, 3) == "quel giusto figliuol d'Anchise"
    assert entity.expected_span_text(lines, 74, 1, 73, 1) is None
    assert entity.expected_span_text(lines, 73, 1, 73, 99) is None


def test_align_line_substring_preserves_exact_spelling():
    line = "e vissi a Roma sotto 'l buono Augusto"
    assert entity.align_line_substring(line, "Roma") == (4, 4, "Roma")
    assert entity.align_line_substring(line, "augusto") == (8, 8, "Augusto")
    assert entity.align_line_substring(line, "NotInLine") is None


def test_validate_entities_flags_structural_and_vocabulary_errors():
    nos = [1, 2]
    texts = ["Poeta fui, e cantai di quel giusto", "figliuol d'Anchise che venne di Troia,"]
    bad = [
        EntityMention(1, 6, 2, 3, "WRONG TEXT", "periphrasis", "PERSON", "Enea"),
        EntityMention(2, 3, 2, 3, "Anchise", "proper", "PERSON", "Anchise"),
        EntityMention(2, 3, 2, 3, "Anchise", "proper", "PERSON", "Anchise"),  # dup
        EntityMention(2, 7, 2, 7, "Troia", "bad_type", "BAD_CAT", ""),
        EntityMention(2, 99, 2, 99, "x", "proper", "PLACE", "Troia"),
    ]
    violations = entity.validate_entities(nos, texts, bad)
    kinds = {v.kind for v in violations}
    assert {"word", "dup", "type", "category", "canonical", "position"} <= kinds


def _rows(*items: tuple[str, str, str]) -> tuple[MorphRow, ...]:
    return tuple(MorphRow(word=w, lemma=l, pos=p) for w, l, p in items)


def test_trim_span_drops_leading_prepositions_and_name_articles():
    texts = {1: "nel mezzo del cammin di nostra vita", 2: "venimmo al piè d'un nobile castello"}
    morph_map = {
        1: _rows(("nel", "in+il", "preposition+article"), ("mezzo", "mezzo", "noun"),
                 ("del", "di+il", "preposition+article"), ("cammin", "cammino", "noun"),
                 ("di", "di", "preposition"), ("nostra", "nostro", "adjective"),
                 ("vita", "vita", "noun")),
        2: _rows(("venimmo", "venire", "verb"), ("al", "a+il", "preposition+article"),
                 ("piè", "piede", "noun"), ("d'", "di", "preposition"),
                 ("un", "uno", "article"), ("nobile", "nobile", "adjective"),
                 ("castello", "castello", "noun")),
    }
    peri = EntityMention(2, 4, 2, 7, "d'un nobile castello", "periphrasis", "PLACE", "Nobile castello")
    trimmed = entity.trim_span(peri, texts, morph_map)
    assert (trimmed.start_token, trimmed.text) == (5, "un nobile castello")  # article kept
    name = EntityMention(2, 4, 2, 7, "d'un nobile castello", "proper", "PLACE", "Nobile castello")
    assert entity.trim_span(name, texts, morph_map).text == "nobile castello"
    single = EntityMention(1, 5, 1, 5, "di", "proper", "PLACE", "X")
    assert entity.trim_span(single, texts, morph_map) == single  # one token is always kept


def test_mention_issues_scope_rules():
    morph_map = {
        1: _rows(("Lo", "il", "article"), ("duca", "duca", "noun"), ("mio", "mio", "adjective")),
        2: _rows(("nostra", "nostro", "adjective"), ("maggior", "maggiore", "adjective"),
                 ("musa", "musa", "noun")),
        3: _rows(("indi", "indi", "adverb")),
        4: _rows(("Forese", "Forese", "verb")),
    }
    role = EntityMention(1, 1, 1, 2, "Lo duca", "periphrasis", "PERSON", "Virgilio")
    assert any("role noun" in i for i in entity.mention_issues(role, morph_map))
    poss = EntityMention(1, 2, 1, 3, "duca mio", "periphrasis", "PERSON", "Virgilio")
    assert any("role noun" in i for i in entity.mention_issues(poss, morph_map))
    generic = EntityMention(2, 1, 2, 3, "nostra maggior musa", "periphrasis", "PERSON", "Virgilio")
    assert entity.mention_issues(generic, morph_map) == []
    adverb = EntityMention(3, 1, 3, 1, "indi", "demonym", "GROUP", "Indiani")
    assert entity.is_non_name_group(adverb, morph_map)
    person = EntityMention(4, 1, 4, 1, "Forese", "proper", "PERSON", "Forese")
    assert not entity.is_non_name_group(person, morph_map)
    composite = EntityMention(4, 1, 4, 1, "Forese", "proper", "PERSON", "Paolo e Francesca")
    assert any("more than one" in i for i in entity.mention_issues(composite, morph_map))
    lower = EntityMention(4, 1, 4, 1, "Forese", "proper", "PERSON", "forese")
    assert any("lowercase" in i for i in entity.mention_issues(lower, morph_map))


def test_is_role_noun_phrase():
    morph_map = {
        1: _rows(("Lo", "il", "article"), ("buon", "buono", "adjective"),
                 ("maestro", "maestro", "noun")),
        2: _rows(("Maestro", "maestro", "noun")),
        3: _rows(("primo", "primo", "adjective"), ("padre", "padre", "noun")),
        4: _rows(("l'", "il", "article"), ("alto", "alto", "adjective"),
                 ("lume", "lume", "noun")),
        5: _rows(("Padre", "padre", "noun"), ("nostro", "nostro", "adjective")),
        6: _rows(("il", "il", "article"), ("Guasco", "guasco", "noun")),
        7: _rows(("gran", "grande", "adjective"), ("Lombardo", "lombardo", "noun")),
        8: _rows(("quel", "quello", "pronoun"), ("di", "di", "preposition"),
                 ("Spagna", "Spagna", "proper noun")),
    }

    def issues(line, end, text, category="PERSON"):
        m = EntityMention(line, 1, line, end, text, "periphrasis", category, "X")
        return entity.mention_issues(m, morph_map)

    assert any("role noun" in i for i in issues(1, 3, "Lo buon maestro"))
    assert any("role noun" in i for i in issues(2, 1, "Maestro"))  # capitalized vocative
    assert issues(3, 2, "primo padre") == []  # an ordinal identifies Adam
    assert issues(4, 3, "l'alto lume", "DEITY") == []  # a standing name of God
    assert issues(5, 2, "Padre nostro", "DEITY") == []
    assert any("role noun" in i for i in issues(6, 2, "il Guasco"))  # a lone demonym
    assert issues(7, 2, "gran Lombardo") == []  # with an adjective, left to review
    assert any("role noun" in i for i in issues(8, 3, "quel di Spagna"))  # elided noun


def test_validate_entities_reports_scope_issues_as_soft_with_morph():
    nos, texts = [1], ["Lo duca mio"]
    morph_map = {
        1: _rows(("Lo", "il", "article"), ("duca", "duca", "noun"), ("mio", "mio", "adjective"))
    }
    rows = [EntityMention(1, 1, 1, 2, "Lo duca", "periphrasis", "PERSON", "Virgilio")]
    assert entity.validate_entities(nos, texts, rows) == []
    soft = entity.validate_entities(nos, texts, rows, morph_map)
    assert [v.kind for v in soft] == ["tag"]


def test_validate_entities_reports_a_mention_with_two_dependency_heads():
    from dante_corpus.dep import DepRow

    nos, texts = [1], ["prender la lonza a la pelle dipinta"]
    rows = [EntityMention(1, 2, 1, 7, "la lonza a la pelle dipinta", "periphrasis", "CREATURE", "Lonza")]

    def dep_map(pelle_head):
        return {1: (
            DepRow(1, 1, "prender", "root", 0, 0),
            DepRow(1, 2, "la", "det", 1, 3),
            DepRow(1, 3, "lonza", "obj", 1, 1),
            DepRow(1, 4, "a", "case", 1, 6),
            DepRow(1, 5, "la", "det", 1, 6),
            DepRow(1, 6, "pelle", *pelle_head),
            DepRow(1, 7, "dipinta", "amod", 1, 6),
        )}

    assert entity.validate_entities(nos, texts, rows, dep_by_line=dep_map(("nmod", 1, 3))) == []
    soft = entity.validate_entities(nos, texts, rows, dep_by_line=dep_map(("obl", 1, 1)))
    assert [v.kind for v in soft] == ["tag"]
    assert "2 dependency heads (lonza/obj, pelle/obl)" in soft[0].detail


def test_write_and_load_entities_round_trip(tmp_path):
    mentions = [
        EntityMention(74, 7, 74, 7, "Troia", "proper", "PLACE", "Troia"),
        EntityMention(73, 6, 74, 3, "quel giusto figliuol d'Anchise", "periphrasis", "PERSON", "Enea"),
    ]
    entity.write_entities("inferno", 1, mentions, base_dir=tmp_path)
    loaded = entity.load_entities("inferno", 1, base_dir=tmp_path)
    assert len(loaded) == 2
    assert loaded[0].entity_id == "73.1"
    assert loaded[0].canonical == "Enea"
    assert loaded[1].entity_id == "74.1"
    assert loaded[1].canonical == "Troia"


def test_zero_mention_sentinel_rows(tmp_path):
    mentions = [EntityMention(74, 7, 74, 7, "Troia", "proper", "PLACE", "Troia")]
    path = entity.write_entities("inferno", 1, mentions, base_dir=tmp_path, empty_units=[76, 1])
    rows = path.read_text(encoding="utf-8").splitlines()[1:]
    assert [r.split("\t")[:4] for r in rows] == [
        ["1", "0", "1", "0"],
        ["74", "7", "74", "7"],
        ["76", "0", "76", "0"],
    ]
    assert [m.text for m in entity.load_entities("inferno", 1, base_dir=tmp_path)] == ["Troia"]
    assert entity.load_row_lines("inferno", 1, base_dir=tmp_path) == {1, 74, 76}
    assert entity.load_row_lines("inferno", 2, base_dir=tmp_path) == frozenset()


def test_canto_entities_and_hashes_inferno_1():
    c = api.canto("inferno", 1)
    mentions = c.entities()
    assert len(mentions) >= 15
    assert "entity" in c.hashes()

    by_span = {m.span_key(): m for m in mentions}
    # Demonyms (lines 68-69)
    assert by_span[(68, 6, 68, 6)].mention_type == "demonym"
    assert by_span[(68, 6, 68, 6)].canonical == "Lombardi"
    assert by_span[(69, 1, 69, 1)].canonical == "Mantovani"
    # Archaic proper noun normalization (line 70)
    assert by_span[(70, 3, 70, 3)].canonical == "Giulio Cesare"
    # Multi-line periphrasis (lines 73-74)
    enea = by_span[(73, 6, 74, 3)]
    assert enea.mention_type == "periphrasis"
    assert enea.category == "PERSON"
    assert enea.canonical == "Enea"


def test_cli_text_entity_text_and_json_formats():
    proc_txt = subprocess.run(
        [sys.executable, "-m", "dante_corpus", "text", "entity", "inferno", "1:73-74"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[quel giusto figliuol d'Anchise] (73.1) 73.6-74.3 periphrasis PERSON -> Enea" in proc_txt.stdout
    assert "[Anchise] (74.1) 74.3 proper PERSON -> Anchise" in proc_txt.stdout

    # Querying line 74 alone still surfaces the multi-line mention ending on line 74
    proc_json = subprocess.run(
        [sys.executable, "-m", "dante_corpus", "text", "entity", "inferno", "1:74", "--format", "json"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc_json.stdout)
    assert any(item["canonical"] == "Enea" and item["start_line"] == 73 for item in payload)


def test_all_100_cantos_entity_layer_zero_violations():
    cantos_checked = 0
    for canticle in api.canticles():
        for number in api.cantos(canticle):
            c = api.canto(canticle, number)
            lines = c.lines()
            nos = [line.no for line in lines]
            texts = [line.text for line in lines]
            mentions = c.entities()
            violations = entity.validate_entities(
                nos, texts, mentions, morph.load_morph(canticle, number),
                dep.load_dep(canticle, number),
            )
            assert not violations, f"{canticle} {number}: {violations}"
            cantos_checked += 1
    assert cantos_checked == 100
    assert (REPO_ROOT / "entity" / "index.tsv").exists()


def test_entity_driver_runs_through_harness_with_stub_and_resume(tmp_path):
    """Verify `entity/entity.py`'s `EntityAdapter` on real frozen Inferno 1 via `StubGenerate`."""
    import importlib.util
    import io

    from dante_corpus.harness import CorpusRunner, RunConfig, StubGenerate, is_log_complete, load_log

    spec = importlib.util.spec_from_file_location("entity_driver", REPO_ROOT / "entity" / "entity.py")
    assert spec is not None and spec.loader is not None
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)

    log_path = tmp_path / "entity.log"
    adapter = driver.EntityAdapter(base_dir=tmp_path, max_units=2)
    # Unit 1: turn 1 malformed -> self-corrects on turn 2 with NONE.
    # Unit 2: succeeds on turn 1 with NONE.
    stub = StubGenerate(["malformed_line", "NONE", "NONE"])
    cfg = RunConfig(
        model="stub:test",
        max_turns=3,
        log_path=log_path,
        use_statusline=False,
    )
    report = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter,
        config=cfg,
        generate=stub,
        stream=io.StringIO(),
    )
    assert report.gate_passed is True
    assert report.units == 2
    assert report.passed_units == 2
    assert len(stub.calls) == 3
    assert is_log_complete(log_path)
    assert (tmp_path / "inferno" / "01.tsv").exists()
    unit_recs = [r for r in load_log(log_path) if r["record"] == "unit"]
    assert len(unit_recs) == 2
    assert unit_recs[0]["attempts"] == 2
    assert unit_recs[1]["attempts"] == 1

    # Both units answered NONE: each leaves a sentinel row, which load_entities() skips.
    assert entity.load_entities("inferno", 1, base_dir=tmp_path) == ()
    assert len(entity.load_row_lines("inferno", 1, base_dir=tmp_path)) == 2

    # Resume is decided from the TSV alone: with the log gone, settled units still cost
    # 0 model calls.
    log_path.unlink()
    stub2 = StubGenerate([])
    report2 = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter,
        config=cfg,
        generate=stub2,
        stream=io.StringIO(),
    )
    assert stub2.calls == []
    assert report2.units == 2
    assert report2.resumed_units == 2

    # A unit beyond the processed ones is still pending, though the TSV exists.
    adapter3 = driver.EntityAdapter(base_dir=tmp_path, max_units=3)
    stub3 = StubGenerate(["NONE"])
    report3 = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter3,
        config=cfg,
        generate=stub3,
        stream=io.StringIO(),
    )
    assert len(stub3.calls) == 1
    assert report3.resumed_units == 2
    assert len(entity.load_row_lines("inferno", 1, base_dir=tmp_path)) == 3

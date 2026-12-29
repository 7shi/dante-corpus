"""Glossary tables: format, coverage of the annotations, hashing and CLI.

The tables under test are written to a temporary directory, so these tests hold both before and
after `resources/glossary/` is populated.
"""

import json

import pytest

from dante_corpus import _paths, analysis, api, canto, entity_glossary, foreign_glosses, glossary, hashes, lexicon
from dante_corpus.annotations import AnnotationStore
from dante_corpus.cli import main

LAYERS = set(hashes.LAYERS)


def write(root, name, rows, header=None):
    root.mkdir(parents=True, exist_ok=True)
    lines = ["\t".join(header or glossary.TABLES[name])] + ["\t".join(map(str, r)) for r in rows]
    (root / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def edit(root, name, old, new):
    path = root / name
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, old
    path.write_text(text.replace(old, new), encoding="utf-8")


def foreign_rows(attested):
    """One row per unbroken run of FOREIGN tokens."""
    runs = []
    for canticle, number, line, token in sorted(attested.foreign):
        if runs and runs[-1][:3] == [canticle, number, line] and runs[-1][4] == token - 1:
            runs[-1][4] = token
        else:
            runs.append([canticle, number, line, token, token])
    for c, n, line, a, b in runs:
        spans = api.Line(line, attested.texts[(c, n)][line]).token_spans
        text = attested.texts[(c, n)][line][spans[a - 1][1]:spans[b - 1][2]]
        yield c, n, line, a, b, text, "la", f"gloss of {text}", "own"


def write_complete(root, attested):
    write(root, "entities.tsv", [(c, k, f"{c} EN", "who it is")
                                 for c, k in sorted(attested.entities)])
    write(root, "lexicon.tsv", [(lemma, pos, 1, f"gloss of {lemma}", "")
                                for lemma, pos in sorted(attested.lemmas)])
    write(root, "foreign.tsv", foreign_rows(attested))


def collect(*addresses):
    attested = glossary.Attested()
    for address in addresses:
        attested.add(canto(*address))
    return attested


@pytest.fixture(scope="module")
def corpus():
    return collect(*((c, n) for c in api.VALID_CANTICLES for n in api.cantos(c)))


@pytest.fixture(scope="module")
def pair():
    """Two cantos, the second with FOREIGN tokens."""
    return collect(("inferno", 1), ("purgatorio", 26))


@pytest.fixture
def root(tmp_path, pair):
    write_complete(tmp_path / "glossary", pair)
    return tmp_path / "glossary"


@pytest.fixture
def absent(tmp_path, monkeypatch):
    monkeypatch.setattr(_paths, "GLOSSARY_DIR", tmp_path / "absent")


def details(attested, root, **kw):
    return [(i.file, i.detail, i.pending) for i in glossary.check_tables(attested, root=root, **kw)]


# --- coverage ------------------------------------------------------------------------------


def test_the_corpus_needs_the_documented_number_of_rows(corpus):
    """The contract the exporter targets. Update the documented counts when annotations change."""
    assert len(corpus.texts) == 100
    counts = {pos: sum(p == pos for _, p in corpus.lemmas) for pos in glossary.CONTENT_POS}
    assert counts == {"noun": 2794, "verb": 1666, "adjective": 1277, "adverb": 247}
    assert (len(corpus.entities), len(corpus.foreign)) == (1256, 257)


def test_complete_tables_pass_for_the_whole_corpus(tmp_path, corpus):
    write_complete(tmp_path, corpus)
    assert details(corpus, tmp_path) == []


def test_missing_rows_are_pending_and_unknown_rows_are_errors(root, pair):
    assert details(pair, root) == []
    edit(root, "entities.tsv", "Virgilio\tPERSON\t", "Nessuno\tPERSON\t")
    edit(root, "lexicon.tsv", "selva\tnoun\t", "selvaccia\tnoun\t")
    assert details(pair, root) == [
        ("entities.tsv", "1 entities without a row: ('Virgilio', 'PERSON')", True),
        ("entities.tsv", "1 entities not in the corpus: ('Nessuno', 'PERSON')", False),
        ("lexicon.tsv", "1 lemmas without a row: ('selva', 'noun')", True),
        ("lexicon.tsv", "1 lemmas not in the corpus: ('selvaccia', 'noun')", False),
    ]


def test_a_partial_selection_does_not_condemn_other_rows(root):
    one = collect(("inferno", 1))
    assert details(one, root, complete=False) == []
    assert any("not in the corpus" in d for _, d, _ in details(one, root))


def test_the_category_disambiguates_homographs(tmp_path, corpus):
    assert {("Sesto", "PERSON"), ("Sesto", "PLACE")} <= corpus.entities
    write(tmp_path, "entities.tsv", [("Sesto", "PERSON", "Sextus", "a"),
                                     ("Sesto", "PLACE", "Sestos", "b")])
    found = entity_glossary(root=tmp_path)
    assert [found["Sesto", k].en for k in ("PERSON", "PLACE")] == ["Sextus", "Sestos"]


def test_fused_tokens_contribute_their_components(pair):
    assert ("rispondere", "verb") in pair.lemmas  # inferno 1:67 Rispuosemi
    assert not any("+" in lemma for lemma, _ in pair.lemmas)


# --- foreign spans -------------------------------------------------------------------------


def test_foreign_rows_must_quote_the_source_and_cover_each_token_once(root, pair):
    rows = sorted((list(r) for r in foreign_rows(pair)), key=lambda r: r[0] == "inferno")
    assert rows[0][:6] == ["purgatorio", 26, 140, 1, 6, "Tan m'abellis vostre cortes deman"]

    def check(*changed):
        write(root, "foreign.tsv", changed)
        return [(d, p) for f, d, p in details(pair, root) if f == "foreign.tsv"]

    wrong = [*rows[0][:5], "Tan m'abelis", "pro", "x", "own"]
    assert any(d.startswith("purgatorio 26:140.1-6: text") and not p
               for d, p in check(wrong, *rows[1:]))
    split = [["purgatorio", 26, 140, 1, 3, "Tan m'abellis", "pro", "x", "own"],
             ["purgatorio", 26, 140, 3, 6, "abellis vostre cortes deman", "pro", "x", "own"]]
    assert check(*split, *rows[1:]) == [("purgatorio 26:140.3-6: overlaps another row", False)]
    assert check(*rows[1:]) == [("6 FOREIGN tokens without a row: purgatorio 26:140.1, "
                                 "purgatorio 26:140.2, purgatorio 26:140.3, purgatorio 26:140.4, "
                                 "purgatorio 26:140.5, ...", True)]
    assert ("purgatorio 26:140.1-60: no such tokens", False) in check(
        ["purgatorio", 26, 140, 1, 60, "Tan", "pro", "x", "own"], *rows[1:])
    assert ("inferno 99:1.1-1: no such canto", False) in check(
        ["inferno", 99, 1, 1, 1, "Tan", "pro", "x", "own"], *rows)


def test_a_foreign_row_needs_the_note_on_its_tokens(root, pair):
    """The note and the table must agree in both directions."""
    attested = collect(("inferno", 7))
    pape = ("inferno", 7, 1, 1, 5, "Pape Satàn, pape Satàn aleppe", "x", "y", "nonsense")
    write(root, "foreign.tsv", [pape])
    assert [d for f, d, _ in details(attested, root) if f == "foreign.tsv"] == []
    write(root, "foreign.tsv", [pape, ("inferno", 7, 2, 1, 1, "cominciò", "x", "y", "own")])
    assert [(d, p) for f, d, p in details(attested, root) if f == "foreign.tsv"] == [
        ("1 tokens without the FOREIGN note: inferno 7:2.1", False)]


def test_whose_words_a_foreign_passage_is():
    uses = {(g.canticle, g.canto, g.line): g.use for g in foreign_glosses()}
    assert {uses["purgatorio", 26, n] for n in range(140, 148)} == {"own"}
    assert (uses["paradiso", 15, 28], uses["purgatorio", 9, 140], uses["inferno", 31, 67]) == (
        "own", "quote", "nonsense")


# --- format --------------------------------------------------------------------------------


@pytest.mark.parametrize("name, row, message", [
    ("entities.tsv", ("A", "PERSON", "a"), "3 cells for 4 columns"),
    ("entities.tsv", ("", "PERSON", "a", "b"), "empty canonical"),
    ("entities.tsv", ("A ", "PERSON", "a", "b"), "canonical has surrounding space"),
    ("entities.tsv", ("Be\u0308atrice", "PERSON", "a", "b"), "canonical is not NFC"),
    ("lexicon.tsv", ("a", "pronoun", 1, "g", ""), "not a content part of speech"),
    ("lexicon.tsv", ("a", "noun", 2, "g", ""), "sense_id 2 for ('a', 'noun'), expected 1"),
    ("lexicon.tsv", ("a", "noun", "one", "g", ""), "not a positive integer: 'one'"),
    ("lexicon.tsv", ("a", "noun", 1, "g", "obsolete"), "unknown flag 'obsolete'"),
    ("foreign.tsv", ("inferno", 0, 1, 1, 1, "a", "la", "g", "own"), "not a positive integer: '0'"),
    ("foreign.tsv", ("inferno", 1, 1, 1, 1, "a", "la", "g", "mine"), "unknown use 'mine'"),
])
def test_malformed_rows_are_errors(tmp_path, name, row, message):
    write(tmp_path, name, [row])
    found = [i for i in glossary.check_tables(glossary.Attested(), root=tmp_path, complete=False)
             if not i.pending]
    assert len(found) == 1 and message in found[0].detail and "line 2" in found[0].detail
    reader = {"entities.tsv": entity_glossary, "lexicon.tsv": lexicon, "foreign.tsv": foreign_glosses}
    with pytest.raises(ValueError, match=name):
        reader[name](root=tmp_path)


def test_file_level_format(tmp_path):
    def errors():
        return [i.detail for i in glossary.check_tables(glossary.Attested(), root=tmp_path, complete=False)
                if not i.pending]

    write(tmp_path, "lexicon.tsv", [], header=("lemma", "pos"))
    assert errors() == ["line 1: header must be lemma, pos, sense_id, gloss_en, flags"]
    path = tmp_path / "lexicon.tsv"
    good = "\t".join(glossary.LEXICON_COLUMNS) + "\na\tnoun\t1\tg\t"
    path.write_bytes(good.encode())
    assert errors() == ["lacks a final newline"]
    path.write_bytes(good.replace("\n", "\r\n").encode() + b"\n")
    assert errors() == ["contains carriage returns"]
    path.write_bytes(b"\xff\n")
    assert len(errors()) == 1 and "not UTF-8" in errors()[0]


def test_duplicate_keys_and_ordered_senses(tmp_path):
    write(tmp_path, "lexicon.tsv", [("a", "noun", 1, "x", ""), ("a", "verb", 1, "y", ""),
                                    ("a", "noun", 2, "z", ""), ("a", "noun", 2, "w", "")])
    (issue,) = [i for i in glossary.check_tables(glossary.Attested(), root=tmp_path, complete=False)
                if not i.pending]
    assert "duplicate key ('a', 'noun', 2) (first on line 4)" in issue.detail


def test_blank_descriptions_are_pending(tmp_path):
    write(tmp_path, "entities.tsv", [("A", "PERSON", "", "")])
    found = [i for i in glossary.check_tables(glossary.Attested(), root=tmp_path, complete=False)
             if i.file == "entities.tsv"]
    assert [i.detail for i in found] == [f"line 2: empty {c} for 'A'" for c in ("en", "gloss")]
    assert all(i.pending for i in found)
    assert entity_glossary(root=tmp_path)["A", "PERSON"].en == ""  # a draft stays readable


@pytest.mark.parametrize("pos, flags, problems", [
    ("noun", [], 0),
    ("noun", ["archaic", "latinism", "poetic", "gallicism", "realm_term"], 0),
    ("noun", ["false_friend:boredom", "false_friend:trouble at sea"], 0),
    ("verb", ["verb:speech", "verb:motion"], 0),
    ("noun", ["verb:speech"], 1),
    ("verb", ["verb:"], 1),
    ("verb", ["verb:Speech"], 1),
    ("noun", ["false_friend"], 1),
    ("noun", ["false_friend: boredom"], 1),
    ("noun", ["archaic:x"], 1),
    ("noun", ["archaic", "archaic"], 1),
    ("noun", [""], 1),
])
def test_flag_vocabulary(pos, flags, problems):
    assert len(glossary.flag_issues(pos, flags)) == problems


# --- canto view ----------------------------------------------------------------------------


def test_canto_view_and_filters(root):
    edit(root, "lexicon.tsv", "selva\tnoun\t1\tgloss of selva\t",
         "selva\tnoun\t1\tforest\tpoetic,realm_term\nselva\tnoun\t2\tconfusion\tarchaic")
    edit(root, "lexicon.tsv", "piaggia\tnoun\t1\tgloss of piaggia\t",
         "piaggia\tnoun\t1\tslope\tfalse_friend:beach")
    g = canto("inferno", 1, glossary_root=root).glossary()
    assert [s.gloss_en for s in g.lexicon()["selva", "noun"]] == ["forest", "confusion"]
    assert ("selva", "noun") in g.lexicon(1, 3) and ("selva", "noun") not in g.lexicon(3, 3)
    assert [s.false_friends for s in g.false_friends()] == [("beach",)]
    assert g.false_friends(1, 12) == ()
    assert [s.sense_id for s in g.archaic(1, 3)] == [2]
    assert [s.lemma for s in g.realm_terms()] == ["selva"]
    assert "Virgilio" in [e.canonical for e in g.entities(79, 79)]
    assert [f.text for f in g.foreign()] == ["Miserere", "sub Iulio"]
    assert g.foreign(1, 60) == ()
    assert [senses[0].lemma for senses in g.token_senses(67, 1)] == ["rispondere"]
    with pytest.raises(ValueError, match="invalid line range"):
        g.entities(0, 1)


def test_foreign_glosses_belong_to_their_canto(root):
    g = canto("purgatorio", 26, glossary_root=root).glossary()
    assert {f.line for f in g.foreign()} == set(range(140, 148))
    assert [f.line for f in g.foreign(140, 140)] == [140]


def test_missing_tables(absent):
    with pytest.raises(FileNotFoundError, match="entities.tsv"):
        entity_glossary()
    with pytest.raises(FileNotFoundError, match="no glossary tables"):
        canto("inferno", 1).glossary()


# --- hash ----------------------------------------------------------------------------------


def test_hash_is_added_without_changing_the_layers(root, absent):
    plain = canto("inferno", 1).hashes()
    assert set(plain) == LAYERS
    with_glossary = canto("inferno", 1, glossary_root=root).hashes()
    assert set(with_glossary) == LAYERS | {"glossary"}
    assert {k: v for k, v in with_glossary.items() if k != "glossary"} == plain
    assert hashes.canto_hashes("inferno", 1, glossary_root=root) == with_glossary


def test_hash_covers_only_attested_rows(root):
    def digests():
        return [canto(*a, glossary_root=root).glossary().digest()
                for a in (("inferno", 1), ("purgatorio", 26))]

    before = digests()
    edit(root, "lexicon.tsv", "gloss of selva\t", "a wood\t")
    after = digests()
    assert after[0] != before[0] and after[1] == before[1]
    edit(root, "foreign.tsv", "gloss of Tan", "a gloss of Tan")
    last = digests()
    assert last[0] == after[0] and last[1] != after[1]


def test_hash_ignores_row_order_but_not_flags(root):
    c = canto("inferno", 1, glossary_root=root)
    before = c.glossary().digest()
    for name in glossary.TABLES:
        head, *rows = (root / name).read_text(encoding="utf-8").splitlines()
        (root / name).write_text("\n".join([head, *reversed(rows)]) + "\n", encoding="utf-8")
    assert c.glossary().digest() == before
    edit(root, "lexicon.tsv", "gloss of selva\t", "gloss of selva\tpoetic")
    assert c.glossary().digest() != before


# --- CLI -----------------------------------------------------------------------------------


def test_cli_text_glossary(root, capsys):
    assert main(["--glossary-root", str(root), "text", "glossary", "inferno", "1:1-3"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("1: Nel mezzo del cammin di nostra vita\n    mezzo (noun)  1. gloss of mezzo\n")
    assert main(["--glossary-root", str(root), "text", "glossary", "purgatorio", "26:140",
                 "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert set(data) == {"entities", "lexicon", "foreign"}
    assert data["foreign"][0]["text"] == "Tan m'abellis vostre cortes deman"


def test_cli_without_tables(absent, tmp_path, capsys):
    assert main(["text", "glossary", "inferno", "1:1"]) == 1
    assert "no glossary tables" in capsys.readouterr().err
    # Which words are foreign decides what coreference has to say, so only a draft without it passes.
    model = analysis.load("inferno", 1)
    for row in model.coref_rows():
        model.set_coref(row.coord, None)
    AnnotationStore(tmp_path / "draft").write(model, expected=None)
    assert main(["--annotation-root", str(tmp_path / "draft"), "check", "inferno", "-c", "1"]) == 0
    assert "Glossary: no tables yet, not checked" in capsys.readouterr().out


def test_cli_hash(root, capsys):
    assert main(["--glossary-root", str(root), "hash", "inferno", "1", "--format", "json"]) == 0
    assert "glossary" in json.loads(capsys.readouterr().out)


def test_check_tolerates_gaps_only_in_a_staged_root(root, monkeypatch, capsys):
    argv = ["check", "inferno", "-c", "1"]
    staged = ["--glossary-root", str(root), *argv]
    monkeypatch.setattr(_paths, "GLOSSARY_DIR", root)
    assert main(staged) == 0 == main(argv)
    assert "Glossary: 0 errors, 0 pending" in capsys.readouterr().out

    edit(root, "lexicon.tsv", "selva\tnoun\t1\tgloss of selva\t\n", "")
    assert main(staged) == 0
    captured = capsys.readouterr()
    assert "0 errors, 1 pending" in captured.out and "selva" in captured.err
    assert main(argv) == 1

    edit(root, "lexicon.tsv", "vita\tnoun\t1\tgloss of vita\t\n", "vita\tnoun\t1\tlife\tnew\n")
    assert main(staged) == 1
    assert "unknown flag 'new'" in capsys.readouterr().err


def test_check_reports_a_wrong_staged_path(tmp_path, capsys):
    assert main(["--glossary-root", str(tmp_path / "typo"), "check", "inferno", "-c", "1"]) == 1
    assert "no glossary tables under" in capsys.readouterr().err


def test_token_queries_and_cli_morph_gloss(root, capsys):
    g = canto("inferno", 1, glossary_root=root).glossary()
    assert [e.canonical for e in g.token_names(79, 5)] == ["Virgilio"]
    assert g.token_names(79, 4) == ()
    passage = canto("purgatorio", 26, glossary_root=root).glossary()
    assert [f.text for f in passage.token_foreign(140, 1)] == ["Tan m'abellis vostre cortes deman"]
    assert passage.token_foreign(140, 2) == ()

    command = ["--glossary-root", str(root), "text", "morph", "inferno", "1:79"]
    assert main(command) == 0
    plain = capsys.readouterr().out
    assert main([*command, "--gloss"]) == 0
    glossed = capsys.readouterr().out.splitlines()
    assert "        1. gloss of fonte" in glossed
    assert "        [Virgilio] PERSON  Virgilio EN: who it is" in glossed
    assert [r for r in glossed if not r.startswith(" " * 8)] == plain.splitlines()

    assert main([*command, "--gloss", "--format", "json"]) == 0
    rows = json.loads(capsys.readouterr().out)[0]["rows"]
    assert rows[4]["names"][0]["canonical"] == "Virgilio" and rows[4]["senses"] == []
    assert rows[7]["senses"][0]["gloss_en"] == "gloss of fonte"
    assert main([*command, "--format", "json"]) == 0
    assert "senses" not in json.loads(capsys.readouterr().out)[0]["rows"][0]


def test_cli_morph_gloss_names_the_part_of_a_fused_token(root, capsys):
    c = canto("inferno", 1)
    line, row = next((no, r) for no, rows in c.morph().items() for r in rows if r.pos == "verb+pronoun")
    assert main(["--glossary-root", str(root), "text", "morph", "inferno", f"1:{line}", "--gloss"]) == 0
    lemma = row.lemma.split("+")[0]
    assert f"        {lemma} (verb)  1. gloss of {lemma}" in capsys.readouterr().out.splitlines()


def test_tokens_join_morphology_and_glosses(root, absent):
    c = canto("inferno", 1, glossary_root=root)
    g = c.glossary()
    tokens = c.tokens()
    assert [(t.line, t.token, t.morph) for t in tokens] == [
        (no, i, row) for no, rows in c.morph().items() for i, row in enumerate(rows, 1)]
    assert all(t.senses == tuple(s for group in g.token_senses(t.line, t.token) for s in group)
               for t in tokens)
    verse = c.tokens(79)
    assert verse == c.tokens(79, 79) == tuple(t for t in tokens if t.line == 79)
    assert {t.line for t in c.tokens(1, 3)} == {1, 2, 3}
    name = verse[4]
    assert (name.word, name.names[0].canonical, name.senses) == ("Virgilio", "Virgilio", ())
    assert name.to_dict()["token"] == 5 and name.to_dict()["names"][0]["category"] == "PERSON"
    passage = canto("purgatorio", 26, glossary_root=root).tokens(140)
    assert [bool(t.foreign) for t in passage[:2]] == [True, False]
    for bad in ((0,), (3, 2), (1, 999)):
        with pytest.raises(ValueError, match="invalid line range"):
            c.tokens(*bad)
    with pytest.raises(FileNotFoundError):
        canto("inferno", 1).tokens(1)

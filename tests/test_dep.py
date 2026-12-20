"""Deterministic tests for Layer 4 dependency parsing/resolution (no model calls)."""

from dante_corpus import api, dep
from dante_corpus.morph import MorphRow

# Dependencies for Inferno I.1-3, matching PLAN.md's worked example (and dep/dep.py's system
# prompt). Head Line/Head Token are the authoritative citation; Head Word is a verification
# anchor only.
SAMPLE_TABLE = """\
| Line | Token | Word | Deprel | Head Line | Head Token | Head Word |
|---|---|---|---|---|---|---|
| 1 | 1 | Nel | case | 1 | 2 | mezzo |
| 1 | 2 | mezzo | obl | 2 | 2 | ritrovai |
| 1 | 3 | del | case | 1 | 4 | cammin |
| 1 | 4 | cammin | nmod | 1 | 2 | mezzo |
| 1 | 5 | di | case | 1 | 7 | vita |
| 1 | 6 | nostra | det:poss | 1 | 7 | vita |
| 1 | 7 | vita | nmod | 1 | 4 | cammin |
| 2 | 1 | mi | expl | 2 | 2 | ritrovai |
| 2 | 2 | ritrovai | root | 0 | 0 | - |
| 2 | 3 | per | case | 2 | 5 | selva |
| 2 | 4 | una | det | 2 | 5 | selva |
| 2 | 5 | selva | obl | 2 | 2 | ritrovai |
| 2 | 6 | oscura | amod | 2 | 5 | selva |
| 3 | 1 | ché | mark | 3 | 6 | smarrita |
| 3 | 2 | la | det | 3 | 4 | via |
| 3 | 3 | diritta | amod | 3 | 4 | via |
| 3 | 4 | via | nsubj | 3 | 6 | smarrita |
| 3 | 5 | era | aux | 3 | 6 | smarrita |
| 3 | 6 | smarrita | advcl | 2 | 2 | ritrovai |
"""


def _lines(start, end):
    lines = api.canto("inferno", 1).lines(start, end)
    return [line.no for line in lines], [line.text for line in lines]


# --- sentence_groups -----------------------------------------------------------------


def test_sentence_groups_basic():
    nos, texts = _lines(1, 9)
    assert dep.sentence_groups(nos, texts) == [[1, 2, 3], [4, 5, 6], [7, 8, 9]]


def test_sentence_groups_embedded_quote_no_break():
    texts = [
        'udì «Dolce Maria!»',
        "e poi continuò a parlare",
        "fino alla fine.",
    ]
    nos = [1, 2, 3]
    assert dep.sentence_groups(nos, texts) == [[1, 2, 3]]


def test_sentence_groups_flushes_final_group_without_terminal():
    nos, texts = [1, 2], ["riga senza punto", "altra riga"]
    assert dep.sentence_groups(nos, texts) == [[1, 2]]


def test_sentence_groups_cap_splits_at_soft_break():
    # 15 synthetic lines, no terminal punctuation until the very end, with a ';' at line 6.
    texts = ["riga" for _ in range(14)] + ["fine."]
    texts[5] = "riga;"
    nos = list(range(1, 16))
    groups = dep.sentence_groups(nos, texts, max_lines=12)
    assert groups == [[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12, 13, 14, 15]]


def test_sentence_groups_cap_hard_splits_without_soft_break():
    texts = ["riga" for _ in range(13)] + ["fine."]
    nos = list(range(1, 15))
    groups = dep.sentence_groups(nos, texts, max_lines=12)
    assert groups == [list(range(1, 13)), list(range(13, 15))]


# --- canon_header ----------------------------------------------------------------------


def test_canon_header():
    assert dep.canon_header("Head Line") == "head_line"
    assert dep.canon_header(" Deprel ") == "deprel"
    assert dep.canon_header("Relation") == "deprel"
    assert dep.canon_header("Reference Equivalent") is None


# --- resolve_chunk / validate_unit round trip -------------------------------------------


def test_resolve_chunk_round_trip():
    nos, texts = _lines(1, 3)
    rows_by_line, mismatches = dep.resolve_chunk(nos, texts, SAMPLE_TABLE)
    assert mismatches == []
    for no in nos:
        assert len(rows_by_line[no]) == len(api.canto("inferno", 1).line(no).tokens)
    root = rows_by_line[2][1]
    assert root.deprel == "root" and root.head_line == 0 and root.head_token == 0
    via = rows_by_line[3][3]  # token 4 = "via"
    assert via.word == "via" and via.deprel == "nsubj" and (via.head_line, via.head_token) == (3, 6)
    smarrita = rows_by_line[3][5]  # token 6 = "smarrita", cross-line head
    assert (smarrita.head_line, smarrita.head_token) == (2, 2)
    assert dep.validate_unit(nos, texts, rows_by_line) == []


def test_resolve_chunk_raises_without_table():
    try:
        dep.resolve_chunk([1], ["x"], "not a table")
    except ValueError:
        return
    raise AssertionError("expected ValueError for unparseable table")


def test_resolve_chunk_flags_head_word_mismatch():
    table = SAMPLE_TABLE.replace(
        "| 3 | 4 | via | nsubj | 3 | 6 | smarrita |",
        "| 3 | 4 | via | nsubj | 3 | 6 | WRONG |",
    )
    nos, texts = _lines(1, 3)
    _, mismatches = dep.resolve_chunk(nos, texts, table)
    assert len(mismatches) == 1
    assert "3.4" in mismatches[0] and "WRONG" in mismatches[0]


# --- validate_unit: hard checks ---------------------------------------------------------


def _unit(rows):
    """Group DepRows by line for validate_unit's rows_by_line argument."""
    by_line: dict[int, list[dep.DepRow]] = {}
    for row in rows:
        by_line.setdefault(row.line, []).append(row)
    return by_line


def test_validate_unit_flags_count():
    nos, texts = [1], ["Nel mezzo del"]
    rows = [dep.DepRow(1, 1, "Nel", "case", 1, 2)]  # only 1 row for 3 tokens
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert any(v.kind == "count" for v in violations)


def test_validate_unit_flags_word():
    nos, texts = [1], ["Nel mezzo"]
    rows = [
        dep.DepRow(1, 1, "Nel", "case", 1, 2),
        dep.DepRow(1, 2, "WRONG", "root", 0, 0),
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert any(v.kind == "word" for v in violations)


def test_validate_unit_flags_out_of_unit_head():
    nos, texts = [1], ["Nel mezzo"]
    rows = [
        dep.DepRow(1, 1, "Nel", "case", 5, 9),  # no line 5 in this unit
        dep.DepRow(1, 2, "mezzo", "root", 0, 0),
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert any(v.kind == "head" for v in violations)


def test_validate_unit_flags_self_head():
    nos, texts = [1], ["Nel mezzo"]
    rows = [
        dep.DepRow(1, 1, "Nel", "case", 1, 1),  # points at itself
        dep.DepRow(1, 2, "mezzo", "root", 0, 0),
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert any(v.kind == "head" for v in violations)


def test_validate_unit_flags_root_deprel_head_inconsistency():
    nos, texts = [1], ["Nel mezzo"]
    rows = [
        dep.DepRow(1, 1, "Nel", "case", 1, 2),
        dep.DepRow(1, 2, "mezzo", "nsubj", 0, 0),  # head 0 but not deprel root
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert any(v.kind == "head" for v in violations)


def test_validate_unit_flags_cycle():
    nos, texts = [1], ["uno due"]
    rows = [
        dep.DepRow(1, 1, "uno", "conj", 1, 2),
        dep.DepRow(1, 2, "due", "conj", 1, 1),  # 1<->2 cycle, no root at all
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    kinds = {v.kind for v in violations}
    assert "cycle" in kinds
    assert "root" in kinds  # no root reached either


def test_validate_unit_flags_missing_root():
    nos, texts = [1], ["Nel"]
    rows = [dep.DepRow(1, 1, "Nel", "case", 1, 1)]  # self-head, no root anywhere
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert any(v.kind == "root" for v in violations)


# --- validate_unit: soft checks ---------------------------------------------------------


def test_validate_unit_flags_unknown_deprel():
    nos, texts = [1], ["Nel mezzo"]
    rows = [
        dep.DepRow(1, 1, "Nel", "bogus", 1, 2),
        dep.DepRow(1, 2, "mezzo", "root", 0, 0),
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert any(v.kind == "vocab" and "bogus" in v.detail for v in violations)


def test_validate_unit_flags_multiple_roots_as_soft():
    nos, texts = [1], ["uno due"]
    rows = [
        dep.DepRow(1, 1, "uno", "root", 0, 0),
        dep.DepRow(1, 2, "due", "root", 0, 0),
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert any(v.kind == "tag" and "root" in v.detail for v in violations)
    assert not any(v.kind in ("count", "word", "head", "cycle") for v in violations)


def test_validate_unit_flags_non_nominal_relcl_head():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["che corre"]
    rows = [
        dep.DepRow(1, 1, "che", "nsubj", 1, 2),
        dep.DepRow(1, 2, "corre", "acl:relcl", 1, 1),  # head "che" is a pronoun: fine
    ]
    morph_rows = {1: [MorphRow(word="che", pos="conjunction"), MorphRow(word="corre", pos="verb")]}
    violations = dep.validate_unit(nos, texts, _unit(rows), morph_rows=morph_rows)
    assert any(v.kind == "tag" and "acl:relcl" in v.detail for v in violations)


def test_validate_unit_accepts_nominal_relcl_head():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["via che corre"]
    rows = [
        dep.DepRow(1, 1, "via", "root", 0, 0),
        dep.DepRow(1, 2, "che", "nsubj", 1, 3),
        dep.DepRow(1, 3, "corre", "acl:relcl", 1, 1),  # head "via" is a noun: fine
    ]
    morph_rows = {
        1: [
            MorphRow(word="via", pos="noun"),
            MorphRow(word="che", pos="pronoun"),
            MorphRow(word="corre", pos="verb"),
        ]
    }
    violations = dep.validate_unit(nos, texts, _unit(rows), morph_rows=morph_rows)
    assert not any(v.kind == "tag" and "acl:relcl" in v.detail for v in violations)


# --- index / np_role ---------------------------------------------------------------------


def test_index_and_np_role():
    from dante_corpus.np import NPSpan

    data = {3: (
        dep.DepRow(3, 2, "la", "det", 3, 4),
        dep.DepRow(3, 3, "diritta", "amod", 3, 4),
        dep.DepRow(3, 4, "via", "nsubj", 3, 6),
    )}
    idx = dep.index(data)
    span = NPSpan(line=3, start=2, end=4, head=4, text="la diritta via")
    assert dep.np_role(span, idx) == "nsubj"

    missing = NPSpan(line=9, start=1, end=1, head=1, text="x")
    assert dep.np_role(missing, idx) == ""


# --- artifact I/O --------------------------------------------------------------------------


def test_write_load_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(dep, "DEP_DIR", tmp_path)
    rows = [
        dep.DepRow(1, 1, "Nel", "case", 1, 2),
        dep.DepRow(1, 2, "mezzo", "root", 0, 0),
    ]
    dep.write_dep("inferno", 1, [(1, rows)])
    assert dep.has_dep("inferno", 1)
    loaded = dep.load_dep("inferno", 1)
    assert loaded[1] == tuple(rows)


def test_validate_unit_flags_two_obj_children_as_soft():
    nos, texts = [1], ["vide Isara ed Era"]
    rows = [
        dep.DepRow(1, 1, "vide", "root", 0, 0),
        dep.DepRow(1, 2, "Isara", "obj", 1, 1),
        dep.DepRow(1, 3, "ed", "cc", 1, 4),
        dep.DepRow(1, 4, "Era", "obj", 1, 1),  # flattened coordination: two obj on one predicate
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    tags = [v for v in violations if v.kind == "tag" and "obj children" in v.detail]
    assert len(tags) == 1
    assert "1.2 'Isara'" in tags[0].detail and "1.4 'Era'" in tags[0].detail
    assert not any(v.kind in ("count", "word", "head", "cycle", "root") for v in violations)


def test_validate_unit_accepts_coordinated_obj_as_conj():
    nos, texts = [1], ["vide Isara ed Era"]
    rows = [
        dep.DepRow(1, 1, "vide", "root", 0, 0),
        dep.DepRow(1, 2, "Isara", "obj", 1, 1),
        dep.DepRow(1, 3, "ed", "cc", 1, 4),
        dep.DepRow(1, 4, "Era", "conj", 1, 2),  # UD shape: later conjunct hangs off the first
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert not any("obj children" in v.detail for v in violations)


def test_validate_unit_counts_obj_children_per_predicate():
    nos, texts = [1], ["vide Isara ed Era vide Senna"]
    rows = [
        dep.DepRow(1, 1, "vide", "root", 0, 0),
        dep.DepRow(1, 2, "Isara", "obj", 1, 1),
        dep.DepRow(1, 3, "ed", "cc", 1, 4),
        dep.DepRow(1, 4, "Era", "conj", 1, 2),
        dep.DepRow(1, 5, "vide", "conj", 1, 1),
        dep.DepRow(1, 6, "Senna", "obj", 1, 5),  # a second predicate's own single obj is fine
    ]
    violations = dep.validate_unit(nos, texts, _unit(rows))
    assert not any("obj children" in v.detail for v in violations)


# --- coordinators (pattern 16) ---------------------------------------------------------


def _coordinator_tags(rows, morph_rows=None, text="travaglie e pene"):
    violations = dep.validate_unit([1], [text], _unit(rows), morph_rows=morph_rows)
    return [v for v in violations if v.kind == "tag" and ("cc " in v.detail or "in conj" in v.detail)]


def test_validate_unit_flags_cc_left_on_the_earlier_conjunct():
    rows = [
        dep.DepRow(1, 1, "travaglie", "root", 0, 0),
        dep.DepRow(1, 2, "e", "cc", 1, 1),  # Inf. 7:20 before pattern 16
        dep.DepRow(1, 3, "pene", "conj", 1, 1),
    ]
    tags = _coordinator_tags(rows)
    assert len(tags) == 1 and "before 1.3 'pene'" in tags[0].detail


def test_validate_unit_accepts_cc_on_the_following_conjunct():
    rows = [
        dep.DepRow(1, 1, "travaglie", "root", 0, 0),
        dep.DepRow(1, 2, "e", "cc", 1, 3),
        dep.DepRow(1, 3, "pene", "conj", 1, 1),
    ]
    assert _coordinator_tags(rows) == []


def test_validate_unit_flags_cc_left_behind_in_a_nested_coordination():
    # The later conjunct hangs off the head itself, not off the first conjunct.
    rows = [
        dep.DepRow(1, 1, "nere", "root", 0, 0),
        dep.DepRow(1, 2, "bramose", "conj", 1, 1),
        dep.DepRow(1, 3, "e", "cc", 1, 2),
        dep.DepRow(1, 4, "correnti", "conj", 1, 2),
    ]
    tags = _coordinator_tags(rows, text="nere bramose e correnti")
    assert len(tags) == 1 and "before 1.4 'correnti'" in tags[0].detail


def test_validate_unit_flags_a_conjunction_in_conj():
    from dante_corpus.morph import MorphRow
    nos, texts = [1], ["E altro disse"]
    rows = [
        dep.DepRow(1, 1, "E", "conj", 1, 3),  # Inf. 9:34 before pattern 16
        dep.DepRow(1, 2, "altro", "obj", 1, 3),
        dep.DepRow(1, 3, "disse", "root", 0, 0),
    ]
    morph_rows = {1: [MorphRow(word="E", pos="conjunction"), MorphRow(word="altro", pos="pronoun"),
                      MorphRow(word="disse", pos="verb")]}
    tags = _coordinator_tags(rows, morph_rows, text=texts[0])
    assert len(tags) == 1 and "(a coordinator is cc)" in tags[0].detail
    rows[0] = dep.DepRow(1, 1, "E", "cc", 1, 3)
    assert _coordinator_tags(rows, morph_rows, text=texts[0]) == []


def test_validate_unit_flags_a_case_after_its_head():
    nos, texts = [1], ["Parole furon queste del mio duca"]
    rows = [
        dep.DepRow(1, 1, "Parole", "attr", 1, 2),
        dep.DepRow(1, 2, "furon", "root", 0, 0),
        dep.DepRow(1, 3, "queste", "nsubj", 1, 2),
        dep.DepRow(1, 4, "del", "case", 1, 1),  # Purg. 18:112 before pattern 18
        dep.DepRow(1, 5, "mio", "det:poss", 1, 6),
        dep.DepRow(1, 6, "duca", "nmod", 1, 1),
    ]
    tags = [v for v in dep.validate_unit(nos, texts, _unit(rows)) if "after its head" in v.detail]
    assert len(tags) == 1 and "'del'" in tags[0].detail
    rows[3] = dep.DepRow(1, 4, "del", "case", 1, 6)
    assert [v for v in dep.validate_unit(nos, texts, _unit(rows)) if "after its head" in v.detail] == []


def test_validate_unit_flags_a_verb_as_advmod():
    from dante_corpus.morph import MorphRow
    nos, texts = [1], ["Da indi scese folgorando"]
    rows = [
        dep.DepRow(1, 1, "Da", "case", 1, 2),
        dep.DepRow(1, 2, "indi", "obl", 1, 3),
        dep.DepRow(1, 3, "scese", "root", 0, 0),
        dep.DepRow(1, 4, "folgorando", "advmod", 1, 3),  # Par. 6:70 before pattern 24
    ]
    morph_rows = {1: [MorphRow(word="Da", pos="preposition"), MorphRow(word="indi", pos="adverb"),
                      MorphRow(word="scese", pos="verb", person="3", number="sg.",
                               tense="remote past", mood="indicative"),
                      MorphRow(word="folgorando", pos="verb", mood="gerund")]}

    def tags():
        return [v for v in dep.validate_unit(nos, texts, _unit(rows), morph_rows=morph_rows)
                if "as advmod" in v.detail]

    assert len(tags()) == 1 and "'folgorando'" in tags()[0].detail
    rows[3] = dep.DepRow(1, 4, "folgorando", "advcl", 1, 3)
    assert tags() == []


def test_validate_unit_flags_a_verb_as_nominal_subject():
    from dante_corpus.morph import MorphRow
    nos, texts = [1], ["pianger ti conven"]
    rows = [
        dep.DepRow(1, 1, "pianger", "nsubj", 1, 3),  # Purg. 30:57 before pattern 25
        dep.DepRow(1, 2, "ti", "iobj", 1, 3),
        dep.DepRow(1, 3, "conven", "root", 0, 0),
    ]
    morph_rows = {1: [MorphRow(word="pianger", pos="verb", mood="infinitive"),
                      MorphRow(word="ti", pos="pronoun", person="2", number="sg."),
                      MorphRow(word="conven", pos="verb", person="3", number="sg.",
                               tense="present", mood="indicative")]}

    def tags():
        return [v for v in dep.validate_unit(nos, texts, _unit(rows), morph_rows=morph_rows)
                if "heading a subject" in v.detail]

    assert len(tags()) == 1 and "'pianger' as nsubj" in tags()[0].detail
    rows[0] = dep.DepRow(1, 1, "pianger", "csubj", 1, 3)
    assert tags() == []


def test_validate_unit_flags_a_verb_as_nominal_complement():
    from dante_corpus.morph import MorphRow
    nos, texts = [1], ["rigiunse al letto suo per ricorcarsi"]
    rows = [
        dep.DepRow(1, 1, "rigiunse", "root", 0, 0),
        dep.DepRow(1, 2, "al", "case", 1, 3),
        dep.DepRow(1, 3, "letto", "obl", 1, 1),
        dep.DepRow(1, 4, "suo", "det:poss", 1, 3),
        dep.DepRow(1, 5, "per", "mark", 1, 6),
        dep.DepRow(1, 6, "ricorcarsi", "obl", 1, 1),  # Purg. 10:15 before pattern 26
    ]
    morph_rows = {1: [MorphRow(word="rigiunse", pos="verb", person="3", number="sg.",
                               tense="remote past", mood="indicative"),
                      MorphRow(word="al", pos="preposition+article"),
                      MorphRow(word="letto", pos="noun", gender="m.", number="sg."),
                      MorphRow(word="suo", pos="adjective"),
                      MorphRow(word="per", pos="preposition"),
                      MorphRow(word="ricorcarsi", pos="verb+pronoun", mood="infinitive")]}

    def tags():
        return [v for v in dep.validate_unit(nos, texts, _unit(rows), morph_rows=morph_rows)
                if "heads a clause" in v.detail]

    assert len(tags()) == 1 and "'ricorcarsi' as obl" in tags()[0].detail
    rows[5] = dep.DepRow(1, 6, "ricorcarsi", "advcl", 1, 1)
    assert tags() == []


def test_validate_unit_flags_a_verb_as_appositive_or_adnominal_with_an_argument():
    from dante_corpus.morph import MorphRow
    nos, texts = [1], ["ne li occhi dal sol percossi"]
    rows = [
        dep.DepRow(1, 1, "ne", "case", 1, 3),
        dep.DepRow(1, 2, "li", "det", 1, 3),
        dep.DepRow(1, 3, "occhi", "root", 0, 0),
        dep.DepRow(1, 4, "dal", "case", 1, 5),
        dep.DepRow(1, 5, "sol", "obl", 1, 6),
        dep.DepRow(1, 6, "percossi", "amod", 1, 3),  # Purg. 32:11 before pattern 27
    ]
    morph_rows = {1: [MorphRow(word="ne", pos="preposition"),
                      MorphRow(word="li", pos="article"),
                      MorphRow(word="occhi", pos="noun", gender="m.", number="pl."),
                      MorphRow(word="dal", pos="preposition+article"),
                      MorphRow(word="sol", pos="noun", gender="m.", number="sg."),
                      MorphRow(word="percossi", pos="verb", gender="m.", number="pl.",
                               tense="past", mood="participle")]}

    def tags():
        return [v for v in dep.validate_unit(nos, texts, _unit(rows), morph_rows=morph_rows)
                if "heads a clause" in v.detail or "heading a clause" in v.detail]

    assert len(tags()) == 1 and "'percossi' as amod" in tags()[0].detail
    rows[5] = dep.DepRow(1, 6, "percossi", "appos", 1, 3)
    assert len(tags()) == 1 and "'percossi' as appos" in tags()[0].detail
    rows[5] = dep.DepRow(1, 6, "percossi", "acl", 1, 3)
    assert tags() == []
    rows[4] = dep.DepRow(1, 5, "sol", "nmod", 1, 3)  # no argument of its own: amod is fine
    rows[5] = dep.DepRow(1, 6, "percossi", "amod", 1, 3)
    assert tags() == []


def test_validate_unit_flags_a_coordinator_cut_off_from_its_conjunct():
    nos, texts = [1], ["indi donne gridavano e mariti"]
    rows = [
        dep.DepRow(1, 1, "indi", "advmod", 1, 3),
        dep.DepRow(1, 2, "donne", "nsubj", 1, 3),
        dep.DepRow(1, 3, "gridavano", "root", 0, 0),
        dep.DepRow(1, 4, "e", "cc", 1, 2),  # Purg. 25:134 before pattern 21
        dep.DepRow(1, 5, "mariti", "nsubj", 1, 3),
    ]
    tags = [v for v in dep.validate_unit(nos, texts, _unit(rows)) if "cut off" in v.detail]
    assert len(tags) == 1 and "[gridavano]" in tags[0].detail
    rows[3] = dep.DepRow(1, 4, "e", "cc", 1, 5)
    rows[4] = dep.DepRow(1, 5, "mariti", "conj", 1, 2)
    assert [v for v in dep.validate_unit(nos, texts, _unit(rows)) if "cut off" in v.detail] == []


def _root_tags(nos, texts, rows):
    return [v for v in dep.validate_unit(nos, texts, _unit(rows)) if "root tokens" in v.detail]


def test_validate_unit_tolerates_a_root_on_each_side_of_a_quote_it_starts_inside():
    # Inf. 5:67 — the last sentence of a quote opened in the previous unit, then narration
    nos, texts = [1], ["Vedi Parìs, Tristano»; e mille ombre mostrommi"]
    rows = [
        dep.DepRow(1, 1, "Vedi", "root", 0, 0),
        dep.DepRow(1, 2, "Parìs", "obj", 1, 1),
        dep.DepRow(1, 3, "Tristano", "conj", 1, 2),
        dep.DepRow(1, 4, "e", "cc", 1, 7),
        dep.DepRow(1, 5, "mille", "nummod", 1, 6),
        dep.DepRow(1, 6, "ombre", "obj", 1, 7),
        dep.DepRow(1, 7, "mostrommi", "root", 0, 0),
    ]
    assert _root_tags(nos, texts, rows) == []


def test_validate_unit_flags_a_second_root_in_a_quote_inside_the_unit():
    # a quote opened and closed in the unit has its inquit there too: a missed `ccomp`
    nos, texts = [1], ["e disse: «Vedi Parìs»"]
    rows = [
        dep.DepRow(1, 1, "e", "cc", 1, 2),
        dep.DepRow(1, 2, "disse", "root", 0, 0),
        dep.DepRow(1, 3, "Vedi", "root", 0, 0),
        dep.DepRow(1, 4, "Parìs", "obj", 1, 3),
    ]
    assert len(_root_tags(nos, texts, rows)) == 1
    rows[2] = dep.DepRow(1, 3, "Vedi", "ccomp", 1, 2)
    assert _root_tags(nos, texts, rows) == []


def test_validate_unit_flags_two_roots_on_the_same_side_of_a_quote_edge():
    nos, texts = [1], ["Vedi Parìs»; e tacque e mostrommi"]
    rows = [
        dep.DepRow(1, 1, "Vedi", "root", 0, 0),
        dep.DepRow(1, 2, "Parìs", "obj", 1, 1),
        dep.DepRow(1, 3, "e", "cc", 1, 4),
        dep.DepRow(1, 4, "tacque", "root", 0, 0),
        dep.DepRow(1, 5, "e", "cc", 1, 6),
        dep.DepRow(1, 6, "mostrommi", "root", 0, 0),
    ]
    assert len(_root_tags(nos, texts, rows)) == 1


# --- subject agreement (Layer 2-aware soft check) ------------------------------------


def _agreement(nos, texts, rows, morph_rows):
    violations = dep.validate_unit(nos, texts, _unit(rows), morph_rows=morph_rows)
    return [v for v in violations if "disagrees with head" in v.detail]


def test_validate_unit_flags_subject_person_disagreement():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["rui Anfïarao"]
    rows = [
        dep.DepRow(1, 1, "rui", "root", 0, 0),
        dep.DepRow(1, 2, "Anfïarao", "nsubj", 1, 1),  # a vocative, not the 2sg verb's subject
    ]
    morph_rows = {
        1: [
            MorphRow(word="rui", lemma="ruere", pos="verb", number="sg.", person="2",
                     tense="present", mood="indicative"),
            MorphRow(word="Anfïarao", lemma="Anfiarao", pos="proper noun", number="sg."),
        ]
    }
    flagged = _agreement(nos, texts, rows, morph_rows)
    assert len(flagged) == 1
    assert "person 3 vs 2" in flagged[0].detail


def test_validate_unit_flags_subject_number_disagreement():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["altri guidi"]
    rows = [
        dep.DepRow(1, 1, "altri", "nsubj", 1, 2),
        dep.DepRow(1, 2, "guidi", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="altri", lemma="altri", pos="pronoun", number="pl."),
            MorphRow(word="guidi", lemma="guidare", pos="verb", number="sg.", person="3"),
        ]
    }
    flagged = _agreement(nos, texts, rows, morph_rows)
    assert len(flagged) == 1
    assert "number pl. vs sg." in flagged[0].detail


def test_validate_unit_accepts_agreeing_subject():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["via corre"]
    rows = [
        dep.DepRow(1, 1, "via", "nsubj", 1, 2),
        dep.DepRow(1, 2, "corre", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="via", lemma="via", pos="noun", number="sg."),
            MorphRow(word="corre", lemma="correre", pos="verb", number="sg.", person="3"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_relative_pronoun_subject():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["tu che onori"]
    rows = [
        dep.DepRow(1, 1, "tu", "root", 0, 0),
        dep.DepRow(1, 2, "che", "nsubj", 1, 3),  # person comes from the antecedent "tu"
        dep.DepRow(1, 3, "onori", "acl:relcl", 1, 1),
    ]
    morph_rows = {
        1: [
            MorphRow(word="tu", lemma="tu", pos="pronoun", number="sg.", person="2"),
            MorphRow(word="che", lemma="che", pos="relative pronoun", number="sg."),
            MorphRow(word="onori", lemma="onorare", pos="verb", number="sg.", person="2"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_coordinated_subject():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["superbia e invidia sono"]
    rows = [
        dep.DepRow(1, 1, "superbia", "nsubj", 1, 4),
        dep.DepRow(1, 2, "e", "cc", 1, 3),
        dep.DepRow(1, 3, "invidia", "conj", 1, 1),  # coordination agrees as a whole
        dep.DepRow(1, 4, "sono", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="superbia", lemma="superbia", pos="noun", number="sg."),
            MorphRow(word="e", lemma="e", pos="conjunction"),
            MorphRow(word="invidia", lemma="invidia", pos="noun", number="sg."),
            MorphRow(word="sono", lemma="essere", pos="verb", number="pl.", person="3"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_fused_non_finite_token():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["è aprirmi"]
    rows = [
        dep.DepRow(1, 1, "è", "root", 0, 0),
        dep.DepRow(1, 2, "aprirmi", "nsubj", 1, 1),  # 1sg is the enclitic *mi*, not the verb
    ]
    morph_rows = {
        1: [
            MorphRow(word="è", lemma="essere", pos="verb", number="sg.", person="3",
                     tense="present", mood="indicative"),
            MorphRow(word="aprirmi", lemma="aprire+mi", pos="verb+pronoun", number="sg.",
                     person="1"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_inclusive_plural_head():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["amendue mostravam"]
    rows = [
        dep.DepRow(1, 1, "amendue", "nsubj", 1, 2),  # "both of us": one member names the group
        dep.DepRow(1, 2, "mostravam", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="amendue", lemma="amendue", pos="pronoun", number="pl."),
            MorphRow(word="mostravam", lemma="mostrare", pos="verb", number="pl.", person="1",
                     tense="imperfect", mood="indicative"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_non_verb_head():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["nome fu vosco"]
    rows = [
        dep.DepRow(1, 1, "nome", "nsubj", 1, 3),  # copular clause: the predicate heads it
        dep.DepRow(1, 2, "fu", "cop", 1, 3),
        dep.DepRow(1, 3, "vosco", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="nome", lemma="nome", pos="noun", number="sg."),
            MorphRow(word="fu", lemma="essere", pos="verb", number="sg.", person="3",
                     tense="remote past", mood="indicative"),
            MorphRow(word="vosco", lemma="voi+con", pos="pronoun+preposition", number="pl.",
                     person="2"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_non_finite_head():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["altri andare"]
    rows = [
        dep.DepRow(1, 1, "altri", "nsubj", 1, 2),
        dep.DepRow(1, 2, "andare", "root", 0, 0),  # infinitive asserts no person/number
    ]
    morph_rows = {
        1: [
            MorphRow(word="altri", lemma="altri", pos="pronoun", number="pl."),
            MorphRow(word="andare", lemma="andare", pos="verb", mood="infinitive"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


# --- the exclusions that closed the rule's 18-position residue (2026-08-14) ------------


def test_validate_unit_skips_flagged_ad_sensum_subject():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["la gente si parton"]
    rows = [
        dep.DepRow(1, 1, "la", "det", 1, 2),
        dep.DepRow(1, 2, "gente", "nsubj", 1, 4),
        dep.DepRow(1, 3, "si", "expl", 1, 4),
        dep.DepRow(1, 4, "parton", "root", 0, 0),
    ]

    def morph(note: str) -> dict:
        return {
            1: [
                MorphRow(word="la", lemma="lo", pos="article", number="sg."),
                MorphRow(word="gente", lemma="gente", pos="noun", number="sg.", note=note),
                MorphRow(word="si", lemma="si", pos="pronoun", number="pl."),
                MorphRow(word="parton", lemma="partire", pos="verb", number="pl.", person="3",
                         tense="present", mood="indicative"),
            ]
        }

    # The flag is a hand-verified per-row exemption, not a blanket rule for the word.
    assert _agreement(nos, texts, rows, morph("AD_SENSUM")) == []
    assert len(_agreement(nos, texts, rows, morph(""))) == 1


def test_validate_unit_skips_foreign_flagged_token():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["Raphel zabi"]
    rows = [
        dep.DepRow(1, 1, "Raphel", "nsubj", 1, 2),
        dep.DepRow(1, 2, "zabi", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="Raphel", lemma="Raphel", pos="noun", number="sg.",
                     note="proper noun, FOREIGN"),
            MorphRow(word="zabi", lemma="sapere", pos="verb", number="sg.", person="2",
                     tense="present", mood="indicative", note="distortion, FOREIGN"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_distributive_subject():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["vanno ciascuna"]
    rows = [
        dep.DepRow(1, 1, "vanno", "root", 0, 0),
        dep.DepRow(1, 2, "ciascuna", "nsubj", 1, 1),  # resumes the plural one member at a time
    ]
    morph_rows = {
        1: [
            MorphRow(word="vanno", lemma="andare", pos="verb", number="pl.", person="3",
                     tense="present", mood="indicative"),
            MorphRow(word="ciascuna", lemma="ciascuno", pos="pronoun", number="sg."),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_phrase_internal_coordination():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["uno e altro coro parver"]
    rows = [
        dep.DepRow(1, 1, "uno", "nmod", 1, 4),
        dep.DepRow(1, 2, "e", "cc", 1, 4),
        dep.DepRow(1, 3, "altro", "nmod", 1, 4),
        dep.DepRow(1, 4, "coro", "nsubj", 1, 5),  # one noun, two coordinated choirs
        dep.DepRow(1, 5, "parver", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="uno", lemma="uno", pos="numeral", number="sg."),
            MorphRow(word="e", lemma="e", pos="conjunction"),
            MorphRow(word="altro", lemma="altro", pos="adjective", number="sg."),
            MorphRow(word="coro", lemma="coro", pos="noun", number="sg."),
            MorphRow(word="parver", lemma="parere", pos="verb", number="pl.", person="3",
                     tense="remote past", mood="indicative"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_comitative_plural_head():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["necesse con contingente fenno"]
    rows = [
        dep.DepRow(1, 1, "necesse", "nsubj", 1, 4),
        dep.DepRow(1, 2, "con", "case", 1, 3),
        dep.DepRow(1, 3, "contingente", "obl", 1, 4),
        dep.DepRow(1, 4, "fenno", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="necesse", lemma="necessario", pos="noun", number="sg."),
            MorphRow(word="con", lemma="con", pos="preposition"),
            MorphRow(word="contingente", lemma="contingente", pos="noun", number="sg."),
            MorphRow(word="fenno", lemma="fare", pos="verb", number="pl.", person="3",
                     tense="remote past", mood="indicative"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []
    # Without the comitative phrase the same pair stays in scope.
    bare = [dep.DepRow(1, 1, "necesse", "nsubj", 1, 2),
            dep.DepRow(1, 2, "fenno", "root", 0, 0)]
    bare_morph = {1: [morph_rows[1][0], morph_rows[1][3]]}
    assert len(_agreement([1], ["necesse fenno"], bare, bare_morph)) == 1


def test_validate_unit_skips_quantified_measure_subject():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["cento miglia sazia"]
    rows = [
        dep.DepRow(1, 1, "cento", "nummod", 1, 2),
        dep.DepRow(1, 2, "miglia", "nsubj", 1, 3),  # a hundred miles, read as one measure
        dep.DepRow(1, 3, "sazia", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="cento", lemma="cento", pos="numeral"),
            MorphRow(word="miglia", lemma="miglio", pos="noun", number="pl."),
            MorphRow(word="sazia", lemma="saziare", pos="verb", number="sg.", person="3",
                     tense="present", mood="indicative"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_copula_agreeing_with_predicate_nominal():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["la prova son le opere"]
    rows = [
        dep.DepRow(1, 1, "la", "det", 1, 2),
        dep.DepRow(1, 2, "prova", "nsubj", 1, 3),
        dep.DepRow(1, 3, "son", "root", 0, 0),
        dep.DepRow(1, 4, "le", "det", 1, 5),
        dep.DepRow(1, 5, "opere", "attr", 1, 3),  # the verb agrees with its complement
    ]
    morph_rows = {
        1: [
            MorphRow(word="la", lemma="lo", pos="article", number="sg."),
            MorphRow(word="prova", lemma="prova", pos="noun", number="sg."),
            MorphRow(word="son", lemma="essere", pos="verb", number="pl.", person="3",
                     tense="present", mood="indicative"),
            MorphRow(word="le", lemma="lo", pos="article", number="pl."),
            MorphRow(word="opere", lemma="opera", pos="noun", number="pl."),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_skips_impersonal_si_with_postposed_subject():
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["non si convenia salmi"]
    rows = [
        dep.DepRow(1, 1, "non", "advmod", 1, 3),
        dep.DepRow(1, 2, "si", "expl", 1, 3),
        dep.DepRow(1, 3, "convenia", "root", 0, 0),
        dep.DepRow(1, 4, "salmi", "nsubj", 1, 3),
    ]
    morph_rows = {
        1: [
            MorphRow(word="non", lemma="non", pos="adverb"),
            MorphRow(word="si", lemma="si", pos="pronoun", number="sg.", note="impersonal"),
            MorphRow(word="convenia", lemma="convenire", pos="verb", number="sg.", person="3",
                     tense="imperfect", mood="indicative"),
            MorphRow(word="salmi", lemma="salmo", pos="noun", number="pl."),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_accepts_coordinated_subject_agreeing_with_one_conjunct():
    """"Tosto che 'l duca e io nel legno fui" (inferno 8:28): Italian lets a finite verb agree
    with one member of a coordinated subject, in either direction, so the person test is
    satisfied by any conjunct."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["'l duca e io fui"]
    rows = [
        dep.DepRow(1, 1, "duca", "nsubj", 1, 4),
        dep.DepRow(1, 2, "e", "cc", 1, 3),
        dep.DepRow(1, 3, "io", "conj", 1, 1),
        dep.DepRow(1, 4, "fui", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="duca", lemma="duca", pos="noun", number="sg."),
            MorphRow(word="e", lemma="e", pos="conjunction"),
            MorphRow(word="io", lemma="io", pos="pronoun", number="sg.", person="1"),
            MorphRow(word="fui", lemma="essere", pos="verb", number="sg.", person="1"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_reports_a_coordination_no_conjunct_of_which_agrees():
    """A coordination has a person even though it has no fixed number: when *no* member carries
    the head's person, the attachment is a real question."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["'l duca e Virgilio fui"]
    rows = [
        dep.DepRow(1, 1, "duca", "nsubj", 1, 4),
        dep.DepRow(1, 2, "e", "cc", 1, 3),
        dep.DepRow(1, 3, "Virgilio", "conj", 1, 1),
        dep.DepRow(1, 4, "fui", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="duca", lemma="duca", pos="noun", number="sg."),
            MorphRow(word="e", lemma="e", pos="conjunction"),
            MorphRow(word="Virgilio", lemma="Virgilio", pos="noun", number="sg."),
            MorphRow(word="fui", lemma="essere", pos="verb", number="sg.", person="1"),
        ]
    }
    assert [v.detail for v in _agreement(nos, texts, rows, morph_rows)] == [
        "nsubj 1.1 'duca' disagrees with head 1.4 'fui': person 3 vs 1"
    ]


def test_validate_unit_reports_a_third_person_subject_under_a_first_plural_head():
    """Rule CR: the "1/2 plural head admits a singular member" exclusion covers the *number*
    test, not the person one. "Ciò ch'io dicea … contrario suon **prendemo**" (purgatorio
    20:102): `Ciò` is the subject of the first conjunct, and no "we" has a lone third person in
    it."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["Ciò prendemo"]
    rows = [
        dep.DepRow(1, 1, "Ciò", "nsubj", 1, 2),
        dep.DepRow(1, 2, "prendemo", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="Ciò", lemma="ciò", pos="pronoun", number="sg."),
            MorphRow(word="prendemo", lemma="prendere", pos="verb", number="pl.", person="1"),
        ]
    }
    assert [v.detail for v in _agreement(nos, texts, rows, morph_rows)] == [
        "nsubj 1.1 'Ciò' disagrees with head 1.2 'prendemo': person 3 vs 1"
    ]


def test_validate_unit_accepts_a_first_person_singular_under_a_first_plural_head():
    """The exclusion still stands for a subject that *could* be one member of the plural — the
    reduced "io [e tu] andiamo" the rule was written for."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["io andiamo"]
    rows = [
        dep.DepRow(1, 1, "io", "nsubj", 1, 2),
        dep.DepRow(1, 2, "andiamo", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="io", lemma="io", pos="pronoun", number="sg.", person="1"),
            MorphRow(word="andiamo", lemma="andare", pos="verb", number="pl.", person="1"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_accepts_a_quantifier_resuming_a_first_plural_subject():
    """"A seder ci **ponemmo** ivi **ambedui**" (purgatorio 4:52): `ambedue`/`amendue` and the
    distributive `uno` stand in for the whole of a "we" the verb already carries."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["ponemmo ambedui"]
    rows = [
        dep.DepRow(1, 1, "ponemmo", "root", 0, 0),
        dep.DepRow(1, 2, "ambedui", "nsubj", 1, 1),
    ]
    morph_rows = {
        1: [
            MorphRow(word="ponemmo", lemma="porre", pos="verb", number="pl.", person="1"),
            MorphRow(word="ambedui", lemma="ambedue", pos="adjective", number="pl."),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


# --- Purgatorio 21-25 read: rule CV -----------------------------------------------------


def test_validate_unit_reports_a_third_person_coordination_under_a_first_plural_head():
    """Rule CV: the 1/2-plural exclusion delegated the coordinate case to the conjunct branch's
    person test, but *returned* before that branch could run. "Né 'l dir l'andar, né l'andar lui
    più lento / facea, ma ragionando **andavam** forte" (purgatorio 24:2): no member of the
    coordination is a "we"."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["'l dir l'andar andavam"]
    rows = [
        dep.DepRow(1, 1, "dir", "conj", 1, 2),
        dep.DepRow(1, 2, "andar", "nsubj", 1, 3),
        dep.DepRow(1, 3, "andavam", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="dir", lemma="dire", pos="noun", number="sg."),
            MorphRow(word="andar", lemma="andare", pos="noun", number="sg."),
            MorphRow(word="andavam", lemma="andare", pos="verb", number="pl.", person="1"),
        ]
    }
    assert [v.detail for v in _agreement(nos, texts, rows, morph_rows)] == [
        "nsubj 1.2 'andar' disagrees with head 1.3 'andavam': person 3 vs 1"
    ]


def test_validate_unit_accepts_a_coordination_whose_nested_conjunct_carries_the_person():
    """Rule CV's other half: a coordination is a **chain**. "La bella donna … e Stazio e io
    seguitavam" (purgatorio 32:28) hangs `io` under `Stazio` under `donna`, so the member that
    carries the person is only reachable by walking `conj` transitively."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["donna Stazio io seguitavam"]
    rows = [
        dep.DepRow(1, 1, "donna", "nsubj", 1, 4),
        dep.DepRow(1, 2, "Stazio", "conj", 1, 1),
        dep.DepRow(1, 3, "io", "conj", 1, 2),
        dep.DepRow(1, 4, "seguitavam", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="donna", lemma="donna", pos="noun", number="sg."),
            MorphRow(word="Stazio", lemma="Stazio", pos="noun", number="sg."),
            MorphRow(word="io", lemma="io", pos="pronoun", number="sg.", person="1"),
            MorphRow(word="seguitavam", lemma="seguire", pos="verb", number="pl.", person="1"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_reports_a_person_clash_a_number_exclusion_used_to_swallow():
    """Rule CV: the number-only exclusions ran *before* the person test and took it down with
    them. Here "coordination inside the subject phrase" licenses the singular-under-plural, and
    the 3-vs-1 person clash is asked anyway."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["coro e altro andavam"]
    rows = [
        dep.DepRow(1, 1, "coro", "nsubj", 1, 4),
        dep.DepRow(1, 2, "e", "cc", 1, 1),
        dep.DepRow(1, 3, "altro", "nmod", 1, 1),
        dep.DepRow(1, 4, "andavam", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="coro", lemma="coro", pos="noun", number="sg."),
            MorphRow(word="e", lemma="e", pos="conjunction"),
            MorphRow(word="altro", lemma="altro", pos="pronoun", number="sg."),
            MorphRow(word="andavam", lemma="andare", pos="verb", number="pl.", person="1"),
        ]
    }
    assert [v.detail for v in _agreement(nos, texts, rows, morph_rows)] == [
        "nsubj 1.1 'coro' disagrees with head 1.4 'andavam': person 3 vs 1"
    ]


def test_validate_unit_still_accepts_the_number_licence_when_the_person_agrees():
    """The same shape with a third-person head: the number exclusion still applies, and the pair
    comes out undecidable exactly as before rule CV."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["coro e altro andavano"]
    rows = [
        dep.DepRow(1, 1, "coro", "nsubj", 1, 4),
        dep.DepRow(1, 2, "e", "cc", 1, 1),
        dep.DepRow(1, 3, "altro", "nmod", 1, 1),
        dep.DepRow(1, 4, "andavano", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="coro", lemma="coro", pos="noun", number="sg."),
            MorphRow(word="e", lemma="e", pos="conjunction"),
            MorphRow(word="altro", lemma="altro", pos="pronoun", number="sg."),
            MorphRow(word="andavano", lemma="andare", pos="verb", number="pl.", person="3"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_validate_unit_accepts_tutti_e_cinque_under_a_first_plural_head():
    """Rule CV: `tutto` joins `_DISTRIBUTIVE_LEMMAS`. "là 've già **tutti e cinque sedavamo**"
    (purgatorio 9:12) names the whole of the "we" the verb carries."""
    from dante_corpus.morph import MorphRow

    nos, texts = [1], ["tutti e cinque sedavamo"]
    rows = [
        dep.DepRow(1, 1, "tutti", "nsubj", 1, 4),
        dep.DepRow(1, 2, "e", "cc", 1, 3),
        dep.DepRow(1, 3, "cinque", "conj", 1, 1),
        dep.DepRow(1, 4, "sedavamo", "root", 0, 0),
    ]
    morph_rows = {
        1: [
            MorphRow(word="tutti", lemma="tutto", pos="adjective", number="pl."),
            MorphRow(word="e", lemma="e", pos="conjunction"),
            MorphRow(word="cinque", lemma="cinque", pos="numeral"),
            MorphRow(word="sedavamo", lemma="sedere", pos="verb", number="pl.", person="1"),
        ]
    }
    assert _agreement(nos, texts, rows, morph_rows) == []


def test_is_fused_non_finite_reads_canonical_and_legacy_rows():
    from dante_corpus.morph import MorphRow
    # canonical: the non-finite mood is in `mood`
    assert dep._is_fused_non_finite(MorphRow(word="aprirmi", lemma="aprire+mi",
                                             pos="verb+pronoun", mood="infinitive"))
    assert dep._is_fused_non_finite(MorphRow(word="venendomi", lemma="venire+mi",
                                             pos="verb+pronoun", mood="gerund"))
    # legacy: an unannotated fused verb (neither tense nor mood)
    assert dep._is_fused_non_finite(MorphRow(word="aprirmi", lemma="aprire+mi",
                                             pos="verb+pronoun", number="sg.", person="1"))
    # a finite fused verb's person is its own
    assert not dep._is_fused_non_finite(MorphRow(
        word="Rispuosemi", lemma="rispondere+mi", pos="verb+pronoun", number="sg.", person="3",
        tense="remote past", mood="indicative"))
    assert not dep._is_fused_non_finite(MorphRow(word="aprire", pos="verb", mood="infinitive"))


def test_np_head_violations_flag_a_bare_infinitive_but_not_a_substantivized_one():
    """Inf. 2:48 *falso veder* is substantivized by its adjective; Par. 5:115 *veder li troni*
    is a clause (docs/history/np/CORRECTIONS.md pattern 19)."""
    from dante_corpus.morph import MorphRow
    from dante_corpus.np import NPSpan
    morph_rows = {1: [MorphRow(word="veder", pos="verb", mood="infinitive"),
                      MorphRow(word="li", pos="article"),
                      MorphRow(word="troni", pos="noun", gender="m.", number="pl.")]}
    rows = {1: [dep.DepRow(1, 1, "veder", "csubj", 0, 0),
                dep.DepRow(1, 2, "li", "det", 1, 3),
                dep.DepRow(1, 3, "troni", "obj", 1, 1)]}
    spans = {1: (NPSpan(1, 1, 3, 1, "veder li troni"), NPSpan(1, 2, 3, 3, "li troni"))}
    found = dep.np_head_violations(spans, rows, morph_rows)
    assert len(found) == 1 and "'veder li troni'" in found[0].detail

    rows[1].append(dep.DepRow(1, 0, "lo", "det", 1, 1))  # an article on the infinitive
    assert dep.np_head_violations(spans, rows, morph_rows) == []


def test_infinitive_marker_violations_want_mark_on_a_bare_infinitive_and_case_on_an_articled_one():
    """Purg. 1:19 *d'amar conforta*: *d'* on the bare *amar* is `mark`; *al veder* takes `case`
    (docs/history/dep/CORRECTIONS.md pattern 31)."""
    from dante_corpus.morph import MorphRow
    morph_rows = {1: [MorphRow(word="d'", pos="preposition"),
                      MorphRow(word="amar", pos="verb", mood="infinitive"),
                      MorphRow(word="al", pos="preposition+article"),
                      MorphRow(word="veder", pos="verb", mood="infinitive")]}
    rows = [dep.DepRow(1, 1, "d'", "case", 1, 2), dep.DepRow(1, 2, "amar", "xcomp", 0, 0),
            dep.DepRow(1, 3, "al", "case", 1, 4), dep.DepRow(1, 4, "veder", "advcl", 1, 2)]
    found = dep._infinitive_marker_violations(rows, morph_rows)
    assert len(found) == 1 and "expected mark" in found[0].detail and "1.1" in found[0].detail

    rows[0] = dep.DepRow(1, 1, "d'", "mark", 1, 2)
    rows[2] = dep.DepRow(1, 3, "al", "mark", 1, 4)
    found = dep._infinitive_marker_violations(rows, morph_rows)
    assert len(found) == 1 and "expected case" in found[0].detail and "1.3" in found[0].detail


def test_comparative_marker_violations_want_case_on_a_compared_phrase_with_no_verb():
    """*come colui che brama*: *come* on the pronoun *colui* (`obl`) is `case`; on a clause
    head (`advcl`) it stays `mark` (docs/history/dep/CORRECTIONS.md pattern 38)."""
    from dante_corpus.morph import MorphRow
    morph_rows = {1: [MorphRow(word="cominciai", pos="verb", mood="indicative"),
                      MorphRow(word="come", pos="conjunction"),
                      MorphRow(word="colui", pos="pronoun")]}
    rows = [dep.DepRow(1, 1, "cominciai", "root", 0, 0), dep.DepRow(1, 2, "come", "mark", 1, 3),
            dep.DepRow(1, 3, "colui", "obl", 1, 1)]
    found = dep._comparative_marker_violations(rows, morph_rows)
    assert len(found) == 1 and "1.2" in found[0].detail and "'colui'" in found[0].detail

    rows[1] = dep.DepRow(1, 2, "come", "case", 1, 3)
    assert dep._comparative_marker_violations(rows, morph_rows) == []

    rows[1] = dep.DepRow(1, 2, "come", "mark", 1, 3)
    rows[2] = dep.DepRow(1, 3, "colui", "advcl", 1, 1)  # a gapped comparative clause
    assert dep._comparative_marker_violations(rows, morph_rows) == []


def test_copular_clause_violations_flag_a_nominal_relation_on_a_copular_predicate():
    """*non parëa s'era laico*: *laico* carries *era* (`cop`), so it is `csubj`, not `nsubj`
    (docs/history/dep/CORRECTIONS.md pattern 38)."""
    rows = [dep.DepRow(1, 1, "parëa", "root", 0, 0), dep.DepRow(1, 2, "s'", "mark", 1, 4),
            dep.DepRow(1, 3, "era", "cop", 1, 4), dep.DepRow(1, 4, "laico", "nsubj", 1, 1)]
    found = dep._copular_clause_violations(rows)
    assert len(found) == 1 and "csubj" in found[0].detail

    rows[3] = dep.DepRow(1, 4, "laico", "csubj", 1, 1)
    assert dep._copular_clause_violations(rows) == []


def test_causee_subject_violations_want_the_causee_as_the_matrix_object():
    """*vidi venire un possente*: the causee *possente* is the `obj` of *vidi*, not the `nsubj`
    of *venire*; a conjunct infinitive keeps its own subject (docs/history/dep/CORRECTIONS.md pattern 39)."""
    from dante_corpus.morph import MorphRow
    morph_rows = {1: [MorphRow(word="vidi", lemma="vedere", pos="verb", mood="indicative"),
                      MorphRow(word="venire", lemma="venire", pos="verb", mood="infinitive"),
                      MorphRow(word="un", lemma="uno", pos="article"),
                      MorphRow(word="possente", lemma="possente", pos="noun")]}
    rows = [dep.DepRow(1, 1, "vidi", "root", 0, 0), dep.DepRow(1, 2, "venire", "xcomp", 1, 1),
            dep.DepRow(1, 3, "un", "det", 1, 4), dep.DepRow(1, 4, "possente", "nsubj", 1, 2)]
    found = dep._causee_subject_violations(rows, morph_rows)
    assert len(found) == 1 and "'possente'" in found[0].detail and "'vedere'" in found[0].detail

    rows[3] = dep.DepRow(1, 4, "possente", "obj", 1, 1)
    assert dep._causee_subject_violations(rows, morph_rows) == []

    rows[3] = dep.DepRow(1, 4, "possente", "nsubj", 1, 2)
    rows[1] = dep.DepRow(1, 2, "venire", "conj", 1, 1)
    assert dep._causee_subject_violations(rows, morph_rows) == []


def test_raised_subject_violations_want_the_subject_on_the_modal_head():
    """*ben dovrebb' esser la tua man più pia*: *man* is the `nsubj` of *dovrebb'*, which heads
    *esser* as `xcomp`, not of *esser* (docs/history/dep/CORRECTIONS.md pattern 40)."""
    from dante_corpus.morph import MorphRow
    morph_rows = {1: [MorphRow(word="dovrebb'", lemma="dovere", pos="verb", mood="conditional"),
                      MorphRow(word="esser", lemma="essere", pos="verb", mood="infinitive"),
                      MorphRow(word="man", lemma="mano", pos="noun")]}
    rows = [dep.DepRow(1, 1, "dovrebb'", "root", 0, 0), dep.DepRow(1, 2, "esser", "xcomp", 1, 1),
            dep.DepRow(1, 3, "man", "nsubj", 1, 2)]
    found = dep._raised_subject_violations(rows, morph_rows)
    assert len(found) == 1 and "'man'" in found[0].detail and "'dovere'" in found[0].detail

    rows[2] = dep.DepRow(1, 3, "man", "nsubj", 1, 1)
    assert dep._raised_subject_violations(rows, morph_rows) == []

    rows[1] = dep.DepRow(1, 1, "dovrebb'", "aux", 1, 2)
    rows[0] = dep.DepRow(1, 2, "esser", "root", 0, 0)
    rows[2] = dep.DepRow(1, 3, "man", "nsubj", 1, 2)
    assert dep._raised_subject_violations(rows, morph_rows) == []


def test_experiencer_dative_violations_want_iobj_on_verbs_of_seeming():
    """*veder mi parve*: *mi* is the dative experiencer of *parve*, `iobj`, not `expl`; *si*
    stays `expl` (docs/history/dep/CORRECTIONS.md pattern 42)."""
    from dante_corpus.morph import MorphRow
    morph_rows = {1: [MorphRow(word="mi", lemma="mi", pos="pronoun"),
                      MorphRow(word="parve", lemma="parere", pos="verb", mood="indicative"),
                      MorphRow(word="si", lemma="si", pos="pronoun")]}
    rows = [dep.DepRow(1, 1, "mi", "expl", 1, 2), dep.DepRow(1, 2, "parve", "root", 0, 0),
            dep.DepRow(1, 3, "si", "expl", 1, 2)]
    found = dep._experiencer_dative_violations(rows, morph_rows)
    assert len(found) == 1 and "'mi'" in found[0].detail

    rows[0] = dep.DepRow(1, 1, "mi", "iobj", 1, 2)
    assert dep._experiencer_dative_violations(rows, morph_rows) == []



def test_modal_head_violations_want_the_modal_as_aux():
    """*può l'omo usare*: *può* is the `aux` of *usare*, not its head; a marked infinitive
    stays an `xcomp` (*vorresti a 'nvitar*) (docs/history/dep/CORRECTIONS.md pattern 45)."""
    from dante_corpus.morph import MorphRow
    morph_rows = {1: [MorphRow(word="può", lemma="potere", pos="verb", mood="indicative"),
                      MorphRow(word="omo", lemma="uomo", pos="noun"),
                      MorphRow(word="usare", lemma="usare", pos="verb", mood="infinitive")]}
    rows = [dep.DepRow(1, 1, "può", "root", 0, 0), dep.DepRow(1, 2, "omo", "nsubj", 1, 1),
            dep.DepRow(1, 3, "usare", "xcomp", 1, 1)]
    found = dep._modal_head_violations(rows, morph_rows)
    assert len(found) == 1 and "'usare'" in found[0].detail

    marked = rows + [dep.DepRow(1, 4, "a", "mark", 1, 3)]
    assert dep._modal_head_violations(marked, morph_rows) == []

    rows = [dep.DepRow(1, 1, "può", "aux", 1, 3), dep.DepRow(1, 2, "omo", "nsubj", 1, 3),
            dep.DepRow(1, 3, "usare", "root", 0, 0)]
    assert dep._modal_head_violations(rows, morph_rows) == []


def _agreement_verdict(rows, morphs, subj, head):
    dep_rows = [dep.DepRow(line=1, token=i, word=w, deprel=r, head_line=1 if h else 0, head_token=h)
                for i, (w, r, h) in enumerate(rows, 1)]
    children = {}
    for r in dep_rows:
        children.setdefault((r.head_line, r.head_token), []).append(r)
    return dep.subject_agreement((1, subj), (1, head), {1: morphs}, children)[0]


def test_subject_agreement_leaves_a_clausal_subject_undecidable():
    # "convien che tu porti" (inferno 3:93): the clause has no person of its own; `adverb` is no verb.
    rows = [("convien", "root", 0), ("porti", "csubj", 1)]
    verb = MorphRow(word="porti", pos="verb", number="sg.", person="2", mood="subjunctive")
    head = MorphRow(word="convien", pos="verb", number="sg.", person="3")
    assert _agreement_verdict(rows, [head, verb], 2, 1) == "undecidable"
    adverb = MorphRow(word="porti", pos="adverb", number="sg.", person="2")
    assert _agreement_verdict(rows, [head, adverb], 2, 1) == "disagree"


def test_subject_agreement_leaves_a_gapped_remnant_undecidable():
    # "si mosse, e io di rietro" (purgatorio 9:69): io heads the orphans of an elided verb.
    rows = [("mosse", "root", 0), ("io", "conj", 1), ("rietro", "orphan", 2)]
    morphs = [MorphRow(word="mosse", pos="verb", number="sg.", person="3"),
              MorphRow(word="io", pos="pronoun", number="sg.", person="1"),
              MorphRow(word="rietro", pos="adverb")]
    assert _agreement_verdict(rows, morphs, 2, 1) == "undecidable"
    assert _agreement_verdict(rows[:2], morphs[:2], 2, 1) == "disagree"


def test_subject_agreement_licenses_a_copula_predicate_agreeing_with_its_nominal():
    # "la sua scrittura fian lettere mozze" (paradiso 19:134), the copula as the predicate.
    rows = [("scrittura", "nsubj", 3), ("fian", "cop", 3), ("lettere", "root", 0)]
    morphs = [MorphRow(word="scrittura", pos="noun", number="sg."),
              MorphRow(word="fian", pos="verb", number="pl.", person="3"),
              MorphRow(word="lettere", pos="noun", number="pl.")]
    assert _agreement_verdict(rows, morphs, 1, 2) == "undecidable"
    morphs[2] = MorphRow(word="lettere", pos="noun", number="sg.")
    assert _agreement_verdict(rows, morphs, 1, 2) == "disagree"


def test_adverb_argument_violations_license_only_nominal_adverbs():
    rows = [dep.DepRow(line=1, token=1, word="pareggia", deprel="root", head_line=0, head_token=0),
            dep.DepRow(line=1, token=2, word="mo", deprel="nsubj", head_line=1, head_token=1)]

    def flagged(pos, lemma):
        morphs = {1: [MorphRow(word="pareggia", pos="verb", number="sg.", person="3"),
                      MorphRow(word="mo", lemma=lemma, pos=pos)]}
        return len(dep._adverb_argument_violations(rows, morphs))

    assert flagged("adverb", "mo") == 1      # a word mentioned as a word is a noun
    assert flagged("noun", "mo") == 0
    assert flagged("adverb", "poco") == 0    # "poco è più morte": a quantity
    assert flagged("adverb+pronoun", "mo") == 0


def test_infinitive_subject_violations_want_a_controlled_infinitive_subjectless():
    # "trova di can farsi lupi" (purgatorio 14:50): the dogs are the obj of trova, not farsi's nsubj.
    def flagged(inf_deprel, with_aux=False):
        rows = [dep.DepRow(line=1, token=1, word="trova", deprel="root", head_line=0, head_token=0),
                dep.DepRow(line=1, token=2, word="can", deprel="nsubj", head_line=1, head_token=3),
                dep.DepRow(line=1, token=3, word="farsi", deprel=inf_deprel, head_line=1, head_token=1)]
        morphs = [MorphRow(word="trova", pos="verb", number="sg.", person="3", mood="indicative"),
                  MorphRow(word="can", pos="noun", number="pl."),
                  MorphRow(word="farsi", pos="verb+pronoun", mood="infinitive")]
        if with_aux:
            rows.append(dep.DepRow(line=1, token=4, word="può", deprel="aux", head_line=1, head_token=3))
            morphs.append(MorphRow(word="può", pos="verb", number="sg.", person="3", mood="indicative"))
        return len(dep._infinitive_subject_violations(rows, {1: morphs}))

    assert flagged("ccomp") == 1
    assert flagged("xcomp") == 1
    assert flagged("csubj") == 0   # "la visïon crescer convene"
    assert flagged("conj") == 0
    assert flagged("ccomp", with_aux=True) == 0


def test_impersonal_infinitive_violations_want_the_infinitive_as_csubj():
    def flagged(deprel, personal=False):
        rows = [dep.DepRow(line=1, token=1, word="convien", deprel="root", head_line=0, head_token=0),
                dep.DepRow(line=1, token=2, word="tenere", deprel=deprel, head_line=1, head_token=1)]
        morphs = [MorphRow(word="convien", lemma="convenire", pos="verb", number="sg.", person="3",
                           mood="indicative"),
                  MorphRow(word="tenere", lemma="tenere", pos="verb", mood="infinitive")]
        if personal:
            rows.append(dep.DepRow(line=1, token=3, word="che", deprel="nsubj", head_line=1, head_token=1))
            morphs.append(MorphRow(word="che", pos="relative pronoun"))
        return len(dep._impersonal_infinitive_violations(rows, {1: morphs}))

    assert flagged("xcomp") == 1
    assert flagged("csubj") == 0
    assert flagged("xcomp", personal=True) == 0


def test_copula_head_violations_want_essere_as_the_cop_of_its_predicate():
    def flagged(deprel, pred_pos="noun", articled=False):
        rows = [dep.DepRow(line=1, token=1, word="esser", deprel="root", head_line=0, head_token=0),
                dep.DepRow(line=1, token=2, word="bella", deprel=deprel, head_line=1, head_token=1)]
        morphs = [MorphRow(word="esser", lemma="essere", pos="verb", mood="infinitive"),
                  MorphRow(word="bella", lemma="bello", pos=pred_pos, gender="f.", number="sg.")]
        if articled:
            rows.insert(0, dep.DepRow(line=1, token=0, word="l'", deprel="det", head_line=1, head_token=1))
        return len(dep._copula_head_violations(rows, {1: morphs}))

    assert flagged("attr") == 1
    assert flagged("xcomp", pred_pos="adjective") == 1
    assert flagged("xcomp", pred_pos="verb") == 0          # a verb predicate is a clause
    assert flagged("attr", articled=True) == 0             # *l'esser più bella*


def test_adjective_nmod_violations_want_obl_unless_the_adjective_is_nominal():
    def flagged(head_deprel, determined=False):
        rows = [dep.DepRow(line=1, token=1, word="piena", deprel=head_deprel, head_line=0 if head_deprel == "root" else 1,
                           head_token=0 if head_deprel == "root" else 4),
                dep.DepRow(line=1, token=2, word="di", deprel="case", head_line=1, head_token=3),
                dep.DepRow(line=1, token=3, word="duolo", deprel="nmod", head_line=1, head_token=1),
                dep.DepRow(line=1, token=4, word="vidi", deprel="root" if head_deprel != "root" else "conj",
                           head_line=0 if head_deprel != "root" else 1, head_token=0 if head_deprel != "root" else 1)]
        if determined:
            rows.append(dep.DepRow(line=1, token=5, word="la", deprel="det", head_line=1, head_token=1))
        morphs = [MorphRow(word="piena", lemma="pieno", pos="adjective"), MorphRow(word="di", lemma="di", pos="preposition"),
                  MorphRow(word="duolo", lemma="duolo", pos="noun"), MorphRow(word="vidi", lemma="vedere", pos="verb"),
                  MorphRow(word="la", lemma="il", pos="article")]
        return len(dep._adjective_nmod_violations(rows, {1: morphs}))

    assert flagged("xcomp") == 1
    assert flagged("obj") == 0                     # *un altro di quelli splendori*
    assert flagged("xcomp", determined=True) == 0  # *la quinta de le luci*


def test_agent_violations_want_da_or_per_on_a_passive_participle():
    def flagged(prep, mood="participle"):
        rows = [dep.DepRow(line=1, token=1, word="vinto", deprel="root", head_line=0, head_token=0),
                dep.DepRow(line=1, token=2, word=prep, deprel="case", head_line=1, head_token=3),
                dep.DepRow(line=1, token=3, word="sonno", deprel="obl:agent", head_line=1, head_token=1)]
        morphs = [MorphRow(word="vinto", lemma="vincere", pos="verb", mood=mood),
                  MorphRow(word=prep, lemma=prep, pos="preposition"), MorphRow(word="sonno", lemma="sonno", pos="noun")]
        return len(dep._agent_violations(rows, {1: morphs}))

    assert flagged("da") == 0
    assert flagged("per") == 0
    assert flagged("di") == 1
    assert flagged("da", mood="indicative") == 1


def test_nominal_modifier_violations():
    def check(word, pos, relation, head, child=None, comparison=False):
        rows = [dep.DepRow(1, 1, word, relation, 1, 2)]
        morphs = [MorphRow(word=word, lemma=word, pos=pos,
                           mood="participle" if pos == "verb" else ""),
                  MorphRow(word=head, lemma=head, pos="noun")]
        children = {}
        if child:
            children[1, 1] = [dep.DepRow(1, 3, "più", child, 1, 1)]
        if comparison:
            children[1, 3] = [dep.DepRow(1, 4, "altre", "obl", 1, 3)]
        return dep._nominal_modifier_violations(rows, {1: morphs}, children)

    assert check("più", "adverb", "amod", "fame")
    assert not check("più", "adverb", "advmod", "fame")
    assert not check("troppo", "adjective", "amod", "disir")
    for relation in ("amod", "appos", "flat"):
        assert check("ser", "noun", relation, "Brunetto")
    assert not check("ser", "noun", "nmod", "Brunetto")
    assert not check("donna", "noun", "appos", "guida")
    assert check("commesse", "verb", "acl", "man")
    assert check("mossa", "verb", "acl", "neve", "advmod")
    for child in ("obl", "aux:pass", "obj", "advcl"):
        assert not check("mossa", "verb", "acl", "neve", child)
    assert not check("trapunta", "verb", "acl", "faccia", "advmod", True)


def test_legacy_attr_is_readable_but_flagged():
    rows = [dep.DepRow(1, 1, "vidi", "root", 0, 0),
            dep.DepRow(1, 2, "spenta", "attr", 1, 1)]
    errors = dep.validate_unit([1], ["vidi spenta"], _unit(rows))
    assert [(e.kind, "legacy attr" in e.detail) for e in errors] == [("tag", True)]
    rows[1] = dep.DepRow(1, 2, "spenta", "xcomp", 1, 1)
    assert not dep.validate_unit([1], ["vidi spenta"], _unit(rows))


def test_nominal_participle_in_elliptical_prepositional_phrase():
    row = dep.DepRow(1, 4, "passuri", "nmod", 1, 1)
    morph = MorphRow(word="passuri", pos="verb", mood="participle")
    children = [dep.DepRow(1, 2, "d'", "case", 1, 4),
                dep.DepRow(1, 3, "i", "det", 1, 4)]
    assert dep._nominal_participle(row, morph, children)
    assert not dep._nominal_participle(row, morph, children[:1])
    assert not dep._nominal_participle(row, morph, children[1:])
    for label in ("obj", "aux:pass", "mark"):
        extra = dep.DepRow(1, 5, "x", label, 1, 4)
        assert not dep._nominal_participle(row, morph, children + [extra])

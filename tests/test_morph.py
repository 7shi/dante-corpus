"""Deterministic tests for Layer 2 morphology parsing/alignment (no model calls)."""

from dante_corpus import api, morph

# A real word table for Inferno I.1-3 (from the dante-llm gptoss output).
SAMPLE_TABLE = """\
| Word | Lemma | Part of Speech | Gender | Number | Person | Tense | Mood | Note |
|---|---|---|---|---|---|---|---|---|
| Nel | in+il | preposition+article | m. | sg. | | | | contraction |
| mezzo | mezzo | noun | m. | sg. | | | | |
| del | di+il | preposition+article | m. | sg. | | | | contraction |
| cammin | cammino | noun | m. | sg. | | | | apocope |
| di | di | preposition | | | | | | |
| nostra | nostro | adjective | f. | sg. | | | | |
| vita | vita | noun | f. | sg. | | | | |
| mi | mi | pronoun | | sg. | 1 | | | reflexive |
| ritrovai | ritrovare | verb | | sg. | 1 | remote past | indicative | |
| per | per | preposition | | | | | | |
| una | uno | article | f. | sg. | | | | indefinite |
| selva | selva | noun | f. | sg. | | | | |
| oscura | oscuro | adjective | f. | sg. | | | | |
| ché | che | conjunction | | | | | | |
| la | la | article | f. | sg. | | | | |
| diritta | diritto | adjective | f. | sg. | | | | |
| via | via | noun | f. | sg. | | | | |
| era | essere | verb | | sg. | 3 | imperfect | indicative | |
| smarrita | smarrire | verb (past participle) | f. | sg. | | | | |
"""


def test_read_table_basic():
    table = morph.read_table(SAMPLE_TABLE)
    assert table is not None
    assert table[0][0] == "Word"
    assert "---" in table[1][0]
    assert table[2][0] == "Nel"


def test_read_table_rejects_non_table():
    assert morph.read_table("no table here\njust prose") is None


def test_fix_cell_normalizes():
    assert morph.fix_cell("number", "singular") == "sg."
    assert morph.fix_cell("gender", "Feminine") == "f."
    assert morph.fix_cell("person", "3rd") == "3"
    assert morph.fix_cell("note", "-") == ""
    assert morph.fix_cell("pos", "**noun**") == "noun"


def test_canon_header():
    assert morph.canon_header("Part of Speech") == "pos"
    assert morph.canon_header(" Lemma ") == "lemma"
    assert morph.canon_header("Reference Equivalent") is None


def test_align_chunk_round_trips_against_tokens():
    lines = api.canto("inferno", 1).lines(1, 3)
    nos = [line.no for line in lines]
    texts = [line.text for line in lines]
    aligned = morph.align_chunk(nos, texts, SAMPLE_TABLE)
    for line in lines:
        rows = aligned[line.no]
        assert tuple(r.word for r in rows) == line.tokens
        # structurally aligned (no count/word violations); the raw LLM table's legacy
        # `verb (past participle)` pos is left for the hard closed-vocabulary check
        assert [v for v in morph.validate_line(line.no, line.text, rows)
                if v.kind in ("count", "word")] == []
    assert [v.detail for v in morph.validate_line(3, lines[2].text, aligned[3])] == [
        "pos='verb (past participle)' for 'smarrita'"
    ]
    # morphology actually landed on the right token
    assert aligned[2][1].lemma == "ritrovare"
    assert aligned[2][1].person == "1"


def test_align_chunk_raises_without_table():
    try:
        morph.align_chunk([1], ["x"], "not a table")
    except ValueError:
        return
    raise AssertionError("expected ValueError for unparseable table")


def test_validate_line_flags_count_and_word():
    rows = [morph.MorphRow(word="Nel"), morph.MorphRow(word="WRONG")]
    violations = morph.validate_line(1, "Nel mezzo del", rows)
    kinds = {v.kind for v in violations}
    assert "count" in kinds  # 2 rows vs 3 tokens
    assert "word" in kinds   # WRONG != mezzo


def test_validate_line_flags_closed_tag():
    rows = [morph.MorphRow(word="Nel", gender="masc")]
    violations = morph.validate_line(1, "Nel", rows)
    assert any(v.kind == "vocab" for v in violations)


def test_split_table_salvages_transformed_word():
    # Second word hallucinated/transformed so it is not found in the source; the aligner
    # must salvage it to the previous line rather than dropping it.
    line_texts = ["uno due", "tre quattro"]
    table = [
        ["Word"],
        ["---"],
        ["uno"],
        ["XX"],
        ["tre"],
        ["quattro"],
    ]
    buckets = morph.split_table(line_texts, table)
    assert [row[0] for row in buckets[0]] == ["uno", "XX"]
    assert [row[0] for row in buckets[1]] == ["tre", "quattro"]


def test_fix_aligned_words_trailing_punct():
    rows = [morph.MorphRow(word="sono,"), morph.MorphRow(word="oscura,")]
    result, errors = morph.fix_aligned_words([1], ["sono oscura"], {1: rows})
    assert errors == []
    assert [r.word for r in result[1]] == ["sono", "oscura"]


def test_fix_aligned_words_apostrophe_cases():
    cases = {
        1: ([morph.MorphRow(word="I")],      "I'"),      # missing trailing '
        2: ([morph.MorphRow(word="nvidia")],  "'nvidia"), # missing leading '
        3: ([morph.MorphRow(word="'el")],    "el"),      # excess leading '
        4: ([morph.MorphRow(word="el'")],    "el"),      # excess trailing '
    }
    nos = list(cases)
    texts = [cases[n][1] for n in nos]
    aligned = {n: cases[n][0] for n in nos}
    result, errors = morph.fix_aligned_words(nos, texts, aligned)
    assert errors == []
    assert result[1][0].word == "I'"
    assert result[2][0].word == "'nvidia"
    assert result[3][0].word == "el"
    assert result[4][0].word == "el"


def test_fix_aligned_words_unfixable_mismatch():
    rows = [morph.MorphRow(word="wrong")]
    result, errors = morph.fix_aligned_words([1], ["right"], {1: rows})
    assert errors != []
    assert result[1][0].word == "wrong"  # unchanged


def test_fix_aligned_words_count_mismatch_passthrough():
    rows = [morph.MorphRow(word="a"), morph.MorphRow(word="b")]
    result, errors = morph.fix_aligned_words([1], ["solo"], {1: rows})
    assert errors == []  # count mismatch lines are skipped, not errored
    assert result[1] == rows  # unchanged


def test_write_load_round_trip(tmp_path):
    rows = [morph.MorphRow(word="Nel", lemma="in+il", pos="preposition+article",
                           gender="m.", number="sg.", note="contraction"),
            morph.MorphRow(word="mezzo", lemma="mezzo", pos="noun", gender="m.", number="sg.")]
    morph.write_morph("inferno", 1, [(1, rows)], base_dir=tmp_path)
    assert morph.has_morph("inferno", 1, base_dir=tmp_path)
    loaded = morph.load_morph("inferno", 1, base_dir=tmp_path)
    assert loaded[1] == tuple(rows)


# --- Closed pos / (mood, tense) / feature checks (docs/history/morph/PLAN.md §3) --------------------


def _row(**kw):
    return morph.MorphRow(word=kw.pop("word", "x"), **kw)


def test_feature_violations_accepts_canonical_rows():
    rows = [
        _row(lemma="in+il", pos="preposition+article", gender="m.", number="sg."),
        _row(lemma="ritrovare", pos="verb", number="sg.", person="1",
             tense="remote past", mood="indicative"),
        _row(lemma="rispondere+mi", pos="verb+pronoun", number="sg.", person="3",
             tense="remote past", mood="indicative"),
        _row(lemma="aprire+mi", pos="verb+pronoun", mood="infinitive"),
        _row(lemma="venire+mi", pos="verb+pronoun", mood="gerund"),
        _row(lemma="smarrire", pos="verb", gender="f.", number="sg.",
             tense="past", mood="participle"),
        _row(lemma="amare", pos="verb", number="sg.", tense="present", mood="participle"),
        _row(lemma="essere", pos="verb", number="sg.", person="3", tense="present",
             mood="conditional"),
        _row(lemma="smarrito", pos="adjective", gender="f.", number="sg."),
    ]
    for row in rows:
        assert morph.feature_violations(row) == [], row


def test_feature_violations_rejects_open_pos():
    assert morph.feature_violations(_row(pos="participle"))
    assert morph.feature_violations(_row(lemma="a+il", pos="preposition + article"))
    assert morph.feature_violations(_row(pos=""))
    assert morph.feature_violations(_row(pos="possessive adjective"))


def test_feature_violations_compound_arity():
    assert morph.feature_violations(_row(lemma="allotta", pos="preposition+article+noun"))
    # a single-component pos may still carry a decomposed lemma (scope is pos-driven)
    assert morph.feature_violations(_row(lemma="scostare+si", pos="verb", mood="infinitive")) == []


def test_feature_violations_mood_tense_matrix():
    bad = [
        ("", ""), ("", "infinitive"), ("indicative", "conditional"), ("indicative", "pluperfect"),
        ("subjunctive", "future"), ("infinitive", "present"), ("gerund", "present"),
        ("imperative", ""),
    ]
    for mood, tense in bad:
        row = _row(lemma="fare", pos="verb", number="sg.", person="3", mood=mood, tense=tense)
        assert morph.feature_violations(row), (mood, tense)


def test_feature_violations_phi_features():
    # host-head rule: no enclitic person on a non-finite fused verb
    assert morph.feature_violations(
        _row(lemma="aprire+mi", pos="verb+pronoun", number="sg.", person="1", mood="infinitive"))
    # finite needs person and number; no gender
    assert morph.feature_violations(
        _row(lemma="vedere", pos="verb", number="sg.", tense="imperfect", mood="indicative"))
    assert morph.feature_violations(
        _row(lemma="vedere+la", pos="verb+pronoun", gender="f.", number="sg.", person="1",
             tense="remote past", mood="indicative"))
    # past participle needs gender and number, never person
    assert morph.feature_violations(
        _row(lemma="fare", pos="verb", number="sg.", tense="past", mood="participle"))
    assert morph.feature_violations(
        _row(lemma="fare", pos="verb", gender="m.", number="sg.", person="3", tense="past",
             mood="participle"))


def test_feature_violations_non_verbs_carry_no_mood_or_tense():
    assert morph.feature_violations(_row(lemma="fumo", pos="noun", tense="present",
                                         mood="subjunctive"))
    assert morph.feature_violations(_row(lemma="volgere", pos="adjective", tense="past"))
    # `adverb` is not a verb component
    assert morph.feature_violations(_row(lemma="bene", pos="adverb", mood="indicative"))


def test_feature_violations_foreign_rows_only_need_closed_pos():
    row = _row(lemma="cantar", pos="verb", number="sg.", note="participle, FOREIGN")
    assert morph.feature_violations(row) == []
    assert morph.feature_violations(_row(pos="particle", note="FOREIGN"))


def test_validate_line_reports_feature_problems_as_hard_feature():
    rows = [morph.MorphRow(word="Nel", lemma="in+il", pos="preposition + article")]
    violations = morph.validate_line(1, "Nel", rows)
    assert [v.kind for v in violations] == ["feature"]


def test_validate_line_keeps_the_pronoun_lemma_convention_soft():
    rows = [morph.MorphRow(word="mi", lemma="me", pos="pronoun")]
    violations = morph.validate_line(1, "mi", rows)
    assert [v.kind for v in violations] == ["tag"]
    foreign = [morph.MorphRow(word="mi", lemma="me", pos="pronoun", note="FOREIGN")]
    assert morph.validate_line(1, "mi", foreign) == []


def test_clitic_features():
    assert morph.clitic_features("mi") == ("1", "sg.", "")
    assert morph.clitic_features("te") == ("2", "sg.", "")
    assert morph.clitic_features("lo") == ("3", "sg.", "m.")
    assert morph.clitic_features("la") == ("3", "sg.", "f.")
    assert morph.clitic_features("li") == ("3", "pl.", "m.")
    assert morph.clitic_features("le") == ("3", "pl.", "f.")
    assert morph.clitic_features("gli") == ("3", "sg.", "m.")
    assert morph.clitic_features("si") == ("3", "", "")
    assert morph.clitic_features("ci") == ("1", "pl.", "")
    assert morph.clitic_features("vi") == ("2", "pl.", "")
    assert morph.clitic_features("ne") == ("", "", "")
    assert morph.clitic_features(" Mi ") == ("1", "sg.", "")
    assert morph.clitic_features("rispondere") == ("", "", "")


def test_clitic_features_adverbial_readings_by_case():
    assert morph.clitic_features("vi", "locative") == ("", "", "")
    assert morph.clitic_features("ci", "locative") == ("", "", "")
    assert morph.clitic_features("ci", "accusative") == ("1", "pl.", "")
    assert morph.clitic_features("ne", "ablative") == ("", "", "")
    assert morph.clitic_features("ne", "accusative") == ("1", "pl.", "")
    assert morph.clitic_features("ne", "dative") == ("1", "pl.", "")
    # a case never empties a personal-only clitic
    assert morph.clitic_features("mi", "locative") == ("1", "sg.", "")


def test_committed_fused_verbs_follow_the_host_head_rule():
    """Corpus invariant: non-finite fused verbs carry no enclitic person (docs/history/morph/PLAN.md §3.3)."""
    for canticle, n in (("inferno", 34), ("purgatorio", 33), ("paradiso", 33)):
        for number in range(1, n + 1):
            for rows in api.canto(canticle, number).morph().values():
                for row in rows:
                    if morph.is_verbal(row.pos) and row.mood in morph.NON_FINITE_MOODS:
                        assert not row.person, (canticle, number, row)


def _pron(word, lemma, pos="pronoun", note=""):
    return morph.MorphRow(word=word, lemma=lemma, pos=pos, note=note)


def test_pronoun_lemma_violations_accepts_the_clitic_form_convention():
    for row in (
        _pron("mi", "mi"), _pron("m'", "mi"), _pron("t'", "ti"), _pron("la", "la"),
        _pron("me", "me"),            # tonic (a me) and atonic (me ne -> mi) both possible
        _pron("me", "mi"),
        _pron("li", "gli"),           # Dante's dative li: the case decides, not the form
        _pron("io", "io"), _pron("te", "te"),
        _pron("dimmi", "dire+mi", "verb+pronoun"),
        _pron("gliel'", "gli+lo", "pronoun+pronoun"),
        _pron("meco", "me+con", "pronoun+preposition"),
        _pron("dien", "di+loro", "preposition+pronoun"),
    ):
        assert morph.pronoun_lemma_violations(row) == [], row


def test_pronoun_lemma_violations_flags_departures():
    assert morph.pronoun_lemma_violations(_pron("mi", "me"))
    assert morph.pronoun_lemma_violations(_pron("ti", "tu"))
    assert morph.pronoun_lemma_violations(_pron("la", "lo"))
    assert morph.pronoun_lemma_violations(_pron("se", "se"))           # allomorph, never a lemma
    assert morph.pronoun_lemma_violations(_pron("dimmi", "dire+me", "verb+pronoun"))
    assert morph.pronoun_lemma_violations(_pron("vedermi", "vedere+io", "verb+pronoun"))
    assert morph.pronoun_lemma_violations(_pron("meco", "mi+con", "pronoun+preposition"))
    # surfaced through feature_violations, exempt when FOREIGN
    assert morph.feature_violations(_pron("mi", "me"))
    assert morph.feature_violations(_pron("m'", "me", note="FOREIGN")) == []


def test_committed_pronoun_lemmas_follow_the_clitic_form_convention():
    """Corpus invariant: no pronoun lemma departs from the clitic-form convention."""
    for canticle, n in (("inferno", 34), ("purgatorio", 33), ("paradiso", 33)):
        for number in range(1, n + 1):
            for rows in api.canto(canticle, number).morph().values():
                for row in rows:
                    if "FOREIGN" not in row.note:
                        assert morph.pronoun_lemma_violations(row) == [], (canticle, number, row)

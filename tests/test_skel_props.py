"""Serve-time propositional attributes (`skel.proposition`): tense, voice, polarity, links."""

import json
import subprocess
import sys

from dante_corpus import dep, skel
from dante_corpus.dep import DepRow
from dante_corpus.morph import MorphRow


def _ctx(morph_rows: list[MorphRow], dep_rows: list[DepRow], case: dict | None = None):
    """Indexes for one line (line 1); `morph_rows` are in token order."""
    data = {1: tuple(dep_rows)}
    return (
        dep.index(data),
        skel.children_index(data),
        skel.morph_index({1: tuple(morph_rows)}),
        case or {},
    )


def _prop(pos, morph_rows, dep_rows, case=None):
    return skel.proposition(pos, *_ctx(morph_rows, dep_rows, case))


V = MorphRow


def test_simple_passive_subordinate_with_marker():
    # ché la diritta via era smarrita  (governed by `ritrovai`, token 7 here)
    m = [V("ché", "perché", "conjunction"), V("la", "lo", "article"), V("diritta", "diritto", "adjective"),
         V("via", "via", "noun"), V("era", "essere", "verb", "", "sg.", "3", "imperfect", "indicative"),
         V("smarrita", "smarrire", "verb", "f.", "sg.", "", "past", "participle"),
         V("ritrovai", "ritrovare", "verb", "", "sg.", "1", "remote past", "indicative")]
    d = [DepRow(1, 1, "ché", "mark", 1, 6), DepRow(1, 2, "la", "det", 1, 4),
         DepRow(1, 3, "diritta", "amod", 1, 4), DepRow(1, 4, "via", "nsubj:pass", 1, 6),
         DepRow(1, 5, "era", "aux:pass", 1, 6), DepRow(1, 6, "smarrita", "advcl", 1, 7),
         DepRow(1, 7, "ritrovai", "root", 0, 0)]
    p = _prop((1, 6), m, d)
    assert (p.mood, p.tense, p.perfect, p.voice, p.polarity) == (
        "indicative", "imperfect", False, "passive", "affirmative")
    assert p.relation == "advcl" and p.governor == (1, 7)
    assert [mk.lemma for mk in p.markers] == ["perché"]
    assert p.summary() == "imperfect indicative · passive"
    root = _prop((1, 7), m, d)
    assert root.relation == "" and root.governor is None


def test_perfect_tenses_from_the_auxiliary():
    # m'avea compunto -> pluperfect; fui giunto -> past anterior (essere, active)
    m = [V("m'", "mi", "pronoun"), V("avea", "avere", "verb", "", "sg.", "3", "imperfect", "indicative"),
         V("compunto", "compungere", "verb", "m.", "sg.", "", "past", "participle")]
    d = [DepRow(1, 1, "m'", "iobj", 1, 3), DepRow(1, 2, "avea", "aux", 1, 3),
         DepRow(1, 3, "compunto", "root", 0, 0)]
    p = _prop((1, 3), m, d, {(1, 1): "dative"})
    assert (p.tense, p.mood, p.perfect, p.voice) == ("pluperfect", "indicative", True, "active")
    m2 = [V("fui", "essere", "verb", "", "sg.", "1", "remote past", "indicative"),
          V("giunto", "giungere", "verb", "m.", "sg.", "", "past", "participle")]
    d2 = [DepRow(1, 1, "fui", "aux", 1, 2), DepRow(1, 2, "giunto", "root", 0, 0)]
    assert _prop((1, 2), m2, d2).tense == "past anterior"


def test_perfect_passive_and_copular_perfect():
    # è stato detto: è aux + stato aux:pass -> present perfect passive
    m = [V("è", "essere", "verb", "", "sg.", "3", "present", "indicative"),
         V("stato", "essere", "verb", "m.", "sg.", "", "past", "participle"),
         V("detto", "dire", "verb", "m.", "sg.", "", "past", "participle")]
    d = [DepRow(1, 1, "è", "aux", 1, 3), DepRow(1, 2, "stato", "aux:pass", 1, 3),
         DepRow(1, 3, "detto", "root", 0, 0)]
    p = _prop((1, 3), m, d)
    assert (p.tense, p.voice, p.perfect) == ("present perfect", "passive", True)
    # è stato vero: the predicate is the copula `stato` (D3); the clause hangs on `vero`
    m2 = [V("è", "essere", "verb", "", "sg.", "3", "present", "indicative"),
          V("stato", "essere", "verb", "m.", "sg.", "", "past", "participle"),
          V("vero", "vero", "adjective", "m.", "sg.")]
    d2 = [DepRow(1, 1, "è", "aux", 1, 3), DepRow(1, 2, "stato", "cop", 1, 3),
          DepRow(1, 3, "vero", "advcl", 1, 9)]
    p2 = _prop((1, 2), m2, d2)
    assert (p2.tense, p2.mood, p2.voice) == ("present perfect", "indicative", "active")
    assert p2.relation == "advcl" and p2.governor == (1, 9)


def test_modal_carries_tense_and_is_named():
    m = [V("puote", "potere", "verb", "", "sg.", "3", "present", "indicative"),
         V("salire", "salire", "verb", "", "", "", "", "infinitive")]
    d = [DepRow(1, 1, "puote", "aux", 1, 2), DepRow(1, 2, "salire", "root", 0, 0)]
    p = _prop((1, 2), m, d)
    assert (p.mood, p.tense, p.modal) == ("indicative", "present", "potere")
    assert p.summary() == "present indicative (potere)"


def test_voice_impersonal_and_reflexive():
    # per me si va (si noted impersonal)
    m = [V("si", "si", "pronoun", note="impersonal"), V("va", "andare", "verb", "", "sg.", "3", "present", "indicative")]
    d = [DepRow(1, 1, "si", "expl", 1, 2), DepRow(1, 2, "va", "root", 0, 0)]
    assert _prop((1, 2), m, d, {(1, 1): "reflexive"}).voice == "impersonal"
    # mi ritrovai: case reads the clitic reflexive
    m2 = [V("mi", "mi", "pronoun"), V("ritrovai", "ritrovare", "verb", "", "sg.", "1", "remote past", "indicative")]
    d2 = [DepRow(1, 1, "mi", "expl", 1, 2), DepRow(1, 2, "ritrovai", "root", 0, 0)]
    assert _prop((1, 2), m2, d2, {(1, 1): "reflexive"}).voice == "reflexive"
    assert _prop((1, 2), m2, d2, {(1, 1): "dative"}).voice == "active"
    # volgendosi: a fused enclitic case/ reads reflexive
    m3 = [V("volgendosi", "volgere+si", "verb+pronoun", mood="gerund")]
    d3 = [DepRow(1, 1, "volgendosi", "root", 0, 0)]
    assert _prop((1, 1), m3, d3, {(1, 1): "reflexive"}).voice == "reflexive"


def test_polarity_from_non_nol_ne_and_negative_quantifiers():
    so = V("so", "sapere", "verb", "", "sg.", "1", "present", "indicative")
    m = [V("Io", "io", "pronoun"), V("non", "non", "adverb"), so]
    d = [DepRow(1, 1, "Io", "nsubj", 1, 3), DepRow(1, 2, "non", "advmod", 1, 3), DepRow(1, 3, "so", "root", 0, 0)]
    p = _prop((1, 3), m, d)
    assert p.polarity == "negative" and p.negators == ((1, 2),)
    # nol vidi: the fused `non+lo` object negates
    m2 = [V("nol", "non+lo", "adverb+pronoun"), V("vidi", "vedere", "verb", "", "sg.", "1", "remote past", "indicative")]
    d2 = [DepRow(1, 1, "nol", "obj", 1, 2), DepRow(1, 2, "vidi", "root", 0, 0)]
    assert _prop((1, 2), m2, d2).negators == ((1, 1),)
    # Nessun m'è fatto oltraggio: a negative quantifier subject, no `non`
    m3 = [V("Nessun", "nessuno", "pronoun"), V("fatto", "fare", "verb", "m.", "sg.", "", "past", "participle")]
    d3 = [DepRow(1, 1, "Nessun", "nsubj:pass", 1, 2), DepRow(1, 2, "fatto", "root", 0, 0)]
    assert _prop((1, 2), m3, d3).polarity == "negative"
    # nessun maggior dolore ... : the quantifier is the subject noun's determiner
    m4 = [V("nessun", "nessuno", "adjective"), V("dolore", "dolore", "noun"),
          V("è", "essere", "verb", "", "sg.", "3", "present", "indicative")]
    d4 = [DepRow(1, 1, "nessun", "det", 1, 2), DepRow(1, 2, "dolore", "nsubj", 1, 3), DepRow(1, 3, "è", "root", 0, 0)]
    assert _prop((1, 3), m4, d4).negators == ((1, 1),)
    # `né` coordinating a conjunct, and `mai` alone, which is not a negator
    m5 = [V("né", "né", "conjunction"), V("mai", "mai", "adverb"),
          V("vide", "vedere", "verb", "", "sg.", "3", "remote past", "indicative")]
    d5 = [DepRow(1, 1, "né", "cc", 1, 3), DepRow(1, 2, "mai", "advmod", 1, 3), DepRow(1, 3, "vide", "conj", 1, 9)]
    p5 = _prop((1, 3), m5, d5)
    assert p5.negators == ((1, 1),) and [mk.word for mk in p5.markers] == ["né"]


def test_verbless_predicate_has_no_verbal_attributes():
    m = [V("cosa", "cosa", "noun")]
    d = [DepRow(1, 1, "cosa", "root", 0, 0)]
    p = _prop((1, 1), m, d)
    assert (p.mood, p.tense, p.voice, p.summary()) == ("", "", "", "")


def test_fused_verb_passive_note_sets_passive_voice():
    m = [V("Védeisi", "vedere+vi+si", "verb+pronoun+pronoun", "", "sg.", "3",
           "present", "indicative", "passive")]
    d = [DepRow(1, 1, "Védeisi", "root", 0, 0)]
    p = _prop((1, 1), m, d, {(1, 1): "locative+reflexive"})
    assert p.voice == "passive"

    # Auxiliary carrying fused passive/impersonal `si` (`potrebbesi veder`, `errar potrebbesi`).
    m2 = [
        V("potrebbesi", "potere+si", "verb+pronoun", "", "sg.", "3",
          "present", "conditional", "contraction, passive"),
        V("veder", "vedere", "verb", "", "", "", "", "infinitive"),
    ]
    d2 = [DepRow(1, 1, "potrebbesi", "aux", 1, 2), DepRow(1, 2, "veder", "root", 0, 0)]
    assert _prop((1, 2), m2, d2, {(1, 1): "reflexive"}).voice == "passive"

    m3 = [
        V("errar", "errare", "verb", "", "", "", "", "infinitive"),
        V("potrebbesi", "potere+si", "verb+pronoun", "", "sg.", "3",
          "present", "conditional", "enclitic, impersonal"),
    ]
    d3 = [DepRow(1, 1, "errar", "root", 0, 0), DepRow(1, 2, "potrebbesi", "aux", 1, 1)]
    assert _prop((1, 1), m3, d3, {(1, 2): "reflexive"}).voice == "impersonal"


def test_cli_text_skel_shows_propositional_attributes():
    proc = subprocess.run(
        [sys.executable, "-m", "dante_corpus", "text", "skel", "inferno", "1:2-3"],
        capture_output=True, text=True, check=True,
    )
    assert "props    remote past indicative · reflexive" in proc.stdout
    assert "props    imperfect indicative · passive" in proc.stdout
    assert "link     advcl -> (2.1) ritrovai [ché]" in proc.stdout
    proc = subprocess.run(
        [sys.executable, "-m", "dante_corpus", "text", "skel", "inferno", "1:13", "--format", "json"],
        capture_output=True, text=True, check=True,
    )
    giunto = next(t for t in json.loads(proc.stdout) if t["word"] == "giunto")
    assert giunto["props"]["tense"] == "past anterior" and giunto["props"]["perfect"] is True
    assert giunto["props"]["relation"] == "advcl" and giunto["props"]["governor"]["id"] == "16.1"

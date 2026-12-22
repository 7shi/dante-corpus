"""Guard the readings reviewed after the paired pilot at 52e299c."""

from dataclasses import replace

import pytest

from dante_corpus import api, dep, morph


def test_reply_forms_preserve_subject_person():
    for name, number, line, token, person in (
        ("inferno", 26, 49, 3, "1"),
        ("purgatorio", 5, 94, 2, "3"),
        ("inferno", 19, 89, 4, "1"),
        ("purgatorio", 13, 106, 4, "3"),
    ):
        canto = api.canto(name, number)
        rows = list(canto.morph()[line])
        form = rows[token - 1]
        assert (form.lemma, form.mood, form.tense, form.person) == (
            "rispondere", "indicative", "remote past", person)
        rows[token - 1] = replace(form, tense="present")
        assert any(v.kind == "tag" and "rispondere" in v.detail
                   for v in morph.validate_line(line, canto.line(line).text, rows))


def test_locatives_and_reflexive_markers():
    sites = {
        "inferno": {
            "obl": [(1, 60, 4), (2, 101, 7), (3, 95, 4), (24, 99, 2), (26, 54, 1),
                    (29, 129, 4), (33, 143, 2)],
            "expl": [(23, 16, 8), (25, 16, 2), (28, 7, 3)],
        },
        "purgatorio": {
            "obl": [(1, 123, 1), (5, 111, 4), (8, 72, 2), (9, 22, 6), (13, 98, 6),
                    (20, 24, 1), (23, 96, 4), (23, 128, 5), (26, 15, 4)],
            "expl": [(4, 112, 2), (8, 62, 6), (9, 63, 8), (14, 5, 6), (18, 127, 10)],
        },
        "paradiso": {
            "obl": [(10, 148, 4), (22, 3, 3), (31, 9, 2), (31, 12, 2)],
            "expl": [(33, 120, 6)],
        },
    }
    for part, groups in sites.items():
        for relation, addresses in groups.items():
            for number, line, token in addresses:
                canto = api.canto(part, number)
                edge = canto.dep()[line][token - 1]
                assert edge.deprel == relation, edge
                roles = [r.role for r in canto.skel_rows()[edge.head_line]
                         if r.token == edge.head_token and (r.arg_line, r.arg_token) == (line, token)]
                if relation == "obl":
                    assert canto.morph()[line][token - 1].lemma == "dove"
                    assert roles == ["obl"]
                else:
                    assert next(r.case for r in canto.case()[line] if r.token == token) == "reflexive"
                    assert not roles


def test_locative_case_diagnostic():
    forms = [morph.MorphRow("dove", "dove", "adverb"), morph.MorphRow("era", "essere", "verb")]
    rows = [dep.DepRow(1, 1, "dove", "case", 1, 2), dep.DepRow(1, 2, "era", "root", 0, 0)]
    issues = dep.validate_unit([1], ["dove era"], {1: rows}, {1: forms})
    assert any(v.kind == "tag" and "locative" in v.detail for v in issues)


def test_result_clause_and_implicit_subject():
    canto = api.canto("inferno", 26)
    marker, verb = canto.dep()[53][2:4]
    assert (marker.deprel, marker.head_line, marker.head_token) == ("mark", 53, 4)
    assert (verb.deprel, verb.head_line, verb.head_token) == ("advcl", 52, 7)
    assert canto.morph()[53][2].pos == "conjunction"
    assert not any(r.token == 3 for r in canto.case().get(53, ()))
    assert [(r.arg_line, r.arg_token) for r in canto.skel_rows()[53]
            if r.token == 4 and r.role == "subj"] == [(0, 0)]


def test_locative_has_a_finite_governor_at_paradiso_10_148():
    canto = api.canto("paradiso", 10)
    head = canto.morph()[148][6]
    assert (head.lemma, head.pos, head.mood, head.tense, head.person, head.number) == (
        "insemprare", "verb", "indicative", "present", "3", "sg.")
    assert {(r.role, r.arg_token) for r in canto.skel_rows()[148] if r.token == 7} == {
        ("subj", 5), ("obl", 4)}


def test_reviewed_reflexives_and_reciprocals():
    import csv
    import json
    from itertools import groupby
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    with (root / "docs/history/reflexives.tsv").open(encoding="utf-8") as stream:
        sites = list(csv.DictReader(stream, delimiter="\t"))
    assert len({(r["part"], r["canto"], r["line"], r["token"]) for r in sites}) == 361
    for (part, number), group in groupby(sites, lambda r: (r["part"], r["canto"])):
        path = root / "annotations" / part / f"{int(number):02}.jsonl"
        with path.open(encoding="utf-8") as stream:
            rows = {(r["line"], r["token"]): r for r in map(json.loads, stream)}
        for site in group:
            key = int(site["line"]), int(site["token"])
            row = rows[key]
            head = rows[tuple(row["dep"]["head"])]
            assert (row["word"], head["word"]) == (site["form"], site["head"]), site
            assert row["case"] == [site["case"]], site
            assert row["dep"]["rel"] == site["rel"], site
            roles = [a["role"] for a in head.get("predicate", []) if tuple(a["target"]) == key]
            expected = [] if site["rel"].startswith("expl") else [site["rel"]]
            assert roles == expected, site


def test_personal_rimembrarsi_and_dative_rimembrare():
    rows = [dep.DepRow(1, 1, "ti", "expl", 1, 2), dep.DepRow(1, 2, "rimembra", "root", 0, 0)]
    clitic = morph.MorphRow("ti", "ti", "pronoun", number="sg.", person="2")
    head = morph.MorphRow("rimembra", "rimembrare", "verb", number="sg.", person="3")
    assert dep._experiencer_dative_violations(rows, {1: [clitic, head]})
    personal = replace(head, word="rimembri", person="2")
    assert not dep._experiencer_dative_violations(rows, {1: [clitic, personal]})
    assert dep._experiencer_dative_violations(rows, {1: [clitic, replace(personal, number="pl.")]})


def test_reflexive_context_and_passive_subjects():
    for part, number, line, token, person in (
        ("inferno", 9, 60, 8, "3"),
        ("paradiso", 25, 85, 9, "2"),
        ("purgatorio", 25, 28, 8, "2"),
    ):
        assert api.canto(part, number).morph()[line][token - 1].person == person
    canto = api.canto("inferno", 11)
    assert canto.dep()[34][0].deprel == "nsubj:pass"
    assert [(r.role, r.arg_line, r.arg_token) for r in canto.skel_rows()[35]
            if r.token == 4 and r.role in {"subj", "obj", "iobj"}] == [
                ("subj", 34, 1), ("subj", 36, 1)]


def test_arguments_recovered_from_expletives():
    for part, number, line, token, relation, case in (
        ("inferno", 3, 93, 6, "obj", "accusative"),
        ("inferno", 9, 49, 4, "iobj", "reflexive"),
        ("inferno", 12, 79, 2, "iobj", "reflexive"),
        ("inferno", 22, 39, 5, "obj", "reflexive"),
        ("inferno", 27, 126, 8, "iobj", "reflexive"),
        ("inferno", 28, 29, 6, "iobj", "reflexive"),
        ("inferno", 29, 85, 7, "obj", "reflexive"),
        ("inferno", 33, 33, 1, "iobj", "reflexive"),
        ("inferno", 33, 58, 7, "iobj", "reflexive"),
        ("inferno", 33, 111, 4, "iobj", "dative"),
        ("inferno", 34, 21, 6, "obj", "reflexive"),
        ("paradiso", 1, 22, 6, "obj", "reflexive"),
        ("paradiso", 6, 33, 4, "iobj", "reflexive"),
        ("paradiso", 17, 100, 4, "obj", "reflexive"),
        ("paradiso", 31, 71, 5, "iobj", "reflexive"),
        ("purgatorio", 7, 106, 4, "iobj", "reflexive"),
        ("purgatorio", 11, 39, 6, "obj", "accusative"),
    ):
        canto = api.canto(part, number)
        edge = canto.dep()[line][token - 1]
        assert edge.deprel == relation, edge
        assert next(r.case for r in canto.case()[line] if r.token == token) == case
        assert [r.role for r in canto.skel_rows()[edge.head_line]
                if r.token == edge.head_token and (r.arg_line, r.arg_token) == (line, token)
                ] == [relation]


def test_carrier_and_passenger():
    boat = api.canto("inferno", 3)
    assert boat.dep()[93][2].deprel == "nsubj"
    assert boat.morph()[93][6].person == "3"
    wing = api.canto("purgatorio", 11)
    assert wing.dep()[39][0].deprel == "nsubj"
    relative = wing.dep()[39][6]
    assert (relative.deprel, relative.head_line, relative.head_token) == ("acl:relcl", 38, 7)
    assert api.canto("purgatorio", 7).dep()[106][6].deprel == "obj"
    assert api.canto("purgatorio", 17).morph()[73][6].person == "2"


def test_reassessed_datives_and_parallel_cities():
    for part, number, line, token, relation in (
        ("inferno", 26, 110, 5, "iobj"),
        ("inferno", 26, 111, 5, "iobj"),
        ("paradiso", 11, 11, 3, "expl"),
        ("purgatorio", 12, 2, 1, "expl"),
        ("purgatorio", 20, 55, 2, "iobj"),
        ("purgatorio", 20, 151, 2, "expl"),
    ):
        canto = api.canto(part, number)
        edge = canto.dep()[line][token - 1]
        assert edge.deprel == relation, edge
        assert next(r.case for r in canto.case()[line] if r.token == token) == "reflexive"
        roles = [(r.line, r.token, r.role) for rows in canto.skel_rows().values()
                 for r in rows if (r.arg_line, r.arg_token) == (line, token)]
        assert roles == ([(edge.head_line, edge.head_token, "iobj")] if relation == "iobj" else [])

    voyage = api.canto("inferno", 26)
    assert voyage.morph()[111][5].person == "1"
    for line, token in [(110, 7), (111, 8)]:
        assert voyage.dep()[line][token - 1].deprel == "obj"
        assert any(r.role == "obj" and (r.arg_line, r.arg_token) == (line, token)
                   for r in voyage.skel_rows()[line])
    sciolto = api.canto("paradiso", 11).dep()[10][5]
    assert (sciolto.deprel, sciolto.head_line, sciolto.head_token) == ("advcl", 12, 3)
    found = api.canto("purgatorio", 20).morph()[55][0]
    assert (found.person, found.tense) == ("1", "remote past")


def test_judas_identification_spans_the_speech_attribution():
    canto = api.canto("inferno", 34)
    relative = canto.morph()[61][4]
    assert (relative.lemma, relative.pos) == ("che", "relative pronoun")
    for line, token, relation, head_line, head_token in (
        (61, 5, "nsubj", 61, 6),
        (61, 6, "acl:relcl", 61, 2),
        (61, 2, "nsubj", 62, 5),
        (62, 4, "cop", 62, 5),
        (62, 5, "ccomp", 62, 1),
    ):
        edge = canto.dep()[line][token - 1]
        assert (edge.deprel, edge.head_line, edge.head_token) == (relation, head_line, head_token)
    rows = canto.skel_rows()
    assert [(r.role, r.arg_line, r.arg_token) for r in rows[61] if r.token == 6] == [
        ("subj", 61, 5), ("obj", 61, 8)]
    assert [(r.role, r.arg_line, r.arg_token) for r in rows[62] if r.token == 4] == [
        ("subj", 61, 2), ("attr", 62, 5)]
    assert [(r.arg_line, r.arg_token) for r in rows[62]
            if r.token == 1 and r.role == "ccomp"] == [(62, 4)]


def test_divine_names_are_predicative_complements():
    canto = api.canto("paradiso", 26)
    for line, token, name, verb in [(134, 1, "I", 3), (136, 2, "El", 4)]:
        form = canto.morph()[line][token - 1]
        assert (form.lemma, form.pos) == (name, "proper noun")
        assert all(r.token != token for r in canto.case()[line])
        edge = canto.dep()[line][token - 1]
        assert (edge.deprel, edge.head_line, edge.head_token) == ("xcomp", line, verb)
        assert [(r.role, r.arg_line, r.arg_token) for r in canto.skel_rows()[line]
                if r.token == verb and r.role in {"subj", "attr"}] == [
            ("subj", 134, 8), ("attr", line, token)]


def test_passive_and_affected_possessor_si():
    for part, number, line, marker, verb, patient in (
        ("inferno", 12, 106, 2, 3, (106, 6)),
        ("inferno", 14, 95, 5, 6, (95, 4)),
        ("inferno", 34, 111, 3, 4, (111, 9)),
        ("paradiso", 10, 71, 1, 2, (71, 4)),
        ("paradiso", 10, 72, 4, 6, (0, 0)),
        ("paradiso", 26, 134, 2, 3, (134, 8)),
        ("paradiso", 26, 136, 3, 4, (134, 8)),
        ("paradiso", 29, 105, 3, 4, (104, 4)),
        ("purgatorio", 18, 82, 7, 8, (83, 1)),
        ("purgatorio", 24, 137, 5, 6, (138, 1)),
    ):
        canto = api.canto(part, number)
        assert canto.dep()[line][marker - 1].deprel == "expl:pass"
        assert next(r.case for r in canto.case()[line] if r.token == marker) == "reflexive"
        args = [r for r in canto.skel_rows()[line] if r.token == verb]
        assert [(r.arg_line, r.arg_token) for r in args if r.role == "subj"] == [patient]
        assert all((r.arg_line, r.arg_token) != (line, marker) for r in args)

    farmer = api.canto("inferno", 24)
    assert farmer.dep()[9][4].deprel == "iobj"
    assert farmer.dep()[10][7].deprel == "expl"
    assert {(r.role, r.arg_token) for r in farmer.skel_rows()[9] if r.token == 6} == {
        ("subj", 4), ("iobj", 5), ("obj", 8)}


def test_fused_sen_keeps_its_oblique_slot_with_verbs_of_motion():
    for part, number, line, token, verb, subject in (
        ("inferno", 14, 81, 6, 7, (81, 8)),
        ("inferno", 23, 145, 7, 8, (145, 3)),
        ("inferno", 27, 2, 9, 10, (1, 7)),
        ("paradiso", 11, 5, 1, 2, (4, 1)),
    ):
        canto = api.canto(part, number)
        assert canto.morph()[line][verb - 1].lemma == "gire"
        assert next(r.case for r in canto.case()[line] if r.token == token) == "reflexive+ablative"
        edge = canto.dep()[line][token - 1]
        assert (edge.deprel, edge.head_line, edge.head_token) == ("expl", line, verb)
        args = [r for r in canto.skel_rows()[line] if r.token == verb]
        assert [(r.arg_line, r.arg_token) for r in args if r.role == "subj"] == [subject]
        assert [r.role for r in args if (r.arg_line, r.arg_token) == (line, token)] == ["obl"]


def test_the_two_senses_report_distinct_replies():
    canto = api.canto("purgatorio", 10)
    quote = canto.dep()[60][8]
    assert (quote.deprel, quote.head_line, quote.head_token) == ("ccomp", 60, 2)
    speaker = canto.dep()[60][6]
    assert (speaker.deprel, speaker.head_line, speaker.head_token) == ("conj", 60, 4)
    args = canto.skel_rows()[60]
    assert [(r.role, r.arg_token) for r in args if r.token == 2] == [
        ("subj", 4), ("obj", 5), ("ccomp", 9)]
    assert [(r.role, r.arg_line, r.arg_token) for r in args if r.token == 9] == [
        ("subj", 0, 0)]


def test_the_two_sides_each_head_a_prepositional_phrase():
    canto = api.canto("purgatorio", 10)
    edges = canto.dep()[26]
    assert (edges[1].deprel, edges[1].head_token) == ("case", 3)
    assert (edges[5].deprel, edges[5].head_token) == ("case", 8)
    assert (edges[7].deprel, edges[7].head_token) == ("conj", 3)
    assert any((r.role, r.arg_line, r.arg_token) == ("obl:da", 26, 3)
               for r in canto.skel_rows()[27] if r.token == 4)


def test_passive_and_oblique_on_fused_and_noted_si():
    # Paradiso 15:18 (`nulla sen perde`): passive voice + independent oblique `ne`.
    par15 = api.canto("paradiso", 15)
    assert par15.dep()[18][0].deprel == "nsubj:pass"
    assert par15.dep()[18][1].deprel == "expl:pass"
    perde_args = [(r.role, r.arg_line, r.arg_token) for r in par15.skel_rows()[18] if r.token == 3]
    assert ("subj", 18, 1) in perde_args and ("obl", 18, 2) in perde_args

    # Pronominal `sen` misclassified as `obj` -> `expl` + `obl`.
    for part, number, line, tok, verb in (
        ("inferno", 13, 104, 6, 7),
        ("paradiso", 31, 105, 7, 8),
    ):
        canto = api.canto(part, number)
        assert canto.dep()[line][tok - 1].deprel == "expl"
        args = [r for r in canto.skel_rows()[line] if r.token == verb]
        assert [r.role for r in args if (r.arg_line, r.arg_token) == (line, tok)] == ["obl"]

    # Fused passive verbs (`Védeisi`, `fassi`).
    purg22 = api.canto("purgatorio", 22)
    assert "passive" in purg22.morph()[112][0].note
    assert purg22.dep()[112][1].deprel == "nsubj:pass"
    purg25 = api.canto("purgatorio", 25)
    assert "passive" in purg25.morph()[127][7].note
    assert purg25.dep()[127][3].deprel == "nsubj:pass"

    # Purgatorio 31:63: `rete si spiega` (passive) vs `o si saetta` (impersonal, no inherited subj).
    purg31 = api.canto("purgatorio", 31)
    assert purg31.dep()[63][0].deprel == "nsubj:pass"
    assert purg31.dep()[63][1].deprel == "expl:pass"
    assert purg31.morph()[63][5].note == "impersonal"
    assert [(r.role, r.arg_line, r.arg_token) for r in purg31.skel_rows()[63] if r.token == 7] == [
        ("subj", 0, 0)
    ]


def test_overlapping_gap_attachment_fixes():
    # Paradiso 14:100-101 (`facean nel profondo Marte quei raggi il venerabil segno`).
    par14 = api.canto("paradiso", 14)
    assert par14.morph()[100][4].pos == "adjective"
    assert (par14.dep()[100][3].deprel, par14.dep()[100][3].head_line, par14.dep()[100][3].head_token) == ("case", 101, 1)
    assert (par14.dep()[100][4].deprel, par14.dep()[100][4].head_line, par14.dep()[100][4].head_token) == ("amod", 101, 1)
    assert (par14.dep()[101][0].deprel, par14.dep()[101][0].head_line, par14.dep()[101][0].head_token) == ("obl", 100, 3)
    assert (par14.dep()[101][5].deprel, par14.dep()[101][5].head_line, par14.dep()[101][5].head_token) == ("obj", 100, 3)
    facean_args = {(r.role, r.arg_line, r.arg_token) for r in par14.skel_rows()[100] if r.token == 3}
    assert ("obj", 101, 6) in facean_args and ("obl:in", 101, 1) in facean_args

    # Paradiso 27:43-45 (`ma per acquisto d'esto viver lieto ... sparser`).
    par27 = api.canto("paradiso", 27)
    assert (par27.dep()[43][0].deprel, par27.dep()[43][0].head_line, par27.dep()[43][0].head_token) == ("cc", 45, 1)
    assert (par27.dep()[43][2].deprel, par27.dep()[43][2].head_line, par27.dep()[43][2].head_token) == ("obl", 45, 1)
    assert any((r.role, r.arg_line, r.arg_token) == ("obl:per", 43, 3)
               for r in par27.skel_rows()[45] if r.token == 1)

    # Inferno 28:58-59 (`che stretta di neve non rechi`).
    inf28 = api.canto("inferno", 28)
    assert (inf28.morph()[58][4].lemma, inf28.morph()[58][4].pos) == ("stretta", "noun")
    assert (inf28.dep()[58][4].deprel, inf28.dep()[58][4].head_line, inf28.dep()[58][4].head_token) == ("nsubj", 59, 2)
    assert (inf28.dep()[58][6].deprel, inf28.dep()[58][6].head_line, inf28.dep()[58][6].head_token) == ("nmod", 58, 5)

    # Purgatorio 3:40 (`e disïar vedeste` coordinates with `State`, not `se ... veder`).
    purg3 = api.canto("purgatorio", 3)
    assert (purg3.dep()[40][2].deprel, purg3.dep()[40][2].head_line, purg3.dep()[40][2].head_token) == ("conj", 37, 1)

    # Purgatorio 14:89 (`ove` attaches to `fatto`, not `reda`).
    purg14 = api.canto("purgatorio", 14)
    assert (purg14.dep()[89][5].deprel, purg14.dep()[89][5].head_line, purg14.dep()[89][5].head_token) == ("advmod", 90, 1)

    # Paradiso 2:91-92 (anticipatory `el` + postverbal subject `lo raggio`).
    par2 = api.canto("paradiso", 2)
    assert (par2.dep()[91][4].deprel, par2.dep()[91][4].head_line, par2.dep()[91][4].head_token) == ("expl", 91, 7)
    assert (par2.dep()[92][2].deprel, par2.dep()[92][2].head_line, par2.dep()[92][2].head_token) == ("nsubj", 91, 7)
    assert any((r.role, r.arg_line, r.arg_token) == ("subj", 92, 3)
               for r in par2.skel_rows()[91] if r.token == 7)

    # Paradiso 23:16-18 (substantivized `quando` + `rischiarando` complementing `vedere`).
    par23 = api.canto("paradiso", 23)
    assert par23.morph()[16][7].pos == "noun"
    assert (par23.dep()[16][7].deprel, par23.dep()[16][7].head_line, par23.dep()[16][7].head_token) == ("obl", 16, 3)
    assert (par23.dep()[18][6].deprel, par23.dep()[18][6].head_line, par23.dep()[18][6].head_token) == ("acl", 17, 7)
    assert any((r.role, r.arg_line, r.arg_token) == ("obl:tra", 16, 8)
               for r in par23.skel_rows()[16] if r.token == 3)


def test_remaining_passive_and_impersonal_fused_verbs_and_par1():
    # Paradiso 1:28-30: impersonal `se ne coglie`; `colpa e vergogna` is parenthetical, not `obj`.
    par1 = api.canto("paradiso", 1)
    assert par1.morph()[28][4].note == "impersonal"
    assert (par1.dep()[30][0].deprel, par1.dep()[30][0].head_line, par1.dep()[30][0].head_token) == ("parataxis", 28, 7)
    assert all(r.role != "obj" for r in par1.skel_rows()[28] if r.token == 7)

    # Fused passive verbs (`Lascisi`, `vedeasi`, `discernesi`, `Fassi`, `potrebbesi`, `potiersi`, `vuolsi` Inf. 7:11).
    for part, number, line, tok, subj_pos in (
        ("inferno", 22, 116, 1, (116, 3)),
        ("paradiso", 5, 107, 1, (107, 3)),
        ("paradiso", 9, 107, 4, (107, 6)),
        ("paradiso", 30, 106, 1, (106, 6)),
        ("inferno", 10, 8, 1, (7, 2)),
    ):
        canto = api.canto(part, number)
        assert "passive" in canto.morph()[line][tok - 1].note
        assert canto.dep()[subj_pos[0]][subj_pos[1] - 1].deprel == "nsubj:pass"

    # Fused impersonal verbs (`vuolsi` Inf. 3:95/5:23, `vivesi` Par. 2:12, `potrebbesi` Purg. 25:120).
    for part, number, line, tok in (
        ("inferno", 3, 95, 1),
        ("inferno", 5, 23, 1),
        ("paradiso", 2, 12, 1),
        ("purgatorio", 25, 120, 4),
    ):
        canto = api.canto(part, number)
        assert "impersonal" in canto.morph()[line][tok - 1].note

    # Remaining local `men`/`ten`/`ne` fixes.
    purg16 = api.canto("purgatorio", 16)
    assert purg16.dep()[38][4].deprel == "expl"
    assert any((r.role, r.arg_line, r.arg_token) == ("obl", 38, 5) for r in purg16.skel_rows()[38] if r.token == 6)
    inf27 = api.canto("inferno", 27)
    assert inf27.dep()[21][2].deprel == "expl"
    assert any((r.role, r.arg_line, r.arg_token) == ("obl", 21, 3) for r in inf27.skel_rows()[21] if r.token == 4)
    par28 = api.canto("paradiso", 28)
    assert par28.dep()[5][4].deprel == "obl"
    assert any((r.role, r.arg_line, r.arg_token) == ("obl", 5, 5) for r in par28.skel_rows()[5] if r.token == 6)
    for part, number, line, tok in (("paradiso", 14, 4, 1), ("purgatorio", 23, 44, 2)):
        canto = api.canto(part, number)
        form = canto.morph()[line][tok - 1]
        assert (form.lemma, form.pos) == ("in", "preposition")
        assert all(r.token != tok for r in canto.case().get(line, ()))

    # Independent discovery from the holdout review pilot: Purg. 2:76.6 `trarresi` is an infinitive.
    purg2 = api.canto("purgatorio", 2)
    trarresi = purg2.morph()[76][5]
    assert (trarresi.lemma, trarresi.pos, trarresi.mood, trarresi.person, trarresi.tense) == (
        "trarre+si", "verb+pronoun", "infinitive", "", "",
    )
    assert next(r.case for r in purg2.case()[76] if r.token == 6) == "reflexive"


@pytest.mark.parametrize("canticle, number, line, token", [
    ("inferno", 12, 99, 4),
    ("purgatorio", 29, 28, 4),
    ("paradiso", 7, 41, 1),
    ("paradiso", 30, 69, 2),
])
def test_conditional_se_is_not_a_reflexive_pronoun(canticle, number, line, token):
    c = api.canto(canticle, number)
    form = c.morph()[line][token - 1]
    assert (form.lemma, form.pos, form.person) == ("se", "conjunction", "")
    assert c.dep()[line][token - 1].deprel == "mark"
    assert token not in {row.token for row in c.case().get(line, ())}
    assert token not in {span.head for span in c.np_rows()[line]}


def test_repeated_imperative_tra_is_trarre():
    rows = api.canto("inferno", 29).morph()
    first, second = rows[125][4], rows[130][1]
    assert (first.word, second.word) == ("Tra'", "tra'")
    assert second.to_dict() == {**first.to_dict(), "word": "tra'"}


@pytest.mark.parametrize("canticle, number, line, token, word, lemma, pos, deprel", [
    ("inferno", 10, 92, 5, "tòrre", "togliere", "verb", "csubj:pass"),
    ("inferno", 20, 60, 7, "gio", "gire", "verb", "root"),
    ("inferno", 25, 78, 5, "gio", "gire", "verb", "conj"),
    ("inferno", 34, 7, 7, "allotta", "allotta", "adverb", "advmod"),
    ("purgatorio", 12, 97, 1, "Menocci", "menare+ci", "verb+pronoun", "root"),
    ("purgatorio", 22, 151, 1, "Mele", "miele", "noun", "nsubj"),
    ("purgatorio", 23, 2, 5, "far", "fare", "verb", "advcl"),
    ("purgatorio", 32, 41, 6, "fora", "essere", "verb", "aux:pass"),
    ("paradiso", 8, 103, 6, "saetta", "saettare", "verb", "csubj"),
    ("paradiso", 22, 29, 5, "fessi", "fare+si", "verb+pronoun", "conj"),
    ("paradiso", 25, 59, 6, "rapporti", "rapportare", "verb", "conj"),
    ("paradiso", 30, 125, 7, "redole", "redolere", "verb", "conj"),
    ("inferno", 1, 110, 1, "fin", "fino", "adverb", "advmod"),
    ("inferno", 4, 72, 2, "orrevol", "orrevole", "adjective", "amod"),
    ("inferno", 7, 46, 2, "fuor", "essere", "verb", "cop"),
    ("inferno", 12, 118, 1, "Mostrocci", "mostrare+ci", "verb+pronoun", "root"),
    ("inferno", 17, 128, 4, "logoro", "logoro", "noun", "obj"),
    ("inferno", 29, 16, 1, "Parte", "parte", "adverb", "advmod"),
    ("inferno", 32, 119, 3, "dallato", "dallato", "adverb", "advmod"),
    ("purgatorio", 2, 51, 4, "gì", "gire", "verb", "conj"),
    ("purgatorio", 13, 13, 7, "porse", "porgere", "verb", "root"),
    ("purgatorio", 24, 50, 3, "nove", "nuovo", "adjective", "amod"),
    ("purgatorio", 28, 34, 3, "ristetti", "ristare", "verb", "root"),
    ("purgatorio", 30, 104, 9, "fura", "furare", "verb", "advcl"),
    ("purgatorio", 31, 39, 7, "sassi", "sapere+si", "verb+pronoun", "conj"),
    ("paradiso", 12, 139, 5, "lucemi", "lucere+mi", "verb+pronoun", "conj"),
    ("paradiso", 22, 45, 4, "cólto", "culto", "noun", "obl"),
    ("paradiso", 26, 14, 8, "porte", "porta", "noun", "acl:relcl"),
    ("paradiso", 28, 23, 1, "alo", "alo", "noun", "nsubj"),
    ("inferno", 14, 91, 3, "fuor", "essere", "verb", "cop"),
    ("inferno", 16, 67, 5, "se", "se", "conjunction", "mark"),
    ("purgatorio", 2, 67, 5, "fuor", "essere", "verb", "aux"),
    ("purgatorio", 18, 139, 3, "fuor", "essere", "verb", "aux:pass"),
    ("paradiso", 17, 22, 3, "fuor", "essere", "verb", "aux:pass"),
    ("inferno", 13, 52, 2, "dilli", "dire+gli", "verb+pronoun", "root"),
    ("inferno", 16, 131, 2, "notando", "nuotare", "verb", "advcl"),
    ("inferno", 28, 20, 5, "nulla", "nulla", "pronoun", "root"),
    ("inferno", 29, 88, 1, "dinne", "dire+ne", "verb+pronoun", "ccomp"),
    ("inferno", 31, 61, 7, "perizoma", "perizoma", "noun", "acl:relcl"),
    ("purgatorio", 13, 152, 6, "perderagli", "perdere+gli", "verb+pronoun", "conj"),
    ("purgatorio", 17, 102, 4, "adovra", "adoperare", "verb", "conj"),
    ("purgatorio", 24, 23, 1, "dal", "da+il", "preposition+article", "case"),
    ("inferno", 4, 16, 8, "accorto", "accorgersi", "verb", "acl:relcl"),
    ("inferno", 6, 75, 8, "accesi", "acceso", "adjective", "amod"),
    ("inferno", 8, 79, 6, "aggirata", "aggirata", "noun", "obj"),
    ("inferno", 18, 30, 7, "colto", "cogliere", "verb", "advcl"),
    ("inferno", 19, 68, 7, "corsa", "correre", "verb", "advcl"),
    ("inferno", 34, 112, 7, "giunto", "giungere", "verb", "root"),
    ("purgatorio", 7, 64, 2, "allungati", "allungare", "verb", "root"),
    ("purgatorio", 13, 27, 7, "inviti", "invito", "noun", "appos"),
    ("paradiso", 2, 16, 1, "Que'", "quello", "adjective", "det"),
    ("paradiso", 14, 93, 3, "stato", "essere", "verb", "cop"),
    ("inferno", 12, 51, 9, "immolle", "immollare", "verb", "conj"),
    ("inferno", 16, 53, 6, "fisse", "figgere", "verb", "ccomp"),
    ("inferno", 19, 47, 4, "pal", "palo", "noun", "obl"),
    ("inferno", 25, 58, 1, "Ellera", "edera", "noun", "nsubj"),
    ("inferno", 32, 15, 1, "mei", "meglio", "adverb", "advmod"),
    ("inferno", 32, 48, 6, "riserrolli", "riserrare+li", "verb+pronoun", "conj"),
    ("inferno", 6, 64, 7, "tencione", "tenzone", "noun", "obl"),
    ("inferno", 33, 2, 3, "forbendola", "forbire+la", "verb+pronoun", "advcl"),
    ("purgatorio", 10, 106, 8, "smaghi", "smagare", "verb", "ccomp"),
    ("purgatorio", 17, 139, 1, "tacciolo", "tacere+lo", "verb+pronoun", "conj"),
    ("paradiso", 17, 12, 10, "mesca", "mescere", "verb", "advcl"),
    ("inferno", 15, 34, 6, "ven", "vi+ne", "pronoun+pronoun", "iobj"),
    ("inferno", 22, 149, 1, "porser", "porgere", "verb", "conj"),
    ("purgatorio", 14, 119, 3, "girà", "gire", "verb", "advcl"),
    ("purgatorio", 16, 106, 1, "Soleva", "solere", "verb", "aux"),
    ("paradiso", 20, 83, 2, "pinse", "pingere", "verb", "conj"),
    ("purgatorio", 13, 93, 9, "apparo", "apparare", "verb", "advcl"),
    ("purgatorio", 28, 40, 6, "gia", "gire", "verb", "acl:relcl"),
    ("purgatorio", 33, 128, 8, "usa", "uso", "adjective", "advcl"),
    ("paradiso", 13, 1, 1, "Imagini", "immaginare", "verb", "root"),
    ("paradiso", 14, 62, 10, "Amme", "amen", "interjection", "obj"),
    ("paradiso", 19, 22, 3, "appresso", "appresso", "adverb", "advmod"),
])
def test_forms_are_not_filed_under_lookalike_lemmas(canticle, number, line, token, word, lemma, pos, deprel):
    c = api.canto(canticle, number)
    form = c.morph()[line][token - 1]
    assert (form.word, form.lemma, form.pos) == (word, lemma, pos)
    assert c.dep()[line][token - 1].deprel == deprel


@pytest.mark.parametrize("canticle, number, line, token, canonical", [
    ("inferno", 18, 50, 1, "Venedico Caccianemico"),
    ("inferno", 18, 50, 4, "Venedico Caccianemico"),
    ("inferno", 26, 34, 3, "Eliseo"),
    ("paradiso", 15, 136, 6, "Eliseo (fratello di Cacciaguida)"),
    ("purgatorio", 20, 50, 6, "Filippi (re di Francia)"),
    ("paradiso", 16, 89, 1, "Filippi (famiglia fiorentina)"),
    ("purgatorio", 24, 29, 6, "Bonifazio dei Fieschi"),
    ("purgatorio", 6, 110, 4, None),
])
def test_names_shared_or_split_between_referents(canticle, number, line, token, canonical):
    found = [m.canonical for m in api.canto(canticle, number).entities()
             if (m.start_line, m.start_token) == (line, token)]
    assert found == ([canonical] if canonical else [])


def test_spelling_variants_share_one_lemma():
    """See "One lemma per word" in docs/history/morph/README.md."""
    retired = {
        "loco", "core", "foco", "surgere", "intrare", "gittare", "sonare", "traere", "maravigliare",
        "maraviglia", "omai", "oramai", "suso", "volontieri", "davante", "contra", "sovra", "sanza",
        "levarsi", "volgersi", "rivolgersi", "Fiorenza", "Giudeo",
    }
    by_word = {"però": "però", "sì": "sì", "poscia": "poscia", "dal": "da+il"}
    for number in (1, 17, 33):
        for canticle in ("inferno", "purgatorio", "paradiso"):
            for rows in api.canto(canticle, number).morph().values():
                for row in rows:
                    assert not retired & set(row.lemma.split("+")), row
                    assert row.lemma == by_word.get(row.word.lower(), row.lemma), row


def test_participial_adjectives_take_the_participial_lemma():
    """No adjective is filed under an infinitive that the same canto uses for a verb."""
    for canticle, number in (("inferno", 19), ("purgatorio", 32), ("paradiso", 2)):
        rows = [row for line in api.canto(canticle, number).morph().values() for row in line]
        infinitives = {row.lemma for row in rows if row.pos == "verb"}
        assert [row for row in rows if row.pos == "adjective" and row.lemma in infinitives] == []


def test_ne_keeps_its_lemma_and_its_case_tells_us_from_the_partitive():
    for canticle, number, line, token, case in (
        ("inferno", 4, 22, 6, "accusative"), ("inferno", 7, 21, 6, "accusative"),
        ("inferno", 17, 42, 2, "dative"), ("purgatorio", 13, 17, 6, "accusative"),
        ("inferno", 3, 57, 4, "ablative"),
    ):
        c = api.canto(canticle, number)
        row = c.morph()[line][token - 1]
        assert row.lemma == "ne"
        assert [r.case for r in c.case()[line] if r.token == token] == [case]
        assert row.person == ("" if case == "ablative" else "1")


@pytest.fixture(scope="module")
def corpus_rows():
    return [row for name in api.canticles() for number in api.cantos(name)
            for rows in api.canto(name, number).morph().values() for row in rows]


def test_reflexive_lemmas_are_the_pronominal_verbs_of_the_rule(corpus_rows):
    allowed = {"accorgersi", "addarsi", "avvedersi", "ingegnarsi", "inginocchiarsi", "lagnarsi",
               "pentirsi", "raccorgersi", "vergognarsi"}
    assert {part for row in corpus_rows for part in row.lemma.split("+") if part.endswith("rsi")} <= allowed


def test_articles_che_and_third_person_pronouns_have_one_lemma(corpus_rows):
    pronouns = {"elli": "egli", "ei": "egli", "ello": "egli", "elle": "ella", "essi": "esso",
                "essa": "esso", "coloro": "colui", "colei": "colui", "costoro": "costui"}
    for row in corpus_rows:
        lemmas, parts = row.lemma.split("+"), row.pos.split("+")
        if len(lemmas) == len(parts):
            assert {a for a, p in zip(lemmas, parts) if p == "article"} <= {"il", "uno"}, row
        if row.word.lower() == "ché" and row.pos == "conjunction":
            assert row.lemma == "ché", row
        if row.pos == "pronoun":
            assert row.lemma == pronouns.get(row.word.lower(), row.lemma), row


def test_fused_verbs_are_split_and_finite_endings_keep_their_mood(corpus_rows):
    for row in corpus_rows:
        word = row.word.lower()
        if row.pos == "verb" and row.mood == "infinitive":
            assert not word.endswith(("rsi", "rmi", "rti", "rci", "rvi", "rne")), row
        if row.pos == "verb" and row.mood == "gerund":
            assert not word.endswith(("dosi", "domi", "doti", "done", "dolo")), row
        if word in ("avea", "avëa", "convenia", "movea", "udia"):
            assert (row.tense, row.mood) == ("imperfect", "indicative"), row
        if row.pos == "verb" and row.mood == "conditional":
            assert not word.endswith("ssi"), row


@pytest.mark.parametrize("canticle, number, line, token, features", [
    ("inferno", 2, 142, 1, ("1", "sg.", "remote past", "indicative")),
    ("inferno", 23, 34, 3, ("3", "sg.", "remote past", "indicative")),
    ("purgatorio", 1, 81, 9, ("2", "sg.", "present", "imperative")),
    ("purgatorio", 14, 148, 1, ("3", "sg.", "present", "indicative")),
    ("paradiso", 11, 102, 8, ("3", "pl.", "remote past", "indicative")),
    ("paradiso", 11, 105, 1, ("3", "sg.", "remote past", "indicative")),
    ("paradiso", 17, 91, 2, ("2", "sg.", "future", "indicative")),
    ("paradiso", 19, 124, 1, ("3", "sg.", "future", "indicative")),
])
def test_finite_verbs_have_the_features_of_their_ending(canticle, number, line, token, features):
    row = api.canto(canticle, number).morph()[line][token - 1]
    assert (row.person, row.number, row.tense, row.mood) == features

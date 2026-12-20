"""Guard the readings reviewed after the paired pilot at 52e299c."""

from dataclasses import replace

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

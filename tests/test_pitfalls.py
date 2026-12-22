"""Check the passage and history evidence for each worked review case."""

import re
from pathlib import Path

from dante_corpus import api

DOCS = Path(__file__).resolve().parents[1] / "docs"
CASES = DOCS / "pitfalls"
PARTS = {"Inf.": "inferno", "Purg.": "purgatorio", "Par.": "paradiso"}
SOURCES = dict(M="morph", C="case", D="dep", P="np", S="skel", E="entity")

# Stable ID -> focal lemma, relation, head, ordered pronoun slots.
# Keep these expectations independent of the current JSONL contents.
READINGS = {
    "001": ("suppa", "obj", (36, 6), None),
    "002": ("venire+mi", "advcl", (60, 2), "dative"),
    "003": ("ti+ne", "expl", (23, 3), "reflexive+ablative"),
    "004": ("che", "nsubj", (20, 8), "nominative"),
    "005": ("divo", "amod", (11, 1), None),
    "006": ("smarrire", "advcl", (2, 2), None),
    "007": ("ser", "nmod", (30, 6), None),
    "008": ("degno", "xcomp", (42, 3), None),
    "009": ("lo", "iobj", (9, 7), "dative"),
    "010": ("essere", "cop", (66, 2), None),
    "011": ("volere+ne", "aux", (36, 6), "accusative"),
    "012": ("Dio", "obj", (103, 1), None),
    "013": ("dismisura", "obj", (36, 5), None),
    "014": ("chi", "obj", (107, 2), "nominative"),
    "015": ("stormire", "xcomp", (114, 2), None),
    "016": ("volere", "aux", (85, 5), None),
    "017": ("dire", "csubj", (4, 8), None),
    "018": ("mo", "nsubj", (7, 5), None),
    "019": ("essere", "cop", (67, 4), None),
    "020": ("degno", "xcomp", (33, 10), None),
    "021": ("trapungere", "acl", (20, 6), None),
    "022": ("amare", "xcomp", (19, 7), None),
    "023": ("ne", "obl", (102, 8), "ablative"),
    "024": ("porre", "conj", (59, 2), None),
    "025": ("egli", "root", (0, 0), "nominative"),
    "026": ("vedere", "root", (0, 0), None),
    "027": ("patire", "nmod", (105, 1), None),
    "028": ("cagione", "obj", (21, 6), None),
    "029": ("quello", "conj", (37, 5), "ablative"),
    "030": ("Giustiniano", "conj", (10, 1), None),
    "031": ("santo", "flat", (17, 9), None),
    "032": ("colui", "dislocated", (110, 5), "nominative"),
}

# Predicate coordinates and diagnostic arguments, including repeated roles.
ARGUMENTS = {
    "002": ((59, 2), {("iobj", 59, 2)}),
    "003": ((23, 3), {("obl", 23, 2)}),
    "004": ((20, 8), {("subj", 20, 1)}),
    "006": ((3, 6), {("subj", 3, 4)}),
    "008": ((42, 7), {("obl:di", 42, 6)}),
    "009": ((9, 7), {("iobj", 9, 6), ("attr", 9, 8)}),
    "010": ((66, 3), {("subj", 0, 0), ("attr", 66, 2)}),
    "011": ((36, 6), {("obj", 36, 5)}),
    "012": ((103, 1), {("obj", 103, 2)}),
    "013": ((36, 5), {("subj", 36, 1), ("obj", 35, 6)}),
    "014": ((107, 7), {("subj", 107, 3)}),
    "015": ((114, 8), {("subj", 114, 7)}),
    "016": ((85, 5), {("subj", 85, 3), ("obj", 85, 6)}),
    "017": ((4, 7), {("subj", 4, 4), ("attr", 4, 8)}),
    "018": ((7, 5), {("subj", 7, 6)}),
    "019": ((67, 1), {("ccomp", 67, 6)}),
    "020": ((33, 2), {("obl:a", 33, 4)}),
    "021": ((21, 9), {("subj", 20, 6)}),
    "022": ((19, 6), {("", 0, 0)}),
    "023": ((102, 8), {("obl", 102, 7)}),
    "024": ((59, 5), {("subj", 58, 5), ("obl:a", 59, 8)}),
    "025": ((91, 7), {("subj", 91, 1), ("subj", 91, 5), ("obj", 91, 3), ("obj", 91, 6)}),
    "027": ((103, 6), {("subj", 105, 1)}),
    "028": ((21, 6), {("obj", 21, 5)}),
}

MENTIONS = {
    "029": ((41, 6), "DEITY", "Gesù Cristo"),
    "030": ((10, 5), "PERSON", "Giustiniano"),
    "031": ((17, 9), "PLACE", "Battistero di San Giovanni"),
    "032": ((110, 3), "PERSON", "Provenzan Salvani"),
}


def check_reading(number, source, line, token):
    edge = source.dep()[line][token - 1]
    form = source.morph()[line][token - 1]
    slots = next((r.case for r in source.case().get(line, ()) if r.token == token), None)
    assert (form.lemma, edge.deprel, (edge.head_line, edge.head_token), slots) == READINGS[number], number
    if number in ARGUMENTS:
        (no, pred), expected = ARGUMENTS[number]
        actual = {(r.role, r.arg_line, r.arg_token) for r in source.skel_rows()[no] if r.token == pred}
        assert expected <= actual, number
    if number in MENTIONS:
        assert [((m.end_line, m.end_token), m.category, m.canonical) for m in source.entities()
                if (m.start_line, m.start_token) == (line, token)] == [MENTIONS[number]], number
    if number == "005":
        assert form.pos == "adjective" and not form.note
    if number == "026":
        assert source.dep()[68][1].deprel == "root"
    if number == "027":
        assert form.tense == "future"
        assert source.morph()[105][8].tense == "past"


def test_worked_examples_cover_inventory_and_cite_accepted_tokens():
    inventory = (DOCS / "INVENTORY.md").read_text(encoding="utf-8")
    topics = {}
    for line in inventory.splitlines():
        if re.match(r"^\| .* \| [MCDPSE]:", line):
            _, _, refs, _, passage, _, _, _ = map(str.strip, line.split("|"))
            assert passage not in topics
            topics[passage] = refs.split()

    index = (CASES / "README.md").read_text(encoding="utf-8")
    ids = set()
    scopes = set()
    for path in CASES.glob("*.md"):
        for section in path.read_text(encoding="utf-8").split("\n## PIT-")[1:]:
            number, body = section.split("\n", 1)
            assert re.fullmatch(r"\d{3}", number) and number not in ids
            ids.add(number)
            title = body.splitlines()[1].removeprefix("### ")
            citation = re.search(
                r"^(.+) · \[((Inf\.|Purg\.|Par\.) (\d+):(\d+))\.(\d+)\]\(([^)]+)\) · \*(.+)\*$",
                body, re.M,
            )
            assert citation, number
            scope, passage, part, canto, line, token, link, word = citation.groups()
            scopes.add(scope)
            assert f"[PIT-{number} · {title}]({path.name}#pit-{number}) — {passage}" in index
            assert link == f"../../annotations/{PARTS[part]}/{int(canto):02}.jsonl"
            source = api.canto(PARTS[part], int(canto))
            assert f"\n> {source.line(int(line)).text}\n" in body
            assert source.morph()[int(line)][int(token) - 1].word == word
            check_reading(number, source, int(line), int(token))
            for verse, position in re.findall(r"\b(\d+)\.(\d+)\b", body):
                assert 1 <= int(position) <= len(source.line(int(verse)).tokens), (number, verse, position)
            for field in ("Possible misreading", "Diagnosis", "Accepted analysis", "Review"):
                assert re.search(rf"^\*\*{field}\*\* — .+", body, re.M)
            for ref in topics.pop(passage):
                assert f"[{ref}](../history/{SOURCES[ref[0]]}/CORRECTIONS.md)" in body
    assert not topics
    assert ids == set(READINGS)
    assert scopes == {"General", "Historical Italian", "Dante-specific", "Passage-specific"}
    assert len(ids) == index.count("#pit-")

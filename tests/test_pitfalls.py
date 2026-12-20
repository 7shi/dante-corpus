"""Check the passage and history evidence for each worked review case."""

import re
from pathlib import Path

from dante_corpus import api

DOCS = Path(__file__).resolve().parents[1] / "docs"
CASES = DOCS / "pitfalls"
PARTS = {"Inf.": "inferno", "Purg.": "purgatorio", "Par.": "paradiso"}
SOURCES = dict(M="morph", C="case", D="dep", P="np", S="skel", E="entity")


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
            for field in ("Possible misreading", "Diagnosis", "Accepted analysis", "Review"):
                assert re.search(rf"^\*\*{field}\*\* — .+", body, re.M)
            for ref in topics.pop(passage):
                assert f"[{ref}](../../{SOURCES[ref[0]]}/CORRECTIONS.md)" in body
    assert not topics
    assert scopes == {"General", "Historical Italian", "Dante-specific", "Passage-specific"}
    assert len(ids) == index.count("#pit-")

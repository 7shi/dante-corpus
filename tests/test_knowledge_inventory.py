"""Check the references in the manually curated Stage 8.1 inventory."""

import ast
import re
from collections import defaultdict
from pathlib import Path

from dante_corpus import api
from dante_corpus.skel import RULES

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "docs/INVENTORY.md").read_text(encoding="utf-8")
SOURCES = dict(M="morph", C="case", D="dep", P="np", S="skel", E="entity")


def rows():
    for line in INDEX.splitlines():
        if not line.startswith("| ") or line.count("|") != 7:
            continue
        topic, records, decision, passage, rules, test = map(str.strip, line[1:-1].split("|"))
        if topic not in ("Topic", "---"):
            yield topic, records, decision, passage, rules, test


def test_every_history_and_registered_rule_is_indexed():
    mapped = defaultdict(set)
    linked = set()
    for topic, records, decision, _, rules, _ in rows():
        assert decision, topic
        for group in records.split():
            key, ids = group.split(":")
            mapped[key].update(ids.split(","))
        if rules != "—":
            linked.update(rules.split())
    assert mapped.keys() == SOURCES.keys()
    for key, directory in SOURCES.items():
        history = (ROOT / "docs/history" / directory / "CORRECTIONS.md").read_text(encoding="utf-8")
        pattern = r"^## (\d+)\." if key in ("S", "E") else r"^\| \*\*(\d+|[a-z])\."
        assert mapped[key] == set(re.findall(pattern, history, re.MULTILINE)), directory
    assert linked == {rule.id for rule in RULES.all_rules()}


def test_example_lines_and_related_tests_exist():
    names = {"Inf.": "inferno", "Purg.": "purgatorio", "Par.": "paradiso"}
    modules = {}
    for topic, _, _, passage, _, reference in rows():
        part, coord = passage.split()
        canto, line = map(int, coord.split(":"))
        assert api.ref(f"{names[part]} {canto}:{line}")[0].no == line, topic
        module, function = reference.split(".")
        if module not in modules:
            path = ROOT / "tests" / f"test_{module}.py"
            tree = ast.parse(path.read_text(encoding="utf-8"))
            modules[module] = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
        assert f"test_{function}" in modules[module], topic


def test_secondary_predicate_contrast():
    """The same dependency label projects different roles in these two examples."""
    from dante_corpus import analysis

    for number, line, token, word, head, role in (
        (1, 51, 7, "grame", 6, "attr"),
        (2, 33, 2, "degno", 10, "xcomp"),
    ):
        unit = analysis.load("inferno", number).unit(line)
        edge = unit.token(line, token).edge
        assert (edge.word, edge.deprel, edge.head_line, edge.head_token) == (word, "xcomp", line, head)
        accepted = next(item.predicates for item in unit.lines if item.source.no == line)
        for records in (accepted, unit.derive()[line]):
            assert [r.role for r in records if r.token == head and
                    (r.arg_line, r.arg_token) == (line, token)] == [role]
            own = [(r.role, r.arg_line, r.arg_token) for r in records if r.token == token]
            assert own == ([] if word == "grame" else [("obl:a", 33, 4)])


def test_reported_review_and_inventory_totals():
    import csv
    from collections import Counter

    with (ROOT / "resources/entity/review.tsv").open(encoding="utf-8", newline="") as stream:
        counts = Counter(row["action"] for row in csv.DictReader(stream, delimiter="\t"))
    assert set(counts) == {"keep", "drop"}
    assert f"{counts['keep']} keep and {counts['drop']} drop" in INDEX
    topics = list(rows())
    records = {(group[0], key) for _, refs, *_ in topics
               for group in refs.split() for key in group.split(":")[1].split(",")}
    assert f"{len(topics)} topics cover {len(records)} source entries" in INDEX


def test_audit_counts_match_published_census():
    audit = (ROOT / "docs/SKELETON_AUDIT.md").read_text(encoding="utf-8")
    catalog = (ROOT / "docs/rules/RULES.md").read_text(encoding="utf-8")
    lines = catalog.split("## Master Rule Index")[1].splitlines()
    hits = {}
    for line in lines:
        if line.startswith("| `"):
            cells = line.split(" | ")
            hits[cells[0].strip("| `")] = int(cells[4].replace(",", ""))
    assert hits.keys() == {rule.id for rule in RULES.all_rules()}
    for family in "DSNV":
        counts = [n for rid, n in hits.items() if rid.startswith(family)]
        row = next(line for line in audit.splitlines() if line.startswith(f"| {family}1–"))
        assert row.endswith(f"| {len(counts)} | {sum(n > 0 for n in counts)} |")
    assert [rid for rid, n in hits.items() if not n] == ["D12"]
    for rid in ("D13", "N3", "N4"):
        assert f"{rid} ({hits[rid]:,}" in audit

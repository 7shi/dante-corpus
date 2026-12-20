"""Check the review guide against accepted annotations and current vocabularies."""

from pathlib import Path

from dante_corpus import analysis, case, entity

GUIDE = (Path(__file__).resolve().parents[1] / "docs/rules/ANNOTATION.md").read_text(encoding="utf-8")


def test_guide_vocabularies():
    slots = GUIDE.split("## Pronoun slots")[1].split("## Dependencies")[0]
    assert {line.split("`")[1] for line in slots.splitlines() if line.startswith("| `")} == set(case.CASES)
    mentions = GUIDE.split("## Entity mentions")[1].split("## Accepted examples")[0]
    assert set(mentions.split("`")[1::2]) == entity.MENTION_TYPES | entity.ENTITY_CATEGORIES


def test_guide_examples():
    cantos = {}
    positions = set()
    table = GUIDE.split("## Accepted examples")[1].split("## Preview")[0]
    for row in table.splitlines():
        if not row.startswith("| ") or row.startswith(("| Canto ", "| ---")):
            continue
        canto, pos, word, lemma, tag, slots, rel, head = row.strip("| ").split(" | ")
        if canto not in cantos:
            part, number = canto.split()
            cantos[canto] = analysis.load(part, int(number))
        line, index = map(int, pos.split("."))
        token = cantos[canto].unit(line).token(line, index)
        assert (token.form.word, token.form.lemma, token.form.pos) == (word, lemma, tag)
        assert (token.pronoun.case if token.pronoun else "-") == slots
        edge = token.edge
        assert (edge.deprel, f"{edge.head_line}.{edge.head_token}") == (rel, head)
        positions.add((canto, pos))
    assert len(positions) == 8

    def verse(canto, no):
        return next(line for line in cantos[canto].unit(no).lines if line.source.no == no)

    def roles(line, pred, target):
        return [r.role for r in line.predicates
                if r.token == pred and (r.arg_line, r.arg_token) == target]

    reply = verse("inferno 1", 67)
    assert any(s.head == 1 and s.text == "+mi" for s in reply.spans)
    assert roles(reply, 1, (67, 1)) == ["iobj"]
    cluster = verse("inferno 3", 118)
    assert [s.text for s in cluster.spans if s.head == 2] == ["+si", "+ne"]
    assert roles(cluster, 3, (118, 2)) == ["obl"]
    title = verse("inferno 15", 30)
    assert {(5, 5, 5), (5, 6, 6)} <= {(s.start, s.end, s.head) for s in title.spans}
    assert any(m.span_key() == (30, 6, 30, 6) and m.canonical == "Brunetto Latini"
               and m.category == "PERSON" for m in title.mentions)
    verb = verse("paradiso 20", 103)
    assert verb.tokens[5].form.number == "pl."
    assert roles(verb, 6, (105, 1)) == ["subj"]
    assert not roles(verb, 6, (105, 6))

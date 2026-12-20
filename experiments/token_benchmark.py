"""Compare token JSONL with the Stage 6.1 baselines and replay Par. 20."""

import json
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256

from dante_corpus import analysis, editing, np, storage, token_storage


def previous_reading(current):
    """Restore the pre-5d243c4 reading in memory for a repeatable edit fixture."""
    model = deepcopy(current)
    unit = model.unit(105)
    line = next(item for item in unit.lines if item.source.no == 105)
    for i in (1, 6):
        token = unit.token(105, i)
        token.form = replace(token.form, pos="adjective")
        token.set_case(None)
    for i in (4, 9):
        token = unit.token(105, i)
        token.form = replace(token.form, lemma="passare")
    for i, rel, head in [(1, "det", 10), (4, "acl", 10), (5, "cc", 10), (6, "det", 10),
                         (7, "case", 9), (8, "det", 9), (9, "acl", 10)]:
        unit.token(105, i).attach(rel, (105, head))
    unit.token(105, 10).attach("nsubj", (103, 6))
    offsets = np.token_spans(line.source.text)
    line.spans = [
        np.NPSpan(105, a, b, h, line.source.text[offsets[a-1][1]:offsets[b-1][2]])
        for a, b, h in [(1, 10, 10), (1, 4, 1), (3, 4, 4), (6, 10, 10), (8, 9, 9), (10, 10, 10)]
    ]
    pred = next(item for item in unit.lines if item.source.no == 103)
    pred.predicates = [replace(row, arg_token=10) if row.token == 6 and row.role == "subj"
                       else row for row in pred.predicates]
    return model


def _context(files, format_name):
    selected = []
    for data in files.values():
        for raw in data.splitlines(True):
            if format_name == "tsv":
                field = raw.split(b"\t", 1)[0]
                no = int(field) if field.isdigit() else 0
            else:
                row = json.loads(raw)
                no = row["line"] if isinstance(row, dict) else 0
            if 103 <= no <= 105:
                selected.append(raw)
    return dict(rows=len(selected), bytes=sum(map(len, selected)))


def replay():
    current = analysis.load("paradiso", 20)
    old = previous_reading(current)
    before, after = old.export(), current.export()
    report = dict(before_sha256={k: sha256(v).hexdigest() for k, v in before.items()})
    for name, encode in [("tsv", analysis.CantoAnalysis.export),
                         ("verse", lambda m: {"verse": storage.encode(m)}),
                         ("token", lambda m: {"token": token_storage.encode(m)})]:
        a, b = encode(old), encode(current)
        report[name] = dict(change=storage._change(a, b), context=_context(a, name))

    # Simulate returning only corrected verse 105 records, with no predicate edits.
    base = token_storage.encode(old)
    original = token_storage.decode(old.source, base)
    if original.export() != before:
        raise ValueError("Lost historical reading")
    changes = {}
    for raw in token_storage.encode(current).splitlines(True):
        row = json.loads(raw)
        if row["line"] == 105:
            changes[row["token"]] = raw
    pending = []
    for raw in base.splitlines(True):
        row = json.loads(raw)
        pending.append(changes[row["token"]] if row["line"] == 105 else raw)
    model = token_storage.decode(old.source, b"".join(pending))
    issues, reviews = editing._check(model, original, False)
    if issues or reviews or model.export() != after:
        raise ValueError(f"Correction did not propagate cleanly: {issues}, {reviews}")
    report["replayed"] = True
    return report


if __name__ == "__main__":
    result = replay()
    result["benchmark"] = storage.experiment(token_storage.encode, token_storage.decode)
    print(json.dumps(result, indent=2, sort_keys=True))

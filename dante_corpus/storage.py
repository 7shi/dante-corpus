"""Read-only Stage 6 experiment with one JSON Lines document per canto."""

import json
from collections import Counter
from dataclasses import replace
from difflib import SequenceMatcher
from hashlib import sha256

from . import analysis, api, case, dep, editing, entity, hashes, inventory, morph, np, skel


def _header(source):
    text = "\n".join(line.text for line in source.lines())
    return ["canto-v1", source.canticle, source.number, sha256(text.encode()).hexdigest()]


def _rows(layer, rows):
    return [[getattr(row, field) for field in analysis._HEADERS[layer][1:]] for row in rows]


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def encode(model):
    """Serialize the six accepted layers. Source and quotes stay external."""
    model.export()  # Validate row ownership before omitting repeated coordinates.
    records = [_json(_header(model.source))]
    for unit in model.units:
        for line in unit.lines:
            no = line.source.no
            tokens = []
            for i, token in enumerate(line.tokens, 1):
                edge = token.edge
                tokens.append([
                    [getattr(token.form, key) for key in morph.COLUMNS],
                    model._widths.get((no, i)),
                    token.pronoun.case if token.pronoun else None,
                    edge.deprel, edge.head_line, edge.head_token,
                ])
            records.append(_json(dict(line=no, tokens=tokens, np=_rows("np", line.spans),
                                      skel=_rows("skel", line.predicates),
                                      entity=_rows("entity", line.mentions),
                                      checkpoint=line.entity_checkpoint)))
    return ("\n".join(records) + "\n").encode()


def decode(source, data):
    """Rebuild the integrated model using only the frozen source and candidate bytes."""
    records = iter(data.splitlines())
    if next(records, None) != _json(_header(source)).encode():
        raise ValueError("Wrong source or schema")
    lines, widths = {}, {}
    for src, raw in zip(source.lines(), records, strict=True):
        no = src.no
        row = json.loads(raw)
        if row["line"] != no:
            raise ValueError(f"Unexpected line at {no}")
        tokens = []
        for i, (word, values) in enumerate(zip(src.tokens, row["tokens"], strict=True), 1):
            cells, width, value, relation, head_line, head_token = values
            form = morph.MorphRow(**dict(zip(morph.COLUMNS, cells, strict=True)))
            if form.word != word:
                raise ValueError(f"Unexpected word at {no}.{i}")
            if width is not None:
                if type(width) is not int or not 2 <= width < len(analysis._HEADERS["morph"]):
                    raise ValueError(f"Invalid width at {no}.{i}")
                widths[no, i] = width
            pronoun = case.CaseRow(no, i, word, value) if value is not None else None
            edge = dep.DepRow(no, i, word, relation, head_line, head_token)
            tokens.append(analysis.TokenAnalysis(form, edge, pronoun))
        lines[no] = analysis.AnalysisLine(
            src, tuple(tokens), [np.NPSpan(no, *r) for r in row["np"]],
            [skel.SkelRow(no, *r) for r in row["skel"]],
            [entity.EntityMention(no, *r) for r in row["entity"]], row["checkpoint"])
    groups = dep.sentence_groups(list(lines), [line.source.text for line in lines.values()])
    units = tuple(analysis.AnalysisUnit(source.canticle, source.number,
                                       tuple(lines[i] for i in group)) for group in groups)
    model = analysis.CantoAnalysis(source, units, widths)
    if encode(model) != data:
        raise ValueError("Noncanonical or unsupported record")
    return model


def _change(before, after):
    """Count complete replacement payloads and the old/new lines in a diff."""
    counts = Counter()
    for name, data in after.items():
        if before[name] == data:
            continue
        counts.update(files=1, replacement_bytes=len(data))
        old, new = before[name].splitlines(True), data.splitlines(True)
        for tag, i, j, k, m in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
            if tag != "equal":
                counts.update(diff_lines=j-i+m-k,
                              diff_bytes=sum(map(len, old[i:j])) + sum(map(len, new[k:m])))
    return counts


def experiment(encode=encode, decode=decode):
    """Measure any candidate codec against the same TSV edits and byte checks."""
    corpus = inventory._complete_corpus()
    report = {name: dict(total=Counter(), notes=Counter()) for name in ("tsv", "jsonl")}
    for name in corpus:
        for number in api.cantos(name):
            original = analysis.load(name, number)
            accepted = original.export()
            data = encode(original)
            model = decode(original.source, data)
            tables = model.export()
            for layer, content in tables.items():
                if content != accepted[layer]:
                    raise ValueError(f"Lossy {layer} round trip at {name} {number}")
            report["tsv"]["total"].update(files=len(tables), bytes=sum(map(len, tables.values())))
            report["jsonl"]["total"].update(files=1, bytes=len(data))

            def measure(label):
                updated = encode(model)
                output = model.export()
                if decode(original.source, updated).export() != output:
                    raise ValueError(f"Lossy edit at {name} {number}")
                report["tsv"].setdefault(label, Counter()).update(_change(tables, output))
                report["jsonl"].setdefault(label, Counter()).update(
                    _change({"canto": data}, {"canto": updated}))

            first = model.units[0].lines[0].tokens[0]
            saved = first.form
            first.form = replace(saved, note=saved.note + " [review]")
            measure("notes")
            first.form = saved
            if (name, number) == ("paradiso", 20):
                unit = model.unit(105)
                unit.token(105, 1).attach("conj", (105, 6))
                unit.token(105, 6).attach("nsubj", (103, 6))
                issues, reviews = editing._check(model, original, False)
                if issues or reviews:
                    raise ValueError((issues, reviews))
                measure("subjects")
    return report


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, sort_keys=True))

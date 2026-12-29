"""Canonical token-v1 JSONL codec for complete Dante cantos."""

import json
from hashlib import sha256

from . import analysis, case, dep, entity, morph, np, skel
from .coref import rows as coref


def _source(source):
    text = "\n".join(line.text for line in source.lines())
    return ["token-v1", source.canticle, source.number, sha256(text.encode()).hexdigest()]


def _span(text, offsets, start, end):
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(offsets):
        raise ValueError("Invalid nominal span")
    return text[offsets[start - 1][1]:offsets[end - 1][2]]


def _coref_item(row, place):
    """The coordinate of the token is not repeated: only the slot in it, or the quote it opens."""
    where, part = coref.split_coord(row.coord)
    if where is None:
        role, _, quote = part.partition(":")
        item = dict(role=role, quote=quote)
    elif where == place:
        item = dict(slot=part) if part else {}
    else:
        raise ValueError(f"Invalid coreference owner {row.coord}")
    item["target"] = row.target.split(" ")
    if row.name:
        item["name"] = row.name.split(coref.NAME_SEPARATOR)
    return item


def _coref_row(item, no, i, word):
    if "role" in item:
        coord = f"{item['role']}:{item['quote']}"
    else:
        coord = f"{no}.{i}" + (f":{item['slot']}" if "slot" in item else "")
    target, name = item["target"], item.get("name", [])
    if not isinstance(target, list) or not isinstance(name, list):
        raise ValueError("Invalid coreference row")
    return coref.Row(coord, word, " ".join(target), coref.NAME_SEPARATOR.join(name))


def _records(model, line, texts):
    no = line.source.no
    records = []
    for i, token in enumerate(line.tokens, 1):
        row = dict(line=no, token=i)
        if no == i == 1:
            row["source"] = _source(model.source)
        row.update({k: v for k, v in token.form.to_dict().items() if v})
        if token.pronoun:
            row["case"] = token.pronoun.case.split(case.SLOT_SEP)
        edge = token.edge
        row["dep"] = dict(rel=edge.deprel, head=[edge.head_line, edge.head_token])
        if (no, i) in model._widths:
            row["width"] = model._widths[no, i]
        if token.coref:
            row["coref"] = [_coref_item(item, (no, i)) for item in token.coref]
        records.append(row)

    def owner(i):
        if not 1 <= i <= len(records):
            raise ValueError(f"Invalid owner at {no}.{i}")
        return records[i - 1]

    offsets = np.token_spans(line.source.text)
    for index, span in enumerate(line.spans):
        item = dict(start=span.start, end=span.end, order=index)
        if span.text != _span(line.source.text, offsets, span.start, span.end):
            item["text"] = span.text
        owner(span.head).setdefault("np", []).append(item)
    if any(a.token > b.token for a, b in zip(line.predicates, line.predicates[1:])):
        raise ValueError("Predicate rows must be grouped in token order")
    for pred in line.predicates:
        row = owner(pred.token)
        if pred.word != row["word"]:
            raise ValueError(f"Predicate word mismatch at {no}.{pred.token}")
        row.setdefault("predicate", []).append(
            dict(role=pred.role, target=[pred.arg_line, pred.arg_token]))
    for index, mention in enumerate(line.mentions):
        if entity.expected_span_text(texts, *mention.span_key()) != mention.text:
            raise ValueError("Entity text mismatch")
        item = dict(end=[mention.end_line, mention.end_token], type=mention.mention_type,
                    category=mention.category, canonical=mention.canonical, order=index)
        owner(mention.start_token).setdefault("entities", []).append(item)
    if line.entity_checkpoint:
        owner(1)["checkpoint"] = True
    return records


def encode(model):
    model.export()
    texts = {line.no: line.text for line in model.source.lines()}
    result = []
    for unit in model.units:
        for line in unit.lines:
            result.extend(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in _records(model, line, texts))
    return ("\n".join(result) + "\n").encode()


def _pair(value):
    if not isinstance(value, list) or len(value) != 2 or any(type(n) is not int for n in value):
        raise ValueError("Expected coordinate pair")
    return value


def _ordered(items):
    if any(type(i) is not int for i in items) or set(items) != set(range(len(items))):
        raise ValueError("Incomplete row order")
    return [items[i] for i in range(len(items))]


def _line(src, records, widths, texts):
    no = src.no
    offsets = np.token_spans(src.text)
    tokens, predicates = [], []
    spans, mentions = {}, {}
    checkpoint = False
    for i, word in enumerate(src.tokens, 1):
        row = next(records, None)
        if not isinstance(row, dict) or (row["line"], row["token"], row["word"]) != (no, i, word):
            raise ValueError(f"Unexpected token at {no}.{i}")
        form = morph.MorphRow.from_dict(row)
        if any(not isinstance(v, str) for v in form.to_dict().values()):
            raise ValueError("Invalid morphology")
        if "width" in row:
            width = row["width"]
            if type(width) is not int or not 2 <= width < len(analysis._HEADERS["morph"]):
                raise ValueError("Invalid morphology width")
            widths[no, i] = width
        pronoun = None
        if "case" in row:
            pronoun = case.CaseRow(no, i, word, case.SLOT_SEP.join(row["case"]))
        edge = row["dep"]
        if not isinstance(edge["rel"], str):
            raise ValueError("Invalid dependency label")
        tokens.append(analysis.TokenAnalysis(
            form, dep.DepRow(no, i, word, edge["rel"], *_pair(edge["head"])), pronoun,
            tuple(_coref_row(item, no, i, word) for item in row.get("coref", []))))
        for item in row.get("np", []):
            start, end = item["start"], item["end"]
            surface = _span(src.text, offsets, start, end)
            spans[item["order"]] = np.NPSpan(no, start, end, i, item.get("text", surface))
        for arg in row.get("predicate", []):
            predicates.append(skel.SkelRow(no, i, word, arg["role"], *_pair(arg["target"])))
        for item in row.get("entities", []):
            end = _pair(item["end"])
            text = entity.expected_span_text(texts, no, i, *end)
            if text is None:
                raise ValueError("Invalid entity span")
            mentions[item["order"]] = entity.EntityMention(
                no, i, *end, text, item["type"], item["category"], item["canonical"])
        if i == 1:
            checkpoint = row.get("checkpoint", False)
            if type(checkpoint) is not bool:
                raise ValueError("Invalid checkpoint")
    return analysis.AnalysisLine(src, tuple(tokens), _ordered(spans), predicates,
                                 _ordered(mentions), checkpoint)


def decode(source, data):
    """Read a complete canonical candidate against the exact source."""
    texts = {line.no: line.text for line in source.lines()}
    records = map(json.loads, data.splitlines())
    widths = {}
    try:
        lines = {src.no: _line(src, records, widths, texts) for src in source.lines()}
        groups = dep.sentence_groups(list(lines), list(texts.values()))
        units = tuple(analysis.AnalysisUnit(source.canticle, source.number,
                                           tuple(lines[i] for i in group)) for group in groups)
        model = analysis.CantoAnalysis(source, units, widths)
        if encode(model) != data:
            raise ValueError("Wrong source or noncanonical token data")
        return model
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid token record") from exc

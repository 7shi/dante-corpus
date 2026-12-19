"""Pre-annotate normalized Italian text or replay Dante with held-out annotations."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

from . import analysis, api, case, dep, entity, hashes, inventory, italian, morph, np
from .skel.models import _row_sort_key


def _training():
    if api.cantos("inferno") != tuple(range(1, 35)):
        raise ValueError("Training requires all 34 Inferno cantos")
    for n in api.cantos("inferno"):
        forms = morph.load_morph("inferno", n)
        cases = case.load_case("inferno", n)
        edges = dep.load_dep("inferno", n)
        for no, rows in forms.items():
            yield rows, cases.get(no, ()), edges[no]


def train():
    return italian.ItalianRules(_training())


def _select(scores, proposed, accepted):
    """Simulate a reviewer. Every conflict and abstention requires the reference."""
    scores["total"] += 1
    if proposed is None:
        scores["abstained"] += 1
    elif proposed == accepted:
        scores["matched"] += 1
        return proposed
    else:
        scores["conflict"] += 1
    return accepted


def _rebuild_tokens(line, rules, scores):
    no = line.source.no
    tokens = line.source.tokens
    proposals = rules.lexicon.propose(tokens)
    forms = []
    for word, proposal, original in zip(tokens, proposals, line.tokens, strict=True):
        accepted = italian.reading(original.form)
        value = _select(scores["morph"], proposal.preferred, accepted)
        scores["morph_basis"][proposal.basis] += 1
        if proposal.preferred == accepted:
            scores["morph_matches"][proposal.basis] += 1
        if original.form.note:
            scores["preserved"]["notes"] += 1
        forms.append(morph.MorphRow(word, *value, note=original.form.note))

    result = []
    for i, (form, original) in enumerate(zip(forms, line.tokens, strict=True)):
        pronoun = None
        if case.scope_slots(form.pos):
            options = rules.case_options(form)
            value = _select(scores["case"], options[0][0] if len(options) == 1 else None,
                            original.pronoun.case)
            pronoun = case.CaseRow(no, i + 1, form.word, value)
        edge = _select(scores["dep"], rules.edge(no, forms, i), original.edge)
        result.append(analysis.TokenAnalysis(form, edge, pronoun))
    return tuple(result)


def _reconcile(scores, proposals, accepted):
    """Keep accepted order, supplying rows from proposals wherever equal."""
    remaining = defaultdict(list)
    for proposal in proposals:
        remaining[proposal].append(proposal)
    output = []
    for row in accepted:
        if remaining[row]:
            output.append(remaining[row].pop())
            scores["matched"] += 1
        else:
            scores["stored_only"] += 1
            output.append(row)
    scores["proposed_only"] += sum(map(len, remaining.values()))
    return output


def _rebuild_spans(line, tokens, scores):
    forms = [t.form for t in tokens]
    edges = [t.edge for t in tokens]
    no = line.source.no
    offsets = np.token_spans(line.source.text)
    candidates = np.clitic_mentions(no, list(line.source.tokens), forms)
    for start, end, head in sorted(italian.nominal_spans(forms, edges)):
        text = line.source.text[offsets[start - 1][1]:offsets[end - 1][2]]
        candidates.append(np.NPSpan(no, start, end, head, text))
    return _reconcile(scores["np"], candidates, line.spans)


def replay(reference, rules, scores):
    """Rebuild after each stage's simulated review, retaining independent decisions."""
    source = reference.source
    texts = {line.no: line.text for line in source.lines()}
    units = []
    for original in reference.units:
        lines = []
        for line in original.lines:
            tokens = _rebuild_tokens(line, rules, scores)
            spans = _rebuild_spans(line, tokens, scores)
            mentions = []
            for mention in line.mentions:
                text = entity.expected_span_text(texts, *mention.span_key())
                if text is None:
                    raise ValueError(f"Invalid entity span {mention.span_key()}")
                mentions.append(replace(mention, text=text))
            scores["preserved"]["entity_decisions"] += len(mentions)
            lines.append(analysis.AnalysisLine(line.source, tokens, spans, [], mentions,
                                               line.entity_checkpoint))
        unit = analysis.AnalysisUnit(source.canticle, source.number, tuple(lines))
        derived = unit.derive()
        for line, accepted in zip(lines, original.lines, strict=True):
            rows = sorted(derived.get(line.source.no, ()), key=_row_sort_key)
            line.predicates = _reconcile(scores["skel"], rows, accepted.predicates)
        units.append(unit)
    return analysis.CantoAnalysis(source, tuple(units), reference._widths.copy())


def evaluate():
    inventory._complete_corpus()
    rules = train()
    result = {}
    for name in ("purgatorio", "paradiso"):
        scores = defaultdict(Counter)
        for number in api.cantos(name):
            reference = analysis.load(name, number)
            rebuilt = replay(reference, rules, scores)
            for layer, data in rebuilt.export().items():
                if data != hashes.artifact_bytes(layer, name, number):
                    raise ValueError(f"Reconstruction mismatch: {layer} {name} {number}")
                scores["verified"]["files"] += 1
            scores["verified"]["cantos"] += 1
        result[name] = scores
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    draft = commands.add_parser("draft", help="Read normalized UTF-8 text without target TSVs")
    draft.add_argument("source", type=Path)
    draft.add_argument("--decisions", type=Path, help="Reviewed morphology keyed by line.token")
    commands.add_parser("evaluate", help="Score proposals and verify reviewed reconstruction")
    args = parser.parse_args()
    if args.command == "draft":
        text = args.source.read_text(encoding="utf-8")
        decisions = json.loads(args.decisions.read_text(encoding="utf-8")) if args.decisions else {}
        result = train().draft(text, decisions)
    else:
        result = evaluate()
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

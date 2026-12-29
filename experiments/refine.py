"""Stage 7.2. Review an Inferno 1 draft without regenerating token analyses."""

import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from dante_corpus import analysis, api, editing, entity, italian, np, skel, token_storage
from . import bootstrap as pilot


def candidates(unit):
    derived = unit.derive()
    spans, predicates = [], []
    for line in unit.lines:
        no = line.source.no
        existing = {(s.start, s.end, s.head) for s in line.spans if not s.text.startswith("+")}
        proposals = italian.nominal_spans([t.form for t in line.tokens], [t.edge for t in line.tokens])
        spans.extend([no, a, b, h] for a, b, h in sorted(proposals - existing))
        for i in range(1, len(line.tokens) + 1):
            before = [r for r in line.predicates if r.token == i]
            after = [r for r in derived.get(no, ()) if r.token == i]
            if Counter(before) != Counter(after):
                predicates.append(dict(id=[no, i], predicate=arguments(after)))
    return dict(extra_np=spans, different_predicates=predicates)


def arguments(rows):
    return [dict(role=r.role, target=[r.arg_line, r.arg_token]) for r in rows]


def prompt(unit, stage):
    common = """Review this Dante passage in medieval Italian. Return ONLY a JSON array of changed
owners. Use [] if nothing needs changing. Each object must contain id [line,token]
and complete replacement arrays for the fields you change on that owner.
Omitted fields and owners stay unchanged. Empty arrays delete that field's rows.
Coordinates are one-based. Never modify words, morphology, case or dependencies.
"""
    if stage == "structure":
        task = """Review noun phrases and predicate arguments. Independently check current analyses,
select useful proposals, remove errors and supply missing analyses. Candidates
are fallible. extra_np entries are [line,startToken,endToken,headToken].
For np return [[startToken,endToken],...] on the head, inclusive on one verse.
Include nested NPs, bare nominal heads where appropriate and pronominal mentions.
Exclude governing prepositions. Every noun needs coverage. Omit fused clitics,
which are kept automatically. For predicate return an array on the predicate
of {"role":"subj","target":[line,token]} objects. Check subjects, coordination,
implicit arguments and complements across verses. Roles: subj, obj, iobj, attr,
xcomp, ccomp, obl, obl:lemma. Use [0,0] for implicit arguments and empty role
with [0,0] for a predicate without arguments. Return all roles for a changed
predicate. Example shape: [{"id":[8,4],"np":[[3,4],[4,4]]}].
"""
    else:
        task = """Find missing named referents, correct existing mentions and resolve their
canonical names using context. Consider proper names, demonyms, symbolic figures
and indirect descriptions that identify a specific entity. Avoid generic nouns
and pronouns. On the first token of each mention return entities as an array
of objects with end [line,token] inclusive, type, category and canonical
(nonempty Italian name). A span may cross lines within this passage.
Use the smallest identifying phrase with one external dependency head.
Types: """ + pilot.dump(sorted(entity.MENTION_TYPES)) + "\nCategories: " + pilot.dump(
            sorted(entity.ENTITY_CATEGORIES)) + "\n"
    context = []
    for line in unit.lines:
        no = line.source.no
        tokens = []
        for i, token in enumerate(line.tokens, 1):
            edge = token.edge
            row = dict(id=[no, i], word=token.form.word, lemma=token.form.lemma,
                       pos=token.form.pos, rel=edge.deprel, head=[edge.head_line, edge.head_token])
            if token.pronoun:
                row["case"] = token.pronoun.case
            if stage == "structure":
                row["np"] = [[s.start, s.end] for s in line.spans
                             if s.head == i and not s.text.startswith("+")]
                row["predicate"] = arguments(r for r in line.predicates if r.token == i)
            else:
                row["entities"] = [dict(end=[m.end_line, m.end_token], type=m.mention_type,
                                        category=m.category, canonical=m.canonical)
                                   for m in line.mentions if m.start_token == i]
            tokens.append({k: v for k, v in row.items() if v != []})
        context.append(dict(text=line.source.text, tokens=tokens))
    payload = dict(passage=context)
    if stage == "structure":
        payload.update(candidates(unit))
    return common + task + pilot.dump(payload)


def apply_patch(unit, stage, reply):
    changes = pilot.parse_reply(reply)
    if not isinstance(changes, list):
        raise ValueError("Expected an array of changed owners")
    allowed = {"np", "predicate"} if stage == "structure" else {"entities"}
    lines = {line.source.no: line for line in unit.lines}
    texts = {n: l.source.text for n, l in lines.items()}
    seen = set()
    for change in changes:
        if not isinstance(change, dict) or not (set(change) & allowed) or set(change) - allowed - {"id"}:
            raise ValueError(f"Supply id and replacement arrays from {sorted(allowed)}")
        no, i = pilot.coord(change["id"])
        token = unit.token(no, i)
        line = lines[no]
        if (no, i) in seen:
            raise ValueError(f"Duplicate owner {no}.{i}")
        seen.add((no, i))
        for field in set(change) - {"id"}:
            if not isinstance(change[field], list):
                raise ValueError(f"Expected array for {field} at {no}.{i}")
        if "np" in change:
            spans = [s for s in line.spans if s.head != i or s.text.startswith("+")]
            offsets = np.token_spans(texts[no])
            for pair in change["np"]:
                start, end = pilot.coord(pair)
                surface = token_storage._span(texts[no], offsets, start, end)
                if not start <= i <= end:
                    raise ValueError(f"NP {pair} must contain head {no}.{i}")
                span = np.NPSpan(no, start, end, i, surface)
                if span in spans:
                    raise ValueError(f"Duplicate NP at {no}.{i}")
                spans.append(span)
            line.spans = sorted(spans, key=lambda s: (s.start, -s.end, s.head))
        if "predicate" in change:
            rows = [r for r in line.predicates if r.token != i]
            for item in change["predicate"]:
                target = pilot.coord(item["target"])
                if target != [0, 0]:
                    unit.token(*target)
                if set(item) != {"role", "target"} or not isinstance(item["role"], str):
                    raise ValueError("Expected role and target")
                rows.append(skel.SkelRow(no, i, token.form.word, item["role"], *target))
            line.predicates = sorted(rows, key=lambda r: r.token)
        if "entities" in change:
            mentions = [m for m in line.mentions if m.start_token != i]
            for item in change["entities"]:
                end = pilot.coord(item["end"])
                unit.token(*end)
                if (set(item) != {"end", "type", "category", "canonical"}
                        or not all(isinstance(item[k], str) and item[k].strip()
                                   for k in ("type", "category", "canonical"))):
                    raise ValueError("Expected end, type, category and canonical name")
                surface = entity.expected_span_text(texts, no, i, *end)
                if not surface or tuple(end) < (no, i):
                    raise ValueError("Invalid entity span")
                mentions.append(entity.EntityMention(no, i, *end, surface, item["type"],
                                                      item["category"], item["canonical"]))
            line.mentions = sorted(mentions, key=lambda m: m.start_token)
            line.entity_checkpoint = True


def validate(unit, stage, reply):
    candidate = deepcopy(unit)
    try:
        apply_patch(candidate, stage, reply)
        source = api.Canto("inferno", 1, tuple(line.source for line in unit.lines))
        model = analysis.CantoAnalysis(source, (candidate,), {})
        issues, reviews = editing._check(model, analysis.CantoAnalysis(source, (unit,), {}), True,
                                         coref=False)
        if issues or reviews:
            raise ValueError(str((issues[:10], reviews)))
        model.export()
        return candidate, None
    except (ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
        return None, f"{type(exc).__name__}: {exc}"[:2000]


def digest(text):
    return sha256(text.encode()).hexdigest()


def request(path, message, unit, stage, opts, remaining, send):
    history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    result = error = None
    if history:
        if history[-1]["prompt"] != digest(message):
            raise ValueError(f"Prompt mismatch for {path}")
        result, error = validate(unit, stage, history[-1]["reply"])
    made = 0
    while result is None and len(history) < opts.attempts and made < remaining:
        query = message
        if history:
            query += ("\nRejected patch: " + history[-1]["reply"] + "\nFeedback: " + error
                      + "\nReturn a corrected complete patch against the original passage.")
        print(f"{path.stem} attempt {len(history)+1}", file=sys.stderr, flush=True)
        start = time.monotonic()
        reply, usage = send(opts.model, query)
        elapsed = time.monotonic() - start
        made += 1
        result, error = validate(unit, stage, reply)
        history.append(dict(prompt=digest(message), seconds=elapsed, usage=usage,
                            input_bytes=len(query.encode()), reply=reply, error=error))
        pilot.save(path, pilot.dump(history))
        if error:
            print(error[:300], file=sys.stderr)
    return result, history, made


def totals(counter):
    actual, expected, hits = (counter[k] for k in ("generated", "reference", "matched"))
    return dict(counter, precision=hits / actual if actual else None,
                recall=hits / expected if expected else None,
                f1=2 * hits / (actual + expected) if actual + expected else None)


def evaluate(original, units, completed):
    reference = analysis.load("inferno", 1)
    report = {}
    for stage, indices in completed.items():
        before, after = pilot.metrics(), pilot.metrics()
        for index in indices:
            gold = reference.units[index-1]
            pilot.compare(before, original.units[index-1], gold)
            pilot.compare(after, units[index-1], gold)
        fields = ("np", "skel") if stage == "structure" else ("entity",)
        report[stage] = {field: dict(before=totals(before[field]), after=totals(after[field]))
                         for field in fields}

    # Count repeated names separately within each unit. A correct referent
    # can still have an incorrect boundary or belong to a different mention.
    for label, key in (("span", lambda m: m.span_key()),
                       ("identity", lambda m: (m.canonical, m.category, m.mention_type))):
        report["entity"][label] = {}
        for phase, models in (("before", original.units), ("after", units)):
            counts = Counter(generated=0, reference=0, matched=0)
            for index in completed["entity"]:
                def mentions(unit):
                    return Counter(key(m) for line in unit.lines for m in line.mentions)

                actual = mentions(models[index-1])
                expected = mentions(reference.units[index-1])
                counts.update(generated=actual.total(), reference=expected.total(),
                              matched=(actual & expected).total())
            report["entity"][label][phase] = totals(counts)

    def bounds(unit):
        return {(s.line, s.start, s.end, s.head) for line in unit.lines
                for s in line.spans if not s.text.startswith("+")}

    suggested, selected, supplied, removed = (Counter() for _ in range(4))
    for index in completed["structure"]:
        base = original.units[index-1]
        before = bounds(base)
        after = bounds(units[index-1])
        gold = bounds(reference.units[index-1])
        options = set(map(tuple, candidates(base)["extra_np"]))
        for counts, spans in ((suggested, options), (selected, options & after),
                              (supplied, after - before - options), (removed, before - after)):
            counts.update(count=len(spans), in_reference=len(gold & spans))
    report["np_selection"] = dict(suggested=suggested, selected=selected,
                                  supplied=supplied, removed=removed)
    return report


def execute(opts, send=pilot.cloud):
    src = api.source_canto("inferno", 1)
    data = opts.source.read_bytes()
    model = token_storage.decode(src, data)
    pilot.checked_bytes(model)
    units = list(model.units)
    selected = units[:opts.units]
    opts.out.mkdir(parents=True, exist_ok=True)
    stages = ("structure", "entity")
    messages = {(i, stage): prompt(unit, stage)
                for i, unit in enumerate(units, 1) for stage in stages}
    config = dict(source=sha256(data).hexdigest(), prompts=digest(pilot.dump(list(messages.values()))))
    manifest = opts.out / "config.json"
    if manifest.exists():
        previous = json.loads(manifest.read_text(encoding="utf-8"))
        if opts.model and opts.model != previous["model"]:
            raise ValueError("Changed model. Use a fresh output directory.")
        if config != {k: previous[k] for k in config}:
            raise ValueError("Changed input or prompts. Use a fresh output directory.")
    elif opts.action == "score":
        raise ValueError("Run the experiment before scoring.")
    elif opts.action == "run":
        pilot.save(manifest, pilot.dump(dict(config, model=opts.model)))
    completed = {stage: [] for stage in stages}
    unresolved = {stage: [] for stage in stages}
    history = []
    calls = 0
    proposals = {}
    for i, original in enumerate(selected, 1):
        proposals[i] = candidates(original)
        for stage in stages:
            path = opts.out / f"{i:03}-{stage}.json"
            message = messages[i, stage]
            if opts.action == "plan":
                pilot.save(path.with_suffix(".prompt.txt"), message)
                continue
            remaining = opts.max_calls - calls if opts.action == "run" else 0
            result, attempts, made = request(path, message, units[i-1], stage, opts, remaining, send)
            calls += made
            history.extend(attempts)
            if result:
                units[i-1] = result
                completed[stage].append(i)
            elif attempts:
                unresolved[stage].append(i)
    report = dict(selected=len(selected), total=len(units), new_calls=calls,
                  prompt_bytes={s: sum(len(messages[i, s].encode()) for i in proposals) for s in stages},
                  proposals={k: sum(len(p[k]) for p in proposals.values())
                             for k in ("extra_np", "different_predicates")})
    if opts.action == "plan":
        pilot.save(opts.out / "candidates.json", pilot.dump(proposals))
        return report
    report.update(completed=completed, unresolved=unresolved, calls=len(history),
                  unattempted={s: len(selected)-len(completed[s])-len(unresolved[s]) for s in stages},
                  seconds=sum(h["seconds"] for h in history))
    for k in ("input_tokens", "output_tokens"):
        values = [h["usage"].get(k) for h in history]
        report[k] = sum(values) if all(v is not None for v in values) else None
    if opts.action == "score":
        report["scores"] = evaluate(model, units, completed)
        pilot.save(opts.out / "score.json", json.dumps(report, indent=2) + "\n")
    elif all(len(done) == len(units) for done in completed.values()):
        output = analysis.CantoAnalysis(src, tuple(units), model._widths.copy())
        pilot.save(opts.out / "refined.jsonl", pilot.checked_bytes(output).decode())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "run", "score"))
    parser.add_argument("--source", type=Path, default=Path("tmp/bootstrap/B/reviewed.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("tmp/refine/B"))
    parser.add_argument("--model")
    parser.add_argument("--units", type=pilot.positive)
    parser.add_argument("--attempts", type=pilot.positive, default=3)
    parser.add_argument("--max-calls", type=pilot.positive, default=2)
    opts = parser.parse_args()
    if opts.action == "run" and not opts.model:
        parser.error("run requires --model")
    print(json.dumps(execute(opts), indent=2))


if __name__ == "__main__":
    main()

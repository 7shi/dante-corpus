"""Inferno 1 cold-start pilot. Only the run subcommand contacts a model."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

from dante_corpus import (analysis, api, case, dep, editing, entity, italian, morph,
                          np, preannotation, skel, token_storage)


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def save(path, text):
    temp = path.with_suffix(path.suffix + ".part")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)


def dictionary():
    return preannotation.Lexicon(
        [(row.word, italian.reading(row)) for row in rows]
        for n in range(2, 35) for rows in api.canto("inferno", n).morph().values())


def groups(source):
    lines = source.lines()
    return dep.sentence_groups([s.no for s in lines], [s.text for s in lines])


def prompt(lines, lexicon):
    inputs = []
    for line in lines:
        rows = []
        for i, word in enumerate(line.tokens, 1):
            rows.append(dict(id=[line.no, i], word=word))
        if lexicon:
            for row, proposal in zip(rows, lexicon.propose(line.tokens), strict=True):
                if proposal.options:
                    row["options"] = [dict(zip(italian.FEATURES, value)) for value, _ in proposal.options]
                    if proposal.preferred:
                        row["preferred"] = next(i for i, (v, _) in enumerate(proposal.options)
                                                if v == proposal.preferred)
        inputs.append(dict(text=line.text, tokens=rows))
    vocab = dict(pos=sorted(morph.CLOSED_ATOMIC_POS), cases=case.CASES,
                 features={k: sorted(v) for k, v in morph.CLOSED_TAGS.items()},
                 tenses_by_mood={k: sorted(v) for k, v in morph.MOOD_TENSES.items()},
                 relations=sorted(dep.DEPRELS - {"attr"}), types=sorted(entity.MENTION_TYPES),
                 categories=sorted(entity.ENTITY_CATEGORIES))
    return """Analyze this complete Dante dependency unit in medieval Italian. Return only a JSON
array in source order, one object per supplied token, including unchanged tokens.
Keys: id [line,token], lemma, pos, gender, number, person, tense, mood, case,
rel, head [line,token], np, entities, note. Always include id, lemma, pos, rel and head.
Use optional note strings for elision, apocope and other linguistic observations.
Omit inapplicable features. Use the closed vocabulary below. Give modern Italian
lemmas. Join fused POS and lemma components with +. Use surface pronoun lemmas.
For every pronoun component including relatives give one case in an ordered array.
Use reflexive for reflexive clitics. Finite verbs need number and person.
Participles need gender and number. Nonfinite verbs have no person.
Use UD dependencies with one root [0,0] and heads within this unit. Use cop on
copulas, xcomp for predicative complements, and nmod on titles preceding names.
On each NP head give np as an array of [startToken,endToken] inclusive ranges
within that line. Cover nouns and proper nouns, including nested phrases.
Clitics are added automatically. On a named mention's first token give entities
as an array of objects with end [line,token], type, category, canonical (string).
Include named periphrases but stay within this unit. Predicate roles are derived.
Only to repair a skeleton error, supply predicate on that token as the complete
replacement array of objects with role (subj,obj,iobj,attr,xcomp,ccomp,obl,obl:lemma)
and target [line,token]. Use [0,0] for an implicit subject.
Dictionary options, when present, are fallible hints. Preferred is a zero-based
option index. Return full readings even when selecting a hint.
Vocabulary:
""" + dump(vocab) + "\nSource:\n" + dump(inputs)


def coord(pair):
    if not isinstance(pair, list) or len(pair) != 2 or any(type(n) is not int for n in pair):
        raise ValueError("Expected a pair of integers")
    return pair


def normalize(row):
    """Normalize only unambiguous encodings. Leave the original reply intact."""
    no, i = row["id"]
    if "np" in row:
        spans = []
        for p in row["np"]:
            if isinstance(p, list) and all(type(n) is int for n in p):
                if len(p) == 3 and p[0] == no:
                    p = p[1:]
                elif len(p) == 4 and p[0] == p[2] == no:
                    p = [p[1], p[3]]
            try:
                spans.append(coord(p))
            except ValueError as exc:
                raise ValueError(f"np at {no}.{i}: use [[startToken,endToken]] on line {no}") from exc
        row["np"] = spans
    if "verb" not in row.get("pos", "").split("+"):
        return
    # Some replies repeat a tenseless mood in the tense column.
    if row.get("mood") in ("infinitive", "gerund") and row.get("tense") == row["mood"]:
        row.pop("tense")
    if row.get("tense") and not row.get("mood"):
        moods = [m for m, values in morph.MOOD_TENSES.items() if row["tense"] in values]
        if len(moods) == 1:
            row["mood"] = moods[0]


def parse_reply(reply):
    text = reply.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.partition("\n")[2][:-3]
    return json.loads(text)


def build(lines, reply, canticle="inferno", number=1):
    rows = parse_reply(reply)
    if not isinstance(rows, list) or len(rows) != sum(len(s.tokens) for s in lines):
        raise ValueError("Return exactly one object per source token")
    iterator = iter(rows)
    texts = {s.no: s.text for s in lines}
    result, overrides = [], {}
    for src in lines:
        no = src.no
        tokens, spans, mentions = [], [], []
        offsets = np.token_spans(src.text)
        for i, word in enumerate(src.tokens, 1):
            row = next(iterator)
            if not isinstance(row, dict) or coord(row["id"]) != [no, i]:
                raise ValueError(f"Expected id {[no, i]}")
            if row.get("word", word) != word:
                raise ValueError(f"Changed word at {no}.{i}")
            normalize(row)
            form = morph.MorphRow(word, note=row.get("note", ""),
                                  **{k: row.get(k, "") for k in italian.FEATURES})
            if (not all(isinstance(v, str) for v in form.to_dict().values()) or
                    not form.lemma or not form.pos or not isinstance(row["rel"], str)):
                raise ValueError(f"Missing or invalid features at {no}.{i}")
            cases = row.get("case", [])
            if not isinstance(cases, list) or any(c not in case.CASES for c in cases):
                raise ValueError(f"Invalid case list at {no}.{i}")
            pronoun = case.CaseRow(no, i, word, "+".join(cases)) if cases else None
            head = coord(row["head"])
            if head != [0, 0] and (head[0] not in texts or
                                    not 1 <= head[1] <= len(lines[head[0]-lines[0].no].tokens)):
                raise ValueError(f"Invalid head at {no}.{i}")
            edge = dep.DepRow(no, i, word, row["rel"], *head)
            tokens.append(analysis.TokenAnalysis(form, edge, pronoun))
            if "predicate" in row:
                args = []
                for arg in row["predicate"]:
                    target = coord(arg["target"])
                    if target != [0, 0] and (target[0] not in texts or
                            not 1 <= target[1] <= len(lines[target[0]-lines[0].no].tokens)):
                        raise ValueError("Invalid predicate target")
                    args.append(skel.SkelRow(no, i, word, arg["role"], *target))
                overrides[no, i] = args
            for pair in row.get("np", []):
                start, end = coord(pair)
                if not 1 <= start <= i <= end <= len(offsets):
                    raise ValueError(f"np at {no}.{i}: {pair} must contain head {i} "
                                     f"within 1..{len(offsets)}. Use [[startToken,endToken]].")
                surface = src.text[offsets[start-1][1]:offsets[end-1][2]]
                spans.append(np.NPSpan(no, start, end, i, surface))
            for item in row.get("entities", []):
                end = coord(item["end"])
                if end[0] not in texts or end[0] < no:
                    raise ValueError("Entity outside unit")
                surface = entity.expected_span_text(texts, no, i, *end)
                if not surface or not all(isinstance(item[k], str) for k in ("type", "category", "canonical")):
                    raise ValueError(f"Invalid entity at {no}.{i}")
                mentions.append(entity.EntityMention(no, i, *end, surface, item["type"],
                                                      item["category"], item["canonical"]))
        forms = [t.form for t in tokens]
        spans.extend(np.clitic_mentions(no, list(src.tokens), forms))
        spans.sort(key=lambda s: (s.start, -s.end, s.head))
        result.append(analysis.AnalysisLine(src, tuple(tokens), spans, [], mentions, True))

    unit = analysis.AnalysisUnit(canticle, number, tuple(result))
    nos = list(texts)
    edges = {s.source.no: [t.edge for t in s.tokens] for s in result}
    forms = {s.source.no: [t.form for t in s.tokens] for s in result}
    problems = dep.validate_unit(nos, list(texts.values()), edges, forms)
    if problems:
        raise ValueError(str(problems[:12]))
    derived = unit.derive()
    for line in result:
        no = line.source.no
        for i in range(1, len(line.tokens) + 1):
            defaults = [r for r in derived.get(no, ()) if r.token == i]
            line.predicates.extend(overrides.get((no, i), defaults))
    model = analysis.CantoAnalysis(api.Canto(canticle, number, tuple(lines)), (unit,), {})
    issues, reviews = editing._check(model, model, False)
    if issues or reviews:
        raise ValueError(str((issues[:12], reviews)))
    model.export()
    return unit


def cloud(model, message):
    from llm7shi import Client
    with open(os.devnull, "w") as sink:
        client = Client(model=model, retries=1, show_params=False, file=sink)
        response = client(message)
    usage = getattr(response, "usage", None)
    return response.text, {k: getattr(usage, k, None) for k in ("input_tokens", "output_tokens")}


def attempt(lines, reply, canticle="inferno", number=1):
    try:
        return build(lines, reply, canticle, number), None
    except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        return None, f"{type(exc).__name__}: {exc}"[:2500]


def checked_bytes(candidate):
    issues = editing.validate(candidate)
    if issues:
        raise ValueError(issues)
    data = token_storage.encode(candidate)
    if token_storage.decode(candidate.source, data).export() != candidate.export():
        raise ValueError("Lossy candidate")
    return data


def execute(root, mode, model, limit, attempts, budget, send=cloud, plan=False):
    source = api.source_canto("inferno", 1)
    lexicon = dictionary() if mode == "B" else None
    return generate(source, root / mode, mode, model, limit, attempts, budget, send, plan, lexicon)


def apply_edits(reply, nos, edits):
    """Consume edits for this unit while preserving the original checkpoint."""
    if any(key.split(".")[0] in {str(n) for n in nos} for key in edits):
        rows = parse_reply(reply)
        for row in rows:
            key = ".".join(map(str, row["id"]))
            if key in edits:
                row.update(edits.pop(key))
        reply = dump(rows)
    return reply


def generate(source, folder, mode, model, limit, attempts, budget, send, plan,
             lexicon=None, store=None, edits=None):
    units = groups(source)
    identity = source.canticle, source.number
    folder.mkdir(parents=True, exist_ok=True)
    accepted, calls = [], 0
    initial = [dict(line=s.no, token=i, word=w) for s in source.lines()
               for i, w in enumerate(s.tokens, 1)]
    tasks = []
    for nos in units:
        lines = source.lines(nos[0], nos[-1])
        tasks.append((lines, prompt(lines, lexicon)))
    fingerprint = sha256(dump([message for _, message in tasks]).encode()).hexdigest()
    config = dict(mode=mode, model=model, fingerprint=fingerprint, version=1)
    if store is not None:
        config.update(canticle=source.canticle, number=source.number)
    manifest = folder / "config.json"
    if not manifest.exists() and any(folder.glob("[0-9][0-9][0-9].json")):
        raise ValueError(f"Missing checkpoint configuration in {folder}")
    if plan and manifest.exists():
        config["model"] = json.loads(manifest.read_text())["model"]
    if manifest.exists() and json.loads(manifest.read_text()) != config:
        raise ValueError(f"Changed model or prompt inputs in {folder}. Choose a fresh output directory.")
    if not plan:
        save(manifest, dump(config))
    save(folder / "initial.jsonl", "".join(dump(r) + "\n" for r in initial))
    for index, (lines, base) in enumerate(tasks[:limit], 1):
        stem = folder / f"{index:03d}"
        save(stem.with_suffix(".prompt.txt"), base)
        if plan:
            continue
        path = stem.with_suffix(".json")
        history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        unit = None
        if history:
            previous = history[-1]["reply"]
            if edits:
                previous = apply_edits(previous, units[index - 1], edits)
            unit, error = attempt(lines, previous, *identity)
        while unit is None and len(history) < attempts and calls < budget:
            message = base
            if history:
                message += ("\nPrevious answer:\n" + history[-1]["reply"] +
                            "\nValidation feedback:\n" + error +
                            "\nCorrect the errors. Return the entire replacement array.")
            print(f"{mode} unit {index}/{len(tasks)} attempt {len(history)+1}", file=sys.stderr, flush=True)
            start = time.monotonic()
            reply, usage = send(model, message)
            elapsed = time.monotonic() - start
            calls += 1
            unit, error = attempt(lines, reply, *identity)
            history.append(dict(reply=reply, error=error, seconds=elapsed, usage=usage,
                                input_bytes=len(message.encode()), output_bytes=len(reply.encode())))
            save(path, dump(history))
            if error:
                print(error[:300], file=sys.stderr)
        if unit:
            accepted.append(unit)
    if edits:
        raise ValueError(f"Unused edits: {list(edits)}")
    status = dict(mode=mode, units=len(tasks), tokens=len(initial), calls=calls,
                  validated=len(accepted), selected=len(tasks[:limit]),
                  initial_prompt_bytes=sum(len(p.encode()) for _, p in tasks[:limit]))
    if len(accepted) == len(tasks):
        candidate = analysis.CantoAnalysis(source, tuple(accepted), {})
        data = checked_bytes(candidate)
        if store is None:
            save(folder / "candidate.jsonl", data.decode())
        else:
            path = store.path(*identity)
            # Coreference is added to the draft afterwards. It is no change of what was made here.
            if not path.exists() or token_storage.encode(store.read(*identity).model.without_coref()) != data:
                store.write(candidate, expected=None)
            status["draft"] = str(path)
    return status


def metrics():
    return {k: Counter(reference=0, generated=0, matched=0)
            for k in (*italian.FEATURES, "morph", "case", "dep", "np", "skel", "entity")}


def compare(scores, unit, reference):
    def count(key, actual, expected):
        a, b = Counter(actual), Counter(expected)
        scores[key].update(generated=a.total(), reference=b.total(), matched=(a & b).total())

    for line, gold in zip(unit.lines, reference.lines, strict=True):
        for token, target in zip(line.tokens, gold.tokens, strict=True):
            a, b = italian.reading(token.form), italian.reading(target.form)
            count("morph", [a], [b])
            for k, x, y in zip(italian.FEATURES, a, b):
                count(k, [x] if x else [], [y] if y else [])
            count("dep", [token.edge], [target.edge])
            count("case", [token.pronoun] if token.pronoun else [],
                  [target.pronoun] if target.pronoun else [])
        count("np", line.spans, gold.spans)
        count("skel", line.predicates, gold.predicates)
        count("entity", line.mentions, gold.mentions)


def score(root):
    reference = analysis.load("inferno", 1)
    result = {}
    accepted = {}
    for mode in ("A", "B"):
        folder = root / mode
        if not (folder / "config.json").exists():
            continue
        config = json.loads((folder / "config.json").read_text())
        valid, history, unresolved = {}, [], []
        scores = metrics()
        for i, gold in enumerate(reference.units, 1):
            path = folder / f"{i:03d}.json"
            if not path.exists():
                continue
            calls = json.loads(path.read_text(encoding="utf-8"))
            history.extend(calls)
            unit, error = attempt([line.source for line in gold.lines], calls[-1]["reply"])
            if error:
                unresolved.append(i)
            else:
                valid[i] = unit
                compare(scores, unit, gold)
        accepted[mode] = valid
        usage = {}
        for k in ("input_tokens", "output_tokens"):
            values = [item["usage"].get(k) for item in history]
            usage[k] = sum(values) if all(v is not None for v in values) else None
        result[mode] = dict(config=config, normalization="same-line-np-unique-mood-v2",
                            calls=len(history), validated=len(valid),
                            total_units=len(reference.units), unresolved=unresolved,
                            unattempted=len(reference.units)-len(valid)-len(unresolved),
                            correction_calls=len(history)-len(valid)-len(unresolved),
                            seconds=sum(h["seconds"] for h in history), usage=usage, scores=scores)
    if len(accepted) == 2:
        common = sorted(accepted["A"].keys() & accepted["B"].keys())
        paired = dict(units=common)
        for mode, valid in accepted.items():
            paired[mode] = metrics()
            for i in common:
                compare(paired[mode], valid[i], reference.units[i-1])
        result["paired"] = paired
    if not result:
        raise ValueError("No run found in this directory")
    save(root / "score.json", json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Use a positive integer")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "run", "score"))
    parser.add_argument("--out", type=Path, default=Path("tmp/bootstrap"))
    parser.add_argument("--model", help="llm7shi provider:model identifier")
    parser.add_argument("--mode", choices=("A", "B", "both"), default="both")
    parser.add_argument("--units", type=positive, help="First N units per mode (default all)")
    parser.add_argument("--attempts", type=positive, default=3, help="Lifetime attempts per unit")
    parser.add_argument("--max-calls", type=positive, default=3, help="New calls per mode this invocation")
    args = parser.parse_args()
    if args.action == "score":
        result = score(args.out)
    else:
        if args.action == "run" and not args.model:
            parser.error("run requires --model")
        modes = "AB" if args.mode == "both" else args.mode
        result = [execute(args.out, mode, args.model, args.units, args.attempts,
                          args.max_calls, plan=args.action == "plan") for mode in modes]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

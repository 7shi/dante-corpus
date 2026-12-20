"""Compare a seed and external model sets to prepare entity review decisions.

The first directory is the seed (the `--bootstrap` output the models were given); the others
are model runs, the last one preferred where they disagree. Rows are grouped by normalized
span (`compare.build_clusters`) and each group gets a default decision:

- seed row: kept (the seed is the baseline; its errors are corrected in the review file);
  dropped if morphology tags a one-word group name as an adverb or verb; sent to review if it
  has another form/scope issue (`entity.mention_issues`);
- not in the seed, all models agree (class A): kept unless a scope rule rejects it;
- models disagree (C), or only some models have it: sent to review unless a scope rule
  rejects it.

Scope rules for model rows (docs/rules/ANNOTATION.md, Entity mentions): `entity.mention_issues` (role nouns, deictic
descriptions, non-names, canonicals naming several entities) and common cosmological nouns
(`sole`, `luna`, …) that the seed does not have.

The review file (`resources/entity/review.tsv`) records a decision for rows that need one and may
override any default: `action` is `keep` or `drop`; non-empty `mention_type`, `category`, or
`canonical` cells replace the row's values. Spans are trimmed (`entity.trim_span`), and
each entity gets one category and one written form (`unify_canonicals`) before writing.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

if __package__:
    from . import compare
else:
    import compare
from dante_corpus import api, entity, morph

REVIEW_COLUMNS = (
    "loc", "class", "text", "action", "mention_type", "category", "canonical", "note",
)
DRAFT_COLUMNS = REVIEW_COLUMNS + ("default", "alternatives", "context")

_CLASS_RANK = {"B": 0, "A": 1, "C": 2, "P": 3, "1": 4}


@dataclass
class Candidate:
    cluster: compare.Cluster
    klass: str  # "B:<verdict>", "A", "C", "P", or "1:<label>"
    source: str
    mention: entity.EntityMention
    decision: str  # "keep", "drop", or "review"
    reason: str = ""
    reviewed: bool = False

    @property
    def loc(self) -> str:
        return compare._loc(self.cluster)

    @property
    def rank(self) -> int:
        return _CLASS_RANK[self.klass.split(":")[0]]


def _read_review(path: Path | None) -> dict[str, dict[str, str]]:
    if path is None or not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    out: dict[str, dict[str, str]] = {}
    for row in rows:
        if row["loc"] in out:
            raise ValueError(f"{path}: duplicate loc {row['loc']}")
        if row["action"] not in ("keep", "drop"):
            raise ValueError(f"{path}: {row['loc']}: action must be keep or drop")
        out[row["loc"]] = row
    return out


def _cosmological(m: entity.EntityMention, rows: list[morph.MorphRow] | None) -> bool:
    if not rows:
        return False
    content = [r for r in rows if r.pos not in ("article", "preposition", "preposition+article")]
    return len(content) == 1 and content[0].lemma.strip().lower() in entity.COSMOLOGICAL_LEMMAS


def _default(
    c: Candidate, m_map: dict[int, tuple[morph.MorphRow, ...]]
) -> tuple[str, str]:
    issues = entity.mention_issues(c.mention, m_map)
    if c.klass.startswith("B:"):
        if entity.is_non_name_group(c.mention, m_map):
            return "drop", issues[0]
        if issues:
            return "review", "; ".join(issues)
        return "keep", ""  # all seed rows the models change were checked (PLAN.md §2.2b)
    if issues:
        return "drop", issues[0]
    if _cosmological(c.mention, entity.span_morph_rows(c.mention, m_map)):
        return "drop", f"common cosmological noun {c.mention.text!r}"
    return ("keep", "") if c.klass == "A" else ("review", c.klass)


def _capitalize(canonical: str) -> str:
    canonical = canonical.strip()
    return canonical[:1].upper() + canonical[1:]


def _context(text_by_line: dict[int, str], m: entity.EntityMention) -> str:
    nos = range(max(m.start_line - 1, min(text_by_line)), m.end_line + 1)
    return " / ".join(f"{no} {text_by_line[no]}" for no in nos if no in text_by_line)


def build_candidates(
    dirs: dict[str, Path], canticles: list[str], spec: str | None, review: dict[str, dict[str, str]]
) -> tuple[list[Candidate], dict[tuple[str, int], tuple[dict, dict]]]:
    labels = list(dirs)
    base, others = labels[0], labels[1:]
    preference = [base] + others[::-1]
    clusters, all_rows = compare.build_clusters(dirs, canticles, spec)

    overlap_index: dict[str, dict] = {o: defaultdict(list) for o in others}
    for o in others:
        for r in all_rows[o]:
            overlap_index[o][(r.canticle, r.canto)].append(r.span)

    cantos: dict[tuple[str, int], tuple[dict, dict]] = {}
    out: list[Candidate] = []
    for cl in clusters:
        key = (cl.canticle, cl.canto)
        if key not in cantos:
            lines = api.canto(cl.canticle, cl.canto).lines()
            cantos[key] = (
                {l.no: l.text for l in lines},
                api.canto(cl.canticle, cl.canto).morph(),
            )
        text_by_line, m_map = cantos[key]
        if base in cl.rows:
            klass = "B:" + compare.baseline_verdict(cl, base, others, overlap_index)
        else:
            klass = compare.model_class(cl, others)
        source = next(label for label in preference if label in cl.rows)
        m = cl.rows[source].mention
        m = entity.trim_span(replace(m, canonical=_capitalize(m.canonical)), text_by_line, m_map)
        c = Candidate(cl, klass, source, m, "keep")
        c.decision, c.reason = _default(c, m_map)

        r = review.get(c.loc)
        if r is not None:
            if r["text"] != cl.text():
                raise ValueError(f"review {c.loc}: text {r['text']!r} != {cl.text()!r}")
            c.reviewed = True
            c.decision = r["action"]
            c.reason = r["note"]
            changes = {
                f: r[f] for f in ("mention_type", "category", "canonical") if r[f].strip()
            }
            if changes:
                c.mention = entity.trim_span(replace(c.mention, **changes), text_by_line, m_map)
        out.append(c)

    unknown = set(review) - {c.loc for c in out}
    if unknown:
        raise ValueError(f"review rows match no candidate: {sorted(unknown)[:10]}")
    return out, cantos


# Spelling and language variants of one entity (keys after `_entity_key` folding). Unlike
# `compare.CANONICAL_ALIASES` (used only for matching), these merge written forms, so they
# exclude first-name and title folds (`Pier`, `San Francesco`) that can name different people.
FORM_ALIASES: dict[str, str] = {
    "geryon": "gerione",
    "geryone": "gerione",
    "lethe": "lete",
    "lucifer": "lucifero",
    "nimrod": "nembrot",
    "nembrotto": "nembrot",
    "styx": "stige",
    "dis": "dite",
    "citta di dite": "dite",
    "phlegethon": "flegetonte",
    "muses": "muse",
    "empyrean": "empireo",
    "empirio": "empireo",
    "empyreo": "empireo",
    "primum mobile": "primo mobile",
    "aeneid": "eneide",
    "italy": "italia",
    "gesu cristo": "cristo",
    "maria vergine": "maria",
    "vergine maria": "maria",
    "francesco d'assisi": "san francesco",
    "san francesco d'assisi": "san francesco",
    "giovanni evangelista": "san giovanni evangelista",
    "ilio": "troia",
    "minos": "minosse",
    "giorno del giudizio": "giudizio universale",
    "dei": "dei pagani",
    "giuda": "giuda iscariota",
    "portinaio del purgatorio": "angelo portiere",
    "israeliti": "ebrei",
    "frati minori": "francescani",
    "dante alighieri": "dante",
    "piccarda donati": "piccarda",
    "catone": "catone l'uticense",
    "lucia": "santa lucia",
    "san domenico": "domenico",
    "domenico di guzman": "domenico",
    "francesco": "san francesco",
    "san bernardo": "bernardo",
}

# Written forms fixed by hand where the most frequent form is ambiguous (bare `Francesco`).
PREFERRED_FORMS = {
    "san francesco": "San Francesco",
}

# Categories that legitimately share a name (a god and its planet, a place and the
# canticle named after it); other category splits of one key are unified by majority.
_HOMONYM_CATEGORIES = (
    frozenset({"DEITY", "ASTRONOMY"}),
    frozenset({"CREATURE", "ASTRONOMY"}),
    frozenset({"PLACE", "WORK"}),
    frozenset({"OTHER", "CREATURE"}),
)


def _entity_key(canonical: str) -> str:
    key = compare._fold(compare._PAREN.sub("", canonical))
    return FORM_ALIASES.get(key, key)


def unify_canonicals(cands: list[Candidate]) -> dict[tuple[str, str], Counter]:
    """Give the kept rows of one entity one category and one written form.

    An entity is a key from `_entity_key` (folded, parenthetical dropped, `FORM_ALIASES`).
    Category: the most frequent one, unless the split is a known homonym pair (`Giove` the
    god and the planet). Form, per category and key: among forms without `mention_issues`,
    the most frequent, then the shortest, unless `PREFERRED_FORMS` names one. Returns the
    forms seen, for reporting.
    """
    kept = [c for c in cands if c.decision == "keep"]
    cats: dict[str, Counter] = defaultdict(Counter)
    for c in kept:
        cats[_entity_key(c.mention.canonical)][c.mention.category] += 1
    for c in kept:
        counts = cats[_entity_key(c.mention.canonical)]
        if len(counts) > 1 and frozenset(counts) not in _HOMONYM_CATEGORIES:
            best = max(counts, key=lambda k: (counts[k], k))
            c.mention = replace(c.mention, category=best)

    def form_key(m: entity.EntityMention) -> tuple[str, str]:
        return (m.category, _entity_key(m.canonical))

    forms: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for c in kept:
        forms[form_key(c.mention)][c.mention.canonical] += 1

    def rank(form: str, counts: Counter) -> tuple:
        probe = entity.EntityMention(0, 0, 0, 0, "", "proper", "PERSON", form)
        return (not entity.mention_issues(probe, {}), counts[form], -len(form), form)

    chosen = {
        key: PREFERRED_FORMS.get(key[1]) or max(counts, key=lambda f: rank(f, counts))
        for key, counts in forms.items()
    }
    for c in kept:
        c.mention = replace(c.mention, canonical=chosen[form_key(c.mention)])
    return forms


def resolve_overlaps(cands: list[Candidate]) -> int:
    """Among overlapping kept rows of one entity, keep the best-ranked (then shortest) row."""
    dropped = 0
    by_canto: dict[tuple[str, int], list[Candidate]] = defaultdict(list)
    for c in cands:
        if c.decision == "keep":
            by_canto[(c.cluster.canticle, c.cluster.canto)].append(c)
    for group in by_canto.values():
        group.sort(key=lambda c: (c.rank, not c.reviewed, _length(c.mention)))
        kept: list[Candidate] = []
        for c in group:
            clash = next(
                (
                    k
                    for k in kept
                    if k.mention.span_key() == c.mention.span_key()
                    or (
                        (k.mention.category, k.mention.canonical)
                        == (c.mention.category, c.mention.canonical)
                        and _overlap(k.mention, c.mention)
                    )
                ),
                None,
            )
            if clash is None:
                kept.append(c)
            else:
                c.decision, c.reason = "drop", f"overlaps {clash.mention.text!r} ({clash.klass})"
                dropped += 1
    return dropped


def _length(m: entity.EntityMention) -> tuple[int, int]:
    return (m.end_line - m.start_line, m.end_token - m.start_token)


def _overlap(a: entity.EntityMention, b: entity.EntityMention) -> bool:
    return (a.start_line, a.start_token) <= (b.end_line, b.end_token) and (
        b.start_line,
        b.start_token,
    ) <= (a.end_line, a.end_token)


def write_draft(path: Path, cands: list[Candidate], cantos, labels: list[str]) -> int:
    rows = [c for c in cands if not c.reviewed and c.decision == "review"]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\", lineterminator="\n")
        w.writerow(DRAFT_COLUMNS)
        for c in rows:
            m = c.mention
            alts = " | ".join(
                f"{label}: {r.mention.text} {r.mention.mention_type}/{r.mention.category}/{r.mention.canonical}"
                for label in labels
                if (r := c.cluster.rows.get(label)) is not None
            )
            text_by_line, _ = cantos[(c.cluster.canticle, c.cluster.canto)]
            w.writerow(
                [c.loc, c.klass, c.cluster.text(), "", "", "", "", "",
                 f"{c.source}: {m.mention_type}/{m.category}/{m.canonical}", alts,
                 _context(text_by_line, m)]
            )
    return len(rows)


def merge(
    dirs: dict[str, Path],
    canticles: list[str],
    spec: str | None,
    review_path: Path | None,
    out_dir: Path | None,
    draft_path: Path | None,
    unit_groups,
) -> int:
    """`unit_groups(nos, texts)` gives the canto's units, for zero-mention sentinels."""
    review = _read_review(review_path)
    cands, cantos = build_candidates(dirs, canticles, spec, review)
    forms = unify_canonicals(cands)
    overlaps = resolve_overlaps(cands)

    table: Counter = Counter()
    for c in cands:
        state = c.decision if c.decision != "keep" or not c.reviewed else "keep (reviewed)"
        if c.decision == "drop" and c.reviewed:
            state = "drop (reviewed)"
        table[(c.klass, state)] += 1
    print("== candidates by class and decision")
    for (klass, state), n in sorted(table.items()):
        print(f"{n:>6}  {klass:<16} {state}")
    reasons = Counter(
        c.reason.split(" '")[0].split(" \"")[0] for c in cands if c.decision == "drop" and not c.reviewed
    )
    print("\n== rule drops")
    for reason, n in reasons.most_common():
        print(f"{n:>6}  {reason}")
    print(f"\noverlap drops: {overlaps}")
    merged = {k: v for k, v in forms.items() if len(v) > 1}
    print(f"entities unified from several written forms: {len(merged)}")

    pending = [c for c in cands if c.decision == "review"]
    print(f"rows awaiting review: {len(pending)}")
    if draft_path is not None:
        n = write_draft(draft_path, cands, cantos, list(dirs))
        print(f"wrote {draft_path} ({n} rows)")

    if out_dir is None:
        return 0
    if pending:
        print("not writing: rows await review")
        return 1
    by_canto: dict[tuple[str, int], list[entity.EntityMention]] = defaultdict(list)
    for c in cands:
        if c.decision == "keep":
            by_canto[(c.cluster.canticle, c.cluster.canto)].append(c.mention)
    total = 0
    for canticle in canticles:
        for number in api.select_cantos(canticle, spec):
            lines = api.canto(canticle, number).lines()
            nos = [l.no for l in lines]
            texts = [l.text for l in lines]
            mentions = by_canto.get((canticle, number), [])
            starts = {m.start_line for m in mentions}
            empty = [g[0] for g in unit_groups(nos, texts) if not starts & set(g)]
            entity.write_entities(canticle, number, mentions, base_dir=out_dir, empty_units=empty)
            total += len(mentions)
    print(f"wrote {total} mentions to {out_dir}")
    return 0

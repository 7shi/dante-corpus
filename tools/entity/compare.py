"""Compare entity annotation sets (external directories laid out like `{canticle}/NN.tsv`).

Used by `entity.py --compare DIR [DIR ...]`. The first directory is the baseline (normally the
`--bootstrap` output, which is also the seed given to the LLM runs); the others are compared
with it and with each other.

Rows are matched after normalization, so that differences in form are not counted as
disagreements:

- **span**: leading prepositions, articles, and articulated prepositions (by `morph/` POS) are
  dropped from the start of the span, as long as a token remains;
- **canonical**: diacritics and case are folded, a trailing parenthetical (`Liri (Verde)`) and a
  saint's title (`San`, `Santa`, …) are dropped, and `CANONICAL_ALIASES` maps known variants
  (English or Latin forms, spelling variants) to one key.

Normalization is used only for matching; reports show the rows as written.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from dante_corpus import api, entity, morph

# Leading tokens with these POS values are not part of the name.
_STRIP_POS = frozenset({"preposition", "article", "preposition+article"})

# Variant canonical keys (after `_fold`) -> one key. Extend as variants are found.
CANONICAL_ALIASES: dict[str, str] = {
    "lethe": "lete",
    "lucifer": "lucifero",
    "geryon": "gerione",
    "geryone": "gerione",
    "nimrod": "nembrot",
    "nembrotto": "nembrot",
    "simon magus": "simon mago",
    "latinus": "latino",
    "ghent": "guanto",
    "lille": "lilla",
    "juba": "iuba",
    "griffin": "grifone",
    "cygnus": "cigno",
    "ursa major": "orsa maggiore",
    "empirio": "empireo",
    "empyreo": "empireo",
    "gesu cristo": "cristo",
    "gesu": "cristo",
    "maria vergine": "maria",
    "vergine maria": "maria",
    "monte purgatorio": "purgatorio",
    "apennino": "appennino",
    "padoani": "padovani",
    "ilio": "troia",
    "ilion": "troia",
    "aquila imperiale": "aquila",
    "francesco d'assisi": "francesco",
    "piero": "pietro",
    "pier": "pietro",
    "santa chiesa": "chiesa",
    "carro": "orsa maggiore",
    "citta di dite": "dite",
}

_TITLES = re.compile(r"^(san|santo|santa|sant'|sant’)\s*")
_PAREN = re.compile(r"\s*\([^)]*\)\s*$")


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(stripped.lower().replace("’", "'").split())


def norm_canonical(canonical: str) -> str:
    """Matching key for a canonical name (see module docstring)."""
    key = _fold(_PAREN.sub("", canonical))
    key = _TITLES.sub("", key)
    if " / " in key:  # bootstrap composites such as "Città di Dite / Lucifero": first part
        key = key.split(" / ")[0].strip()
    key = CANONICAL_ALIASES.get(key, key)
    return CANONICAL_ALIASES.get(_TITLES.sub("", key), key)


SpanKey = tuple[int, int, int, int]


def norm_span(m: entity.EntityMention, morph_map: dict[int, tuple[morph.MorphRow, ...]]) -> SpanKey:
    """Span with leading prepositions/articles dropped (start line only)."""
    sl, st, el, et = m.span_key()
    rows = morph_map.get(sl, ())
    last = et if sl == el else len(rows)
    while st < last and st <= len(rows) and rows[st - 1].pos in _STRIP_POS:
        st += 1
    return (sl, st, el, et)


def _overlaps(a: SpanKey, b: SpanKey) -> bool:
    return (a[0], a[1]) <= (b[2], b[3]) and (b[0], b[1]) <= (a[2], a[3])


@dataclass(frozen=True)
class Row:
    canticle: str
    canto: int
    mention: entity.EntityMention
    span: SpanKey
    canon: str


@dataclass
class Cluster:
    """Rows of all sets sharing one normalized span in one canto."""

    canticle: str
    canto: int
    span: SpanKey
    rows: dict[str, Row]  # set label -> row

    def text(self) -> str:
        return next(iter(self.rows.values())).mention.text


def load_set(base_dir: Path, canticle: str, number: int, morph_map) -> list[Row]:
    if not entity.has_entities(canticle, number, base_dir=base_dir):
        raise FileNotFoundError(entity.artifact_path(canticle, number, base_dir))
    return [
        Row(canticle, number, m, norm_span(m, morph_map), norm_canonical(m.canonical))
        for m in entity.load_entities(canticle, number, base_dir=base_dir)
    ]


def build_clusters(
    dirs: dict[str, Path], canticles: list[str], spec: str | None
) -> tuple[list[Cluster], dict[str, list[Row]]]:
    clusters: list[Cluster] = []
    all_rows: dict[str, list[Row]] = {label: [] for label in dirs}
    for canticle in canticles:
        for number in api.select_cantos(canticle, spec):
            m_map = api.canto(canticle, number).morph()
            by_span: dict[SpanKey, dict[str, Row]] = defaultdict(dict)
            for label, d in dirs.items():
                for row in load_set(d, canticle, number, m_map):
                    all_rows[label].append(row)
                    # Two rows of one set can normalize to the same span (e.g. "il Sole"
                    # and "Sole"); keep the first.
                    by_span[row.span].setdefault(label, row)
            for span in sorted(by_span):
                clusters.append(Cluster(canticle, number, span, by_span[span]))
    return clusters, all_rows


# --- Baseline verdicts ----------------------------------------------------------------

BASELINE_VERDICTS = (
    ("kept", "every other set has the span with the same canonical"),
    ("kept-partly", "some other sets keep it; the rest relabel, move, or drop it"),
    ("relabeled", "no other set keeps it; at least one has the span with another canonical"),
    ("moved", "no other set keeps it; at least one has an overlapping span"),
    ("dropped", "no other set has the span or an overlapping one"),
)


def baseline_verdict(
    cluster: Cluster, base: str, others: list[str], overlap_index: dict[str, dict]
) -> str:
    b = cluster.rows[base]
    same = [o for o in others if o in cluster.rows and cluster.rows[o].canon == b.canon]
    present = [o for o in others if o in cluster.rows]
    if len(same) == len(others):
        return "kept"
    if same:
        return "kept-partly"
    if present:
        return "relabeled"
    for o in others:
        for span in overlap_index[o].get((cluster.canticle, cluster.canto), ()):
            if _overlaps(span, cluster.span):
                return "moved"
    return "dropped"


# --- Model-row classes ----------------------------------------------------------------

MODEL_CLASSES = (
    ("A", "not in the baseline; all other sets agree on span and canonical"),
    ("C", "not in the baseline; all other sets have the span, canonicals differ"),
    ("1", "not in the baseline; only one set has the span (suffix: which set)"),
    ("P", "not in the baseline; some but not all of the other sets have it (3+ sets)"),
)


def model_class(cluster: Cluster, others: list[str]) -> str:
    present = [o for o in others if o in cluster.rows]
    if len(present) == 1:
        return f"1:{present[0]}"
    if len(present) < len(others):
        return "P"
    canons = {cluster.rows[o].canon for o in present}
    return "A" if len(canons) == 1 else "C"


# --- Report ---------------------------------------------------------------------------


def _set_summary(rows: list[Row]) -> str:
    mt = Counter(r.mention.mention_type for r in rows)
    multi = sum(r.mention.start_line != r.mention.end_line for r in rows)
    distinct = len({(r.mention.category, r.mention.canonical) for r in rows})
    return (
        f"{len(rows)} mentions ({multi} multi-line), {distinct} distinct canonicals; "
        + ", ".join(f"{k} {v}" for k, v in mt.most_common())
    )


def _loc(c: Cluster) -> str:
    sl, st, el, et = c.span
    tail = f"{st}-{et}" if sl == el else f"{st}-{el}.{et}"
    return f"{c.canticle[:3]}{c.canto:02d}:{sl}.{tail}"


def compare(
    dirs: dict[str, Path],
    canticles: list[str],
    spec: str | None,
    out_path: Path | None = None,
) -> int:
    labels = list(dirs)
    base, others = labels[0], labels[1:]
    clusters, all_rows = build_clusters(dirs, canticles, spec)

    print("== sets")
    for label in labels:
        print(f"{label:>12}: {dirs[label]}  {_set_summary(all_rows[label])}")

    overlap_index: dict[str, dict] = {o: defaultdict(list) for o in others}
    for o in others:
        for r in all_rows[o]:
            overlap_index[o][(r.canticle, r.canto)].append(r.span)

    labeled: list[tuple[Cluster, str]] = [
        (c, f"B:{baseline_verdict(c, base, others, overlap_index)}")
        if base in c.rows
        else (c, model_class(c, others))
        for c in clusters
    ]
    verdicts = [(c, k[2:]) for c, k in labeled if k.startswith("B:")]
    classes = [(c, k) for c, k in labeled if not k.startswith("B:")]

    print(f"\n== baseline rows ({base}) by verdict of {', '.join(others)}")
    vc = Counter(v for _, v in verdicts)
    for name, desc in BASELINE_VERDICTS:
        print(f"{vc[name]:>6}  {name:<12} {desc}")

    print(f"\n== rows not in {base}, by agreement of {', '.join(others)}")
    cc = Counter(k for _, k in classes)
    for name in sorted(cc):
        print(f"{cc[name]:>6}  {name}")

    if out_path is not None:
        with out_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\", lineterminator="\n")
            header = ["loc", "class", "text"]
            for label in labels:
                header += [f"{label}.span", f"{label}.type", f"{label}.category", f"{label}.canonical"]
            w.writerow(header)
            for c, k in labeled:
                cells = [_loc(c), k, c.text()]
                for label in labels:
                    r = c.rows.get(label)
                    if r is None:
                        cells += ["", "", "", ""]
                    else:
                        m = r.mention
                        cells += [m.text, m.mention_type, m.category, m.canonical]
                w.writerow(cells)
        print(f"\nwrote {out_path} ({len(labeled)} rows)")
    return 0

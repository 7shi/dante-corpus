#!/usr/bin/env python3
"""Entity Mention Layer driver for Dante's Divina Commedia.

Supports:
- `--check`: mechanically validate `entity/<canticle>/NN.tsv` (0 model calls).
- `--stats`: print corpus-wide mention counts by `mention_type` and `category` (0 model calls).
- `--index`: aggregate `entity/<canticle>/NN.tsv` into `entity/index.tsv` by canonical entity.
- `--compare DIR [DIR ...]`: compare entity sets laid out like `entity/` (first = baseline) after
  span/canonical normalization (`entity/compare.py`); `--compare-out` writes a row-level TSV.
- `--merge SEED MODEL [MODEL ...]`: build the adopted data from a seed set and model sets with
  scope rules and the review file `entity/review.tsv` (`entity/merge.py`); writes
  `entity/<canticle>/NN.tsv` once no row awaits review, `--merge-draft` lists those rows.
- `--bootstrap`: deterministically build `entity/<canticle>/NN.tsv` from `proper_noun/`,
  Layer-2 `morph/`, Layer-4 `dep/`, and the scholarly Dante gazetteer (`entity/gazetteer.py`).
- `-m MODEL`: run an LLM refinement/extraction pass over sentence units (`dep.sentence_groups`)
  via `dante_corpus.harness` (`CorpusRunner` + `EntityAdapter`), mechanically gated by
  `dante_corpus.entity.validate_entities` with per-unit disk durability and JSONL logging.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Sequence

_ENTITY_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _ENTITY_DIR.parent
if str(_ENTITY_DIR) not in sys.path:
    sys.path.insert(0, str(_ENTITY_DIR))

from dante_corpus import api, dep, entity, morph  # noqa: E402
from dante_corpus.harness import (  # noqa: E402
    CantoContext,
    CorpusRunner,
    RunConfig,
    UnitRunResult,
    UnitSpec,
    add_harness_args,
    config_from_args,
    load_prompts,
)
import compare  # noqa: E402
import merge  # noqa: E402
from gazetteer import extract_canto_mentions_bootstrap  # noqa: E402

PROPER_NOUN_DIR = _ROOT_DIR / "proper_noun"
CANTICLE_ABBREV = {"inferno": "i", "purgatorio": "pu", "paradiso": "pa"}

PROMPTS = load_prompts(_ENTITY_DIR)
SYSTEM_PROMPT = PROMPTS["System Prompt"]


def load_proper_noun_seed(canticle: str, number: int) -> dict[int, list[str]]:
    path = PROPER_NOUN_DIR / canticle / f"{number:02d}.tsv"
    if not path.exists():
        return {}
    out: dict[int, list[str]] = {}
    for row in path.read_text(encoding="utf-8").splitlines():
        if not row.strip():
            continue
        parts = row.split("\t")
        lno = int(parts[0])
        out[lno] = [p for p in parts[1:] if p]
    return out


def unit_groups(nos: list[int], texts: list[str]) -> list[list[int]]:
    """The canto's sentence units (`dep.sentence_groups`), shared by bootstrap and LLM runs."""
    return [list(g) for g in dep.sentence_groups(nos, texts, dep.MAX_UNIT_LINES)]


def bootstrap_canto(canticle: str, number: int, force: bool = False) -> int:
    if not force and entity.has_entities(canticle, number):
        return len(entity.load_entities(canticle, number))
    c = api.canto(canticle, number)
    lines = c.lines()
    nos = [l.no for l in lines]
    texts = [l.text for l in lines]
    pn_seed = load_proper_noun_seed(canticle, number)
    m_map = morph.load_morph(canticle, number)
    d_map = dep.load_dep(canticle, number)
    mentions = extract_canto_mentions_bootstrap(nos, texts, pn_seed, m_map, d_map)
    starts = {m.start_line for m in mentions}
    empty_units = [g[0] for g in unit_groups(nos, texts) if not starts & set(g)]
    entity.write_entities(canticle, number, mentions, empty_units=empty_units)
    return len(mentions)


def check_cantos(
    canticles: list[str], spec: str | None, show_stats: bool = False, strict: bool = False,
) -> int:
    hard = 0
    soft = 0
    total_mentions = 0
    multi_line = 0
    by_type: Counter[str] = Counter()
    by_cat: Counter[str] = Counter()
    distinct_canonicals: set[tuple[str, str]] = set()

    for canticle in canticles:
        for number in api.select_cantos(canticle, spec):
            if not entity.has_entities(canticle, number):
                print(f"{canticle} {number}: missing artifact", file=sys.stderr)
                hard += 1
                continue
            c = api.canto(canticle, number)
            lines = c.lines()
            nos = [l.no for l in lines]
            texts = [l.text for l in lines]
            mentions = entity.load_entities(canticle, number)
            total_mentions += len(mentions)
            for m in mentions:
                by_type[m.mention_type] += 1
                by_cat[m.category] += 1
                distinct_canonicals.add((m.category, m.canonical))
                if m.start_line != m.end_line:
                    multi_line += 1
            violations = entity.validate_entities(
                nos, texts, mentions, morph.load_morph(canticle, number),
                dep.load_dep(canticle, number),
            )
            for v in violations:
                if v.kind == "tag":
                    soft += 1
                else:
                    hard += 1
                print(f"{canticle} {number}:{v.line} [{v.kind}] {v.detail}")

    print(f"check complete: {hard} hard, {soft} soft violation(s)")
    if show_stats:
        print(
            f"mentions: {total_mentions} total ({multi_line} multi-line), "
            f"{len(distinct_canonicals)} distinct canonical entities"
        )
        print("by mention_type:", dict(by_type.most_common()))
        print("by category:", dict(by_cat.most_common()))
    return 1 if hard > 0 or (strict and soft > 0) else 0


def build_index(canticles: list[str], spec: str | None) -> Path:
    entries: dict[tuple[str, str], list[tuple[tuple[int, int, int, int], str, str, str]]] = defaultdict(list)
    cant_order = {name: idx for idx, name in enumerate(("inferno", "purgatorio", "paradiso"))}

    for canticle in canticles:
        abbrev = CANTICLE_ABBREV[canticle]
        c_idx = cant_order[canticle]
        for number in api.select_cantos(canticle, spec):
            if not entity.has_entities(canticle, number):
                continue
            for m in entity.load_entities(canticle, number):
                loc = (
                    f"{abbrev}:{number}:{m.start_line}.{m.start_token}"
                    if (m.start_line, m.start_token) == (m.end_line, m.end_token)
                    else (
                        f"{abbrev}:{number}:{m.start_line}.{m.start_token}-{m.end_token}"
                        if m.start_line == m.end_line
                        else f"{abbrev}:{number}:{m.start_line}.{m.start_token}-{m.end_line}.{m.end_token}"
                    )
                )
                sort_key = (c_idx, number, m.start_line, m.start_token)
                entries[(m.canonical, m.category)].append((sort_key, loc, m.mention_type, m.text))

    out_path = _ENTITY_DIR / "index.tsv"
    lines = ["canonical\tcategory\tcount\tmention_types\tsurfaces\tlocations"]
    for (canonical, category) in sorted(entries, key=lambda k: (k[0].lower(), k[1])):
        items = sorted(entries[(canonical, category)], key=lambda x: x[0])
        mtypes = ",".join(sorted({x[2] for x in items}))
        surfaces = " | ".join(sorted({x[3] for x in items}))
        locs = " ".join(x[1] for x in items)
        lines.append(f"{canonical}\t{category}\t{len(items)}\t{mtypes}\t{surfaces}\t{locs}")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{out_path}: {len(entries)} canonical entities indexed.")
    return out_path


def parse_llm_unit_reply(
    reply_text: str,
    unit_nos: list[int],
    text_by_no: dict[int, str],
) -> tuple[list[entity.EntityMention] | None, str]:
    """Parse an LLM reply for one sentence unit into `EntityMention` rows (no exceptions)."""
    unit_set = set(unit_nos)
    cleaned = [
        ln.strip()
        for ln in reply_text.strip().splitlines()
        if ln.strip() and not ln.strip().startswith("```")
    ]
    if not cleaned:
        return None, "empty response (expected TAB-separated rows or NONE)"
    if cleaned == ["NONE"]:
        return [], ""

    mentions: list[entity.EntityMention] = []
    for raw in cleaned:
        parts = [p.strip() for p in raw.split("\t")]
        if len(parts) != 7:
            return None, f"expected 7 TAB-separated columns, got {len(parts)} in {raw!r}"
        if not all(p.isdigit() for p in parts[:4]):
            return None, f"non-integer coordinates in {raw!r}"
        sl, st, el, et = (int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3]))
        if sl not in unit_set or el not in unit_set:
            return None, f"span ({sl}.{st}-{el}.{et}) outside unit lines {unit_nos[0]}-{unit_nos[-1]}"
        expected_txt = entity.expected_span_text(text_by_no, sl, st, el, et)
        if expected_txt is None:
            return None, f"out-of-bounds token coordinates ({sl}.{st}-{el}.{et})"
        mentions.append(
            entity.EntityMention(
                start_line=sl,
                start_token=st,
                end_line=el,
                end_token=et,
                text=expected_txt,
                mention_type=parts[4],
                category=parts[5],
                canonical=parts[6],
            )
        )
    return mentions, ""


class EntityAdapter:
    """`dante_corpus.harness.LayerAdapter` for the Entity Mention Layer."""

    name = "entity"

    def __init__(self, *, base_dir: Path | None = None, max_units: int | None = None):
        self.base_dir = base_dir
        self.max_units = max_units

    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def prompt_digest(self) -> str:
        return PROMPTS.digest()

    def load_canto(
        self, canticle: str, canto: int, *, force: bool = False
    ) -> CantoContext:
        c = api.canto(canticle, canto)
        lines = c.lines()
        nos_all = [l.no for l in lines]
        texts_all = [l.text for l in lines]
        text_by_no = dict(zip(nos_all, texts_all))
        morph_by_no = morph.load_morph(canticle, canto)
        dep_by_no = dep.load_dep(canticle, canto)
        seed_all = extract_canto_mentions_bootstrap(
            nos_all,
            texts_all,
            load_proper_noun_seed(canticle, canto),
            morph_by_no,
            dep_by_no,
        )
        groups = unit_groups(nos_all, texts_all)
        if self.max_units is not None:
            groups = groups[: self.max_units]

        # Resume checkpoint is the TSV itself: a unit is processed iff one of its lines holds
        # a row (a mention or a zero-mention sentinel). The JSONL log is never consulted.
        existing: tuple[entity.EntityMention, ...] = ()
        row_lines: frozenset[int] = frozenset()
        if not force and entity.has_entities(canticle, canto, base_dir=self.base_dir):
            existing = entity.load_entities(canticle, canto, base_dir=self.base_dir)
            row_lines = entity.load_row_lines(canticle, canto, base_dir=self.base_dir)

        units: list[UnitSpec] = []
        # Only processed units are kept here and written back: an unprocessed unit must leave
        # no row in the TSV, or a resumed run would take it as done.
        mentions_by_unit: dict[str, list[entity.EntityMention]] = {}
        settled: set[str] = set()

        for group in groups:
            gset = set(group)
            unit_seeds = [
                m for m in seed_all if m.start_line in gset and m.end_line in gset
            ]
            spec = UnitSpec(
                canticle=canticle,
                canto=canto,
                line_start=group[0],
                line_end=group[-1],
                payload={
                    "unit_nos": list(group),
                    "text_by_no": text_by_no,
                    "morph_by_no": morph_by_no,
                    "dep_by_no": dep_by_no,
                },
                initial=unit_seeds,
            )
            units.append(spec)
            if gset & row_lines:
                mentions_by_unit[spec.unit_id] = [
                    m for m in existing if m.start_line in gset
                ]
                settled.add(spec.unit_id)

        return CantoContext(
            canticle=canticle,
            canto=canto,
            nos=nos_all,
            units=units,
            settled_units=settled,
            state={
                "mentions_by_unit": mentions_by_unit,
                "unit_starts": {u.unit_id: u.line_start for u in units},
            },
        )

    def build_user_prompt(
        self,
        unit: UnitSpec,
        current: list[entity.EntityMention] | None,
        feedback: str | None,
    ) -> str:
        unit_nos: list[int] = unit.payload["unit_nos"]
        text_by_no: dict[int, str] = unit.payload["text_by_no"]
        tok_lines = []
        for no in unit_nos:
            toks = " ".join(
                f"{i}:{t}"
                for i, (t, _, _) in enumerate(entity.alpha_token_offsets(text_by_no[no]), 1)
            )
            tok_lines.append(f"{no}: {text_by_no[no]}\n   tokens: {toks}")

        seed_rows = current or []
        seed_str = (
            "\n".join(
                f"{m.start_line}\t{m.start_token}\t{m.end_line}\t{m.end_token}\t"
                f"{m.mention_type}\t{m.category}\t{m.canonical}\t({m.text})"
                for m in seed_rows
            )
            if seed_rows
            else "(none)"
        )
        parts = [
            f"Passage: {unit.canticle.capitalize()} Canto {unit.canto} "
            f"(lines {unit.line_start}-{unit.line_end})",
            "Lines and tokens:\n" + "\n".join(tok_lines),
            "Current / seed mentions (keep, refine, or add missing mentions):\n" + seed_str,
        ]
        if feedback:
            parts.append(feedback)
        return "\n\n".join(parts)

    def parse(
        self, text: str, unit: UnitSpec
    ) -> tuple[list[entity.EntityMention] | None, str]:
        return parse_llm_unit_reply(
            text, unit.payload["unit_nos"], unit.payload["text_by_no"]
        )

    def validate(
        self, value: list[entity.EntityMention], unit: UnitSpec
    ) -> tuple[Sequence[morph.Violation], Sequence[morph.Violation]]:
        unit_nos: list[int] = unit.payload["unit_nos"]
        text_by_no: dict[int, str] = unit.payload["text_by_no"]
        unit_texts = [text_by_no[no] for no in unit_nos]
        violations = entity.validate_entities(
            unit_nos, unit_texts, value, unit.payload.get("morph_by_no"),
            unit.payload.get("dep_by_no"),
        )
        hard = [v for v in violations if v.kind != "tag"]
        soft = [v for v in violations if v.kind == "tag"]
        return hard, soft

    def summarize_value(self, value: list[entity.EntityMention]) -> str:
        return f"{len(value)} mention(s)"

    def save_unit(
        self,
        ctx: CantoContext,
        unit: UnitSpec,
        result: UnitRunResult[list[entity.EntityMention]],
    ) -> None:
        # A failed unit is not written, so it stays pending and is retried on the next run.
        if not result.passed or result.value is None:
            return
        mentions_by_unit: dict[str, list[entity.EntityMention]] = ctx.state[
            "mentions_by_unit"
        ]
        mentions_by_unit[unit.unit_id] = list(result.value)
        unit_starts: dict[str, int] = ctx.state["unit_starts"]
        all_mentions = [m for items in mentions_by_unit.values() for m in items]
        empty_units = [
            unit_starts[uid] for uid, items in mentions_by_unit.items() if not items
        ]
        entity.write_entities(
            ctx.canticle,
            ctx.canto,
            all_mentions,
            base_dir=self.base_dir,
            empty_units=empty_units,
        )


def run_llm_extraction(
    canticles: list[str],
    args: argparse.Namespace,
    *,
    generate=None,
    base_dir: Path | None = None,
) -> int:
    """Drive `EntityAdapter` across the selected cantos via `CorpusRunner`."""
    targets = [
        (canticle, number)
        for canticle in canticles
        for number in api.select_cantos(canticle, args.canto)
    ]
    config: RunConfig = config_from_args(args)
    adapter = EntityAdapter(base_dir=base_dir)
    report = CorpusRunner().run(
        targets, adapter=adapter, config=config, generate=generate
    )
    return 0 if report.gate_passed else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Entity Mention Layer driver (check, stats, bootstrap, index, LLM build)"
    )
    parser.add_argument("canticles", nargs="+", choices=["inferno", "purgatorio", "paradiso"])
    parser.add_argument("-c", "--canto", help=api.CANTO_SPEC_HELP)
    parser.add_argument("--check", action="store_true", help="Validate entity TSVs (no model call)")
    parser.add_argument("--strict", action="store_true", help="with --check: also fail (exit 1) on soft violations")
    parser.add_argument("--stats", action="store_true", help="Validate and report mention statistics")
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="Deterministically build entity TSVs from proper_noun + morph + dep + gazetteer",
    )
    parser.add_argument(
        "--index",
        action="store_true",
        help="Aggregate entity/index.tsv across selected cantos",
    )
    parser.add_argument(
        "--compare",
        nargs="+",
        metavar="DIR",
        help="Compare entity sets (directories laid out like entity/); the first is the baseline",
    )
    parser.add_argument(
        "--compare-out",
        type=Path,
        metavar="TSV",
        help="With --compare: write the row-level comparison to this TSV",
    )
    parser.add_argument(
        "--merge",
        nargs="+",
        metavar="DIR",
        help="Build entity/<canticle>/ from a seed set and model sets (first = seed, last = preferred)",
    )
    parser.add_argument(
        "--review",
        type=Path,
        default=_ENTITY_DIR / "review.tsv",
        metavar="TSV",
        help="With --merge: review decisions (default: entity/review.tsv)",
    )
    parser.add_argument(
        "--merge-draft",
        type=Path,
        metavar="TSV",
        help="With --merge: write the rows awaiting review, with defaults and context",
    )
    parser.add_argument(
        "--merge-dry-run",
        action="store_true",
        help="With --merge: report only, do not write entity/<canticle>/",
    )
    add_harness_args(
        parser,
        default_model=None,
        default_max_turns=3,
        expose_temperature=True,
        default_temperature=0.2,
    )
    args = parser.parse_args()

    if err := api.check_canto_spec(args.canticles, args.canto):
        parser.error(err)

    for opt in ("compare", "merge"):
        names = getattr(args, opt)
        if not names:
            continue
        if len(names) < 2:
            parser.error(f"--{opt} needs at least two directories")
        dirs: dict[str, Path] = {}
        for d in names:
            path = Path(d)
            label = path.name or str(path)
            if label in dirs:
                parser.error(f"--{opt}: duplicate directory name {label!r}")
            dirs[label] = path
        if opt == "compare":
            return compare.compare(dirs, args.canticles, args.canto, args.compare_out)
        return merge.merge(
            dirs,
            args.canticles,
            args.canto,
            args.review,
            None if args.merge_dry_run else entity.ENTITY_DIR,
            args.merge_draft,
            unit_groups,
        )

    rc = 0
    if args.bootstrap:
        total = 0
        cantos_n = 0
        for canticle in args.canticles:
            for number in api.select_cantos(canticle, args.canto):
                total += bootstrap_canto(canticle, number, force=args.force)
                cantos_n += 1
        print(f"Bootstrapped {total} entity mentions across {cantos_n} canto(s).")

    if args.model or args.dry_run:
        rc = run_llm_extraction(args.canticles, args)

    if args.index:
        build_index(args.canticles, args.canto)

    if args.check or args.stats or not (args.bootstrap or args.model or args.dry_run or args.index):
        rc = check_cantos(args.canticles, args.canto, show_stats=args.stats, strict=args.strict)

    return rc


if __name__ == "__main__":
    sys.exit(main())

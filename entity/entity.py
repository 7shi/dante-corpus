#!/usr/bin/env python3
"""Entity Mention Layer driver for Dante's Divina Commedia.

Supports:
- `--check`: mechanically validate `entity/<canticle>/NN.tsv` (0 model calls).
- `--stats`: print corpus-wide mention counts by `mention_type` and `category` (0 model calls).
- `--index`: aggregate `entity/<canticle>/NN.tsv` into `entity/index.tsv` by canonical entity.
- `--bootstrap`: deterministically build `entity/<canticle>/NN.tsv` from `proper_noun/`,
  Layer-2 `morph/`, Layer-4 `dep/`, and the scholarly Dante gazetteer (`entity/gazetteer.py`).
- `-m MODEL`: run an LLM refinement/extraction pass over sentence units (`dep.sentence_groups`)
  via `llm7shi`, mechanically gated by `dante_corpus.entity.validate_entities`.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

_ENTITY_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _ENTITY_DIR.parent
if str(_ENTITY_DIR) not in sys.path:
    sys.path.insert(0, str(_ENTITY_DIR))

from dante_corpus import api, dep, entity, morph  # noqa: E402
from gazetteer import extract_canto_mentions_bootstrap  # noqa: E402

PROPER_NOUN_DIR = _ROOT_DIR / "proper_noun"
CANTICLE_ABBREV = {"inferno": "i", "purgatorio": "pu", "paradiso": "pa"}

LLM_PROMPT_TEMPLATE = """Below is a consecutive sentence unit from Dante's Divine Comedy ({canticle} Canto {canto}),
with 1-based line numbers and 1-based alpha tokens per line.

Extract all entity mentions in this unit:
1. `proper`: literal proper nouns (people, deities, creatures/demons, places/rivers/afterlife realms, noble families, stars/planets, titles of works).
2. `periphrasis`: epithets, titles, or periphrases referring to a specific named entity (e.g. "quel giusto / figliuol d'Anchise" -> Enea, "il cantor de lo Spirito Santo" -> Davide, "re de l'universo" -> Dio). May span across a line break.
3. `demonym`: peoples, civic demonyms, religious groups, or factions (e.g. "lombardi" -> Lombardi, "Guelfi" -> Guelfi).

Do NOT extract ordinary common nouns or bare pronouns ("io", "tu", "lui").

Categories (closed set): PERSON, DEITY, CREATURE, PLACE, GROUP, ASTRONOMY, WORK, OTHER.

Lines and tokens:
{token_listing}

Existing seed mentions (keep or refine if accurate):
{seed_listing}

Output one TAB-separated row per mention (and NOTHING ELSE — no header, no markdown fence, no commentary):
start_line<TAB>start_token<TAB>end_line<TAB>end_token<TAB>mention_type<TAB>category<TAB>canonical

If the unit contains no entity mentions at all, output the single word: NONE"""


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
    entity.write_entities(canticle, number, mentions)
    return len(mentions)


def check_cantos(canticles: list[str], spec: str | None, show_stats: bool = False) -> int:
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
            violations = entity.validate_entities(nos, texts, mentions)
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
    return 1 if hard > 0 else 0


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
    """Parse and mechanically validate an LLM reply for one sentence unit."""
    unit_set = set(unit_nos)
    cleaned = [
        ln.strip()
        for ln in reply_text.strip().splitlines()
        if ln.strip() and not ln.strip().startswith("```")
    ]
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

    unit_texts = [text_by_no[no] for no in unit_nos]
    violations = entity.validate_entities(unit_nos, unit_texts, mentions)
    if violations:
        v0 = violations[0]
        return None, f"line {v0.line} [{v0.kind}]: {v0.detail}"
    return mentions, ""


def run_llm_extraction(canticles: list[str], args: argparse.Namespace) -> int:
    """Lazy-import `llm7shi` and refine/extract entity mentions unit-by-unit."""
    from llm7shi import Client
    from llm7shi.statusline import StatusLine

    class UnitEntityClient(Client):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.unit_nos: list[int] = []
            self.text_by_no: dict[int, str] = {}
            self.parsed: list[entity.EntityMention] | None = None
            self.problem: str = ""

        def should_retry(self, resp, schema=None) -> str | None:
            self.parsed, self.problem = None, ""
            reason = super().should_retry(resp, schema)
            if reason is not None:
                self.problem = reason
                return reason
            self.parsed, self.problem = parse_llm_unit_reply(
                resp.text, self.unit_nos, self.text_by_no
            )
            return self.problem or None

    ui = StatusLine()
    client = UnitEntityClient(
        model=args.model,
        include_thoughts=args.think,
        temperature=args.temperature,
        file=ui.stream,
        show_params=False,
        keep_history=False,
    )

    for canticle in canticles:
        all_cantos = api.cantos(canticle)
        for number in api.select_cantos(canticle, args.canto):
            if not args.force and entity.has_entities(canticle, number):
                ui.log(f"✓ {canticle} {number}: skipped (exists; pass --force to regenerate)")
                continue
            c = api.canto(canticle, number)
            lines = c.lines()
            nos_all = [l.no for l in lines]
            texts_all = [l.text for l in lines]
            text_by_no = dict(zip(nos_all, texts_all))
            seed_all = extract_canto_mentions_bootstrap(
                nos_all,
                texts_all,
                load_proper_noun_seed(canticle, number),
                morph.load_morph(canticle, number),
                dep.load_dep(canticle, number),
            )

            collected: list[entity.EntityMention] = []
            units = dep.sentence_groups(nos_all, texts_all, dep.MAX_UNIT_LINES)
            label = f"{canticle.capitalize()} {number}/{len(all_cantos)}"
            with ui.progress(len(lines), label=label, dual=True) as prog:
                for unit in units:
                    prog.update(unit[0])
                    tok_lines = []
                    for no in unit:
                        toks = " ".join(
                            f"{i}:{t}"
                            for i, (t, _, _) in enumerate(entity.alpha_token_offsets(text_by_no[no]), 1)
                        )
                        tok_lines.append(f"{no}: {text_by_no[no]}\n   tokens: {toks}")
                    unit_seeds = [m for m in seed_all if m.start_line in unit and m.end_line in unit]
                    seed_str = (
                        "\n".join(
                            f"{m.start_line}\t{m.start_token}\t{m.end_line}\t{m.end_token}\t{m.mention_type}\t{m.category}\t{m.canonical}\t({m.text})"
                            for m in unit_seeds
                        )
                        if unit_seeds
                        else "(none)"
                    )
                    prompt = LLM_PROMPT_TEMPLATE.format(
                        canticle=canticle.capitalize(),
                        canto=number,
                        token_listing="\n".join(tok_lines),
                        seed_listing=seed_str,
                    )
                    client.unit_nos = unit
                    client.text_by_no = text_by_no
                    ui.log("")
                    client(prompt)
                    ui.stream.end()
                    if client.parsed is not None:
                        collected.extend(client.parsed)
                    else:
                        ui.stream.error(
                            f"✗ {canticle} {number} lines {unit[0]}-{unit[-1]} fell back to seed: {client.problem}"
                        )
                        collected.extend(unit_seeds)
            entity.write_entities(canticle, number, collected)
            ui.log(f"✓ {canticle} {number}: wrote {len(collected)} entity mentions")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Entity Mention Layer driver (check, stats, bootstrap, index, LLM build)")
    parser.add_argument("canticles", nargs="+", choices=["inferno", "purgatorio", "paradiso"])
    parser.add_argument("-c", "--canto", help=api.CANTO_SPEC_HELP)
    parser.add_argument("--check", action="store_true", help="Validate entity TSVs (no model call)")
    parser.add_argument("--stats", action="store_true", help="Validate and report mention statistics")
    parser.add_argument("--bootstrap", action="store_true", help="Deterministically build entity TSVs from proper_noun + morph + dep + gazetteer")
    parser.add_argument("--index", action="store_true", help="Aggregate entity/index.tsv across selected cantos")
    parser.add_argument("--force", action="store_true", help="Overwrite existing canto TSVs during --bootstrap or -m build")
    parser.add_argument("-m", "--model", help="LLM model for unit-level extraction/refinement via llm7shi")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--think", action="store_true")
    args = parser.parse_args()

    if err := api.check_canto_spec(args.canticles, args.canto):
        parser.error(err)

    rc = 0
    if args.bootstrap:
        total = 0
        cantos_n = 0
        for canticle in args.canticles:
            for number in api.select_cantos(canticle, args.canto):
                total += bootstrap_canto(canticle, number, force=args.force)
                cantos_n += 1
        print(f"Bootstrapped {total} entity mentions across {cantos_n} canto(s).")

    if args.model:
        rc = run_llm_extraction(args.canticles, args)

    if args.index:
        build_index(args.canticles, args.canto)

    if args.check or args.stats or not (args.bootstrap or args.model or args.index):
        rc = check_cantos(args.canticles, args.canto, show_stats=args.stats)

    return rc


if __name__ == "__main__":
    sys.exit(main())

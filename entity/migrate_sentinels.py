#!/usr/bin/env python3
"""One-off migration: add zero-mention sentinel rows to entity TSVs written before sentinels.

Older `entity.py` runs left no row for a processed sentence unit with no mentions, so a resumed
run cannot tell it from an unprocessed one. This script backfills a sentinel (`L 0 L 0`) for
each such unit, judging from the TSVs alone:

- A canto is complete when a later canto (in run order: inferno, purgatorio, paradiso; canto
  number ascending) has a TSV in the same directory: every zero-mention unit gets a sentinel.
- The last canto present may be partial: units are processed in order, so only zero-mention
  units before the last unit holding a row get a sentinel; later ones stay pending.
- `--all-complete` treats every canto as complete (use it when the run that wrote the
  directory is known to have finished its last canto).

Mentions are kept as they are; running the script again changes nothing.

    uv run entity/migrate_sentinels.py entity entity/gemma4 entity/bootstrap --all-complete
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ENTITY_DIR = Path(__file__).resolve().parent
if str(_ENTITY_DIR) not in sys.path:
    sys.path.insert(0, str(_ENTITY_DIR))

from dante_corpus import api, entity  # noqa: E402
from entity import unit_groups  # noqa: E402

CANTICLES = ("inferno", "purgatorio", "paradiso")


def present_cantos(base_dir: Path) -> list[tuple[str, int]]:
    """TSVs in `base_dir`, in run order."""
    return [
        (canticle, number)
        for canticle in CANTICLES
        for number in api.select_cantos(canticle, None)
        if entity.has_entities(canticle, number, base_dir=base_dir)
    ]


def migrate_canto(base_dir: Path, canticle: str, number: int, complete: bool, dry_run: bool) -> int:
    """Add missing sentinels to one canto; return how many were added."""
    lines = api.canto(canticle, number).lines()
    groups = unit_groups([l.no for l in lines], [l.text for l in lines])
    mentions = entity.load_entities(canticle, number, base_dir=base_dir)
    row_lines = entity.load_row_lines(canticle, number, base_dir=base_dir)
    mention_lines = {m.start_line for m in mentions}

    has_row = [bool(set(g) & row_lines) for g in groups]
    if complete:
        processed = len(groups)
    else:
        processed = max((i + 1 for i, hit in enumerate(has_row) if hit), default=0)

    existing_sentinels = row_lines - mention_lines
    new_sentinels = [
        g[0] for g, hit in zip(groups[:processed], has_row[:processed]) if not hit
    ]
    if new_sentinels and not dry_run:
        entity.write_entities(
            canticle,
            number,
            mentions,
            base_dir=base_dir,
            empty_units=sorted(existing_sentinels | set(new_sentinels)),
        )
    return len(new_sentinels)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dirs", nargs="+", type=Path, help="Directories holding <canticle>/NN.tsv")
    parser.add_argument("--all-complete", action="store_true", help="Treat every canto as complete")
    parser.add_argument("-n", "--dry-run", action="store_true", help="Report without writing")
    args = parser.parse_args()

    for base_dir in args.dirs:
        cantos = present_cantos(base_dir.resolve())
        added = 0
        for i, (canticle, number) in enumerate(cantos):
            complete = args.all_complete or i < len(cantos) - 1
            n = migrate_canto(base_dir.resolve(), canticle, number, complete, args.dry_run)
            if n:
                print(f"{base_dir} {canticle} {number}: +{n} sentinel(s)"
                      + ("" if complete else " (last canto, partial rule)"))
            added += n
        verb = "would add" if args.dry_run else "added"
        print(f"{base_dir}: {len(cantos)} canto(s), {verb} {added} sentinel(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python
"""Check and read the coreference of the annotations. No model is called.

  uv run python coref/layer.py check                     # all cantos
  uv run python coref/layer.py check inferno -c 10 --notes       # also what should be read
  uv run python coref/layer.py show inferno -c 10        # the verse, and who is meant
  uv run python coref/layer.py show inferno -c 10 --annotation-root tmp/drafts/annotations
"""
from __future__ import annotations

import argparse
from pathlib import Path

from dante_corpus import api as dc_api
from dante_corpus import glossary as dc_glossary
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.frame import Frame
from dante_corpus.coref.layer import Figures, check


def read(args, canticle: str, number: int):
    canto = dc_api.canto(canticle, number, annotation_root=args.annotation_root)
    return list(canto.coref()), Frame(CantoIndex(canticle, number, canto))

def make_check(args, canticle: str, canto: int) -> bool:
    names = {canonical for canonical, _ in dc_glossary.entity_glossary()} | {"Dante", "mondo dei vivi"}
    errors, notes = check(*read(args, canticle, canto), names)
    print(f"{canticle} {canto}: {len(errors)} errors, {len(notes)} to read")
    for x in errors:
        print(f"  error  {x}")
    for x in notes if args.notes else ():
        print(f"  read   {x}")
    return not errors


def make_show(args, canticle: str, canto: int) -> bool:
    rows, frame = read(args, canticle, canto)
    figures, at = Figures(rows, frame), {}
    first = {qc.span.quote_id: qc.span.start_line for qc in frame.adapter.quote_contexts}
    for r in rows:
        line = int(r.coord.split(".")[0]) if r.coord[0].isdigit() else first[r.coord.partition(":")[2]]
        at.setdefault(line, []).append(r)
    for line in frame.canto.lines():
        print(f"{line.no:3} {line.text}")
        for r in at.get(line.no, ()):
            print(f"      {r.coord:16} {r.word:14} {r.target:28} {figures.describe(r.coord)}")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("check", "show"))
    ap.add_argument("canticles", nargs="*", metavar="canticle", help="inferno / purgatorio / paradiso (default: all)")
    ap.add_argument("-c", "--cantos", help=dc_api.CANTO_SPEC_HELP)
    ap.add_argument("--annotation-root", type=Path, help="read a draft instead of the accepted annotations")
    ap.add_argument("--notes", action="store_true", help="check: also list what should be read")
    args = ap.parse_args()
    canticles = args.canticles or list(dc_api.VALID_CANTICLES)
    if bad := set(canticles) - set(dc_api.VALID_CANTICLES):
        ap.error(f"unknown canticle: {', '.join(bad)}")
    if args.command != "check" and not (args.canticles and args.cantos):
        ap.error("name a canticle and its cantos")
    if err := dc_api.check_canto_spec(canticles, args.cantos):
        ap.error(err)
    run = {"check": make_check, "show": make_show}[args.command]
    return 0 if all([run(args, c, n) for c in canticles for n in dc_api.select_cantos(c, args.cantos)]) else 1


if __name__ == "__main__":
    raise SystemExit(main())

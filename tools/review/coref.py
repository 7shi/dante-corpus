#!/usr/bin/env python
"""List the coreference rows worth reading again. They may be right. No model is called.

  uv run python tools/review/coref.py                       # how many there are in each canto
  uv run python tools/review/coref.py inferno -c 10 --list  # which, and why
  uv run python tools/review/coref.py inferno -c 10 --list --annotation-root tmp/drafts/annotations

`dante-corpus check` reports the errors, `dante-corpus text coref` shows who is meant.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from dante_corpus import api as dc_api
from dante_corpus import glossary as dc_glossary
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.frame import Frame
from dante_corpus.coref.layer import check


def read(args, canticle: str, number: int):
    canto = dc_api.canto(canticle, number, annotation_root=args.annotation_root)
    return list(canto.coref()), Frame(CantoIndex(canticle, number, canto))


def report(args, canticle: str, canto: int) -> bool:
    names = {canonical for canonical, _ in dc_glossary.entity_glossary()} | {"Dante", "mondo dei vivi"}
    errors, notes = check(*read(args, canticle, canto), names)
    print(f"{canticle} {canto}: {len(errors)} errors, {len(notes)} to read")
    for x in errors:
        print(f"  error  {x}")
    for x in notes if args.list else ():
        print(f"  read   {x}")
    return not errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("canticles", nargs="*", metavar="canticle", help="inferno / purgatorio / paradiso (default: all)")
    ap.add_argument("-c", "--cantos", help=dc_api.CANTO_SPEC_HELP)
    ap.add_argument("--annotation-root", type=Path, help="read a draft instead of the accepted annotations")
    ap.add_argument("--list", action="store_true", help="also say which rows, and why")
    args = ap.parse_args()
    canticles = args.canticles or list(dc_api.VALID_CANTICLES)
    if bad := set(canticles) - set(dc_api.VALID_CANTICLES):
        ap.error(f"unknown canticle: {', '.join(bad)}")
    if err := dc_api.check_canto_spec(canticles, args.cantos):
        ap.error(err)
    return 0 if all([report(args, c, n) for c in canticles for n in dc_api.select_cantos(c, args.cantos)]) else 1


if __name__ == "__main__":
    raise SystemExit(main())

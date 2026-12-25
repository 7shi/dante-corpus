#!/usr/bin/env python
"""Draft, check and read the tables of the coreference layer. No model is called.

  uv run python coref/layer.py draft inferno -c 10       # coref/inferno/10.tsv from the stored answers
  uv run python coref/layer.py check                     # every table there is
  uv run python coref/layer.py check inferno -c 10 --notes       # also what should be read
  uv run python coref/layer.py show inferno -c 10        # the verse, and who is meant
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from dante_corpus import api as dc_api
from dante_corpus import glossary as dc_glossary
from dante_corpus._paths import ROOT_DIR
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.layer import Figures, check, draft, frame_of, layer_path, load, save
from dante_corpus.coref.questions import Questions, Reply, answers_path, load_answers

ANSWERS = ROOT_DIR / "tmp" / "coref" / "answers"


def make_draft(args, canticle: str, canto: int) -> bool:
    path, source = layer_path(canticle, canto), answers_path(args.answers, canticle, canto)
    if path.exists() and not args.force:
        print(f"{canticle} {canto}: {path} exists and may hold corrections; --force replaces it")
        return False
    if not source.exists():
        print(f"{canticle} {canto}: no answers in {source}")
        return False
    questions, stored = Questions(CantoIndex(canticle, canto)), load_answers(source)
    used = missing = stale = 0
    unused = []
    for q in questions.ask():
        rec = stored.get(q.id)
        if rec is None or q.options and rec["answer"] not in {o.node for o in q.options}:
            missing += 1
            continue
        used += 1
        stale += rec["digest"] != q.digest
        questions.answer(q, Reply(rec["answer"], rec["line"]))
        if q.kind == "Identity" and not questions.is_proper(rec["answer"]) and re.search(r"\b[A-ZÀ-Þ]", rec["answer"]):
            unused.append(f"{q.node}: {rec['answer']}")
    rows = draft(questions)
    save(path, rows)
    print(f"{canticle} {canto}: {len(rows)} rows from {used} answers"
          + (f"; {missing} questions without an answer" if missing else "")
          + (f"; {stale} answers to a question that reads differently now" if stale else ""))
    for x in unused:                    # *il padre di Guido Cavalcanti*: he may have a name of his own
        print(f"  described, not named: {x}")
    for c in questions.frame.conflicts:
        print(f"  not joined, two names: {c.a} / {c.b} ({c.why})")
    return True


def make_check(args, canticle: str, canto: int) -> bool:
    path = layer_path(canticle, canto)
    if not path.exists():
        return True
    names = {canonical for canonical, _ in dc_glossary.entity_glossary()} | {"Dante"}
    errors, notes = check(load(path), frame_of(canticle, canto), names)
    print(f"{canticle} {canto}: {len(errors)} errors, {len(notes)} to read")
    for x in errors:
        print(f"  error  {x}")
    for x in notes if args.notes else ():
        print(f"  read   {x}")
    return not errors


def make_show(args, canticle: str, canto: int) -> bool:
    path = layer_path(canticle, canto)
    if not path.exists():
        print(f"no table: {path}")
        return False
    rows, frame = load(path), frame_of(canticle, canto)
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
    ap.add_argument("command", choices=("draft", "check", "show"))
    ap.add_argument("canticles", nargs="*", metavar="canticle", help="inferno / purgatorio / paradiso (default: all)")
    ap.add_argument("-c", "--cantos", help=dc_api.CANTO_SPEC_HELP)
    ap.add_argument("--answers", type=Path, default=ANSWERS, help="draft: folder that holds <canticle>/NN.jsonl")
    ap.add_argument("--force", action="store_true", help="draft: replace a table that exists")
    ap.add_argument("--notes", action="store_true", help="check: also list what should be read")
    args = ap.parse_args()
    canticles = args.canticles or list(dc_api.VALID_CANTICLES)
    if bad := set(canticles) - set(dc_api.VALID_CANTICLES):
        ap.error(f"unknown canticle: {', '.join(bad)}")
    if args.command != "check" and not (args.canticles and args.cantos):
        ap.error("name a canticle and its cantos")
    if err := dc_api.check_canto_spec(canticles, args.cantos):
        ap.error(err)
    run = {"draft": make_draft, "check": make_check, "show": make_show}[args.command]
    return 0 if all([run(args, c, n) for c in canticles for n in dc_api.select_cantos(c, args.cantos)]) else 1


if __name__ == "__main__":
    raise SystemExit(main())

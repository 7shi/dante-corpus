"""Build driver for the pronoun case annex — a per-step generation script.

Mirrors `morph/morph.py`: the model proposes a Markdown table per chunk of source lines,
the table is aligned to the deterministic positions (`case.align_unit`) and frozen as
`case/<canticle>/NN.tsv`. The runtime API never calls a model.

What differs from Layer 2 is the *unit* and the *scope*. The unit is the parse unit
(`dep.sentence_groups`, derived from the source punctuation alone, not from the `dep/`
artifact) because case is decided by the governing verb, which is frequently on another
line; consecutive units are merged up to `--chunk` lines per call. The scope is every
pronoun-POS token, read off Layer 2's own `pos` column, so a line with no pronoun costs
nothing and produces no rows.

    uv run case.py inferno -m google:gemma-4-31b-it     # all of Inferno (resumes)
    uv run case.py inferno -c 1 -m ...                  # just canto 1
    uv run case.py inferno -c 12- -m ...                # canto 12 on (also 11-20, 1,5,7)
    uv run case.py inferno --force -m ...               # rebuild from scratch
    uv run case.py inferno --check                      # code-only, no model
    uv run case.py inferno -n                           # dry run: pending chunks, no LLM
    uv run case.py inferno --clean                      # drop chunks with violations
    uv run case.py inferno --stats                      # census + the dep adjudication

**Blind by construction.** The prompt carries the passage and the marked pronouns and
nothing else — no `dep/` row, no `skel/` row, no hint that a position is disputed. That
blindness is what makes the column a genuine third independent read rather than an artifact
manufactured to close Layer-5 violations, and it is the design constraint the whole annex
rests on (`case/PLAN.md`, *Independence*). `--stats`' adjudication section is therefore a
**post-freeze** report: generate, validate, commit, *then* join against `dep`.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path
from typing import Sequence

from dante_corpus import api, case, dep, morph
from dante_corpus.harness import (
    CantoContext,
    CorpusRunner,
    UnitRunResult,
    UnitSpec,
    add_harness_args,
    config_from_args,
    load_prompts,
)

PROMPTS = load_prompts(Path(__file__).resolve().parent)
SYSTEM_PROMPT = PROMPTS["System Prompt"]

RETRIES = 2


def _morph_rows(canticle: str, number: int) -> dict[int, tuple[morph.MorphRow, ...]]:
    return morph.load_morph(canticle, number) if morph.has_morph(canticle, number) else {}


def _units(canticle: str, number: int) -> list[list[int]]:
    """The canto's parse units, from the source punctuation alone (no `dep/` artifact)."""
    lines = api.canto(canticle, number).lines()
    return dep.sentence_groups([l.no for l in lines], [l.text for l in lines])


def _chunks(units: list[list[int]], size: int) -> list[list[int]]:
    """Merge consecutive parse units up to `size` lines. A unit is never split: the whole
    point of the unit is that the governing verb of a clitic stays in the same call."""
    out: list[list[int]] = []
    current: list[int] = []
    for unit in units:
        if current and len(current) + len(unit) > size:
            out.append(current)
            current = []
        current.extend(unit)
    if current:
        out.append(current)
    return out


def _marked(text: str, tokens: set[int]) -> str:
    """`text` with each listed alpha token (1-based, Layer-1 numbering) wrapped in `**`."""
    from dante_corpus.tokenizer import has_alpha, tokenize

    out, seen = [], 0
    for tok in tokenize(text):
        if has_alpha(tok):
            seen += 1
            if seen in tokens:
                out.append(f"**{tok}**")
                continue
        out.append(tok)
    return "".join(out)


def _prompt(nos: list[int], texts: dict[int, str], expected: list[case.Target]) -> str:
    by_line: dict[int, set[int]] = {}
    for target in expected:
        by_line.setdefault(target.line, set()).add(target.token)
    body = "\n".join(
        f"{no} {_marked(texts[no], by_line.get(no, set()))}" for no in nos
    )
    return "Name the case of every marked pronoun in this passage:\n\n" + body


class CaseAdapter:
    """`dante_corpus.harness.LayerAdapter` for the pronoun case annex."""

    name = "case"

    def __init__(self, *, chunk_size: int = 12, max_units: int | None = None):
        self.chunk_size = chunk_size
        self.max_units = max_units

    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def prompt_digest(self) -> str:
        return PROMPTS.digest()

    def load_canto(
        self, canticle: str, canto: int, *, force: bool = False
    ) -> CantoContext:
        lines = api.canto(canticle, canto).lines()
        nos_all = [line.no for line in lines]
        texts = {line.no: line.text for line in lines}
        morph_rows = _morph_rows(canticle, canto)
        if not morph_rows:
            return CantoContext(
                canticle=canticle,
                canto=canto,
                nos=nos_all,
                units=[],
                state={"committed": {}},
            )

        committed: dict[int, list[case.CaseRow]] = {}
        if not force and case.has_case(canticle, canto):
            committed = {
                no: list(rows)
                for no, rows in case.load_case(canticle, canto).items()
            }
        done = set(committed)

        all_chunks = _chunks(_units(canticle, canto), self.chunk_size)
        units: list[UnitSpec] = []
        settled: set[str] = set()
        for chunk in all_chunks:
            expected = case.unit_targets(chunk, morph_rows)
            if not expected:
                continue
            spec = UnitSpec(
                canticle=canticle,
                canto=canto,
                line_start=chunk[0],
                line_end=chunk[-1],
                payload={
                    "nos": list(chunk),
                    "texts": {no: texts[no] for no in chunk},
                    "morph_rows": {no: morph_rows.get(no, ()) for no in chunk},
                    "expected": expected,
                },
            )
            units.append(spec)
            wanted = {t.line for t in expected}
            if wanted <= done:
                settled.add(spec.unit_id)

        if self.max_units is not None:
            units = units[: self.max_units]

        return CantoContext(
            canticle=canticle,
            canto=canto,
            nos=nos_all,
            units=units,
            settled_units=settled,
            state={"committed": committed},
        )

    def build_user_prompt(
        self,
        unit: UnitSpec,
        current: dict[int, list[case.CaseRow]] | None,
        feedback: str | None,
    ) -> str:
        prompt = _prompt(
            unit.payload["nos"],
            unit.payload["texts"],
            unit.payload["expected"],
        )
        if feedback:
            return prompt + "\n\n" + feedback
        return prompt

    def parse(
        self, text: str, unit: UnitSpec
    ) -> tuple[dict[int, list[case.CaseRow]] | None, str]:
        try:
            rows = case.align_unit(unit.payload["expected"], text)
        except ValueError as exc:
            return None, str(exc)
        grouped: dict[int, list[case.CaseRow]] = {}
        for row in rows:
            grouped.setdefault(row.line, []).append(row)
        return grouped, ""

    def validate(
        self, value: dict[int, list[case.CaseRow]], unit: UnitSpec
    ) -> tuple[Sequence[morph.Violation], Sequence[morph.Violation]]:
        texts = unit.payload["texts"]
        morph_rows = unit.payload["morph_rows"]
        hard = [
            v
            for no in unit.payload["nos"]
            for v in case.validate_line(
                no, texts[no], morph_rows.get(no, ()), value.get(no, [])
            )
        ]
        return hard, []

    def summarize_value(self, value: dict[int, list[case.CaseRow]]) -> str:
        n = sum(len(rows) for rows in value.values())
        return f"{n} row(s)"

    def save_unit(
        self,
        ctx: CantoContext,
        unit: UnitSpec,
        result: UnitRunResult[dict[int, list[case.CaseRow]]],
    ) -> None:
        if not result.passed or result.value is None:
            return
        committed: dict[int, list[case.CaseRow]] = ctx.state["committed"]
        for no in unit.payload["nos"]:
            committed.pop(no, None)
        committed.update({no: rows for no, rows in result.value.items() if rows})
        case.write_case(
            ctx.canticle,
            ctx.canto,
            [(no, committed[no]) for no in sorted(committed)],
        )


def build(canticles: list[str], args: argparse.Namespace, *, generate=None) -> int:
    targets = [
        (canticle, number)
        for canticle in canticles
        for number in api.select_cantos(canticle, args.canto)
    ]
    config = config_from_args(args)
    adapter = CaseAdapter(chunk_size=args.chunk)
    report = CorpusRunner().run(
        targets, adapter=adapter, config=config, generate=generate
    )
    return 0 if report.gate_passed else 1


def check(canticles: list[str], spec: str | None) -> int:
    """Formal checks only — there is no deterministic ground truth for case, and the one
    cross-check that exists (`dep`'s obj/iobj) is the very judgment under adjudication, so
    it belongs in `--stats`, never here (see case/PLAN.md)."""
    hard = 0
    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not case.has_case(canticle, number):
                print(f"Missing: case/{canticle}/{number:02d}.tsv", file=sys.stderr)
                hard += 1
                continue
            data = case.load_case(canticle, number)
            morph_rows = _morph_rows(canticle, number)
            missing: list[int] = []
            for line in api.canto(canticle, number).lines():
                rows = list(data.get(line.no, ()))
                expected = case.targets(line.no, list(morph_rows.get(line.no, ())))
                if expected and not rows:
                    missing.append(line.no)
                    hard += 1
                    continue
                for v in case.validate_line(line.no, line.text,
                                            morph_rows.get(line.no, ()), rows):
                    print(f"{canticle} {number}:{v.line} [{v.kind}] {v.detail}",
                          file=sys.stderr)
                    hard += 1
            if missing:
                print(f"{canticle} {number}: missing lines {missing}", file=sys.stderr)
    print(f"check complete: {hard} hard violation(s)")
    return 1 if hard else 0


def clean(canticles: list[str], size: int, spec: str | None) -> int:
    """Drop every chunk holding a violation, so the next build re-requests exactly those."""
    removed = 0
    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not case.has_case(canticle, number):
                continue
            data = {no: list(rows)
                    for no, rows in case.load_case(canticle, number).items()}
            morph_rows = _morph_rows(canticle, number)
            texts = {line.no: line.text
                     for line in api.canto(canticle, number).lines()}
            bad: set[int] = set()
            for chunk in _chunks(_units(canticle, number), size):
                for no in chunk:
                    rows = data.get(no, [])
                    if case.validate_line(no, texts[no], morph_rows.get(no, ()), rows):
                        bad.update(chunk)
                        break
            hit = bad & data.keys()
            if hit:
                for no in hit:
                    data.pop(no, None)
                case.write_case(canticle, number,
                                [(no, data[no]) for no in sorted(data)])
                print(f"Cleaned case/{canticle}/{number:02d}.tsv "
                      f"— removed lines {sorted(hit)}")
            removed += len(hit)
    print(f"clean complete: {removed} line(s) removed")
    return 0


# `dep` names the same distinctions with a different vocabulary. This is the only cross-check
# that exists, and it is exactly what step 4 hand-verifies — a contradiction here is a
# *candidate* for a Layer-4 correction round, never an automatic edit and never a checker
# exemption (case/PLAN.md, *Adjudication output, not exemption*).
#
# `nsubj` was added after the Inferno-1 smoke test: three of its rows are relative pronouns
# that are plainly the subject of their clause, read `nominative` by `case` and `obj` by
# Layer 4. The pilot sampled clitics only and so never saw that class, and with the original
# obj/iobj-only mapping it fell out of the candidate list entirely.
_DEP_EXPECTS = {"obj": "accusative", "iobj": "dative", "nsubj": "nominative", "nsubj:pass": "nominative"}

# Only a value that competes for the same slot counts as a contradiction. `reflexive` against
# `obj` is not one: it is a level difference (the reflexive of `mi volsi` may well be Layer 4's
# `obj`), and folding it in would manufacture candidates out of a distinction both layers get
# right in their own terms.
_CORE = frozenset({"nominative", "accusative", "dative"})

# Pairs that cannot both be right, for deprels with no single expected case. `obl` admits
# `ablative` / `dative` / `locative` and so has no entry above, but a pronoun Layer 4 attached
# as an oblique cannot bear the subject case. Reported separately so it does not distort the
# agreement rates.
_IMPOSSIBLE = frozenset({("obl", "nominative")})


# The oblique tail is the vocabulary's open question, deferred to after the corpus pass by
# an explicit decision (case/CORRECTIONS.md, *The oblique tail*). A value earns its place if
# it changes the *slot* the pronoun fills, not what the oblique means — so the deciding
# evidence is the `dep` deprel distribution below, not the word forms. Word forms were tried
# first and gave the wrong answer: the same form under two values is exactly what a case
# column exists to record (`lor danno` vs `di lor suona`), so form overlap says nothing about
# slot identity. See case/CORRECTIONS.md, *The subset argument was wrong*.
_OBLIQUE = ("ablative", "genitive", "locative")


# The verified residue against `dep` (case/CORRECTIONS.md, *Verified structural residue*) falls
# in three kinds; a position outside them is a candidate error, so `--stats` counts it apart.
_FREE_RELATIVE_LEMMAS = frozenset({"chi", "chiunque", "quanto", "quantunque"})
_COMPARATIVE_MARKERS = frozenset({"come", "che"})


def _residue_kind(row_morph, dep_row, dep_children, morph_rows) -> str:
    """`free relative`, `Latin quotation`, `comparative standard`, or `` (unclassified)."""
    if row_morph is not None and row_morph.lemma in _FREE_RELATIVE_LEMMAS:
        return "free relative"
    if row_morph is not None and "latin" in row_morph.note.lower():
        return "Latin quotation"
    for c in dep_children.get((dep_row.line, dep_row.token), ()):
        rows = morph_rows.get(c.line, ())
        m = rows[c.token - 1] if 1 <= c.token <= len(rows) else None
        if c.deprel == "case" and m is not None and m.lemma in _COMPARATIVE_MARKERS:
            return "comparative standard"
    return ""


def stats(canticles: list[str], spec: str | None, full: bool = False) -> int:
    census = Counter()
    by_word = Counter()
    pos_census = Counter()
    oblique_by_word = Counter()
    oblique_by_deprel = Counter()
    covered = 0
    agree = Counter()
    contradictions: list[str] = []
    impossible: list[str] = []

    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not case.has_case(canticle, number):
                continue
            data = case.load_case(canticle, number)
            morph_rows = _morph_rows(canticle, number)
            dep_rows = dep.load_dep(canticle, number) if dep.has_dep(canticle, number) else {}
            dep_idx = {(r.line, r.token): r for rows in dep_rows.values() for r in rows}
            dep_children: dict = {}
            for r in dep_idx.values():
                dep_children.setdefault((r.head_line, r.head_token), []).append(r)
            for no, rows in data.items():
                by_pos = {index: row.pos
                          for index, row in enumerate(morph_rows.get(no, ()), start=1)}
                for row in rows:
                    covered += 1
                    for value in row.cases():
                        census[value] += 1
                        if value in _OBLIQUE:
                            oblique_by_word[(value, row.word.lower())] += 1
                    by_word[(row.word.lower(), row.case)] += 1
                    pos_census[by_pos.get(row.token, "")] += 1
                    dep_row = dep_idx.get((row.line, row.token))
                    if dep_row is None:
                        continue
                    for value in row.cases():
                        if value in _OBLIQUE:
                            oblique_by_deprel[(value, dep_row.deprel)] += 1
                    line_morph = morph_rows.get(row.line, ())
                    row_morph = line_morph[row.token - 1] if 1 <= row.token <= len(line_morph) else None
                    kind = _residue_kind(row_morph, dep_row, dep_children, morph_rows)
                    for value in row.cases():
                        if (dep_row.deprel, value) in _IMPOSSIBLE:
                            impossible.append(
                                f"{canticle} {number}:{row.line}.{row.token} {row.word!r} "
                                f"case={value} vs dep={dep_row.deprel} [{kind or 'UNCLASSIFIED'}]")
                    want = _DEP_EXPECTS.get(dep_row.deprel)
                    if want is None:
                        continue
                    values = row.cases()
                    if want in values:
                        agree[dep_row.deprel] += 1
                    elif any(v in _CORE for v in values):
                        agree[f"{dep_row.deprel}!"] += 1
                        contradictions.append(
                            f"{canticle} {number}:{row.line}.{row.token} {row.word!r} "
                            f"case={row.case} vs dep={dep_row.deprel} [{kind or 'UNCLASSIFIED'}]")

    print(f"rows: {covered}")
    print(f"vocabulary: {census.most_common()}")
    print(f"pos: {pos_census.most_common(10)}")

    total = sum(census.values())
    tail = sum(census[v] for v in _OBLIQUE)
    print(f"\noblique tail: {tail} of {total} "
          f"({tail / total:.1%} — the vocabulary's open question)" if total else "")
    for value in _OBLIQUE:
        forms = [(w, n) for (v, w), n in oblique_by_word.items() if v == value]
        forms.sort(key=lambda item: -item[1])
        rels = [(r, n) for (v, r), n in oblique_by_deprel.items() if v == value]
        rels.sort(key=lambda item: -item[1])
        print(f"  {value:<10} {census[value]:>5}  {forms[:6]}")
        print(f"  {'':<10} {'':>5}  dep: {rels[:5]}")
    print("  -> the deprels decide it: a value holding a slot the others do not earns its")
    print("     place. Word forms do not — the same form under two values is the point.")
    print("\nagreement with dep (post-freeze adjudication input, not a check):")
    for deprel, want in _DEP_EXPECTS.items():
        ok, no = agree[deprel], agree[f"{deprel}!"]
        total = ok + no
        rate = f"{ok / total:.0%}" if total else "n/a"
        print(f"  dep={deprel:<5} ({want}): {ok} agree, {no} contradict ({rate})")
    print(f"\ncontradictions: {len(contradictions)} "
          f"— candidates for a hand-verified Layer-4 round, not automatic edits")
    for item in (contradictions if full else contradictions[:40]):
        print(f"  {item}")
    if not full and len(contradictions) > 40:
        print(f"  ... and {len(contradictions) - 40} more")

    print(f"\nimpossible pairings: {len(impossible)} "
          f"— combinations neither layer can be right about together")
    for item in (impossible if full else impossible[:20]):
        print(f"  {item}")
    if not full and len(impossible) > 20:
        print(f"  ... and {len(impossible) - 20} more")
    unclassified = sum(item.endswith("[UNCLASSIFIED]") for item in contradictions + impossible)
    print(f"\nunclassified residue: {unclassified} — outside the verified kinds "
          f"(free relative, Latin quotation, comparative standard): candidate errors")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="case.py")
    parser.add_argument("canticles", nargs="+", help="canticle names, e.g. inferno")
    parser.add_argument("--chunk", type=int, default=12,
                        help="max lines per LLM call; parse units are never split (default 12)")
    parser.add_argument("-c", "--canto", metavar="SPEC", help=api.CANTO_SPEC_HELP)
    parser.add_argument("--check", action="store_true", help="validate artifacts, no model call")
    parser.add_argument("--clean", action="store_true",
                        help="remove chunks with violations, then exit")
    parser.add_argument("--stats", action="store_true",
                        help="census + the post-freeze dep adjudication, no model call")
    parser.add_argument("--full", action="store_true",
                        help="with --stats, list every candidate instead of the first 40/20")
    add_harness_args(parser, default_model=None, default_max_turns=3)
    args = parser.parse_args()

    if err := api.check_canto_spec(args.canticles, args.canto):
        parser.error(err)

    if args.check:
        return check(args.canticles, args.canto)
    if args.stats:
        return stats(args.canticles, args.canto, args.full)
    if args.clean:
        return clean(args.canticles, args.chunk, args.canto)
    if args.dry_run:
        return build(args.canticles, args)
    if not args.model:
        parser.error("--model is required for building (or pass --check / --stats / --dry-run)")
    return build(args.canticles, args)


if __name__ == "__main__":
    sys.exit(main())

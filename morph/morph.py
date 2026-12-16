"""Build driver for Layer 2 (morphology) — a per-step generation script.

Like `02-markup/markup.py` in the dante-analyze project, the script that *generates* an
artifact lives in its own step directory (here `morph/`), while the parsing, alignment, and
I/O it depends on stay in the shared package (`dante_corpus/morph.py`, consumed by the
runtime API). A local LLM proposes a Markdown word table per chunk of lines, which is parsed
and aligned to the deterministic tokens (`morph.align_chunk`) and frozen as
`morph/<canticle>/NN.tsv`. The runtime API never calls a model.

Generation resumes from its own output: each chunk's rows are written back to the TSV as
soon as they validate, so an interrupted run continues where it stopped — already-committed
lines are skipped and only the remaining chunks are requested.

    uv run morph.py inferno -m ollama:gpt-oss        # all of Inferno (resumes)
    uv run morph.py inferno -c 1 -m ollama:gpt-oss   # just canto 1
    uv run morph.py inferno -c 12- -m ollama:gpt-oss # canto 12 on (also 11-20, 1,5,7)
    uv run morph.py inferno --force -m ...           # rebuild from scratch
    uv run morph.py inferno --check                  # code-only, no model
    uv run morph.py inferno -n                       # dry run: show pending chunks, no LLM
    uv run morph.py inferno --clean                  # remove chunks with count violations

`--check` validates committed artifacts against the deterministic tokens (every token gets
exactly one row; words are verbatim; closed-tag membership) — the structural verification bar.
"""

import argparse
import sys
from pathlib import Path
from typing import Sequence

from dante_corpus import api, morph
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


def _chunks(lines: tuple[api.Line, ...], size: int):
    for start in range(0, len(lines), size):
        yield lines[start : start + size]


def _load_committed(canticle: str, number: int) -> list[tuple[int, list[morph.MorphRow]]]:
    """Already-frozen rows for a canto, ordered by line number — the checkpoint to resume from."""
    if not morph.has_morph(canticle, number):
        return []
    data = morph.load_morph(canticle, number)
    return [(no, list(rows)) for no, rows in sorted(data.items())]


def _merge_tables(text: str) -> str:
    """Merge multiple Markdown pipe-tables into one.

    Handles two failure modes:
    - Blank line between tables: gap + repeated header + separator are removed.
    - No blank line: repeated header appears inline within the body and is removed in place.
    In both cases trailing blank lines before the repeated header are also stripped.
    """
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    first_header: list[str] | None = None

    i = 0
    while i < len(lines):
        stripped = lines[i].rstrip()
        if stripped.startswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            # Repeated header followed by a separator → skip both (and trailing blanks in out)
            if (first_header is not None
                    and cells == first_header
                    and i + 1 < len(lines)
                    and lines[i + 1].rstrip().startswith("|")
                    and "---" in lines[i + 1]):
                while out and out[-1].rstrip() == "":
                    out.pop()
                i += 2
                continue
            # First header: next line is a separator
            if (first_header is None
                    and i + 1 < len(lines)
                    and lines[i + 1].rstrip().startswith("|")
                    and "---" in lines[i + 1]):
                first_header = cells
            out.append(lines[i])
        else:
            out.append(lines[i])
        i += 1

    return "".join(out)


def _classify_violations(
    line_no: int, text: str, rows: list[morph.MorphRow]
) -> tuple[list[morph.Violation], list[morph.Violation]]:
    """Split validate_line results into (hard, soft). tag -> soft; count/word -> hard."""
    hard, soft = [], []
    for v in morph.validate_line(line_no, text, rows):
        (soft if v.kind == "tag" else hard).append(v)
    return hard, soft


class MorphAdapter:
    """`dante_corpus.harness.LayerAdapter` for Layer 2 (morphology)."""

    name = "morph"

    def __init__(self, *, chunk_size: int = 3, max_units: int | None = None):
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
        committed: dict[int, list[morph.MorphRow]] = {}
        if not force:
            committed = {no: rows for no, rows in _load_committed(canticle, canto)}
        done = set(committed)

        units: list[UnitSpec] = []
        settled: set[str] = set()
        for chunk in _chunks(lines, self.chunk_size):
            nos = [line.no for line in chunk]
            texts = [line.text for line in chunk]
            spec = UnitSpec(
                canticle=canticle,
                canto=canto,
                line_start=nos[0],
                line_end=nos[-1],
                payload={"nos": nos, "texts": texts},
            )
            units.append(spec)
            if all(no in done for no in nos):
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
        current: dict[int, list[morph.MorphRow]] | None,
        feedback: str | None,
    ) -> str:
        nos: list[int] = unit.payload["nos"]
        texts: list[str] = unit.payload["texts"]
        prompt = "Create a word table for these lines:\n\n" + "\n".join(
            f"{no} {text}" for no, text in zip(nos, texts)
        )
        if feedback:
            return prompt + "\n\n" + feedback
        return prompt

    def parse(
        self, text: str, unit: UnitSpec
    ) -> tuple[dict[int, list[morph.MorphRow]] | None, str]:
        nos: list[int] = unit.payload["nos"]
        texts: list[str] = unit.payload["texts"]
        table_text = _merge_tables(text)
        try:
            aligned = morph.align_chunk(nos, texts, table_text)
        except ValueError as exc:
            return None, str(exc)
        aligned, word_errors = morph.fix_aligned_words(nos, texts, aligned)
        if word_errors:
            return None, "; ".join(word_errors)
        return aligned, ""

    def validate(
        self, value: dict[int, list[morph.MorphRow]], unit: UnitSpec
    ) -> tuple[Sequence[morph.Violation], Sequence[morph.Violation]]:
        hard: list[morph.Violation] = []
        soft: list[morph.Violation] = []
        for no, text in zip(unit.payload["nos"], unit.payload["texts"]):
            h, s = _classify_violations(no, text, list(value.get(no, [])))
            hard.extend(h)
            soft.extend(s)
        return hard, soft

    def summarize_value(self, value: dict[int, list[morph.MorphRow]]) -> str:
        n = sum(len(rows) for rows in value.values())
        return f"{n} row(s)"

    def save_unit(
        self,
        ctx: CantoContext,
        unit: UnitSpec,
        result: UnitRunResult[dict[int, list[morph.MorphRow]]],
    ) -> None:
        if not result.passed or result.value is None:
            return
        committed: dict[int, list[morph.MorphRow]] = ctx.state["committed"]
        for no in unit.payload["nos"]:
            committed[no] = list(result.value.get(no, []))
        morph.write_morph(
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
    adapter = MorphAdapter(chunk_size=args.chunk)
    report = CorpusRunner().run(
        targets, adapter=adapter, config=config, generate=generate
    )
    return 0 if report.gate_passed else 1


def check(canticles: list[str], spec: str | None, strict: bool = False) -> int:
    hard = 0
    soft = 0
    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not morph.has_morph(canticle, number):
                print(f"Missing: morph/{canticle}/{number:02d}.tsv", file=sys.stderr)
                hard += 1
                continue
            data = morph.load_morph(canticle, number)
            missing: list[int] = []
            for line in api.canto(canticle, number).lines():
                rows = list(data.get(line.no, ()))
                hard_vs, soft_vs = _classify_violations(line.no, line.text, rows)
                for v in hard_vs:
                    if not rows and v.kind == "count":
                        missing.append(v.line)
                    else:
                        print(f"{canticle} {number}:{v.line} [{v.kind}] {v.detail}",
                              file=sys.stderr)
                    hard += 1
                for v in soft_vs:
                    soft += 1
                    print(f"{canticle} {number}:{v.line} [{v.kind}] {v.detail}",
                          file=sys.stderr)
            if missing:
                print(f"{canticle} {number}: missing lines {missing}", file=sys.stderr)
    print(f"check complete: {hard} hard, {soft} soft violation(s)")
    return 1 if hard or (strict and soft) else 0


def clean(canticles: list[str], size: int, spec: str | None) -> int:
    removed = 0
    fixed = 0
    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not morph.has_morph(canticle, number):
                continue
            data = morph.load_morph(canticle, number)
            lines = api.canto(canticle, number).lines()

            # Remove chunks with any violation (hard or soft)
            bad: set[int] = set()
            for chunk in _chunks(lines, size):
                for line in chunk:
                    rows = list(data.get(line.no, ()))
                    hard_vs, soft_vs = _classify_violations(line.no, line.text, rows)
                    if hard_vs or soft_vs:
                        for l in chunk:
                            bad.add(l.no)
                        break
            has_data = bad & data.keys()
            if has_data:
                for no in bad:
                    data.pop(no, None)

            # Fix trailing punctuation in remaining lines
            present = [l for l in lines if l.no in data]
            fixed_data, _ = morph.fix_aligned_words(
                [l.no for l in present],
                [l.text for l in present],
                {no: list(rows) for no, rows in data.items()},
            )
            word_fixed = [no for no, rows in fixed_data.items()
                          if any(r.word != f.word
                                 for r, f in zip(data[no], rows))]
            for no in word_fixed:
                data[no] = tuple(fixed_data[no])

            if has_data or word_fixed:
                out = sorted(data.items())
                morph.write_morph(canticle, number, [(no, list(rows)) for no, rows in out])
                if has_data:
                    print(f"Cleaned morph/{canticle}/{number:02d}.tsv"
                          f" — removed lines {sorted(bad)}")
                if word_fixed:
                    print(f"Fixed words morph/{canticle}/{number:02d}.tsv"
                          f" — lines {sorted(word_fixed)}")
            removed += len(has_data)
            fixed += len(word_fixed)
    print(f"clean complete: {removed} line(s) removed, {fixed} line(s) word-fixed")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="morph.py")
    parser.add_argument("canticles", nargs="+", help="canticle names, e.g. inferno")
    parser.add_argument("--chunk", type=int, default=3, help="lines per LLM call (default 3)")
    parser.add_argument("-c", "--canto", metavar="SPEC", help=api.CANTO_SPEC_HELP)
    parser.add_argument("--check", action="store_true", help="validate artifacts, no model call")
    parser.add_argument("--strict", action="store_true", help="with --check: also fail (exit 1) on soft violations")
    parser.add_argument("--clean", action="store_true",
                        help="remove chunks with count violations, then exit")
    add_harness_args(parser, default_model=None, default_max_turns=3)
    args = parser.parse_args()

    if err := api.check_canto_spec(args.canticles, args.canto):
        parser.error(err)

    if args.check:
        return check(args.canticles, args.canto, strict=args.strict)
    if args.clean:
        return clean(args.canticles, args.chunk, args.canto)
    if args.dry_run:
        return build(args.canticles, args)
    if not args.model:
        parser.error("--model is required for building (or pass --check / --dry-run)")
    return build(args.canticles, args)


if __name__ == "__main__":
    sys.exit(main())

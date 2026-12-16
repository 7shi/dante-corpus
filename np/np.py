"""Build driver for Layer 3 (noun-phrase enumeration) — a per-step generation script.

Like `morph/morph.py` (Layer 2), the script that *generates* an artifact lives in its own step
directory (here `np/`), while the parsing, alignment, nesting, and I/O it depends on stay in the
shared package (`dante_corpus/np.py`, consumed by the runtime API). An LLM proposes a Markdown
table listing every noun phrase per chunk of lines, which is parsed and aligned to the
deterministic tokens (`np.align_chunk`) and frozen as `np/<canticle>/NN.tsv`. The runtime API
never calls a model.

Generation resumes from its own output: each chunk's spans are written back to the TSV as soon
as they validate, so an interrupted run continues where it stopped — already-committed lines are
skipped and only the remaining chunks are requested.

    uv run np.py inferno -m ollama:gpt-oss        # all of Inferno (resumes)
    uv run np.py inferno -c 1 -m ollama:gpt-oss   # just canto 1
    uv run np.py inferno -c 12- -m ollama:gpt-oss # canto 12 on (also 11-20, 1,5,7)
    uv run np.py inferno --force -m ...           # rebuild from scratch
    uv run np.py inferno --check                  # code-only, no model
    uv run np.py inferno -n                       # dry run: show pending chunks, no LLM
    uv run np.py inferno --clean                  # remove chunks with hard violations
    uv run np.py inferno --fix-clitics            # reconcile clitic mentions w/ Layer 2, no model
    uv run np.py inferno --fix-repeats            # reassign duplicate repeat spans, no model
    uv run np.py inferno --fix -m ollama:gpt-oss  # regenerate lines with soft violations

`--check` validates committed artifacts against the deterministic tokens (every NP is a
contiguous token run with its head inside and verbatim text), and — when Layer-2 morphology is
present — reports soft coverage (every nominal token heads at least one NP).

When Layer-2 morphology is present, generation itself also consumes it: the prompt is annotated
with each line's function-word tokens (`dante_corpus.np.non_content_tokens`) so the model avoids
picking one as a phrase's head, rather than only catching it after the fact in `--check`.
"""

import argparse
import sys
from pathlib import Path
from typing import Sequence

from dante_corpus import api, morph, np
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


def _load_committed(canticle: str, number: int) -> list[tuple[int, list[np.NPSpan]]]:
    """Already-frozen spans for a canto, ordered by line number — the checkpoint to resume from.

    Includes zero-NP sentinel lines (present with an empty list), so a processed-but-empty line
    still counts as done."""
    if not np.has_np(canticle, number):
        return []
    data = np.load_np(canticle, number)
    return [(no, list(spans)) for no, spans in sorted(data.items())]


def _merge_tables(text: str) -> str:
    """Merge multiple Markdown pipe-tables into one (shared recovery pattern; see PLAN.md).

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
            if (first_header is not None
                    and cells == first_header
                    and i + 1 < len(lines)
                    and lines[i + 1].rstrip().startswith("|")
                    and "---" in lines[i + 1]):
                while out and out[-1].rstrip() == "":
                    out.pop()
                i += 2
                continue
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
    line_no: int, text: str, spans: list[np.NPSpan], morph_rows: list | None
) -> tuple[list[morph.Violation], list[morph.Violation]]:
    """Split validate_line results into (hard, soft). tag -> soft; range/head/word -> hard."""
    hard, soft = [], []
    for v in np.validate_line(line_no, text, spans, morph_rows):
        (soft if v.kind == "tag" else hard).append(v)
    return hard, soft


def _morph_rows(canticle: str, number: int) -> dict[int, list]:
    """Layer-2 rows per line for soft checks, or {} when morphology is absent."""
    if not morph.has_morph(canticle, number):
        return {}
    return {no: list(rows) for no, rows in morph.load_morph(canticle, number).items()}


def _build_prompt(
    nos: list[int], texts: list[str], morph_rows: dict[int, list] | None
) -> str:
    hints = []
    if morph_rows is not None:
        for no, text in zip(nos, texts):
            rows = morph_rows.get(no)
            if not rows:
                continue
            flagged = np.non_content_tokens(text, rows)
            if flagged:
                hints.append(
                    f"{no}: " + ", ".join(f"{word} ({pos})" for word, pos in flagged)
                )
    prompt = "List the noun phrases for these lines:\n\n" + "\n".join(
        f"{no} {text}" for no, text in zip(nos, texts)
    )
    if hints:
        prompt += "\n\nFunction words (never choose as Head):\n" + "\n".join(hints)
    return prompt


class NpAdapter:
    """`dante_corpus.harness.LayerAdapter` for Layer 3 (noun phrases; build and --fix)."""

    name = "np"

    def __init__(
        self,
        *,
        chunk_size: int = 3,
        fix_only: bool = False,
        max_units: int | None = None,
    ):
        self.chunk_size = chunk_size
        self.fix_only = fix_only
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
        lines_by_no = {line.no: line for line in lines}
        morph_rows = _morph_rows(canticle, canto)

        if self.fix_only:
            if not np.has_np(canticle, canto) or not morph_rows:
                return CantoContext(
                    canticle=canticle,
                    canto=canto,
                    nos=nos_all,
                    units=[],
                    state={"committed": {}, "morph_rows": morph_rows, "lines_by_no": lines_by_no},
                )
            committed = {
                no: list(spans) for no, spans in np.load_np(canticle, canto).items()
            }
            units: list[UnitSpec] = []
            for no in sorted(committed):
                line = lines_by_no[no]
                _, soft_before = _classify_violations(
                    no, line.text, committed[no], morph_rows.get(no)
                )
                tag_before = [v for v in soft_before if "clitic mention" not in v.detail]
                if not tag_before:
                    continue
                units.append(
                    UnitSpec(
                        canticle=canticle,
                        canto=canto,
                        line_start=no,
                        line_end=no,
                        payload={
                            "nos": [no],
                            "texts": [line.text],
                            "morph_rows": {no: morph_rows[no]} if no in morph_rows else {},
                            "tag_before": len(tag_before),
                        },
                        initial={no: list(committed[no])},
                    )
                )
            if self.max_units is not None:
                units = units[: self.max_units]
            return CantoContext(
                canticle=canticle,
                canto=canto,
                nos=nos_all,
                units=units,
                state={"committed": committed, "morph_rows": morph_rows, "lines_by_no": lines_by_no},
            )

        committed = {} if force else {no: spans for no, spans in _load_committed(canticle, canto)}
        done = set(committed)
        units = []
        settled: set[str] = set()
        for chunk in _chunks(lines, self.chunk_size):
            nos = [line.no for line in chunk]
            texts = [line.text for line in chunk]
            spec = UnitSpec(
                canticle=canticle,
                canto=canto,
                line_start=nos[0],
                line_end=nos[-1],
                payload={
                    "nos": nos,
                    "texts": texts,
                    "morph_rows": {no: morph_rows[no] for no in nos if no in morph_rows},
                },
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
            state={"committed": committed, "morph_rows": morph_rows, "lines_by_no": lines_by_no},
        )

    def build_user_prompt(
        self,
        unit: UnitSpec,
        current: dict[int, list[np.NPSpan]] | None,
        feedback: str | None,
    ) -> str:
        prompt = _build_prompt(
            unit.payload["nos"], unit.payload["texts"], unit.payload["morph_rows"]
        )
        if feedback:
            return prompt + "\n\n" + feedback
        return prompt

    def parse(
        self, text: str, unit: UnitSpec
    ) -> tuple[dict[int, list[np.NPSpan]] | None, str]:
        nos: list[int] = unit.payload["nos"]
        texts: list[str] = unit.payload["texts"]
        morph_rows: dict[int, list] = unit.payload["morph_rows"]
        table_text = _merge_tables(text)
        try:
            aligned, unaligned = np.align_chunk(nos, texts, table_text, morph_rows)
        except ValueError as exc:
            return None, str(exc)
        if unaligned:
            return None, f"{unaligned} unalignable NP row(s)"
        for no, line_text in zip(nos, texts):
            rows = morph_rows.get(no)
            if rows:
                tokens = [tok for tok, _, _ in np.token_spans(line_text)]
                aligned.setdefault(no, []).extend(
                    np.clitic_mentions(no, tokens, rows)
                )
        return aligned, ""

    def validate(
        self, value: dict[int, list[np.NPSpan]], unit: UnitSpec
    ) -> tuple[Sequence[morph.Violation], Sequence[morph.Violation]]:
        morph_rows: dict[int, list] = unit.payload["morph_rows"]
        hard: list[morph.Violation] = []
        soft: list[morph.Violation] = []
        for no, text in zip(unit.payload["nos"], unit.payload["texts"]):
            h, s = _classify_violations(no, text, list(value.get(no, [])), morph_rows.get(no))
            hard.extend(h)
            soft.extend(s)
        return hard, soft

    def summarize_value(self, value: dict[int, list[np.NPSpan]]) -> str:
        n = sum(len(spans) for spans in value.values())
        return f"{n} span(s)"

    def save_unit(
        self,
        ctx: CantoContext,
        unit: UnitSpec,
        result: UnitRunResult[dict[int, list[np.NPSpan]]],
    ) -> None:
        if not result.passed or result.value is None:
            return
        committed: dict[int, list[np.NPSpan]] = ctx.state["committed"]
        if self.fix_only:
            no = unit.payload["nos"][0]
            text = unit.payload["texts"][0]
            new_spans = list(result.value.get(no, []))
            _, soft_after = _classify_violations(
                no, text, new_spans, unit.payload["morph_rows"].get(no)
            )
            tag_after = [v for v in soft_after if "clitic mention" not in v.detail]
            if len(tag_after) >= unit.payload["tag_before"]:
                return
            committed[no] = new_spans
        else:
            for no in unit.payload["nos"]:
                committed[no] = list(result.value.get(no, []))
        np.write_np(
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
    adapter = NpAdapter(chunk_size=args.chunk, fix_only=False)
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
            if not np.has_np(canticle, number):
                print(f"Missing: np/{canticle}/{number:02d}.tsv", file=sys.stderr)
                hard += 1
                continue
            data = np.load_np(canticle, number)
            morph_rows = _morph_rows(canticle, number)
            missing: list[int] = []
            for line in api.canto(canticle, number).lines():
                if line.no not in data:
                    missing.append(line.no)
                    hard += 1
                    continue
                spans = list(data.get(line.no, ()))
                hard_vs, soft_vs = _classify_violations(
                    line.no, line.text, spans, morph_rows.get(line.no)
                )
                for v in hard_vs:
                    print(f"{canticle} {number}:{v.line} [{v.kind}] {v.detail}", file=sys.stderr)
                    hard += 1
                for v in soft_vs:
                    soft += 1
                    print(f"{canticle} {number}:{v.line} [{v.kind}] {v.detail}", file=sys.stderr)
            if missing:
                print(f"{canticle} {number}: missing lines {missing}", file=sys.stderr)
    print(f"check complete: {hard} hard, {soft} soft violation(s)")
    return 1 if hard or (strict and soft) else 0


def fix_clitics(canticles: list[str], spec: str | None) -> int:
    """Reconcile clitic mentions with Layer 2 in frozen artifacts — deterministic, no model call.

    The `+lemma` spans a fused enclitic implies are a pure function of the frozen Layer-2
    artifact, so they can be brought back in line in place without rebuilding. Two directions,
    both against `clitic_mentions()`:

    - **Add** what Layer 2 now implies and the artifact lacks — artifacts built before
      `clitic_mentions()` existed had none at all, and a later Layer-2 correction that splits a
      fused token further (`sen` -> `si+ne`) leaves the frozen artifact short by the same measure.
    - **Drop** a mention on a fused host that Layer 2 no longer implies — the mirror case, left by
      a correction that *re-reads* the fusion (`nol` from `non+ne` to `non+lo`, `seco` from
      `con+se` to `sé+con`). Only hosts with a compound POS are reconciled this way: Inferno 18
      and 23 carry a canto-local `+lemma` on ordinary single-token pronouns too, which no Layer-2
      row implies and which this pass is not the instrument to decide about (see CORRECTIONS.md).
    """
    added = removed = 0
    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not np.has_np(canticle, number):
                continue
            data = np.load_np(canticle, number)
            morph_rows = _morph_rows(canticle, number)
            out: list[tuple[int, list[np.NPSpan]]] = []
            n_added = n_removed = 0
            for line in api.canto(canticle, number).lines():
                if line.no not in data:
                    continue
                spans = list(data[line.no])
                rows = morph_rows.get(line.no)
                if rows:
                    tokens = [tok for tok, _, _ in np.token_spans(line.text)]
                    expected = np.clitic_mentions(line.no, tokens, rows)
                    want = {(m.head, m.text) for m in expected}
                    kept = []
                    for s in spans:
                        fused = (s.text.startswith("+") and 1 <= s.head <= len(rows)
                                 and len(rows[s.head - 1].pos.split("+")) >= 2)
                        if fused and (s.head, s.text) not in want:
                            n_removed += 1
                            continue
                        kept.append(s)
                    have = {(s.head, s.text) for s in kept if s.text.startswith("+")}
                    missing = [m for m in expected if (m.head, m.text) not in have]
                    spans = kept + missing
                    n_added += len(missing)
                out.append((line.no, spans))
            if n_added or n_removed:
                np.write_np(canticle, number, out)
                print(f"Fixed np/{canticle}/{number:02d}.tsv — "
                      f"added {n_added}, removed {n_removed} clitic mention(s)")
                added += n_added
                removed += n_removed
    print(f"fix-clitics complete: {added} mention(s) added, {removed} removed")
    return 0


def fix_repeats(canticles: list[str], spec: str | None) -> int:
    """Backfill repeated-word/phrase spans onto distinct occurrences — deterministic, no model call.

    Artifacts built before `align_chunk` tracked claimed occurrences collapsed every proposal for
    a repeated word or phrase in one line (e.g. "a poco a poco") onto the first occurrence,
    leaving identical duplicate rows. Reassigns each duplicate to a further, unclaimed occurrence
    of the same run when one exists."""
    changed = 0
    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not np.has_np(canticle, number):
                continue
            data = np.load_np(canticle, number)
            out: list[tuple[int, list[np.NPSpan]]] = []
            n_changed = 0
            for line in api.canto(canticle, number).lines():
                if line.no not in data:
                    continue
                spans, n = np.dedupe_repeats(line.no, line.text, list(data[line.no]))
                out.append((line.no, spans))
                n_changed += n
            if n_changed:
                np.write_np(canticle, number, out)
                print(f"Fixed np/{canticle}/{number:02d}.tsv — reassigned {n_changed} repeat(s)")
                changed += n_changed
    print(f"fix-repeats complete: {changed} span(s) reassigned")
    return 0


def fix(canticles: list[str], args: argparse.Namespace, *, generate=None) -> int:
    """Re-run the model on lines carrying soft ("tag") violations, keeping only real improvements."""
    targets = [
        (canticle, number)
        for canticle in canticles
        for number in api.select_cantos(canticle, args.canto)
    ]
    config = config_from_args(args)
    adapter = NpAdapter(fix_only=True)
    report = CorpusRunner().run(
        targets, adapter=adapter, config=config, generate=generate
    )
    return 0 if report.gate_passed else 1


def clean(canticles: list[str], size: int, spec: str | None) -> int:
    removed = 0
    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not np.has_np(canticle, number):
                continue
            data = np.load_np(canticle, number)
            lines = api.canto(canticle, number).lines()

            # Remove chunks with any hard violation (soft coverage is reported, not cleaned).
            bad: set[int] = set()
            for chunk in _chunks(lines, size):
                for line in chunk:
                    spans = list(data.get(line.no, ()))
                    hard_vs, _ = _classify_violations(line.no, line.text, spans, None)
                    if hard_vs:
                        for l in chunk:
                            bad.add(l.no)
                        break
            has_data = bad & data.keys()
            if has_data:
                for no in bad:
                    data.pop(no, None)
                out = sorted(data.items())
                np.write_np(canticle, number, [(no, list(spans)) for no, spans in out])
                print(f"Cleaned np/{canticle}/{number:02d}.tsv — removed lines {sorted(bad)}")
            removed += len(has_data)
    print(f"clean complete: {removed} line(s) removed")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="np.py")
    parser.add_argument("canticles", nargs="+", help="canticle names, e.g. inferno")
    parser.add_argument("--chunk", type=int, default=3, help="lines per LLM call (default 3)")
    parser.add_argument("-c", "--canto", metavar="SPEC", help=api.CANTO_SPEC_HELP)
    parser.add_argument("--check", action="store_true", help="validate artifacts, no model call")
    parser.add_argument("--strict", action="store_true", help="with --check: also fail (exit 1) on soft violations")
    parser.add_argument("--clean", action="store_true",
                        help="remove chunks with hard violations, then exit")
    parser.add_argument("--fix-clitics", action="store_true",
                        help="reconcile clitic mentions with Layer 2, no model call")
    parser.add_argument("--fix-repeats", action="store_true",
                        help="reassign duplicate repeated-word spans to distinct occurrences, no model call")
    parser.add_argument("--fix", action="store_true",
                        help="regenerate lines with soft violations, keep only improvements")
    add_harness_args(parser, default_model=None, default_max_turns=3)
    args = parser.parse_args()

    if err := api.check_canto_spec(args.canticles, args.canto):
        parser.error(err)

    if args.check:
        return check(args.canticles, args.canto, strict=args.strict)
    if args.fix_clitics:
        return fix_clitics(args.canticles, args.canto)
    if args.fix_repeats:
        return fix_repeats(args.canticles, args.canto)
    if args.clean:
        return clean(args.canticles, args.chunk, args.canto)
    if args.fix:
        if not args.model and not args.dry_run:
            parser.error("--model is required for --fix")
        return fix(args.canticles, args)
    if args.dry_run:
        return build(args.canticles, args)
    if not args.model:
        parser.error("--model is required for building (or pass --check / --dry-run)")
    return build(args.canticles, args)


if __name__ == "__main__":
    sys.exit(main())

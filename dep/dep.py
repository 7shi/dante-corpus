"""Build driver for Layer 4 (dependency / grammatical role) — a per-step generation script.

Like `morph/morph.py` (Layer 2) and `np/np.py` (Layer 3), the script that *generates* an
artifact lives in its own step directory (here `dep/`), while parsing, resolution, validation,
and I/O stay in the shared package (`dante_corpus/dep.py`, consumed by the runtime API). The
runtime API never calls a model.

Unlike Layer 2/3, which chunk source lines into fixed-size groups and align free-text model
output back to them by substring search, a dependency tree needs every head to resolve within
its parse unit — so lines are grouped into *sentences* (`dep.sentence_groups`) and the model is
given an authoritative numbered token list to cite indices from, rather than being asked to
reproduce words the code then has to re-find.

Generation resumes from its own output: each parse unit's rows are written back to the TSV as
soon as they validate, so an interrupted run continues where it stopped.

    uv run dep.py inferno -m ollama:gpt-oss        # all of Inferno (resumes)
    uv run dep.py inferno -c 1 -m ollama:gpt-oss   # just canto 1
    uv run dep.py inferno -c 12- -m ollama:gpt-oss # canto 12 on (also 11-20, 1,5,7)
    uv run dep.py inferno --force -m ...           # rebuild from scratch
    uv run dep.py inferno --check                  # code-only, no model
    uv run dep.py inferno -n                       # dry run: show pending units, no LLM
    uv run dep.py inferno --clean                  # remove parse units with hard violations
    uv run dep.py inferno --fix-labels             # relabel off-vocabulary respellings, no model
    uv run dep.py inferno --fix -m ollama:gpt-oss  # regenerate units with soft violations

`--check` validates committed artifacts against the deterministic tokens (every token has
exactly one row, every head resolves in-unit, no cycles, at least one root per unit, every
deprel in the frozen UD vocabulary) and reports soft violations (more than one root in a unit,
`acl:relcl` heads that are not nominal, and the other convention checks of `validate_unit`).

When Layer-2 morphology is present, generation annotates the numbered token list with each
token's part of speech, and the `acl:relcl`-head soft check uses it too.
"""

import argparse
import dataclasses
import sys
from pathlib import Path
from typing import Sequence

from dante_corpus import api, dep, morph, np
from dante_corpus.harness import (
    CantoContext,
    CorpusRunner,
    UnitRunResult,
    UnitSpec,
    add_harness_args,
    config_from_args,
    load_prompts,
)
from dante_corpus.tokenizer import has_alpha, tokenize

PROMPTS = load_prompts(Path(__file__).resolve().parent)
SYSTEM_PROMPT = PROMPTS["System Prompt"]

RETRIES = 2


def _alpha_tokens(text: str) -> list[str]:
    return [t for t in tokenize(text) if has_alpha(t)]


def _units(lines: tuple[api.Line, ...], size: int) -> list[tuple[api.Line, ...]]:
    """Group a canto's lines into dependency parse units (see `dep.sentence_groups`)."""
    nos = [line.no for line in lines]
    texts = [line.text for line in lines]
    by_no = {line.no: line for line in lines}
    return [tuple(by_no[no] for no in group) for group in dep.sentence_groups(nos, texts, size)]


def _load_committed(canticle: str, number: int) -> list[tuple[int, list[dep.DepRow]]]:
    """Already-frozen rows for a canto, ordered by line number — the checkpoint to resume from."""
    if not dep.has_dep(canticle, number):
        return []
    data = dep.load_dep(canticle, number)
    return [(no, list(rows)) for no, rows in sorted(data.items())]


def _morph_rows(canticle: str, number: int) -> dict[int, list]:
    """Layer-2 rows per line for POS hints and the acl:relcl soft check, or {} when absent."""
    if not morph.has_morph(canticle, number):
        return {}
    return {no: list(rows) for no, rows in morph.load_morph(canticle, number).items()}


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


def _prompt(nos: list[int], texts: list[str], morph_rows: dict[int, list]) -> str:
    lines_block = "\n".join(f"{no} {text}" for no, text in zip(nos, texts))
    token_lines: list[str] = []
    for no, text in zip(nos, texts):
        tokens = _alpha_tokens(text)
        rows = morph_rows.get(no)
        for i, tok in enumerate(tokens, start=1):
            pos = f" ({rows[i - 1].pos})" if rows and i - 1 < len(rows) else ""
            token_lines.append(f"{no}.{i} {tok}{pos}")
    return (
        "Parse the dependencies for this sentence:\n\n"
        + lines_block
        + "\n\nTokens (Line.Token Word (POS)):\n"
        + "\n".join(token_lines)
    )


def _classify_violations(
    nos: list[int], texts: list[str], rows_by_line: dict[int, list[dep.DepRow]],
    morph_rows: dict[int, list] | None,
) -> tuple[list[morph.Violation], list[morph.Violation]]:
    """Split validate_unit results into (hard, soft). tag -> soft; rest -> hard."""
    hard, soft = [], []
    for v in dep.validate_unit(nos, texts, rows_by_line, morph_rows):
        (soft if v.kind == "tag" else hard).append(v)
    return hard, soft


class DepAdapter:
    """`dante_corpus.harness.LayerAdapter` for Layer 4 (dependency trees; build and --fix)."""

    name = "dep"

    def __init__(
        self,
        *,
        chunk_size: int = dep.MAX_UNIT_LINES,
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
        texts_all = [line.text for line in lines]
        text_by_no = dict(zip(nos_all, texts_all))
        morph_rows = _morph_rows(canticle, canto)

        if self.fix_only:
            if not dep.has_dep(canticle, canto):
                return CantoContext(
                    canticle=canticle,
                    canto=canto,
                    nos=nos_all,
                    units=[],
                    state={"committed": {}},
                )
            committed = {
                no: list(rows) for no, rows in dep.load_dep(canticle, canto).items()
            }
            units: list[UnitSpec] = []
            for group in dep.sentence_groups(nos_all, texts_all, dep.MAX_UNIT_LINES):
                if any(no not in committed for no in group):
                    continue
                unit_texts = [text_by_no[no] for no in group]
                rows_by_line = {no: list(committed[no]) for no in group}
                _, soft_before = _classify_violations(
                    group, unit_texts, rows_by_line, morph_rows
                )
                if not soft_before:
                    continue
                units.append(
                    UnitSpec(
                        canticle=canticle,
                        canto=canto,
                        line_start=group[0],
                        line_end=group[-1],
                        payload={
                            "nos": list(group),
                            "texts": unit_texts,
                            "morph_rows": {
                                no: morph_rows[no] for no in group if no in morph_rows
                            },
                            "soft_before": len(soft_before),
                        },
                        initial=rows_by_line,
                    )
                )
            if self.max_units is not None:
                units = units[: self.max_units]
            return CantoContext(
                canticle=canticle,
                canto=canto,
                nos=nos_all,
                units=units,
                state={"committed": committed},
            )

        committed = {} if force else {no: rows for no, rows in _load_committed(canticle, canto)}
        done = set(committed)
        units = []
        settled: set[str] = set()
        for unit in _units(lines, self.chunk_size):
            nos = [line.no for line in unit]
            texts = [line.text for line in unit]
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
            state={"committed": committed},
        )

    def build_user_prompt(
        self,
        unit: UnitSpec,
        current: dict[int, list[dep.DepRow]] | None,
        feedback: str | None,
    ) -> str:
        prompt = _prompt(
            unit.payload["nos"], unit.payload["texts"], unit.payload["morph_rows"]
        )
        if feedback:
            return prompt + "\n\n" + feedback
        return prompt

    def parse(
        self, text: str, unit: UnitSpec
    ) -> tuple[dict[int, list[dep.DepRow]] | None, str]:
        nos: list[int] = unit.payload["nos"]
        texts: list[str] = unit.payload["texts"]
        table_text = _merge_tables(text)
        try:
            rows_by_line, mismatches = dep.resolve_chunk(nos, texts, table_text)
        except ValueError as exc:
            return None, str(exc)
        if mismatches:
            return None, "; ".join(mismatches)
        return rows_by_line, ""

    def validate(
        self, value: dict[int, list[dep.DepRow]], unit: UnitSpec
    ) -> tuple[Sequence[morph.Violation], Sequence[morph.Violation]]:
        return _classify_violations(
            unit.payload["nos"],
            unit.payload["texts"],
            value,
            unit.payload["morph_rows"],
        )

    def summarize_value(self, value: dict[int, list[dep.DepRow]]) -> str:
        n = sum(len(rows) for rows in value.values())
        return f"{n} row(s)"

    def save_unit(
        self,
        ctx: CantoContext,
        unit: UnitSpec,
        result: UnitRunResult[dict[int, list[dep.DepRow]]],
    ) -> None:
        if not result.passed or result.value is None:
            return
        committed: dict[int, list[dep.DepRow]] = ctx.state["committed"]
        if self.fix_only:
            _, soft_after = _classify_violations(
                unit.payload["nos"],
                unit.payload["texts"],
                result.value,
                unit.payload["morph_rows"],
            )
            if len(soft_after) >= unit.payload["soft_before"]:
                return
        for no in unit.payload["nos"]:
            committed[no] = list(result.value.get(no, []))
        dep.write_dep(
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
    adapter = DepAdapter(chunk_size=args.chunk, fix_only=False)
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
            if not dep.has_dep(canticle, number):
                print(f"Missing: dep/{canticle}/{number:02d}.tsv", file=sys.stderr)
                hard += 1
                continue
            data = dep.load_dep(canticle, number)
            morph_rows = _morph_rows(canticle, number)
            lines = api.canto(canticle, number).lines()
            text_by_no = {line.no: line.text for line in lines}
            nos_all = [line.no for line in lines]
            texts_all = [line.text for line in lines]
            missing = [no for no in nos_all if no not in data]
            hard += len(missing)
            for unit in dep.sentence_groups(nos_all, texts_all, dep.MAX_UNIT_LINES):
                if any(no in missing for no in unit):
                    continue  # already counted above; don't double-report as a count violation
                unit_texts = [text_by_no[no] for no in unit]
                rows_by_line = {no: list(data[no]) for no in unit}
                hard_vs, soft_vs = _classify_violations(unit, unit_texts, rows_by_line, morph_rows)
                for v in hard_vs:
                    print(f"{canticle} {number}:{v.line} [{v.kind}] {v.detail}", file=sys.stderr)
                    hard += 1
                for v in soft_vs:
                    soft += 1
                    print(f"{canticle} {number}:{v.line} [{v.kind}] {v.detail}", file=sys.stderr)
            if np.has_np(canticle, number):
                for v in dep.np_head_violations(np.load_np(canticle, number), data, morph_rows):
                    soft += 1
                    print(f"{canticle} {number}:{v.line} [{v.kind}] {v.detail}", file=sys.stderr)
            if missing:
                print(f"{canticle} {number}: missing lines {missing}", file=sys.stderr)
    print(f"check complete: {hard} hard, {soft} soft violation(s)")
    return 1 if hard or (strict and soft) else 0


def clean(canticles: list[str], size: int, spec: str | None) -> int:
    removed = 0
    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not dep.has_dep(canticle, number):
                continue
            data = dep.load_dep(canticle, number)
            lines = api.canto(canticle, number).lines()
            nos_all = [line.no for line in lines]
            texts_all = [line.text for line in lines]
            text_by_no = dict(zip(nos_all, texts_all))

            # Remove parse units with any hard violation (soft is reported, not cleaned).
            bad: set[int] = set()
            for unit in dep.sentence_groups(nos_all, texts_all, size):
                unit_texts = [text_by_no[no] for no in unit]
                rows_by_line = {no: list(data.get(no, ())) for no in unit}
                hard_vs, _ = _classify_violations(unit, unit_texts, rows_by_line, None)
                if hard_vs:
                    bad.update(unit)
            has_data = bad & data.keys()
            if has_data:
                for no in bad:
                    data.pop(no, None)
                out = sorted(data.items())
                dep.write_dep(canticle, number, [(no, list(rows)) for no, rows in out])
                print(f"Cleaned dep/{canticle}/{number:02d}.tsv — removed lines {sorted(bad)}")
            removed += len(has_data)
    print(f"clean complete: {removed} line(s) removed")
    return 0


# Off-vocabulary labels the model used that are pure respellings or near-synonyms of a relation
# already in `dep.DEPRELS` — safe to rewrite deterministically, no model call. Measured across the
# full 100-canto build; see dep/README.md's *Check* section for the counts behind each mapping.
LABEL_ALIASES = {
    "relcl": "acl:relcl",
    "nsubjpass": "nsubj:pass",
    "auxpass": "aux:pass",
    "indobj": "iobj",
    "iobl": "iobj",
    "numeral": "nummod",
    "nmod:poss": "det:poss",
    "intj": "discourse",
    "interjection": "discourse",
    "refl": "expl:pass",
    "reflex": "expl:pass",
    "pron": "expl:pass",
    "pred": "xcomp",
    "predadj": "xcomp",
    "acomp": "xcomp",
    "obj:comp": "xcomp",
    "obj:pred": "xcomp",
}


def fix_labels(canticles: list[str], spec: str | None) -> int:
    """Rewrite off-vocabulary deprels that are pure respellings of a frozen label in place.

    Deterministic, no model call: `LABEL_ALIASES` maps each label to the `dep.DEPRELS` member it
    stands in for (e.g. `nsubjpass` -> `nsubj:pass`, `refl`/`reflex`/`pron` -> `expl:pass`)."""
    changed = 0
    for canticle in canticles:
        numbers = api.select_cantos(canticle, spec)
        for number in numbers:
            if not dep.has_dep(canticle, number):
                continue
            data = dep.load_dep(canticle, number)
            n_changed = 0
            out: list[tuple[int, list[dep.DepRow]]] = []
            for no, rows in sorted(data.items()):
                new_rows = []
                for row in rows:
                    alias = LABEL_ALIASES.get(row.deprel)
                    if alias:
                        row = dataclasses.replace(row, deprel=alias)
                        n_changed += 1
                    new_rows.append(row)
                out.append((no, new_rows))
            if n_changed:
                dep.write_dep(canticle, number, out)
                print(f"Fixed dep/{canticle}/{number:02d}.tsv — relabeled {n_changed} row(s)")
                changed += n_changed
    print(f"fix-labels complete: {changed} row(s) relabeled")
    return 0


def fix(canticles: list[str], args: argparse.Namespace, *, generate=None) -> int:
    """Re-run the model on parse units carrying soft ("tag") violations, keeping only real improvements."""
    targets = [
        (canticle, number)
        for canticle in canticles
        for number in api.select_cantos(canticle, args.canto)
    ]
    config = config_from_args(args)
    adapter = DepAdapter(fix_only=True)
    report = CorpusRunner().run(
        targets, adapter=adapter, config=config, generate=generate
    )
    return 0 if report.gate_passed else 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="dep.py")
    parser.add_argument("canticles", nargs="+", help="canticle names, e.g. inferno")
    parser.add_argument("--chunk", type=int, default=dep.MAX_UNIT_LINES,
                        help=f"max lines per parse unit (default {dep.MAX_UNIT_LINES})")
    parser.add_argument("-c", "--canto", metavar="SPEC", help=api.CANTO_SPEC_HELP)
    parser.add_argument("--check", action="store_true", help="validate artifacts, no model call")
    parser.add_argument("--strict", action="store_true", help="with --check: also fail (exit 1) on soft violations")
    parser.add_argument("--clean", action="store_true",
                        help="remove parse units with hard violations, then exit")
    parser.add_argument("--fix-labels", action="store_true",
                        help="relabel off-vocabulary deprels that are pure respellings, no model call")
    parser.add_argument("--fix", action="store_true",
                        help="regenerate parse units carrying soft violations, keep only improvements")
    add_harness_args(parser, default_model=None, default_max_turns=3)
    args = parser.parse_args()

    if err := api.check_canto_spec(args.canticles, args.canto):
        parser.error(err)

    if args.check:
        return check(args.canticles, args.canto, strict=args.strict)
    if args.clean:
        return clean(args.canticles, args.chunk, args.canto)
    if args.fix_labels:
        return fix_labels(args.canticles, args.canto)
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

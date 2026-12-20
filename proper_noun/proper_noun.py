"""
Extract proper nouns from the Italian text of Dante's *Divine Comedy*,
one row per Italian line.

Drives `dante_corpus.harness.CorpusRunner` via `ProperNounAdapter`, preserving
the verbatim-substring alignment, variable-length TSV format, per-group disk
durability (append when extending, sorted rewrite when filling a gap), and
missing-line resume while inheriting all `docs/HARNESS.md` standing patterns
(stateful `llm7shi` Client, `<verdict>` retry feedback, `HarnessStatusLine`,
streaming JSONL logs, and `RunReport`).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, NamedTuple, Sequence, Tuple

import dante_corpus
from dante_corpus.harness import (
    CantoContext,
    CorpusRunner,
    UnitRunResult,
    UnitSpec,
    add_harness_args,
    config_from_args,
    load_prompts,
)

PROPER_NOUN_DIR = Path(__file__).resolve().parent
DEFAULT_BLOCK_SIZE = 3

PROMPTS = load_prompts(PROPER_NOUN_DIR)
SYSTEM_PROMPT = PROMPTS["System Prompt"]
PROMPT_TEMPLATE = PROMPTS["User Prompt Template"]


class ItalianLine:
    """Represents a single line of Italian source text, read via dante_corpus."""

    def __init__(self, full_text: str, line_num: int):
        self.full_text = full_text
        self.line_num = line_num

    def __repr__(self):
        return f"ItalianLine({self.full_text!r}, line_num={self.line_num})"


def load_italian_lines(canticle: str, canto: int) -> List[ItalianLine]:
    """Load a canto's Italian lines via the dante_corpus API."""
    return [
        ItalianLine(line.text, line.no)
        for line in dante_corpus.canto(canticle, canto).lines()
    ]


def chunk_lines(lines: List[ItalianLine], block_size: int) -> List[List[ItalianLine]]:
    return [lines[i : i + block_size] for i in range(0, len(lines), block_size)]


def pending_groups(
    italian_lines: List[ItalianLine], rows: dict, block_size: int
) -> List[List[ItalianLine]]:
    """Each `block_size`-line block's lines that have no row yet, split into contiguous runs."""
    groups: List[List[ItalianLine]] = []
    for block in chunk_lines(italian_lines, block_size):
        run: List[ItalianLine] = []
        for line in block:
            if line.line_num in rows:
                if run:
                    groups.append(run)
                    run = []
            else:
                run.append(line)
        if run:
            groups.append(run)
    return groups


def normalize(text: str) -> str:
    return text.translate(str.maketrans("’‘`´", "''''")).lower()


def find_verbatim(noun: str, line: str) -> str | None:
    pos = normalize(line).find(normalize(noun))
    if pos < 0:
        return None
    return line[pos : pos + len(noun)]


class LineRow(NamedTuple):
    """One row of output: an Italian line and its proper nouns."""

    line: ItalianLine
    nouns: List[str]


def validate_group(
    text: str, lines: List[ItalianLine]
) -> Tuple[List[List[str]], str] | Tuple[None, str]:
    """Parse and mechanically validate a TSV reply against the group's Italian lines."""
    expected = [line.line_num for line in lines]
    got: List[int] = []
    fields: List[List[str]] = []
    for row in text.strip().splitlines():
        row = row.strip()
        if not row or row.startswith("```"):
            continue
        number, *nouns = (field.strip() for field in row.split("\t"))
        if not number.isdigit():
            return None, f"row {row!r} does not start with a line number"
        got.append(int(number))
        fields.append(nouns)
    if got != expected:
        return None, f"line numbers {got} do not match the group's lines {expected}"

    rows: List[List[str]] = []
    for line, found in zip(lines, fields):
        nouns: List[str] = []
        for noun in found:
            if not noun:
                return None, f"line {line.line_num}: empty proper noun"
            verbatim = find_verbatim(noun, line.full_text)
            if verbatim is None:
                return None, (
                    f"line {line.line_num}: proper noun {noun!r} does not occur in "
                    f"the line {line.full_text!r}"
                )
            if verbatim not in nouns:
                nouns.append(verbatim)
        rows.append(nouns)
    return rows, ""


def format_row(line: ItalianLine, nouns: List[str]) -> str:
    return "\t".join([str(line.line_num), *nouns])


def append_rows(texts: List[str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for text in texts:
            f.write(text + "\n")
        f.flush()


def rewrite_tsv(rows: dict[int, str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for line_num in sorted(rows):
            f.write(rows[line_num] + "\n")
        f.flush()


def load_tsv(
    path: Path, italian_lines: List[ItalianLine]
) -> Tuple[dict[int, str], bool]:
    """Load an existing `<NN>.tsv` as `(rows_by_line, is_sorted)`."""
    rows: dict[int, str] = {}
    order: List[int] = []
    for row_num, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not text.strip():
            continue
        field = text.split("\t")[0]
        if not field.isdigit() or not 1 <= int(field) <= len(italian_lines):
            raise ValueError(
                f"{path} row {row_num}: {field!r} is not a line number of this canto (1-{len(italian_lines)})"
            )
        line_num = int(field)
        if line_num in rows:
            raise ValueError(f"{path} row {row_num}: line {line_num} appears twice")
        rows[line_num] = text
        order.append(line_num)
    return rows, order == sorted(order)


class ProperNounAdapter:
    """`dante_corpus.harness.LayerAdapter` for proper-noun extraction."""

    name = "proper_noun"

    def __init__(
        self,
        *,
        block_size: int = DEFAULT_BLOCK_SIZE,
        base_dir: Path | None = None,
        max_units: int | None = None,
    ):
        self.block_size = block_size
        self.base_dir = base_dir if base_dir is not None else PROPER_NOUN_DIR
        self.max_units = max_units

    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def prompt_digest(self) -> str:
        return PROMPTS.digest()

    def load_canto(
        self, canticle: str, canto: int, *, force: bool = False
    ) -> CantoContext:
        italian_lines = load_italian_lines(canticle, canto)
        nos_all = [line.line_num for line in italian_lines]
        tsv_path = self.base_dir / canticle / f"{canto:02d}.tsv"

        rows: dict[int, str] = {}
        in_order = True
        if not force and tsv_path.exists():
            rows, in_order = load_tsv(tsv_path, italian_lines)

        groups = pending_groups(italian_lines, rows, self.block_size)
        if self.max_units is not None:
            groups = groups[: self.max_units]

        units = [
            UnitSpec(
                canticle=canticle,
                canto=canto,
                line_start=group[0].line_num,
                line_end=group[-1].line_num,
                payload={"lines": group},
            )
            for group in groups
        ]
        return CantoContext(
            canticle=canticle,
            canto=canto,
            nos=nos_all,
            units=units,
            state={
                "tsv_path": tsv_path,
                "rows": rows,
                "in_order": in_order,
                "disk_max": max(rows, default=0),
            },
        )

    def build_user_prompt(
        self,
        unit: UnitSpec,
        current: List[List[str]] | None,
        feedback: str | None,
    ) -> str:
        lines: List[ItalianLine] = unit.payload["lines"]
        n = len(lines)
        numbered = "\n".join(f"{line.line_num} {line.full_text}" for line in lines)
        prompt = PROMPT_TEMPLATE.format(n=n, numbered=numbered)
        if feedback:
            return prompt + "\n\n" + feedback
        return prompt

    def parse(
        self, text: str, unit: UnitSpec
    ) -> tuple[List[List[str]] | None, str]:
        return validate_group(text, unit.payload["lines"])

    def validate(
        self, value: List[List[str]], unit: UnitSpec
    ) -> tuple[Sequence, Sequence]:
        return [], []

    def summarize_value(self, value: List[List[str]]) -> str:
        n = sum(len(nouns) for nouns in value)
        return f"{n} noun(s)"

    def save_unit(
        self,
        ctx: CantoContext,
        unit: UnitSpec,
        result: UnitRunResult[List[List[str]]],
    ) -> None:
        if not result.passed or result.value is None:
            return
        lines: List[ItalianLine] = unit.payload["lines"]
        nums = [line.line_num for line in lines]
        texts = [format_row(line, nouns) for line, nouns in zip(lines, result.value)]
        rows: dict[int, str] = ctx.state["rows"]
        rows.update(zip(nums, texts))
        tsv_path: Path = ctx.state["tsv_path"]
        if ctx.state["in_order"] and nums[0] > ctx.state["disk_max"]:
            append_rows(texts, tsv_path)
        else:
            rewrite_tsv(rows, tsv_path)
            ctx.state["in_order"] = True
        ctx.state["disk_max"] = max(rows)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Extract proper nouns from the Italian text, one row per processed line "
            "(variable-length TSV, one LLM call per group of consecutive lines)"
        )
    )
    parser.add_argument(
        "canticles",
        nargs="+",
        choices=["inferno", "purgatorio", "paradiso"],
        help="Cantica name(s)",
    )
    parser.add_argument("-c", "--canto", help=dante_corpus.api.CANTO_SPEC_HELP)
    parser.add_argument(
        "-b",
        "--block-size",
        type=int,
        default=DEFAULT_BLOCK_SIZE,
        help=(
            f"Number of Italian lines per LLM call (default: {DEFAULT_BLOCK_SIZE}); "
            "a rerun asks about at most this many, and only missing lines"
        ),
    )
    parser.add_argument(
        "-o",
        "--out-dir",
        type=Path,
        help=(
            "Directory holding <canticle>/<NN>.tsv (default: proper_noun/), "
            "e.g. proper_noun/qwen3.8fn for a comparison run"
        ),
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Process only the first pending group per canto, for a quick smoke test",
    )
    add_harness_args(
        parser,
        default_model="ollama:qwen3.6",
        default_max_turns=3,
        expose_temperature=True,
        default_temperature=1.0,
    )

    args = parser.parse_args()
    if err := dante_corpus.api.check_canto_spec(args.canticles, args.canto):
        parser.error(err)
    if args.block_size < 1:
        parser.error("--block-size must be at least 1")

    targets = [
        (canticle, canto)
        for canticle in args.canticles
        for canto in dante_corpus.api.select_cantos(canticle, args.canto)
    ]
    config = config_from_args(args)
    adapter = ProperNounAdapter(
        block_size=args.block_size,
        base_dir=args.out_dir.resolve() if args.out_dir else None,
        max_units=1 if args.test else None,
    )
    report = CorpusRunner().run(targets, adapter=adapter, config=config)
    return 0 if report.gate_passed else 1


if __name__ == "__main__":
    sys.exit(main())

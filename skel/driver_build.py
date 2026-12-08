"""Build driver for Layer 5 (initial extraction and whole-unit regeneration)."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from dante_corpus import api, dep, morph, skel
from dante_corpus.harness import (
    CantoContext,
    CorpusRunner,
    UnitRunResult,
    UnitSpec,
    config_from_args,
    load_prompts,
)

try:
    from .driver_ui import (
        _alpha_tokens,
        _case_rows,
        _dep_rows,
        _load_committed,
        _log_field_notes,
        _morph_rows,
        _np_rows,
        _split_field_notes,
        _units,
    )
except ImportError:
    from driver_ui import (
        _alpha_tokens,
        _case_rows,
        _dep_rows,
        _load_committed,
        _log_field_notes,
        _morph_rows,
        _np_rows,
        _split_field_notes,
        _units,
    )

PROMPTS = load_prompts(Path(__file__).resolve().parent)
SYSTEM_PROMPT = PROMPTS["System Prompt"]

RETRIES = 2


def _merge_tables(text: str) -> str:
    """Merge multiple Markdown pipe-tables into one."""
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


def _prompt(
    nos: list[int], texts: list[str], morph_rows: dict[int, list], np_rows: dict[int, list],
    hint: str | None = None,
) -> str:
    lines_block = "\n".join(f"{no} {text}" for no, text in zip(nos, texts))
    token_lines: list[str] = []
    for no, text in zip(nos, texts):
        tokens = _alpha_tokens(text)
        rows = morph_rows.get(no)
        for i, tok in enumerate(tokens, start=1):
            pos = f" ({rows[i - 1].pos})" if rows and i - 1 < len(rows) else ""
            token_lines.append(f"{no}.{i} {tok}{pos}")
    np_lines: list[str] = []
    for no in nos:
        for span in sorted(np_rows.get(no, ()), key=lambda s: (s.start, -s.end)):
            np_lines.append(f"{no}.{span.head} [{span.text}]")
    parts = [
        "Give the predicate-argument skeleton for this sentence:\n\n" + lines_block,
        "Tokens (Line.Token Word (POS)):\n" + "\n".join(token_lines),
    ]
    if np_lines:
        parts.append("Noun phrases (Line.Head [text]):\n" + "\n".join(np_lines))
    if hint:
        parts.append(hint)
    return "\n\n".join(parts)


def _parse_skel_reply(
    text: str,
    nos: list[int],
    texts: list[str],
) -> tuple[dict[int, list[skel.SkelRow]] | None, str]:
    table_text, _notes = _split_field_notes(text)
    table_text = _merge_tables(table_text)
    try:
        rows_by_line, mismatches = skel.resolve_chunk(nos, texts, table_text)
    except ValueError as exc:
        return None, str(exc)
    if mismatches:
        return None, "; ".join(mismatches)
    return rows_by_line, ""


class SkelAdapter:
    """`dante_corpus.harness.LayerAdapter` for Layer 5 (predicate-argument skeleton)."""

    name = "skel"

    def __init__(
        self,
        *,
        chunk_size: int = dep.MAX_UNIT_LINES,
        max_units: int | None = None,
    ):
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
        committed: dict[int, list[skel.SkelRow]] = {}
        if not force:
            committed = {no: rows for no, rows in _load_committed(canticle, canto)}
        done = set(committed)
        morph_rows = _morph_rows(canticle, canto)
        np_rows = _np_rows(canticle, canto)
        dep_rows = _dep_rows(canticle, canto)
        case_rows = _case_rows(canticle, canto)

        units: list[UnitSpec] = []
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
                    "np_rows": {no: np_rows[no] for no in nos if no in np_rows},
                    "dep_rows": {no: dep_rows[no] for no in nos if no in dep_rows},
                    "case_rows": {no: case_rows[no] for no in nos if no in case_rows},
                    "hint": None,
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
        current: dict[int, list[skel.SkelRow]] | None,
        feedback: str | None,
    ) -> str:
        prompt = _prompt(
            unit.payload["nos"],
            unit.payload["texts"],
            unit.payload["morph_rows"],
            unit.payload["np_rows"],
            unit.payload.get("hint"),
        )
        if feedback:
            return prompt + "\n\n" + feedback
        return prompt

    def parse(
        self, text: str, unit: UnitSpec
    ) -> tuple[dict[int, list[skel.SkelRow]] | None, str]:
        return _parse_skel_reply(text, unit.payload["nos"], unit.payload["texts"])

    def validate(
        self, value: dict[int, list[skel.SkelRow]], unit: UnitSpec
    ) -> tuple[Sequence[morph.Violation], Sequence[morph.Violation]]:
        hard, soft = [], []
        for v in skel.validate_unit(
            unit.payload["nos"],
            unit.payload["texts"],
            value,
            unit.payload["morph_rows"],
            unit.payload["np_rows"],
            unit.payload["dep_rows"],
            unit.payload["case_rows"],
        ):
            (soft if v.kind == "tag" else hard).append(v)
        return hard, soft

    def summarize_value(self, value: dict[int, list[skel.SkelRow]]) -> str:
        n = sum(len(rows) for rows in value.values())
        return f"{n} row(s)"

    def save_unit(
        self,
        ctx: CantoContext,
        unit: UnitSpec,
        result: UnitRunResult[dict[int, list[skel.SkelRow]]],
    ) -> None:
        if not result.passed or result.value is None:
            return
        committed: dict[int, list[skel.SkelRow]] = ctx.state["committed"]
        for no in unit.payload["nos"]:
            committed[no] = list(result.value.get(no, []))
        skel.write_skel(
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
    adapter = SkelAdapter(chunk_size=args.chunk)
    report = CorpusRunner().run(
        targets, adapter=adapter, config=config, generate=generate
    )
    return 0 if report.gate_passed else 1

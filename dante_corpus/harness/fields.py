"""Line-oriented `label: text` field parser and JSONL-backed adapter base (`docs/HARNESS.md`)."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .loop import UnitRunResult, UnitSpec, Violation
from .prompts import PromptSet, prompt_digest
from .runner import CantoContext

__all__ = [
    "FieldAdapter",
    "parse_fields",
]

_FIELD_LINE = re.compile(r"[\s*]*(\w+)[\s*]*:[\s*]*(.*?)[\s*]*")


def parse_fields(text: str, fields: Sequence[str]) -> tuple[dict[str, str] | None, str]:
    """Parse `label: value` lines (allowing Markdown bold labels) for the declared `fields`."""
    wanted = set(fields)
    found: dict[str, str] = {}
    for line in text.splitlines():
        m = _FIELD_LINE.fullmatch(line)
        if m and m[1] in wanted:
            if m[1] in found:
                return None, f"`{m[1]}:` is there more than once."
            found[m[1]] = m[2]
    missing = [f for f in fields if not found.get(f)]
    if missing:
        return None, "Missing or empty: " + ", ".join(f"`{f}:`" for f in missing)
    return found, ""


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _rewrite_jsonl(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


class FieldAdapter:
    """Base `LayerAdapter` for tasks that answer `label: text` fields per unit and store one JSONL row per unit.

    Subclasses define `fields`, `prompts`, `units()`, `prompt_vars()`, and optionally `validate()`.
    """

    fields: tuple[str, ...]
    prompts: PromptSet

    def __init__(self, name: str, output: str | Path, model: str):
        self.name = name
        self.output = Path(output)
        self.model = model

    def system_prompt(self) -> str:
        return self.prompts["System Prompt"]

    def prompt_digest(self) -> str:
        return self.prompts.digest()

    def output_path(self, canticle: str, canto: int) -> Path:
        return self.output / canticle / f"{canto:02d}.jsonl"

    def units(self, canticle: str, canto: int) -> tuple[list[int], list[UnitSpec]]:
        raise NotImplementedError

    def prompt_vars(self, unit: UnitSpec) -> dict[str, object]:
        raise NotImplementedError

    def _asked(self, unit: UnitSpec) -> str:
        return prompt_digest("\n".join((self.model, self.prompt_digest(), self.build_user_prompt(unit, None, None))))

    def load_canto(self, canticle: str, canto: int, *, force: bool = False) -> CantoContext:
        nos, units = self.units(canticle, canto)
        path = self.output_path(canticle, canto)
        existing = _read_jsonl(path)
        stored = {r["lines"][0]: r for r in existing} if not force else {}
        kept = {u.line_start: stored[u.line_start] for u in units if stored.get(u.line_start, {}).get("asked") == self._asked(u)}
        # Track whether the file on disk matches `kept` in order so new units can simply append.
        file_clean = len(existing) == len(kept) and [r["lines"][0] for r in existing] == sorted(kept)
        settled = {u.unit_id for u in units if u.line_start in kept}
        return CantoContext(canticle, canto, nos, units, settled_units=settled, state=[path, kept, file_clean])

    def build_user_prompt(self, unit: UnitSpec, current: Any | None, feedback: str | None) -> str:
        body = self.prompts["User Prompt"].format(**self.prompt_vars(unit))
        return body + (f"\n\n{feedback}" if feedback else "")

    def parse(self, text: str, unit: UnitSpec) -> tuple[dict[str, str] | None, str]:
        return parse_fields(text, self.fields)

    def validate(self, value: dict[str, str], unit: UnitSpec) -> tuple[Sequence[Violation], Sequence[Violation]]:
        return [], []

    def save_unit(self, ctx: CantoContext, unit: UnitSpec, result: UnitRunResult) -> None:
        if not result.passed or result.value is None:
            return
        path, kept, file_clean = ctx.state
        row = {"lines": [unit.line_start, unit.line_end], **result.value, "asked": self._asked(unit)}
        can_append = file_clean and (not kept or unit.line_start > max(kept))
        kept[unit.line_start] = row
        if can_append:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
        else:
            _rewrite_jsonl(path, [kept[n] for n in sorted(kept)])
            ctx.state[2] = True

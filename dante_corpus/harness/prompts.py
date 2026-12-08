"""Prompt file loader for layer drivers (`PROMPT.md` with L1-heading sections).

Each layer directory stores its prompts in a plain `PROMPT.md` file where each
prompt is introduced by a level-1 Markdown heading (`# System Prompt`,
`# User Prompt Template`, etc.). Headings inside a prompt body use level 2
(`##`) or deeper, and `# ` lines inside fenced code blocks are ignored.

`load_prompts()` parses that file into a `PromptSet` mapping heading titles to
prompt bodies and computes a stable SHA-256 `digest()` so `CorpusRunner` can
stamp every JSONL `summary` record with the exact prompt version that ran.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

__all__ = [
    "PromptError",
    "PromptSet",
    "load_prompts",
    "prompt_digest",
]


class PromptError(Exception):
    """A `PROMPT.md` file is missing, malformed, or lacks a requested section."""


def prompt_digest(text: str) -> str:
    """Stable SHA-256 hex digest of a prompt string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class PromptSet:
    """Parsed sections of one `PROMPT.md` file plus its SHA-256 digest."""

    path: Path
    sections: dict[str, str]
    _digest: str

    def __getitem__(self, name: str) -> str:
        if name not in self.sections:
            available = ", ".join(self.sections) or "(none)"
            raise PromptError(
                f"{self.path}: missing prompt section {name!r} (available: {available})"
            )
        return self.sections[name]

    def get(self, name: str, default: str | None = None) -> str | None:
        return self.sections.get(name, default)

    def __contains__(self, name: object) -> bool:
        return name in self.sections

    def __iter__(self) -> Iterator[str]:
        return iter(self.sections)

    def __len__(self) -> int:
        return len(self.sections)

    def keys(self):
        return self.sections.keys()

    def digest(self) -> str:
        """SHA-256 hex digest of the `PROMPT.md` file bytes."""
        return self._digest


def load_prompts(path: str | Path) -> PromptSet:
    """Load prompts from `PROMPT.md` (accepts either a directory or a file path)."""
    p = Path(path)
    target = (p / "PROMPT.md") if p.is_dir() else p
    if not target.is_file():
        raise PromptError(f"{target}: prompt file not found")

    raw_bytes = target.read_bytes()
    text = raw_bytes.decode("utf-8")

    sections: dict[str, list[str]] = {}
    current: str | None = None
    fence_char: str | None = None
    fence_len = 0

    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        if fence_char is not None:
            if stripped.startswith(fence_char * fence_len) and stripped.strip(fence_char).strip() == "":
                fence_char = None
                fence_len = 0
            if current is not None:
                sections[current].append(line)
            continue

        if stripped.startswith("```") or stripped.startswith("~~~"):
            ch = stripped[0]
            n = len(stripped) - len(stripped.lstrip(ch))
            if n >= 3:
                fence_char = ch
                fence_len = n
                if current is not None:
                    sections[current].append(line)
                continue

        if line.startswith("# ") and not line.startswith("##"):
            title = line[2:].strip()
            if not title:
                raise PromptError(f"{target}:{lineno}: empty L1 heading")
            if title in sections:
                raise PromptError(f"{target}:{lineno}: duplicate prompt section {title!r}")
            current = title
            sections[current] = []
            continue

        if current is not None:
            sections[current].append(line)

    if not sections:
        raise PromptError(f"{target}: no L1 heading ('# <Prompt Name>') found")

    cleaned = {title: "\n".join(lines).strip("\n") for title, lines in sections.items()}
    return PromptSet(
        path=target,
        sections=cleaned,
        _digest=hashlib.sha256(raw_bytes).hexdigest(),
    )

"""Deterministic testing helpers (`docs/HARNESS.md` §7).

`StubGenerate` stands in for `llm7shi_generate`: it returns scripted raw text
replies through the exact same `generate(messages) -> str` + `.reset()` surface,
so tests exercise real prompts, real parsers, real validators, real JSONL logs,
and real resume logic without touching a model or network.
"""

from __future__ import annotations

from typing import Callable, Iterable

__all__ = ["StubGenerate"]


class StubGenerate:
    """Scripted `generate(messages) -> str` callable with `.reset()` tracking."""

    def __init__(
        self,
        replies: Iterable[str] | Callable[[list[dict]], str],
    ):
        self._handler: Callable[[list[dict]], str] | None = (
            replies if callable(replies) else None
        )
        self._queue: list[str] = [] if callable(replies) else list(replies)
        self.calls: list[list[dict]] = []
        self.resets: int = 0

    def __call__(self, messages: list[dict]) -> str:
        snapshot = [dict(m) for m in messages]
        self.calls.append(snapshot)
        if self._handler is not None:
            return self._handler(snapshot)
        if not self._queue:
            raise AssertionError(
                f"StubGenerate exhausted after {len(self.calls) - 1} call(s)"
            )
        return self._queue.pop(0)

    def reset(self) -> None:
        self.resets += 1

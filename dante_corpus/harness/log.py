"""Streaming JSONL log sink (`docs/HARNESS.md` §5).

Enforces the standing JSONL log contract automatically for every CLI built on
`dante_corpus.harness`:

- One JSON object appended and flushed per settled unit of work (durable on
  interrupt).
- Final `{"record": "summary", ...}` record closes each run.
- The log is a record only: the runner never reads it back, and resuming is
  decided from each layer's own output. `append=True` (default) keeps earlier
  runs' records and appends after them; `append=False` truncates (`--truncate`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TextIO

__all__ = [
    "JsonlLog",
    "is_log_complete",
    "load_log",
]


def load_log(path: str | Path) -> list[dict]:
    """Parse a JSONL log into records, skipping blank lines and torn tails."""
    p = Path(path)
    if not p.exists():
        return []
    records: list[dict] = []
    with p.open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError:
                continue
            if isinstance(record, dict):
                records.append(record)
    return records


def is_log_complete(path: str | Path) -> bool:
    """True when the log exists and its last valid record is `record == "summary"`."""
    records = load_log(path)
    return bool(records) and records[-1].get("record") == "summary"


class JsonlLog:
    """Streaming JSONL artifact file, opened in append or truncate mode.

    Structured callers use `append(record)` and `write_summary(metrics)`. The
    `.stream` text handle is shared with `llm7shi_generate(request_log=...)` so
    `llm_request`/`llm_response` records land in the same file.
    """

    def __init__(self, path: str | Path, *, append: bool = True):
        self.path = Path(path)
        self.append_mode = append
        self._fh: TextIO | None = None

    def open(self) -> None:
        """Open the sink for writing; existing records are never read back.

        In append mode a torn last line (a killed run) is closed with a newline so
        the next record starts on a line of its own; `load_log` skips the torn one.
        """
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.append_mode:
            self._fh = self.path.open("w", encoding="utf-8")
            return
        torn = False
        if self.path.exists() and self.path.stat().st_size > 0:
            with self.path.open("rb") as fh:
                fh.seek(-1, 2)
                torn = fh.read(1) != b"\n"
        self._fh = self.path.open("a", encoding="utf-8")
        if torn:
            self._fh.write("\n")
            self._fh.flush()

    @property
    def stream(self) -> TextIO:
        """Underlying open text handle (e.g. for `llm7shi_generate(request_log=...)`)."""
        if self._fh is None:
            raise RuntimeError("JsonlLog is not open")
        return self._fh

    def append(self, record: dict) -> None:
        """Append one JSON record and flush immediately."""
        if self._fh is None:
            raise RuntimeError("JsonlLog is not open")
        self._fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._fh.flush()

    def write_summary(self, metrics: dict, **extra) -> dict:
        """Append the final `summary` completion marker and flush."""
        record = {"record": "summary", **extra, **metrics}
        self.append(record)
        return record

    def close(self) -> None:
        if self._fh is not None:
            self._fh.flush()
            self._fh.close()
            self._fh = None

    def __enter__(self) -> "JsonlLog":
        self.open()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

"""Streaming JSONL log sink with atomic resume (`HARNESS.md` §5).

Enforces the standing JSONL log contract automatically for every CLI built on
`dante_corpus.harness`:

- One JSON object appended and flushed per settled unit of work (durable on
  interrupt).
- Final `{"record": "summary", ...}` record acts as the completion marker.
- In `resume=True` mode, an existing log is read at startup: torn/unparsable
  trailing lines are skipped (never fatal), any superseded `summary` records are
  stripped atomically (`NamedTemporaryFile` + `os.replace`) so the completion
  marker stays exact, and prior records are returned to the runner to rebuild
  aggregates and skip completed work.
- In `resume=False` mode (truncate), the file is opened fresh (`"w"`).
"""

from __future__ import annotations

import json
import os
import tempfile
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


def _rewrite_without_summaries(path: Path, records: list[dict]) -> None:
    """Atomically rewrite `path` keeping every non-summary record."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp:
            for rec in records:
                tmp.write(json.dumps(rec, ensure_ascii=False) + "\n")
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


class JsonlLog:
    """Streaming JSONL artifact file supporting both resume and truncate modes.

    Also exposes `.write(str)` / `.flush()` compatibility if needed, though
    structured callers should use `append(record)` and `write_summary(metrics)`.
    A `.request_sink` text-stream view is provided for `llm7shi_generate(request_log=...)`
    so `llm_request`/`llm_response` records share the same file handle cleanly.
    """

    def __init__(self, path: str | Path, *, resume: bool = True):
        self.path = Path(path)
        self.resume = resume
        self.prior_records: list[dict] = []
        self._fh: TextIO | None = None

    def open(self) -> list[dict]:
        """Open the sink, loading prior records and stripping old summaries on resume."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.resume and self.path.exists():
            raw = load_log(self.path)
            had_summary = any(r.get("record") == "summary" for r in raw)
            kept = [r for r in raw if r.get("record") != "summary"]
            if had_summary or len(kept) != len(raw):
                _rewrite_without_summaries(self.path, kept)
            self.prior_records = kept
            self._fh = self.path.open("a", encoding="utf-8")
        else:
            self.prior_records = []
            self._fh = self.path.open("w", encoding="utf-8")
        return list(self.prior_records)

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

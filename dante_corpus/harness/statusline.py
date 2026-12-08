"""Rich status bar and live-run progress markers (`HARNESS.md` §4).

`llm7shi.statusline.StatusLine` renders a spinner + completed/total bar that
coexists with streamed LLM output on one shared Rich console. `HarnessStatusLine`
adds two harness-wide conventions on top of it:

- **Retry accounting (`wait_retry`)**: llm7shi auto-retries transient API 429
  backoffs silently; `_CountingConsoleStream` counts every retry and sums its
  requested delay (`api_retries`, `api_retry_seconds`), exposed to runners via
  `retry_snapshot` / `retry_delta`.
- **Two elapsed clocks**: when an enclosing Makefile spans multiple processes
  and passes `--started-at`, `run_started_at` is forwarded to
  `progress(started_at=...)` so the run's cumulative clock appears beside the
  label while the per-process clock stays at the far right.

Import of `llm7shi.statusline` is guarded so the harness works even when the
optional `statusline` extra is absent (falling back to plain stderr lines).
"""

from __future__ import annotations

import sys

try:
    from llm7shi.statusline import StatusLine, StatusLineConsoleStream
except ImportError:  # pragma: no cover - rich ships via llm7shi[statusline]
    HarnessStatusLine = None
else:

    class _CountingConsoleStream(StatusLineConsoleStream):
        """Stream that keeps a tally of the time spent waiting on retries."""

        def __init__(self, console, status_line):
            super().__init__(console, status_line)
            self.api_retries = 0
            self.api_retry_seconds = 0.0

        def wait_retry(self, delay, message="Retrying..."):
            self.api_retries += 1
            try:
                self.api_retry_seconds += float(delay)
            except (TypeError, ValueError):
                pass
            super().wait_retry(delay, message)

    class HarnessStatusLine(StatusLine):
        """StatusLine whose stream counts retries, and whose bar shows the
        enclosing run's elapsed time when the caller supplies its start."""

        def __init__(self, *, run_started_at: float | None = None):
            super().__init__()
            self.stream = _CountingConsoleStream(self.console, self)
            self.run_started_at: float | None = run_started_at

        def progress(self, total, start=0, label=None, started_at=None):
            return super().progress(total, start, label, started_at or self.run_started_at)


def retry_snapshot(status_line) -> tuple[int, float] | None:
    """`(count, seconds)` of API-retry backoffs seen so far, or None if untracked."""
    stream = getattr(status_line, "stream", None)
    count = getattr(stream, "api_retries", None)
    if count is None:
        return None
    return count, getattr(stream, "api_retry_seconds", 0.0)


def retry_delta(
    snapshot: tuple[int, float] | None, status_line
) -> tuple[int, float] | None:
    """Backoff `(count, seconds)` accumulated since `snapshot`; None if untracked."""
    if snapshot is None:
        return None
    now = retry_snapshot(status_line)
    if now is None:
        return 0, 0.0
    return max(now[0] - snapshot[0], 0), max(now[1] - snapshot[1], 0.0)


def progress_separator(label: str, index: int, total: int, stream=None) -> None:
    """Announce a major unit (e.g. canto) with its `[index/total]` run position."""
    stream = sys.stderr if stream is None else stream
    print(f"\n===== [{index}/{total}] {label} =====", file=stream, flush=True)


def progress_subseparator(label: str, stream=None) -> None:
    """Divide named passes inside a session or canto."""
    stream = sys.stderr if stream is None else stream
    print(f"--- {label} ---", file=stream, flush=True)


__all__ = [
    "HarnessStatusLine",
    "progress_separator",
    "progress_subseparator",
    "retry_delta",
    "retry_snapshot",
]

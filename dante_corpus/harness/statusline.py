"""Rich status bar and live-run progress markers (`docs/HARNESS.md` §5).

`llm7shi.statusline.StatusLine` renders a spinner + completed/total bar that
coexists with streamed LLM output on one shared Rich console. `HarnessStatusLine`
adds two harness-wide conventions on top of it:

- **Retry accounting (`wait_retry`)**: llm7shi auto-retries transient API 429
  backoffs silently; `_CountingConsoleStream` counts every retry and sums its
  requested delay (`api_retries`, `api_retry_seconds`), exposed to runners via
  `retry_snapshot` / `retry_delta`.
- **Two elapsed clocks**: every bar is opened with `dual=True`. The column
  beside the label shows the run's elapsed time: measured from `--started-at`
  (`run_started_at`, a unix timestamp) when an enclosing Makefile passes one,
  otherwise from this process's start. The far-right column shows the current
  canto's elapsed time, restarting with each canto's bar.
- **Line numbers**: a bar over part of a canto (`progress(..., lines=(82, 99))`)
  reads `90/99`, the current and the last line, and fills by the position in the part.

Import of `llm7shi.statusline` is guarded so the harness works even when the
optional `statusline` extra is absent (falling back to plain stderr lines).
"""

from __future__ import annotations

import sys

try:
    from rich.text import Text

    from llm7shi.statusline import (
        ElapsedColumn,
        MofNColumn,
        ProcessElapsedColumn,
        ProgressContext,
        StatusLine,
        StatusLineConsoleStream,
    )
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

    class _LineColumn(MofNColumn):
        """`line/last line`; other rows, such as the retry countdown, as usual."""

        def render(self, task):
            if "line" not in task.fields:
                return super().render(task)
            return Text(f"{task.fields['line']}/{task.fields['last']}", style="progress.download")

    class _HarnessProgressContext(ProgressContext):
        """Dual-clock bar whose label-side clock honors `run_started_at`."""

        lines: tuple[int, int] | None = None

        def __enter__(self):
            super().__enter__()
            if self.lines:
                self._progress.update(self._task, line=self.lines[0], last=self.lines[1])
            return self

        def relabel(self, label):
            self._progress.update(self._task, description=label)

        def update(self, completed):
            if self.lines is None:
                return super().update(completed)
            # a question may belong to a quote that starts before the part
            first, last = self.lines
            done = min(max(completed - first + 1, 0), last - first + 1)
            self._progress.update(self._task, completed=done, line=completed)

        def columns(self):
            columns = super().columns()
            columns[self.index_of(columns, MofNColumn)] = _LineColumn()
            run_started_at = getattr(self._status_line, "run_started_at", None)
            if self._dual and run_started_at is not None:
                # `--started-at` is a unix timestamp handed across processes, so
                # it is read against wall-clock time, not the monotonic clock
                i = self.index_of(columns, ProcessElapsedColumn)
                columns[i] = ElapsedColumn(run_started_at, monotonic=False)
            return columns

    class HarnessStatusLine(StatusLine):
        """StatusLine whose stream counts retries, and whose bar shows the run's
        elapsed time beside the label (from `run_started_at` when given, else
        from process start) and the canto's elapsed time at the far right."""

        progress_context_class = _HarnessProgressContext

        def __init__(self, *, run_started_at: float | None = None):
            super().__init__()
            self.stream = _CountingConsoleStream(self.console, self)
            self.run_started_at: float | None = run_started_at

        def progress(self, total, start=0, label=None, started_at=None, dual=True,
                     lines=None):
            # dual: run clock beside the label; the trailing clock starts fresh
            # (monotonic) when this bar opens, i.e. per canto
            bar = super().progress(total, start, label, started_at, dual)
            bar.lines = lines
            return bar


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

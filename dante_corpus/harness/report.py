"""Aggregate reporting: machine-readable `metrics()` and human `summary()` (`docs/HARNESS.md` §5).

`RunReport` consumes the exact JSONL records streamed by `CorpusRunner`
(`add_unit` / `add_canto`) for this run, plus `replayed` placeholders for units
the layer's artifact already holds. Keeping both faces backed by one accumulator guarantees `metrics()`
(embedded in the log's `summary` record) and `summary()` (printed by the CLI)
never drift.

All timings are summed per-turn / per-canto durations — never a start-to-end
wall span, so interrupted and resumed runs remain comparable.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

__all__ = [
    "SLOW_TURN_SECONDS",
    "RunReport",
]

SLOW_TURN_SECONDS = 300.0


@dataclass
class RunReport:
    """Aggregates streamed unit and canto records and renders both metrics and a summary."""

    layer: str = ""
    gate_pass_rate: float = 1.0
    cantos: int = 0
    cantos_passed: int = 0
    units: int = 0
    passed_units: int = 0
    resumed_units: int = 0
    stop_reasons: Counter = field(default_factory=Counter)
    hard_violations: int = 0
    soft_violations: int = 0
    violation_kinds: Counter = field(default_factory=Counter)
    turn_seconds: list[float] = field(default_factory=list)
    unit_seconds: list[float] = field(default_factory=list)
    canto_seconds: list[float] = field(default_factory=list)
    api_retries: list[int] = field(default_factory=list)
    api_retry_seconds: list[float] = field(default_factory=list)

    def add_unit(self, record: dict) -> None:
        self.units += 1
        self.passed_units += int(bool(record.get("passed")))
        if record.get("replayed"):
            self.resumed_units += 1
        reason = record.get("stop_reason") or ("replayed" if record.get("replayed") else "?")
        self.stop_reasons[reason] += 1
        self.hard_violations += int(record.get("hard_violations") or 0)
        self.soft_violations += int(record.get("soft_violations") or 0)
        for kind, count in (record.get("violation_kinds") or {}).items():
            self.violation_kinds[kind] += int(count)
        turns = record.get("turn_seconds") or []
        for s in turns:
            self.turn_seconds.append(float(s))
        elapsed = record.get("elapsed_seconds")
        if elapsed is not None:
            self.unit_seconds.append(float(elapsed))

    def add_canto(self, record: dict) -> None:
        self.cantos += 1
        self.cantos_passed += int(bool(record.get("passed")))
        seconds = record.get("elapsed_seconds")
        if seconds is not None:
            self.canto_seconds.append(float(seconds))
        retries = record.get("api_retries")
        if retries is not None:
            self.api_retries.append(int(retries))
            self.api_retry_seconds.append(float(record.get("api_retry_seconds") or 0.0))

    @property
    def pass_rate(self) -> float:
        return (self.passed_units / self.units) if self.units else 1.0

    @property
    def gate_passed(self) -> bool:
        return self.hard_violations == 0 and self.pass_rate >= self.gate_pass_rate

    def metrics(self) -> dict:
        turn_total = round(sum(self.turn_seconds), 3) if self.turn_seconds else 0.0
        turn_mean = (
            round(sum(self.turn_seconds) / len(self.turn_seconds), 3)
            if self.turn_seconds
            else None
        )
        turn_max = round(max(self.turn_seconds), 3) if self.turn_seconds else None
        slow_turns = sum(1 for s in self.turn_seconds if s >= SLOW_TURN_SECONDS)

        return {
            "layer": self.layer or None,
            "cantos": self.cantos,
            "cantos_passed": self.cantos_passed,
            "units": self.units,
            "passed_units": self.passed_units,
            "failed_units": self.units - self.passed_units,
            "resumed_units": self.resumed_units,
            "pass_rate": round(self.pass_rate, 4),
            "gate_pass_rate": self.gate_pass_rate,
            "gate_passed": self.gate_passed,
            "stop_reasons": dict(self.stop_reasons),
            "hard_violations": self.hard_violations,
            "soft_violations": self.soft_violations,
            "violation_kinds": dict(self.violation_kinds),
            "turn_count": len(self.turn_seconds),
            "turn_seconds_total": turn_total,
            "turn_seconds_mean": turn_mean,
            "turn_seconds_max": turn_max,
            "slow_turns": slow_turns,
            "unit_seconds_total": round(sum(self.unit_seconds), 3) if self.unit_seconds else 0.0,
            "unit_seconds_max": round(max(self.unit_seconds), 3) if self.unit_seconds else None,
            "wall_clock_seconds": round(sum(self.canto_seconds), 3) if self.canto_seconds else 0.0,
            "api_retries": sum(self.api_retries) if self.api_retries else None,
            "api_retry_seconds": (
                round(sum(self.api_retry_seconds), 3) if self.api_retry_seconds else None
            ),
        }

    def summary(self) -> str:
        gate_status = "PASS" if self.gate_passed else "FAIL"
        header = f"layer: {self.layer}" if self.layer else "run summary"
        lines = [
            header,
            f"cantos: {self.cantos_passed}/{self.cantos} passing",
            f"units: {self.passed_units}/{self.units} passing "
            f"(rate {self.pass_rate:.1%}, gate >= {self.gate_pass_rate:.0%} & 0 hard: {gate_status})"
            + (f", resumed {self.resumed_units}" if self.resumed_units else ""),
            f"violations: hard {self.hard_violations}, soft {self.soft_violations}",
        ]
        if self.stop_reasons:
            reasons = ", ".join(
                f"{k}={v}" for k, v in sorted(self.stop_reasons.items())
            )
            lines.append(f"  stop reasons: {reasons}")
        if self.violation_kinds:
            top = ", ".join(
                f"{k}={v}"
                for k, v in sorted(self.violation_kinds.items(), key=lambda kv: -kv[1])[:6]
            )
            lines.append(f"  top violation kinds: {top}")
        if self.turn_seconds:
            total = sum(self.turn_seconds)
            mean = total / len(self.turn_seconds)
            mx = max(self.turn_seconds)
            slow = sum(1 for s in self.turn_seconds if s >= SLOW_TURN_SECONDS)
            lines.append(
                f"turns: {len(self.turn_seconds)} in {total:.1f}s "
                f"(mean {mean:.1f}s, max {mx:.1f}s, slow >= {int(SLOW_TURN_SECONDS)}s: {slow})"
            )
        if self.canto_seconds:
            lines.append(
                f"summed canto time: {sum(self.canto_seconds):.1f}s across {len(self.canto_seconds)} canto(s)"
            )
        if self.api_retries:
            lines.append(
                f"api retries: {sum(self.api_retries)} (~{sum(self.api_retry_seconds):.1f}s backoff)"
            )
        return "\n".join(lines)

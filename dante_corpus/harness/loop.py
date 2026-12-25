"""Generic bounded unit-execution loop with structured error feedback (`docs/HARNESS.md` §4).

Layer-agnostic: the value type `T` can be any layer's representation (list of
`EntityMention`, dict of `CaseRow`, `DepRow`, `SkelRow`, etc.). The loop owns:

- Explicit session boundaries via `generate.reset()` (`reset_per_turn=True` for
  fixed-context iteration, or once at unit start when `reset_per_turn=False`).
- Per-call `request_context(...)` tagging so `llm_request` / `llm_response`
  records join cleanly to the unit.
- Non-raising error discipline (§4): parse failures and validation violations
  never raise across the loop boundary; they are formatted into structured
  feedback and handed back to the model for self-correction.
- Refusal-is-identity: a failed attempt never overwrites an already-accepted
  value (or `initial`).
- Per-turn wall-clock timing (`turn_seconds`) and one-line live progress (§5).
"""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Generic, Protocol, Sequence, TypeVar, runtime_checkable

from .llm import request_context

__all__ = [
    "DEFAULT_MAX_TURNS",
    "SAMPLE_VIOLATIONS",
    "AttemptRecord",
    "UnitRunResult",
    "UnitSpec",
    "Violation",
    "format_feedback",
    "run_unit_loop",
    "violation_dict",
]

T = TypeVar("T")

DEFAULT_MAX_TURNS = 3
SAMPLE_VIOLATIONS = 10


@runtime_checkable
class Violation(Protocol):
    """Structural contract for a validation finding (`dante_corpus.morph.Violation` matches)."""

    line: int
    kind: str
    detail: str


def violation_dict(v: Violation) -> dict:
    return {"line": v.line, "kind": v.kind, "detail": v.detail}


@dataclass(frozen=True)
class UnitSpec:
    """Coordinates and layer-specific payload for one unit of work."""

    canticle: str
    canto: int
    line_start: int
    line_end: int
    payload: Any = None
    initial: Any = None
    unit_id: str = ""
    step: tuple[int, int] | None = None  # which pass over the canto it belongs to, for the bar

    def __post_init__(self) -> None:
        if not self.unit_id:
            object.__setattr__(
                self,
                "unit_id",
                f"{self.canticle}:{self.canto}:{self.line_start}-{self.line_end}",
            )

    def coords(self) -> dict:
        return {
            "unit_id": self.unit_id,
            "canticle": self.canticle,
            "canto": self.canto,
            "line_start": self.line_start,
            "line_end": self.line_end,
        }


@dataclass
class AttemptRecord:
    """Telemetry for a single model turn inside `run_unit_loop`."""

    attempt: int
    accepted: bool
    valid: bool
    reason: str  # "accepted" | "parse_error" | "hard_invalid" | "soft_remaining"
    parse_error: str = ""
    hard_errors: list[dict] = field(default_factory=list)
    soft_errors: list[dict] = field(default_factory=list)
    seconds: float = 0.0

    def to_dict(self) -> dict:
        return {
            "attempt": self.attempt,
            "accepted": self.accepted,
            "valid": self.valid,
            "reason": self.reason,
            "parse_error": self.parse_error or None,
            "hard_errors": list(self.hard_errors[:SAMPLE_VIOLATIONS]),
            "soft_errors": list(self.soft_errors[:SAMPLE_VIOLATIONS]),
            "seconds": round(self.seconds, 3),
        }


@dataclass
class UnitRunResult(Generic[T]):
    """Outcome of running one unit through `run_unit_loop`."""

    unit: dict
    value: T | None
    passed: bool
    stop_reason: str  # "settled" | "fixed_point" | "budget" | "unanswered"
    attempts: list[AttemptRecord] = field(default_factory=list)
    turn_seconds: list[float] = field(default_factory=list)
    hard_violations: list[dict] = field(default_factory=list)
    soft_violations: list[dict] = field(default_factory=list)
    replayed: bool = False
    used_fallback: bool = False

    def to_record(self) -> dict:
        kinds = Counter(
            v["kind"] for v in (self.hard_violations + self.soft_violations)
        )
        return {
            "record": "unit",
            **self.unit,
            "passed": self.passed,
            "stop_reason": self.stop_reason,
            "replayed": self.replayed,
            "used_fallback": self.used_fallback,
            "attempts": len(self.attempts),
            "hard_violations": len(self.hard_violations),
            "soft_violations": len(self.soft_violations),
            "violation_kinds": dict(kinds),
            "sample_violations": (self.hard_violations + self.soft_violations)[
                :SAMPLE_VIOLATIONS
            ],
            "turn_seconds": [round(s, 3) for s in self.turn_seconds],
            "elapsed_seconds": round(sum(self.turn_seconds), 3),
            "attempt_details": [a.to_dict() for a in self.attempts],
        }


def format_feedback(
    *,
    parse_error: str = "",
    hard: Sequence[Violation] = (),
    soft: Sequence[Violation] = (),
) -> str:
    """Format parse/validation errors as structured feedback for the next turn."""
    parts: list[str] = []
    if parse_error:
        parts.append(
            "Your previous answer could not be parsed and was NOT accepted:\n"
            f"- {parse_error}"
        )
    if hard:
        items = "\n".join(
            f"- line {v.line} [{v.kind}]: {v.detail}" for v in hard[:SAMPLE_VIOLATIONS]
        )
        parts.append(
            "Your previous answer failed validation and was NOT accepted:\n" + items
        )
    if soft:
        items = "\n".join(
            f"- line {v.line} [{v.kind}]: {v.detail}" for v in soft[:SAMPLE_VIOLATIONS]
        )
        parts.append(
            "Your previous answer was structurally valid but still has these warnings:\n"
            + items
        )
    if not parts:
        return ""
    parts.append("Please fix the issues above and return the complete output for this unit.")
    return "<verdict>\n" + "\n\n".join(parts) + "\n</verdict>"


def _announce_turn(stream, unit: UnitSpec, rec: AttemptRecord, summary: str) -> None:
    if stream is None:
        return
    extra = f" ({summary})" if summary else ""
    print(
        f"[{unit.canticle} {unit.canto} L{unit.line_start}-{unit.line_end}] "
        f"turn {rec.attempt}: {rec.reason}{extra} ({rec.seconds:.1f}s)",
        file=stream,
        flush=True,
    )


def run_unit_loop(
    *,
    unit: UnitSpec,
    generate: Callable[[list[dict]], str],
    system_prompt: str,
    build_user_prompt: Callable[[UnitSpec, T | None, str | None], str],
    parse: Callable[[str, UnitSpec], tuple[T | None, str]],
    validate: Callable[[T, UnitSpec], tuple[Sequence[Violation], Sequence[Violation]]] | None = None,
    summarize_value: Callable[[T], str] | None = None,
    equal: Callable[[T, T], bool] | None = None,
    max_turns: int = DEFAULT_MAX_TURNS,
    reset_per_turn: bool = True,
    progress_stream=None,
) -> UnitRunResult[T]:
    """Run a bounded generate -> parse -> validate -> feedback loop for one unit."""
    current: T | None = unit.initial
    accepted_any = False
    last_hard: list[Violation] = []
    last_soft: list[Violation] = []
    feedback: str | None = None

    attempts: list[AttemptRecord] = []
    turn_seconds: list[float] = []
    stop_reason = "budget"

    reset = getattr(generate, "reset", None)
    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    if not reset_per_turn and callable(reset):
        reset()

    for turn in range(1, max(1, max_turns) + 1):
        if reset_per_turn:
            if callable(reset):
                reset()
            user_text = build_user_prompt(unit, current, feedback)
            call_messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ]
        else:
            if turn == 1:
                messages.append(
                    {"role": "user", "content": build_user_prompt(unit, current, None)}
                )
            else:
                messages.append({"role": "user", "content": feedback or ""})
            call_messages = list(messages)

        began = time.monotonic()
        with request_context(
            canticle=unit.canticle,
            canto=unit.canto,
            line_start=unit.line_start,
            line_end=unit.line_end,
            unit_id=unit.unit_id,
        ):
            reply = generate(call_messages)
        seconds = time.monotonic() - began
        turn_seconds.append(seconds)

        if not reset_per_turn:
            messages.append({"role": "assistant", "content": str(reply or "")})

        try:
            parsed, parse_err = parse(str(reply or ""), unit)
        except Exception as exc:  # §4: never raise across the loop boundary
            parsed, parse_err = None, f"{type(exc).__name__}: {exc}"

        if parse_err or parsed is None:
            err_msg = parse_err or "empty or unparsable response"
            rec = AttemptRecord(
                attempt=turn,
                accepted=False,
                valid=False,
                reason="parse_error",
                parse_error=err_msg,
                seconds=seconds,
            )
            attempts.append(rec)
            _announce_turn(progress_stream, unit, rec, err_msg[:80])
            feedback = format_feedback(parse_error=err_msg)
            continue

        if validate is not None:
            hard_seq, soft_seq = validate(parsed, unit)
            hard = list(hard_seq)
            soft = list(soft_seq)
        else:
            hard, soft = [], []

        if hard:
            last_hard, last_soft = hard, soft
            rec = AttemptRecord(
                attempt=turn,
                accepted=False,
                valid=False,
                reason="hard_invalid",
                hard_errors=[violation_dict(v) for v in hard],
                soft_errors=[violation_dict(v) for v in soft],
                seconds=seconds,
            )
            attempts.append(rec)
            _announce_turn(
                progress_stream, unit, rec, f"{len(hard)} hard, {len(soft)} soft"
            )
            feedback = format_feedback(hard=hard, soft=soft)
            continue

        # Structurally valid (0 hard violations): accept candidate.
        same = (
            accepted_any
            and current is not None
            and (equal(parsed, current) if equal is not None else parsed == current)
        )
        current = parsed
        accepted_any = True
        last_hard, last_soft = [], soft
        reason = "accepted" if not soft else "soft_remaining"
        rec = AttemptRecord(
            attempt=turn,
            accepted=True,
            valid=not soft,
            reason=reason,
            soft_errors=[violation_dict(v) for v in soft],
            seconds=seconds,
        )
        attempts.append(rec)
        summary_str = summarize_value(parsed) if summarize_value is not None else ""
        if soft:
            summary_str = (
                f"{summary_str}, {len(soft)} soft" if summary_str else f"{len(soft)} soft"
            )
        _announce_turn(progress_stream, unit, rec, summary_str)

        if not soft:
            stop_reason = "settled"
            break
        if same:
            stop_reason = "fixed_point"
            break
        feedback = format_feedback(soft=soft)
    else:
        stop_reason = "budget"

    if not accepted_any and current is None:
        stop_reason = "unanswered"

    passed = accepted_any and not last_hard
    return UnitRunResult(
        unit=unit.coords(),
        value=current,
        passed=passed,
        stop_reason=stop_reason,
        attempts=attempts,
        turn_seconds=turn_seconds,
        hard_violations=[violation_dict(v) for v in last_hard],
        soft_violations=[violation_dict(v) for v in last_soft],
        used_fallback=not accepted_any and current is not None,
    )

"""Standard CLI flags and config builder for harness-backed drivers (`docs/HARNESS.md` §5)."""

from __future__ import annotations

import argparse

from .llm import DEFAULT_MODEL
from .loop import DEFAULT_MAX_TURNS
from .runner import RunConfig

__all__ = [
    "add_harness_args",
    "config_from_args",
]


def step_position(text: str) -> tuple[int, int]:
    """`2/6` as `(2, 6)`."""
    index, _, total = text.partition("/")
    try:
        found = int(index), int(total)
    except ValueError:
        found = 0, 0
    if not 1 <= found[0] <= found[1]:
        raise argparse.ArgumentTypeError(f"not a step like 2/6: {text}")
    return found


def add_harness_args(
    parser: argparse.ArgumentParser,
    *,
    default_model: str | None = None,
    default_max_turns: int = DEFAULT_MAX_TURNS,
    expose_temperature: bool = True,
    default_temperature: float | None = None,
) -> argparse.ArgumentParser:
    """Attach the standard harness flags to a driver's `ArgumentParser`."""
    group = parser.add_argument_group("harness options")
    group.add_argument(
        "-m",
        "--model",
        default=default_model,
        help="LLM model identifier passed to llm7shi (e.g. ollama:gemma4:31b-it-qat)",
    )
    group.add_argument(
        "--max-turns",
        type=int,
        default=default_max_turns,
        help=f"Maximum LLM turns per unit (default: {default_max_turns})",
    )
    if expose_temperature:
        group.add_argument(
            "--temperature",
            type=float,
            default=default_temperature,
            help="Sampling temperature (default: backend default)",
        )
    group.add_argument(
        "--log",
        dest="log_path",
        default=None,
        help="Streaming JSONL log file path (append+flush per unit, summary per run; never read back)",
    )
    group.add_argument(
        "--truncate",
        action="store_true",
        help="Truncate --log on startup instead of appending to it",
    )
    group.add_argument(
        "--verbose",
        action="store_true",
        help="Show llm7shi model parameters and verbose stream output",
    )
    group.add_argument(
        "--started-at",
        type=float,
        default=None,
        help="Unix epoch start time of an enclosing Make run (origin of the status bar's run clock; default: process start)",
    )
    group.add_argument(
        "--step",
        type=step_position,
        default=None,
        metavar="I/N",
        help="Position of this run among several of an enclosing Make run, shown beside the canto in the status bar",
    )
    group.add_argument(
        "--min-send-interval",
        type=float,
        default=0.0,
        help="Minimum seconds between consecutive LLM sends (0 = disabled)",
    )
    group.add_argument(
        "--max-length",
        type=int,
        default=None,
        help="Answer-text character cap forwarded to llm7shi.Client(max_length=...)",
    )
    group.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="List pending units without calling the model or writing artifacts",
    )
    group.add_argument(
        "--force",
        action="store_true",
        help="Re-run already-settled units instead of resuming",
    )
    return parser


def config_from_args(
    args: argparse.Namespace,
    *,
    reset_per_turn: bool = True,
    prompt_digest: str | None = None,
) -> RunConfig:
    """Build a `RunConfig` from parsed CLI arguments."""
    return RunConfig(
        model=getattr(args, "model", None) or DEFAULT_MODEL,
        temperature=getattr(args, "temperature", None),
        max_turns=int(getattr(args, "max_turns", DEFAULT_MAX_TURNS)),
        log_path=getattr(args, "log_path", None),
        log_append=not bool(getattr(args, "truncate", False)),
        verbose=bool(getattr(args, "verbose", False)),
        started_at=getattr(args, "started_at", None),
        step=getattr(args, "step", None),
        min_send_interval=float(getattr(args, "min_send_interval", 0.0)),
        max_length=getattr(args, "max_length", None),
        dry_run=bool(getattr(args, "dry_run", False)),
        force=bool(getattr(args, "force", False)),
        reset_per_turn=reset_per_turn,
        prompt_digest=prompt_digest,
    )

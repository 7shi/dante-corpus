"""File access for complete token-v1 cantos on a local POSIX filesystem."""

from __future__ import annotations

import fcntl
import os
from dataclasses import dataclass, replace
from pathlib import Path

from . import _paths, _transaction, analysis, api, token_storage
from ._transaction import Conflict


def relative_path(canticle: str, number: int) -> Path:
    if (canticle not in api.VALID_CANTICLES or type(number) is not int
            or not 1 <= number <= (34 if canticle == "inferno" else 33)):
        raise ValueError(f"Invalid canto {canticle} {number}")
    return Path(canticle) / f"{number:02d}.jsonl"


@dataclass(frozen=True)
class Snapshot:
    model: analysis.CantoAnalysis
    data: bytes


class AnnotationStore:
    """Read canonical snapshots and write against an explicit prior version."""

    def __init__(self, root: Path | None = None):
        self.root = _paths.ANNOTATIONS_DIR if root is None else Path(root)

    def path(self, canticle: str, number: int) -> Path:
        return self.root / relative_path(canticle, number)

    def journal(self, canticle: str, number: int) -> Path:
        return self.path(canticle, number).with_name(f".{number:02d}.jsonl.edit-journal")

    def _check_pending(self, canticle, number):
        journal = self.journal(canticle, number)
        if journal.exists():
            raise Conflict(f"Unfinished save. Recover {journal} before editing")

    def read(self, canticle: str, number: int) -> Snapshot:
        path = self.path(canticle, number)
        self._check_pending(canticle, number)
        data = path.read_bytes()
        self._check_pending(canticle, number)
        source = replace(api.source_canto(canticle, number), _annotation_root=self.root)
        try:
            model = token_storage.decode(source, data)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        return Snapshot(model, data)

    def write(self, model: analysis.CantoAnalysis, *, expected: bytes | None) -> Snapshot:
        """Create with expected=None or replace only the exact bytes previously read."""
        name, number = model.source.canticle, model.source.number
        path = self.path(name, number)
        data = token_storage.encode(model)
        source = replace(model.source, _analysis=None, _legacy=False, _annotation_root=self.root)
        restored = token_storage.decode(source, data)
        if restored.export() != model.export():
            raise ValueError(f"Lossy annotation conversion for {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            self._check_pending(name, number)
            if api.source_canto(name, number).lines() != model.source.lines():
                raise Conflict(f"Source changed for {path}")
            current = path.read_bytes() if path.exists() else None
            if current != expected:
                raise Conflict(f"Annotation changed for {path}")
            if current != data:
                _transaction._replace(path, data)
        finally:
            os.close(fd)
        return Snapshot(restored, data)

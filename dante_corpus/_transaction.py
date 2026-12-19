"""Recoverable replacement of one canto's annotation files on a local POSIX filesystem."""

from __future__ import annotations

import base64
import fcntl
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from . import api, hashes

LAYERS = ("morph", "case", "dep", "np", "skel", "entity")


class Conflict(RuntimeError):
    """The checkout changed or an earlier save requires recovery."""


def _sync(directory: Path):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _replace(path: Path, data: bytes):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            if path.exists():
                os.fchmod(stream.fileno(), path.stat().st_mode & 0o777)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
        _sync(path.parent)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def _locked(name, number, *, annotation_root=None):
    if name not in api.VALID_CANTICLES or type(number) is not int or number not in api.cantos(name):
        raise ValueError(f"Invalid canto {name} {number}")
    if annotation_root is None:
        paths = {layer: hashes.artifact_path(layer, name, number) for layer in LAYERS}
        directory = paths["morph"].parent
        journal = directory / f".{number:02d}.edit-journal"
    else:
        from .annotations import AnnotationStore

        store = AnnotationStore(annotation_root)
        paths = {"jsonl": store.path(name, number)}
        directory = paths["jsonl"].parent
        journal = store.journal(name, number)
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield paths, journal
    finally:
        os.close(fd)


def _restore(paths, journal):
    entries = json.loads(journal.read_bytes())
    if not entries or not entries.keys() <= paths.keys():
        raise Conflict(f"Invalid journal at {journal}")
    versions = {}
    for layer, (before, after) in entries.items():
        path = paths[layer]
        old, new = (base64.b64decode(value, validate=True) for value in (before, after))
        current = path.read_bytes()
        if current not in (old, new):
            raise Conflict(f"Unexpected contents at {path}. Retaining {journal}")
        if current != old:
            versions[path] = old
    for path, old in versions.items():
        _replace(path, old)
    journal.unlink()
    _sync(journal.parent)


def recover(name: str, number: int, *, annotation_root: Path | None = None) -> bool:
    """Roll back an interrupted save, refusing to overwrite a third version."""
    with _locked(name, number, annotation_root=annotation_root) as (paths, journal):
        if not journal.exists():
            return False
        _restore(paths, journal)
        return True


def commit(name, number, original, updated, source_bytes, *, annotation_root=None):
    with _locked(name, number, annotation_root=annotation_root) as (paths, journal):
        if journal.exists():
            raise Conflict(f"Unfinished save. Recover {journal} before editing")
        if hashes.artifact_bytes("text", name, number) != source_bytes:
            raise Conflict("Source changed since import")
        for layer, path in paths.items():
            if not path.exists() or path.read_bytes() != original[layer]:
                raise Conflict(f"{path} changed since import")
        changed = [layer for layer in paths if original[layer] != updated[layer]]
        if not changed:
            return
        entries = {layer: [base64.b64encode(data[layer]).decode("ascii")
                           for data in (original, updated)] for layer in changed}
        _replace(journal, json.dumps(entries).encode())
        try:
            for layer in changed:
                if not paths[layer].exists() or paths[layer].read_bytes() != original[layer]:
                    raise Conflict(f"{paths[layer]} changed during save")
                _replace(paths[layer], updated[layer])
            if hashes.artifact_bytes("text", name, number) != source_bytes:
                raise Conflict("Source changed during save")
            for layer, path in paths.items():
                if path.read_bytes() != updated[layer]:
                    raise Conflict(f"Unexpected contents after writing {path}")
        except BaseException:
            _restore(paths, journal)
            raise
        journal.unlink()
        _sync(journal.parent)

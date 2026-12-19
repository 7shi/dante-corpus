"""Content hashes for corpus artifacts.

Every canto x layer artifact is content-addressed by the sha256 of its file bytes, so a
consumer can record exactly which parse a derived artifact annotated and recompute only what a
regeneration actually changed (PLAN.md "Downstream Verification Loop": findings carry these
hashes). Regenerating one canto changes only that canto's hash for the layers touched — nothing
else downstream is invalidated. Quotes live in one XML file per canticle, so their hash covers
only the bytes of that canto's `<canto n="N">` element, keeping it canto-granular too.

This module is intentionally thin and stays free of `api`: it dispatches to each layer
module's own `artifact_path` alias (added alongside `morph.py`/`np.py`/`dep.py`/`skel.py`'s
existing `_artifact_path`), so path ownership stays with the layer that defines the artifact.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from . import case as _case
from . import dep as _dep
from . import entity as _entity
from . import morph as _morph
from . import np as _np
from . import skel as _skel
from ._paths import QUOTES_DIR, SRC_DIR

# `case`, `entity` and `quotes` are appended, not inserted: adding keys moves no existing
# artifact's hash.
LAYERS = ("text", "morph", "np", "dep", "skel", "case", "entity", "quotes")

_ARTIFACT_PATH = {
    "morph": _morph.artifact_path,
    "case": _case.artifact_path,
    "np": _np.artifact_path,
    "dep": _dep.artifact_path,
    "skel": _skel.artifact_path,
    "entity": _entity.artifact_path,
}


def artifact_path(layer: str, canticle: str, number: int) -> Path:
    """The file holding one canto x layer artifact. For `quotes` it is the canticle's XML file,
    of which only the canto's element is hashed (`artifact_bytes`)."""
    if layer == "text":
        return SRC_DIR / canticle / f"{number:02d}.txt"
    if layer == "quotes":
        return QUOTES_DIR / f"{canticle}.xml"
    if layer in _ARTIFACT_PATH:
        return _ARTIFACT_PATH[layer](canticle, number)
    raise ValueError(f"unknown layer: {layer}")


def _canto_element(data: bytes, number: int) -> bytes | None:
    """The bytes of `<canto n="N">...</canto>` (or a self-closing `<canto n="N"/>`), or None."""
    start = data.find(f'<canto n="{number}"'.encode())
    if start < 0:
        return None
    open_end = data.find(b">", start)
    if data[open_end - 1 : open_end] == b"/":
        return data[start : open_end + 1]
    close = data.find(b"</canto>", open_end)
    return data[start : close + len(b"</canto>")] if close >= 0 else None


def _exports(root, canticle, number):
    from .annotations import AnnotationStore

    return AnnotationStore(root).read(canticle, number).model.export()


def artifact_bytes(layer: str, canticle: str, number: int, *,
                   annotation_root: Path | None = None) -> bytes | None:
    """The bytes one canto x layer artifact is hashed over, or None when it does not exist."""
    if annotation_root is not None and layer in _ARTIFACT_PATH:
        return _exports(annotation_root, canticle, number)[layer]
    path = artifact_path(layer, canticle, number)
    if not path.exists():
        return None
    data = path.read_bytes()
    return _canto_element(data, number) if layer == "quotes" else data


def artifact_hash(layer: str, canticle: str, number: int, *,
                  annotation_root: Path | None = None) -> str:
    """sha256 hex digest of one canto x layer artifact's bytes."""
    data = artifact_bytes(layer, canticle, number, annotation_root=annotation_root)
    if data is None:
        raise FileNotFoundError(f"{layer} artifact for {canticle} {number}")
    return hashlib.sha256(data).hexdigest()


def canto_hashes(canticle: str, number: int, *, annotation_root: Path | None = None) -> dict[str, str]:
    """{layer: sha256} for every layer whose artifact currently exists for this canto."""
    exports = None if annotation_root is None else _exports(annotation_root, canticle, number)
    return from_exports(canticle, number, exports)


def from_exports(canticle: str, number: int, exports: dict[str, bytes] | None) -> dict[str, str]:
    """Hash all annotation streams from one snapshot, keeping text and quotes external."""
    result: dict[str, str] = {}
    for layer in LAYERS:
        if exports is not None and layer in _ARTIFACT_PATH:
            data = exports[layer]
        else:
            data = artifact_bytes(layer, canticle, number)
        if data is not None:
            result[layer] = hashlib.sha256(data).hexdigest()
    return result

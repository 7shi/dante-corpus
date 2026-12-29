"""Content hashes for corpus artifacts.

Annotation hashes cover the logical TSV exports of one JSONL snapshot.
Text hashes cover the source file and quote hashes cover one canto element.
The `glossary` hash is not a layer: `Canto.hashes` adds it from the attested rows.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from ._paths import QUOTES_DIR, SRC_DIR

# `case`, `entity`, `quotes` and `coref` are appended, not inserted: adding keys moves no existing
# artifact's hash.
LAYERS = ("text", "morph", "np", "dep", "skel", "case", "entity", "quotes", "coref")

ANNOTATION_VIEWS = frozenset(LAYERS) - {"text", "quotes"}


def artifact_path(layer: str, canticle: str, number: int) -> Path:
    """The file holding one canto x layer artifact. For `quotes` it is the canticle's XML file,
    of which only the canto's element is hashed (`artifact_bytes`)."""
    if layer == "text":
        return SRC_DIR / canticle / f"{number:02d}.txt"
    if layer == "quotes":
        return QUOTES_DIR / f"{canticle}.xml"
    if layer in ANNOTATION_VIEWS:
        from .annotations import AnnotationStore
        return AnnotationStore().path(canticle, number)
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
    if layer in ANNOTATION_VIEWS:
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


def canto_hashes(canticle: str, number: int, *, annotation_root: Path | None = None,
                 glossary_root: Path | None = None) -> dict[str, str]:
    """{layer: sha256} for every layer whose artifact currently exists for this canto, with
    `glossary` added when glossary tables exist."""
    from .api import canto

    return canto(canticle, number, annotation_root=annotation_root,
                 glossary_root=glossary_root).hashes()


def from_exports(canticle: str, number: int, exports: dict[str, bytes] | None) -> dict[str, str]:
    """Hash all annotation streams from one snapshot, keeping text and quotes external."""
    result: dict[str, str] = {}
    for layer in LAYERS:
        if exports is not None and layer in ANNOTATION_VIEWS:
            data = exports[layer]
        else:
            data = artifact_bytes(layer, canticle, number)
        if data is not None:
            result[layer] = hashlib.sha256(data).hexdigest()
    return result

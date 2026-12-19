"""Stage 7.4. Stage Dante token files and verify compatibility without publishing."""

import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
from unittest.mock import patch
from hashlib import sha256
import json
from pathlib import Path

from dante_corpus import analysis, hashes, inventory
from dante_corpus.annotations import AnnotationStore, relative_path

LAYERS = ("morph", "case", "dep", "np", "skel", "entity")


@contextmanager
def baseline(root):
    """Bind legacy readers to an explicit export in this single-process tool."""
    from dante_corpus import case, dep, entity, morph, np, skel

    with ExitStack() as stack:
        for module in (morph, case, dep, np, skel, entity):
            layer = module.__name__.split(".")[-1]
            stack.enter_context(patch.object(module, layer.upper() + "_DIR", root / layer))
        yield


def addresses():
    return [(name, number) for name, count in inventory._complete_corpus().items()
            for number in range(1, count + 1)]


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def convert(folder):
    """Generate into a fresh staging tree. Never update an existing snapshot."""
    corpus = addresses()
    folder.mkdir(parents=True, exist_ok=False)
    store = AnnotationStore(folder / "annotations")
    for name, number in corpus:
        model = analysis.load_tsv(name, number)
        store.write(model, expected=None)
    return verify(folder, record=True)


def verify(folder, *, record=False, export=None):
    """Read from disk, compare each layer and optionally restore a separate tree."""
    corpus = addresses()
    root = folder / "annotations"
    store = AnnotationStore(root)
    expected = {relative_path(name, number) for name, number in corpus}
    actual = {p.relative_to(root) for p in root.rglob("*.jsonl")}
    if actual != expected:
        raise ValueError(f"Unexpected file set: missing={expected-actual}, extra={actual-expected}")
    manifest = folder / "manifest.json"
    if not record and not manifest.is_file():
        raise ValueError("Incomplete snapshot: missing manifest")
    if export is not None:
        export.mkdir(parents=True, exist_ok=False)
    entries = {}
    counts = Counter()
    for name, number in corpus:
        path = relative_path(name, number)
        snapshot = store.read(name, number)
        model, raw = snapshot.model, snapshot.data
        output = model.export()
        if set(output) != set(LAYERS):
            raise ValueError(f"Unexpected layers for {path}")
        entry = dict(jsonl=sha256(raw).hexdigest(), source=hashes.artifact_hash("text", name, number))
        counts.update(cantos=1, tokens=len(raw.splitlines()), units=len(model.units),
                      lines=len(model.source.lines()), jsonl_bytes=len(raw))
        for layer in LAYERS:
            data = output[layer]
            if export is not None:
                target = export / layer / name / f"{number:02d}.tsv"
                write_new(target, data)
                data = target.read_bytes()
            digest = sha256(data).hexdigest()
            if data != hashes.tsv_bytes(layer, name, number):
                raise ValueError(f"TSV or hash mismatch: {path} {layer}")
            entry[layer] = digest
            counts.update(tsvs=1, tsv_bytes=len(data))
        entries[path.as_posix()] = entry
    payload = (json.dumps(entries, indent=2, sort_keys=True) + "\n").encode()
    if record:
        write_new(manifest, payload)
    elif manifest.read_bytes() != payload:
        raise ValueError("Snapshot differs from its recorded manifest")
    return dict(counts, manifest_sha256=sha256(payload).hexdigest())


def export_tsv(folder):
    """Export the current JSONL tree without consulting the migration baseline."""
    folder.mkdir(parents=True, exist_ok=False)
    store = AnnotationStore()
    counts = Counter()
    for name, number in addresses():
        model = store.read(name, number).model
        for layer, data in model.export().items():
            write_new(folder / layer / name / f"{number:02d}.tsv", data)
            counts.update(tsvs=1, tsv_bytes=len(data))
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify", "export"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--export", type=Path, help="Fresh directory for restored TSVs on verify")
    parser.add_argument("--baseline", type=Path, help="TSV tree for build or verify")
    args = parser.parse_args()
    if args.action == "export" and args.baseline:
        parser.error("export reads the current JSONL tree")
    if args.action != "export" and not args.baseline:
        parser.error("build and verify require --baseline pointing to a TSV tree")
    if args.export and args.action != "verify":
        parser.error("--export requires verify")
    if args.action == "export":
        result = export_tsv(args.folder)
    else:
        with baseline(args.baseline):
            if args.action == "build":
                result = convert(args.folder)
            else:
                result = verify(args.folder, export=args.export)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

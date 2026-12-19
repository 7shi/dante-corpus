"""Stage 7.4. Stage Dante token files and verify compatibility without publishing."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from dante_corpus import analysis, api, hashes, inventory, token_storage

LAYERS = ("morph", "case", "dep", "np", "skel", "entity")


def addresses():
    return [(name, number) for name, count in inventory._complete_corpus().items()
            for number in range(1, count + 1)]


def relative(name, number):
    return Path(name) / f"{number:02d}.jsonl"


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def convert(folder):
    """Generate into a fresh staging tree. Never update an existing snapshot."""
    corpus = addresses()
    folder.mkdir(parents=True, exist_ok=False)
    for name, number in corpus:
        model = analysis.load(name, number)
        write_new(folder / "annotations" / relative(name, number), token_storage.encode(model))
    return verify(folder, record=True)


def verify(folder, *, record=False, export=None):
    """Read from disk, compare each layer and optionally restore a separate tree."""
    corpus = addresses()
    root = folder / "annotations"
    expected = {relative(name, number) for name, number in corpus}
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
        path = relative(name, number)
        raw = (root / path).read_bytes()
        source = api.canto(name, number)
        try:
            model = token_storage.decode(source, raw)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        output = model.export()
        if set(output) != set(LAYERS):
            raise ValueError(f"Unexpected layers for {path}")
        entry = dict(jsonl=sha256(raw).hexdigest(), source=hashes.artifact_hash("text", name, number))
        counts.update(cantos=1, tokens=len(raw.splitlines()), units=len(model.units),
                      lines=len(source.lines()), jsonl_bytes=len(raw))
        for layer in LAYERS:
            data = output[layer]
            if export is not None:
                target = export / layer / name / f"{number:02d}.tsv"
                write_new(target, data)
                data = target.read_bytes()
            digest = sha256(data).hexdigest()
            if (data != hashes.artifact_bytes(layer, name, number) or
                    digest != hashes.artifact_hash(layer, name, number)):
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--export", type=Path, help="Fresh directory for restored TSVs on verify")
    args = parser.parse_args()
    if args.action == "build":
        if args.export:
            parser.error("--export requires verify")
        result = convert(args.folder)
    else:
        result = verify(args.folder, export=args.export)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

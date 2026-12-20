"""Compare views of imported TSVs and accepted JSONL across all 100 cantos."""

import argparse
from dataclasses import replace
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from dante_corpus import api, cli, hashes

from .migrate import addresses
from .tsv import load_tsv

VIEWS = ("morph", "case", "np", "dep", "skel", "entities", "phrases", "bracketed", "hashes")
COMMANDS = ("morph", "case", "np", "dep", "skel", "entity", "phrase", "hash")


def render(argv):
    with redirect_stdout(StringIO()) as stream:
        if cli.main(argv):
            raise ValueError(f"CLI failed for {argv}")
        return stream.getvalue()


def compare(root, name, number, baseline):
    model = load_tsv(name, number, baseline)
    original = replace(model.source, _analysis=model)
    staged = api.canto(name, number, annotation_root=root)
    for view in VIEWS:
        if getattr(original, view)() != getattr(staged, view)():
            raise ValueError(f"API mismatch for {name} {number} {view}")
    if hashes.canto_hashes(name, number, annotation_root=root) != original.hashes():
        raise ValueError(f"Hash mismatch for {name} {number}")
    for command in COMMANDS:
        prefix = ["hash"] if command == "hash" else ["text", command]
        for fmt in ("text", "json"):
            args = [*prefix, name, str(number), "--format", fmt]
            with patch.object(api, "canto", return_value=original):
                expected = render(args)
            if expected != render(["--annotation-root", str(root), *args]):
                raise ValueError(f"CLI mismatch for {args}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    corpus = addresses()
    args = parser.parse_args()
    for name, number in corpus:
        compare(args.root, name, number, args.baseline)
    print(f"{len(corpus)} cantos, {len(corpus)*len(VIEWS)} views, "
          f"{len(corpus)*len(COMMANDS)*2} CLI outputs matched")

"""Move the coreference tables (`coref/<canticle>/NN.tsv`) into `annotations/`, and compare the two.

  uv run python tools/migration/coref.py            # every canto: the view must equal the table
  uv run python tools/migration/coref.py --write    # put the tables into cantos that have no rows yet

Nothing but the `coref` field of the token records may change, or a canto is not written.
"""
from __future__ import annotations

import argparse
import hashlib
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy

from dante_corpus import api
from dante_corpus.annotations import AnnotationStore
from dante_corpus.coref.layer import layer_path, load


def move(canticle: str, number: int, write: bool) -> str:
    """What is wrong with one canto, or nothing."""
    store, path = AnnotationStore(), layer_path(canticle, number)
    snapshot = store.read(canticle, number)
    if write and not snapshot.model.has_coref:
        model = deepcopy(snapshot.model)
        for row in load(path):
            model.set_coref(row.coord, row.target, row.name)
        before, after = snapshot.model.export(), model.export()
        if changed := [view for view in before if view != "coref" and before[view] != after[view]]:
            return f"{', '.join(changed)} would change"
        if after["coref"] != path.read_bytes():
            return "the rows do not give the table back"
        snapshot = store.write(model, expected=snapshot.data)
    view, table = snapshot.model.export()["coref"], path.read_bytes()
    return "" if view == table else (
        f"the view ({hashlib.sha256(view).hexdigest()[:12]}) differs from the table "
        f"({hashlib.sha256(table).hexdigest()[:12]})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    write = ap.parse_args().write
    cantos = [(name, number) for name in api.VALID_CANTICLES for number in api.cantos(name)]
    with ProcessPoolExecutor(6) as pool:
        problems = list(pool.map(move, *zip(*cantos), [write] * len(cantos)))
    for (name, number), problem in zip(cantos, problems):
        if problem:
            print(f"{name} {number}: {problem}")
    print(f"{len(cantos)} cantos, {sum(map(bool, problems))} with problems")
    return int(any(problems))


if __name__ == "__main__":
    raise SystemExit(main())

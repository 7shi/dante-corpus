"""Export the entity catalog from the integrated Dante annotations."""

import argparse
from collections import defaultdict
from pathlib import Path

from dante_corpus import api

CANTICLE_ABBREV = {"inferno": "i", "purgatorio": "pu", "paradiso": "pa"}


def build_index(out_path: Path) -> Path:
    entries: dict[tuple[str, str], list[tuple[tuple[int, int, int, int], str, str, str]]] = defaultdict(list)
    cant_order = {name: idx for idx, name in enumerate(("inferno", "purgatorio", "paradiso"))}

    for canticle in api.canticles():
        abbrev = CANTICLE_ABBREV[canticle]
        c_idx = cant_order[canticle]
        for number in api.cantos(canticle):
            for m in api.canto(canticle, number).entities():
                loc = (
                    f"{abbrev}:{number}:{m.start_line}.{m.start_token}"
                    if (m.start_line, m.start_token) == (m.end_line, m.end_token)
                    else (
                        f"{abbrev}:{number}:{m.start_line}.{m.start_token}-{m.end_token}"
                        if m.start_line == m.end_line
                        else f"{abbrev}:{number}:{m.start_line}.{m.start_token}-{m.end_line}.{m.end_token}"
                    )
                )
                sort_key = (c_idx, number, m.start_line, m.start_token)
                entries[(m.canonical, m.category)].append((sort_key, loc, m.mention_type, m.text))

    lines = ["canonical\tcategory\tcount\tmention_types\tsurfaces\tlocations"]
    for (canonical, category) in sorted(entries, key=lambda k: (k[0].lower(), k[1])):
        items = sorted(entries[(canonical, category)], key=lambda x: x[0])
        mtypes = ",".join(sorted({x[2] for x in items}))
        surfaces = " | ".join(sorted({x[3] for x in items}))
        locs = " ".join(x[1] for x in items)
        lines.append(f"{canonical}\t{category}\t{len(items)}\t{mtypes}\t{surfaces}\t{locs}")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{out_path}: {len(entries)} canonical entities indexed.")
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build_index(parser.parse_args().output)

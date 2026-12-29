"""Import an explicit interchange tree for offline migration and comparison."""

import csv
from pathlib import Path

from dante_corpus import api, case, dep, entity, morph, np, skel
from dante_corpus._paths import tsv_path
from dante_corpus.coref.rows import FIELDS, Row
from dante_corpus.analysis import AnalysisLine, AnalysisUnit, CantoAnalysis, TokenAnalysis, _HEADERS


def load_coref(path: Path) -> list[Row]:
    with Path(path).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f"{path}: the columns must be {', '.join(FIELDS)}")
        rows = list(reader)
    for number, row in enumerate(rows, start=2):
        if None in row or None in row.values():
            raise ValueError(f"{path}:{number}: needs {len(FIELDS)} columns")
    return [Row(**row) for row in rows]


def load_tsv(canticle: str, number: int, baseline: Path) -> CantoAnalysis:
    """Read a complete canto through the existing readers, preserving TSV layout."""
    source = api.source_canto(canticle, number)
    forms = morph.load_morph(canticle, number, base_dir=baseline / "morph")
    edges = dep.load_dep(canticle, number, base_dir=baseline / "dep")
    cases = case.load_case(canticle, number, base_dir=baseline / "case")
    spans = np.load_np(canticle, number, base_dir=baseline / "np")
    predicates = skel.load_skel(canticle, number, base_dir=baseline / "skel")
    mentions, checkpoints = entity._read_rows(tsv_path(canticle, number, baseline / "entity"))
    lines = {}
    for line in source.lines():
        no = line.no
        pronouns = {row.token: row for row in cases.get(no, ())}
        tokens = tuple(TokenAnalysis(form, edge, pronouns.get(i))
                       for i, (form, edge) in enumerate(zip(forms[no], edges[no], strict=True), 1))
        if len(tokens) != len(line.tokens):
            raise ValueError(f"Token count mismatch at line {no}")
        lines[no] = AnalysisLine(line, tokens, list(spans[no]), list(predicates[no]),
                                 entity_checkpoint=no in checkpoints)
    for mention in mentions:
        lines[mention.start_line].mentions.append(mention)

    groups = dep.sentence_groups(list(lines), [item.source.text for item in lines.values()])
    units = tuple(AnalysisUnit(canticle, number, tuple(lines[i] for i in group)) for group in groups)
    widths = {}
    path = tsv_path(canticle, number, baseline / "morph")
    coords = ((no, i) for no, line in lines.items() for i in range(1, len(line.tokens) + 1))
    for pos, raw in zip(coords, path.read_bytes().splitlines()[1:], strict=True):
        width = raw.count(b"\t") + 1
        if width < len(_HEADERS["morph"]):
            widths[pos] = width
    analysis = CantoAnalysis(source, units, widths)
    # Coreference came after the cutover. A tree from before it has no such tables.
    table = tsv_path(canticle, number, baseline / "coref")
    if table.exists():
        for row in load_coref(table):
            analysis.set_coref(row.coord, row.target, row.name)
    # The legacy readers intentionally accept some noncanonical encodings.
    # Reject anything we cannot reproduce before allowing edits to that canto.
    for name, data in analysis.export().items():
        if name == "coref" and not table.exists():
            continue
        if data != tsv_path(canticle, number, baseline / name).read_bytes():
            raise ValueError(f"Lossy {name} import for {canticle} {number}")
    return analysis

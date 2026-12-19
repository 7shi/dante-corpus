"""Editable, in-memory views of a frozen canto. Export returns bytes only."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from . import api, case, dep, entity, hashes, morph, np, skel


@dataclass
class TokenAnalysis:
    """One aligned token. A fused form has one case row with ordered slots."""

    form: morph.MorphRow
    edge: dep.DepRow
    pronoun: case.CaseRow | None = None

    def attach(self, relation: str, head: tuple[int, int]) -> None:
        self.edge = replace(self.edge, deprel=relation, head_line=head[0], head_token=head[1])

    def set_case(self, value: str | None) -> None:
        self.pronoun = (None if value is None else
                        case.CaseRow(self.edge.line, self.edge.token, self.form.word, value))


@dataclass
class AnalysisLine:
    source: api.Line
    tokens: tuple[TokenAnalysis, ...]
    spans: list[np.NPSpan]
    predicates: list[skel.SkelRow]
    mentions: list[entity.EntityMention] = field(default_factory=list)
    entity_checkpoint: bool = False


@dataclass(frozen=True)
class AnalysisUnit:
    """A dependency parse unit sharing its lines with the owning canto."""

    canticle: str
    number: int
    lines: tuple[AnalysisLine, ...]

    def token(self, line: int, token: int) -> TokenAnalysis:
        for item in self.lines:
            if item.source.no == line and 1 <= token <= len(item.tokens):
                return item.tokens[token - 1]
        raise KeyError((line, token))

    def derive(self) -> dict[int, list[skel.SkelRow]]:
        """Preview the mechanical skeleton without replacing accepted arguments."""
        by_line = {line.source.no: line.tokens for line in self.lines}
        return skel.derive_unit(
            list(by_line),
            {n: [t.edge for t in tokens] for n, tokens in by_line.items()},
            {n: [t.form for t in tokens] for n, tokens in by_line.items()},
            {n: [t.pronoun for t in tokens if t.pronoun] for n, tokens in by_line.items()},
        )


_HEADERS = {name: module._TSV_HEADER for name, module in (
    ("morph", morph), ("case", case), ("dep", dep), ("np", np), ("skel", skel),
    ("entity", entity),
)}


def _tsv(values) -> str:
    cells = [str(value) for value in values]
    if any("\t" in s or "\n" in s or "\r" in s for s in cells):
        raise ValueError("TSV cells must not contain tabs or line breaks")
    return "\t".join(cells)


@dataclass(frozen=True)
class CantoAnalysis:
    source: api.Canto
    units: tuple[AnalysisUnit, ...]
    # Only short morphology rows require layout metadata.
    _widths: dict[tuple[int, int], int] = field(repr=False)

    def unit(self, line: int) -> AnalysisUnit:
        for unit in self.units:
            if unit.lines[0].source.no <= line <= unit.lines[-1].source.no:
                return unit
        raise KeyError(line)

    def mentions_at(self, line: int) -> tuple[entity.EntityMention, ...]:
        """Include mentions that start in an earlier unit, without copying ownership."""
        self.source.line(line)
        return tuple(mention for unit in self.units for item in unit.lines
                     for mention in item.mentions if mention.start_line <= line <= mention.end_line)

    def export(self) -> dict[str, bytes]:
        """Serialize pending edits without sorting arguments or writing the checkout."""
        output = {name: [_tsv(header)] for name, header in _HEADERS.items()}
        for unit in self.units:
            for line in unit.lines:
                no = line.source.no
                for i, token in enumerate(line.tokens, 1):
                    edge, form, pronoun = token.edge, token.form, token.pronoun
                    if (edge.line, edge.token, edge.word) != (no, i, form.word):
                        raise ValueError(f"Misaligned dependency at {no}.{i}")
                    cells = [no, *(getattr(form, key) for key in morph.COLUMNS)]
                    width = self._widths.get((no, i), len(cells))
                    if any(cells[width:]):
                        width = len(cells)
                    output["morph"].append(_tsv(cells[:width]))
                    output["dep"].append(_tsv(getattr(edge, k) for k in _HEADERS["dep"]))
                    if pronoun:
                        if (pronoun.line, pronoun.token, pronoun.word) != (no, i, form.word):
                            raise ValueError(f"Misaligned case at {no}.{i}")
                        output["case"].append(_tsv((no, i, pronoun.word, pronoun.case)))

                if not line.spans:
                    output["np"].append(_tsv((no, 0, 0, 0, "")))
                if not line.predicates:
                    output["skel"].append(_tsv((no, 0, "", "", 0, 0)))
                if line.entity_checkpoint and not line.mentions:
                    output["entity"].append(_tsv((no, 0, no, 0, "", "", "", "")))
                for name, rows in (("np", line.spans), ("skel", line.predicates),
                                   ("entity", line.mentions)):
                    header = _HEADERS[name]
                    for row in rows:
                        if getattr(row, header[0]) != no:
                            raise ValueError(f"Misaligned {name} row at line {no}")
                        output[name].append(_tsv(getattr(row, key) for key in header))
        return {name: ("\n".join(rows) + "\n").encode("utf-8") for name, rows in output.items()}


def load(canticle: str, number: int) -> CantoAnalysis:
    from .annotations import AnnotationStore
    return AnnotationStore().read(canticle, number).model


def load_tsv(canticle: str, number: int) -> CantoAnalysis:
    """Read a complete canto through the existing readers, preserving TSV layout."""
    source = replace(api.source_canto(canticle, number), _legacy=True)
    forms = source.morph()
    edges = source.dep()
    cases = source.case()
    spans = np.load_np(canticle, number)
    predicates = skel.load_skel(canticle, number)
    mentions, checkpoints = entity._read_rows(entity.artifact_path(canticle, number))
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
    path = morph.artifact_path(canticle, number)
    coords = ((no, i) for no, line in lines.items() for i in range(1, len(line.tokens) + 1))
    for pos, raw in zip(coords, path.read_bytes().splitlines()[1:], strict=True):
        width = raw.count(b"\t") + 1
        if width < len(_HEADERS["morph"]):
            widths[pos] = width
    analysis = CantoAnalysis(source, units, widths)
    # The legacy readers intentionally accept some noncanonical encodings.
    # Reject anything we cannot reproduce before allowing edits to that canto.
    for name, data in analysis.export().items():
        if data != hashes.tsv_bytes(name, canticle, number):
            raise ValueError(f"Lossy {name} import for {canticle} {number}")
    return analysis

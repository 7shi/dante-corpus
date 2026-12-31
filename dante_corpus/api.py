import re
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .analysis import CantoAnalysis
    from .coref.reading import Figure, Parties, Referent
    from .events import Edge, Events, Presence
    from .scenes import Journey, SceneView

from . import case as _case
from . import dep as _dep
from . import entity as _entity
from . import glossary as _glossary
from . import hashes as _hashes
from . import links as _links
from . import morph as _morph
from . import np as _np
from . import phrase as _phrase
from . import quotes as _quote
from . import skel as _skel
from ._paths import SRC_DIR, QUOTES_DIR
from .coref import rows as _coref
from .tokenizer import token_spans

MorphRow = _morph.MorphRow
CaseRow = _case.CaseRow
CaseSlot = _case.CaseSlot
CorefRow = _coref.Row
NPSpan = _np.NPSpan
DepRow = _dep.DepRow
SkelArg = _skel.SkelArg
SkelTuple = _skel.SkelTuple
EntityMention = _entity.EntityMention
Phrase = _phrase.Phrase
Link = _links.Link
Mention = _links.Mention
Candidate = _links.Candidate
QuoteSpan = _quote.QuoteSpan
QuoteFrame = _quote.QuoteFrame
CantoGlossary = _glossary.CantoGlossary
EntityGloss = _glossary.EntityGloss
ForeignGloss = _glossary.ForeignGloss
LemmaSense = _glossary.LemmaSense
Token = _glossary.Token
entity_glossary = _glossary.entity_glossary
lexicon = _glossary.lexicon
foreign_glosses = _glossary.foreign_glosses

CANTO_COUNTS = {"inferno": 34, "purgatorio": 33, "paradiso": 33}
VALID_CANTICLES = tuple(CANTO_COUNTS)
REF_RE = re.compile(
    r"^(?P<canticle>inferno|purgatorio|paradiso)\s+"
    r"(?P<canto>\d+)"
    r"(?::(?P<start>\d+)(?:-(?P<end>\d+))?)?$"
)


def _check_canticle(canticle: str) -> str:
    if canticle not in VALID_CANTICLES:
        raise ValueError(f"unknown canticle: {canticle}")
    return canticle


def _it_canticle_dir(canticle: str):
    return SRC_DIR / _check_canticle(canticle)


def _canto_base_path(canticle: str, number: int):
    return _it_canticle_dir(canticle) / f"{number:02d}"


@dataclass(frozen=True)
class Line:
    no: int
    text: str

    @cached_property
    def token_spans(self) -> tuple[tuple[str, int, int], ...]:
        """`(token, start_col, end_col)` in 0-based columns; entry n is token n of the views."""
        return tuple(token_spans(self.text))

    @cached_property
    def tokens(self) -> tuple[str, ...]:
        return tuple(token for token, _, _ in self.token_spans)

    def to_dict(self) -> dict[str, object]:
        return {"no": self.no, "text": self.text, "tokens": list(self.tokens)}


@dataclass(frozen=True)
class Canto:
    canticle: str
    number: int
    _lines: tuple[Line, ...]
    _analysis: "CantoAnalysis | None" = field(default=None, repr=False, compare=False)

    _annotation_root: Path | None = field(default=None, repr=False, compare=False)
    _glossary_root: Path | None = field(default=None, repr=False, compare=False)

    @cached_property
    def _snapshot(self):
        if self._analysis is not None:
            return self._analysis
        from .annotations import AnnotationStore
        return AnnotationStore(self._annotation_root).read(self.canticle, self.number).model

    def _rows(self):
        for unit in self._snapshot.units:
            for line in unit.lines:
                yield line.source.no, line

    def has_layer(self, layer: str) -> bool:
        """All annotation views belong to the same snapshot. Only a draft can be without `coref`."""
        if layer not in _hashes.ANNOTATION_VIEWS:
            raise ValueError(f"Unknown annotation layer: {layer}")
        return self._snapshot.has_coref if layer == "coref" else self._snapshot is not None

    def line(self, number: int) -> Line:
        if not 1 <= number <= len(self._lines):
            raise ValueError(f"line out of range: {number}")
        return self._lines[number - 1]

    def lines(self, start: int = 1, end: int | None = None) -> tuple[Line, ...]:
        if end is None:
            end = len(self._lines)
        if not (1 <= start <= end <= len(self._lines)):
            raise ValueError(f"invalid line range: {start}-{end}")
        return self._lines[start - 1 : end]

    @cached_property
    def _quotes(self) -> tuple[QuoteSpan, ...]:
        return load_quotes(self.canticle, self.number)

    def quotes(self) -> tuple[QuoteSpan, ...]:
        return self._quotes

    def quote_tokens(self, span: QuoteSpan, *, own: bool = False) -> tuple[tuple[int, int], ...]:
        """`(line, token)` positions inside `span`; `own` leaves out nested quotes."""
        return _quote.quote_tokens(self, span, own=own)

    def enclosing_quote(self, pos: tuple[int, int]) -> QuoteSpan | None:
        """The innermost quote containing the token at `pos`."""
        return _quote.enclosing_quote(self, pos)

    def quote_frame(self, span: QuoteSpan) -> QuoteFrame:
        """Reporting links, vocatives and 1st/2nd-person tokens of `span` (see `quotes.py`)."""
        return _quote.quote_frame(self, span)

    def unit_ranges(self) -> tuple[tuple[int, int], ...]:
        """Inclusive `(first, last)` verses of each parse unit. They partition the canto."""
        return tuple((u.lines[0].source.no, u.lines[-1].source.no) for u in self._snapshot.units)

    def enclosing_unit_range(self, start_line: int, end_line: int) -> tuple[int, int]:
        """The verses of the parse units that `start_line`-`end_line` touches."""
        self.lines(start_line, end_line)  # reject an invalid range
        touched = [r for r in self.unit_ranges() if r[0] <= end_line and r[1] >= start_line]
        return touched[0][0], touched[-1][1]

    def morph(self) -> dict[int, tuple[MorphRow, ...]]:
        """Accepted morphology: line-number -> per-token MorphRows (no model call)."""
        return {n: tuple(t.form for t in line.tokens) for n, line in self._rows()}

    def case(self) -> dict[int, tuple[CaseRow, ...]]:
        """Accepted pronoun case: line-number -> CaseRows (no model call).

        Sparse — only pronoun-POS tokens carry a row, so a line without one has no key."""
        return {n: rows for n, line in self._rows()
                if (rows := tuple(t.pronoun for t in line.tokens if t.pronoun))}

    def case_slots(self) -> tuple[CaseSlot, ...]:
        """One entry per pronoun component, with its features and syntactic function, in
        reading order (see `case.case_slots`; derived, no model call)."""
        return _case.case_slots(self.morph(), self.case(), self.dep(), self.skel())

    def np_rows(self) -> dict[int, tuple[NPSpan, ...]]:
        """Accepted spans before nesting, grouped by verse."""
        return {n: tuple(line.spans) for n, line in self._rows()}

    def skel_rows(self) -> dict[int, tuple[_skel.SkelRow, ...]]:
        """Accepted predicate rows before grouping into tuples."""
        return {n: tuple(line.predicates) for n, line in self._rows()}

    def np(self) -> tuple[NPSpan, ...]:
        """Accepted noun phrases as a nested forest, ordered by (line, start, -end).

        Each span carries its line, token range, head index, verbatim text, a derived id, and
        its nested children (no model call)."""
        return _np.nest_rows(self.np_rows())

    def dep(self) -> dict[int, tuple[DepRow, ...]]:
        """Accepted dependencies: line-number -> per-token DepRows (no model call)."""
        return {n: tuple(t.edge for t in line.tokens) for n, line in self._rows()}

    def skel(self) -> tuple[SkelTuple, ...]:
        """Accepted predicate arguments: grouped, identified tuples, ordered by
        (line, token) (no model call)."""
        return _skel.tuples_rows(self.skel_rows())

    def _scope(self, start: int, end: int | None) -> range:
        first, last = self.enclosing_unit_range(start, len(self._lines) if end is None else end)
        return range(first, last + 1)

    def phrases(self, start: int = 1, end: int | None = None) -> tuple[Phrase, ...]:
        """Serve-time nested constituents derived from dependencies and morphology,
        ordered by (first position, size descending); discontinuous ones carry several pieces
        (see `phrase.py`; no artifact, no model call).

        A line range is widened to its enclosing parse units, so no constituent is cut."""
        scope = self._scope(start, end)
        return _phrase.phrases({n: rows for n, rows in self.dep().items() if n in scope}, self.morph())

    def bracketed(self, start: int = 1, end: int | None = None) -> dict[int, str]:
        """Each line's text with `phrases()` as parentheses; `{n}` local labels join the pieces
        of a discontinuous constituent: `(foo {0}) (bar) ({0} baz)` reads `(foo baz) (bar)`.

        A line range is widened to its enclosing parse units: the result then has the lines of
        those units, every bracket closes and the first label is `{0}`."""
        scope = self._scope(start, end)
        return _phrase.bracket({line.no: line.text for line in self._lines if line.no in scope},
                               self.phrases(start, end))

    @cached_property
    def _reference(self) -> "_links.Reference":
        return _links.Reference(self)

    def links(self) -> tuple[Link, ...]:
        """Positions that syntax makes refer to the same thing (see `links.py`; derived, no
        model call)."""
        return self._reference.links()

    def open_mentions(self, start: int = 1, end: int | None = None) -> tuple[Mention, ...]:
        """The pronouns and unexpressed subjects of finite verbs whose referent may be asked."""
        return self._reference.open_mentions(start, end)

    def candidates(self, mention: Mention | tuple, lines: int = _links.CONTEXT_LINES
                   ) -> tuple[Candidate, ...]:
        """The phrases a mention could refer to: those of its sentence and of the `lines` before
        it, with distance, role and agreement. None is dropped for disagreeing."""
        return self._reference.candidates(mention, lines)

    def entities(self) -> tuple[EntityMention, ...]:
        """Accepted mentions: single- and multi-line proper nouns, periphrases, and
        demonyms ordered by (start_line, start_token, end_line, end_token) (no model call)."""
        return _entity.assign_ids([m for _, line in self._rows() for m in line.mentions])

    def coref(self) -> tuple[CorefRow, ...]:
        """Accepted coreference: for each pronoun, unexpressed subject, adverb of place, party of a
        quote and noun that points elsewhere, the word it takes up, in reading order (no model call)."""
        return self._snapshot.coref_rows()

    @cached_property
    def _reading(self):
        from .coref.reading import Reading
        return Reading(self)

    def figures(self) -> tuple["Figure", ...]:
        """Everyone and everything the pronouns, unexpressed subjects, names and quotes of the canto stand for, in the order of
        first mention, each with all its mentions and quotes (derived from `coref()`, no model call)."""
        return self._reading.figures()

    def figure(self, name: str) -> "Figure":
        """The figure with this name or id: `Virgilio`, `narrator`, `131.5`. Raises `KeyError` if the canto has none."""
        for figure in self.figures():
            if name in (figure.id, figure.name):
                return figure
        raise KeyError(name)

    def referent(self, position: "Mention | tuple | str") -> "Referent | None":
        """Who is meant at a position: `(13, 7)`, `(7, 2, "subj")`, `"7.2:subj"` or `"speaker:5:88"`. A relative pronoun means its
        antecedent, a predicate noun the subject. `None` for a word that stands for nothing."""
        return self._reading.referent(position)

    def parties(self, quote: "QuoteSpan | str") -> "Parties":
        """Speaker and addressee of a quote, given as a span or by its id."""
        return self._reading.parties(quote)

    def arguments(self, predicate: SkelTuple) -> tuple[tuple[SkelArg, "Referent | None"], ...]:
        """The arguments of a predicate of `skel()`, each with who is meant."""
        return self._reading.arguments(predicate)

    @cached_property
    def _events(self):
        from .events import Events
        return Events(self)

    def events(self) -> "Events":
        """Every predicate with who is meant by its arguments and the contexts it holds in, beside the quotes as sayings, the nouns
        that say what someone is to someone, and the poet's calls (derived, no model call)."""
        return self._events

    def graph(self, *, things: bool = False) -> tuple["Edge", ...]:
        """Who does something that concerns whom, in reading order. `things` adds places and things."""
        from .events.graph import graph
        return tuple(graph(self._events, things))

    def presence(self) -> tuple["Presence", ...]:
        """Who is on stage and who is only spoken of, by verse, as far as grammar tells."""
        from .events.presence import presence
        return tuple(presence(self._events))

    @cached_property
    def _journey(self):
        from .scenes import Journey
        return Journey(self)

    def journey(self, *, raw: bool = False) -> "Journey":
        """Where the travellers are and who comes and goes: rules, with a reader's exceptions laid over them (no model call).
        `raw` leaves out those of this canto."""
        if raw:
            from .scenes import Journey
            return Journey(self, ())
        return self._journey

    def scenes(self, *, everything: bool = False) -> tuple["SceneView", ...]:
        """The scenes cut by the journey, each with its place, its figures and what happens. `everything` adds events
        without a figure, such as the scenery."""
        from .scenes.view import views
        return views(self._journey, everything)

    def proper_nouns(self) -> tuple[EntityMention, ...]:
        """Return proper names and demonyms in source order with their original entity IDs."""
        return tuple(m for m in self.entities() if m.mention_type in ("proper", "demonym"))

    def glossary(self) -> CantoGlossary:
        """The entity, lemma and foreign-span glosses attested in this canto (see `glossary.py`)."""
        return _glossary.canto_glossary(self, root=self._glossary_root)

    def tokens(self, start: int | None = None, end: int | None = None) -> tuple[Token, ...]:
        """Tokens with morphology and glosses: the whole canto, verse `start`, or `start` to `end`."""
        if start is None:
            start, end = 1, len(self._lines) if end is None else end
        return _glossary.canto_tokens(self, start, start if end is None else end)

    def hashes(self) -> dict[str, str]:
        """Content hashes (SHA-256) for this canto, keyed by view name (`text`/`morph`/`np`/`dep`/`skel`/`case`/`entity`/`quotes`/`coref`; see `hashes.py`).

        `glossary` is added when glossary tables exist. It covers only the rows attested here."""
        result = _hashes.from_exports(self.canticle, self.number, self._snapshot.export())
        if _glossary.available(self._glossary_root):
            result["glossary"] = self.glossary().digest()
        return result

    def to_dict(self) -> dict[str, object]:
        return {
            "canticle": self.canticle,
            "canto": self.number,
            "lines": [line.to_dict() for line in self._lines],
        }


def canticles() -> tuple[str, ...]:
    return tuple(name for name in VALID_CANTICLES if (_it_canticle_dir(name)).exists())


def cantos(canticle: str) -> tuple[int, ...]:
    """Canto numbers present in `src/<canticle>/`.

    Raises `FileNotFoundError` when the canticle has no source cantos at all — an unbuilt `src/`
    tree is a missing prerequisite, not an empty corpus. Every caller is a build or `--check`
    driver that iterates the result, so returning `()` here would make them report success without
    having examined anything. Use `canticles()` to probe which canticles are present.
    """
    directory = _it_canticle_dir(canticle)
    paths = sorted(directory.glob("[0-9][0-9].txt"))
    if not paths:
        raise FileNotFoundError(
            f"no source cantos under {directory} — run `make -C src` to build the source tree"
        )
    return tuple(int(path.stem) for path in paths)


CANTICLE_SPEC_HELP = "canticle(s): inferno, purgatorio, paradiso, comma-separated, or all (default: all)"

# The one `-c` help string every build driver shows, so the selection syntax is documented
# identically in `morph.py --help` and `skel.py --help`.
CANTO_SPEC_HELP = ("limit to these cantos: all, N, N-M, N- (from N on), -M (up to M), "
                   "or a comma-separated mix, e.g. all / 12- / -20 / 11-20 / 1,5,7 / 1,3-5,11-")


def select_canticles(spec: str | None) -> tuple[str, ...]:
    """The canticles a spec selects: `all` (or `None`) for all three, or a comma-separated list."""
    if spec is None or spec.strip().lower() == "all":
        return VALID_CANTICLES
    chosen: list[str] = []
    for item in spec.split(","):
        name = item.strip().lower()
        if not name:
            raise ValueError(f"empty canticle in {spec!r}")
        if name == "all":
            return VALID_CANTICLES
        chosen.append(_check_canticle(name))
    return tuple(dict.fromkeys(chosen))


def parse_canto_spec(spec: str) -> tuple[tuple[int | None, int | None], ...]:
    """Parse a build driver's `-c` selection into inclusive `(start, end)` bounds.

    The grammar is one comma-separated list of `N`, `N-M`, `N-` (open end) and `-M` (open start):
    `12-`, `-20`, `11-20`, `1,5,7`, `1,3-5,11-`. `None` on either side means unbounded, so the
    bound is resolved against whichever cantos the canticle actually has — a spec is a filter,
    never an assertion that a numbered canto exists.

    Raises `ValueError` with a message naming the offending item; callers that are argparse-driven
    pass it to `parser.error` (see `check_canto_spec`).
    """
    ranges: list[tuple[int | None, int | None]] = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            raise ValueError(f"empty canto range in {spec!r}")
        head, dash, tail = item.partition("-")
        head, tail = head.strip(), tail.strip()
        if not dash:
            if not head.isdigit():
                raise ValueError(f"not a canto number: {item!r}")
            ranges.append((int(head), int(head)))
            continue
        if not head and not tail:
            raise ValueError(f"canto range with no bound: {item!r}")
        if (head and not head.isdigit()) or (tail and not tail.isdigit()):
            raise ValueError(f"not a canto range: {item!r}")
        start = int(head) if head else None
        end = int(tail) if tail else None
        if start is not None and end is not None and start > end:
            raise ValueError(f"canto range runs backwards: {item!r}")
        ranges.append((start, end))
    return tuple(ranges)


def select_cantos(canticle: str, spec: str | None) -> tuple[int, ...]:
    """The cantos of `canticle` a `-c` spec selects, in canto order; all of them when `spec` is
    `None` or `'all'`. Raises `ValueError` for an unparsable spec, or for one that matches no canto
    at all — a selection that would silently do nothing is a typo, not a no-op run."""
    available = cantos(canticle)
    if spec is None or spec.strip().lower() == "all":
        return available
    ranges = parse_canto_spec(spec)
    selected = tuple(
        n for n in available
        if any((start is None or n >= start) and (end is None or n <= end)
               for start, end in ranges)
    )
    if not selected:
        raise ValueError(f"no canto of {canticle} matches {spec!r} "
                         f"(it has {available[0]}-{available[-1]})")
    return selected


def check_canto_spec(canticles: Iterable[str], spec: str | None) -> str | None:
    """Validate a `-c` spec against every canticle a run names, up front: the message to hand to
    `parser.error`, or `None` when the spec is good. Build drivers call this before doing any
    work, so a typo fails at the command line instead of part-way through a canticle."""
    if spec is None:
        return None
    for canticle in canticles:
        try:
            select_cantos(canticle, spec)
        except ValueError as exc:
            return str(exc)
    return None


def _load_lines(canticle: str, number: int) -> tuple[Line, ...]:
    path = _canto_base_path(canticle, number).with_suffix(".txt")
    if not path.exists():
        raise FileNotFoundError(path)
    lines = [
        Line(no=index, text=raw)
        for index, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if raw.strip()
    ]
    return tuple(lines)


def canto(canticle: str, number: int, *, annotation_root: Path | None = None,
          glossary_root: Path | None = None) -> Canto:
    """Pin one JSONL snapshot for all annotation views. `glossary_root` selects staged tables."""
    from .annotations import AnnotationStore

    model = AnnotationStore(annotation_root).read(canticle, number).model
    return Canto(canticle, number, model.source.lines(), model, _glossary_root=glossary_root)


def source_canto(canticle: str, number: int) -> Canto:
    """Load only text. Annotation queries resolve the default snapshot lazily."""
    _check_canticle(canticle)
    return Canto(
        canticle=canticle,
        number=number,
        _lines=_load_lines(canticle, number),
    )


def _parse_line_attr(value: str) -> tuple[int, int]:
    if "-" in value:
        start, end = value.split("-", 1)
        return int(start), int(end)
    point = int(value)
    return point, point


def _parse_col_attr(value: str) -> tuple[int, int]:
    start, end = value.split("-", 1)
    return int(start), int(end)


def _parse_quote_node(node: ET.Element) -> QuoteSpan:
    start_line, end_line = _parse_line_attr(node.attrib["line"])
    start_col, end_col = _parse_col_attr(node.attrib["col"])
    return QuoteSpan(
        quote_id=node.attrib["id"],
        start_line=start_line,
        end_line=end_line,
        start_col=start_col,
        end_col=end_col,
        marker=node.attrib["marker"],
        head=node.attrib.get("head"),
        children=tuple(_parse_quote_node(child) for child in node.findall("q")),
    )


def load_quotes(canticle: str, number: int) -> tuple[QuoteSpan, ...]:
    path = QUOTES_DIR / f"{_check_canticle(canticle)}.xml"
    if not path.exists():
        raise FileNotFoundError(path)
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    canto_node = root.find(f"./canto[@n='{number}']")
    if canto_node is None:
        raise ValueError(f"canto {number} not found in {path}")
    return tuple(_parse_quote_node(node) for node in canto_node.findall("q"))


def quote_xml(canticle: str, number: int) -> str:
    path = QUOTES_DIR / f"{_check_canticle(canticle)}.xml"
    if not path.exists():
        raise FileNotFoundError(path)
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    canto_node = root.find(f"./canto[@n='{number}']")
    if canto_node is None:
        raise ValueError(f"canto {number} not found in {path}")
    return ET.tostring(canto_node, encoding="unicode")


def ref(spec: str) -> tuple[Line, ...]:
    match = REF_RE.fullmatch(spec.strip())
    if not match:
        raise ValueError(f"invalid reference: {spec}")

    selected_canto = source_canto(match.group("canticle"), int(match.group("canto")))
    start_text = match.group("start")
    if start_text is None:
        return selected_canto.lines()
    end_text = match.group("end")
    start = int(start_text)
    end = int(end_text) if end_text is not None else start
    return selected_canto.lines(start, end)

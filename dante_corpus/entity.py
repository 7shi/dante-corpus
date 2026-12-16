"""Entity Mention Layer for Dante's Divina Commedia.

Serves token-addressed, multi-line capable entity mentions across all 100 cantos,
covering literal proper nouns (`proper`), epithets and periphrases (`periphrasis`,
e.g. "quel giusto / figliuol d'Anchise" -> "Enea"), and demonyms/factions (`demonym`,
e.g. "lombardi", "mantoani").

Like `morph.py`, `np.py`, `dep.py`, and `case.py`, this module stays free of `api`
and `dante_corpus.harness` so it can be imported directly by `api.py` and `hashes.py`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Iterable

from ._paths import ENTITY_DIR
from .dep import DepRow
from .morph import MorphRow, Violation
from .tokenizer import has_alpha, tokenize

MENTION_TYPES = frozenset({"proper", "periphrasis", "demonym"})
ENTITY_CATEGORIES = frozenset({
    "PERSON",
    "DEITY",
    "CREATURE",
    "PLACE",
    "GROUP",
    "ASTRONOMY",
    "WORK",
    "OTHER",
})

_TSV_HEADER = (
    "start_line",
    "start_token",
    "end_line",
    "end_token",
    "text",
    "mention_type",
    "category",
    "canonical",
)


@dataclass(frozen=True)
class EntityMention:
    """One token-addressed entity mention (single-line or multi-line)."""

    start_line: int
    start_token: int
    end_line: int
    end_token: int
    text: str
    mention_type: str
    category: str
    canonical: str = ""
    entity_id: str = ""

    def span_key(self) -> tuple[int, int, int, int]:
        return (self.start_line, self.start_token, self.end_line, self.end_token)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.entity_id,
            "start_line": self.start_line,
            "start_token": self.start_token,
            "end_line": self.end_line,
            "end_token": self.end_token,
            "text": self.text,
            "mention_type": self.mention_type,
            "category": self.category,
            "canonical": self.canonical,
        }


def alpha_token_offsets(line_text: str) -> list[tuple[str, int, int]]:
    """Return 0-based character `(token, start_char, end_char)` for every alpha token in `line_text`."""
    spans: list[tuple[str, int, int]] = []
    cursor = 0
    for tok in tokenize(line_text):
        end = cursor + len(tok)
        if has_alpha(tok):
            spans.append((tok, cursor, end))
        cursor = end
    return spans


def expected_span_text(
    text_by_line: dict[int, str],
    start_line: int,
    start_token: int,
    end_line: int,
    end_token: int,
) -> str | None:
    """Compute the deterministic verbatim substring spanning `(start_line, start_token)..(end_line, end_token)`.

    Single-line spans slice the exact substring of that line between the two alpha tokens;
    multi-line spans slice from `start_token` through the last alpha token of `start_line`,
    the alpha-token span of any intermediate lines, and the first alpha token through `end_token`
    of `end_line`, joining lines with a single space.
    """
    if start_line > end_line:
        return None
    for no in range(start_line, end_line + 1):
        if no not in text_by_line:
            return None

    if start_line == end_line:
        offsets = alpha_token_offsets(text_by_line[start_line])
        if not (1 <= start_token <= end_token <= len(offsets)):
            return None
        c0 = offsets[start_token - 1][1]
        c1 = offsets[end_token - 1][2]
        return text_by_line[start_line][c0:c1]

    parts: list[str] = []
    for no in range(start_line, end_line + 1):
        offsets = alpha_token_offsets(text_by_line[no])
        if not offsets:
            return None
        if no == start_line:
            if not (1 <= start_token <= len(offsets)):
                return None
            c0, c1 = offsets[start_token - 1][1], offsets[-1][2]
        elif no == end_line:
            if not (1 <= end_token <= len(offsets)):
                return None
            c0, c1 = offsets[0][1], offsets[end_token - 1][2]
        else:
            c0, c1 = offsets[0][1], offsets[-1][2]
        parts.append(text_by_line[no][c0:c1])
    return " ".join(parts)


def align_line_substring(
    line_text: str,
    surface: str,
    min_token: int = 1,
) -> tuple[int, int, str] | None:
    """Align a verbatim surface string within a single line to 1-based `(start_token, end_token, exact_text)`."""
    offsets = alpha_token_offsets(line_text)
    if not offsets:
        return None
    norm_line = line_text.translate(str.maketrans("’‘`´", "''''")).lower()
    norm_surf = surface.strip().translate(str.maketrans("’‘`´", "''''")).lower()
    if not norm_surf:
        return None

    search_from = offsets[min_token - 1][1] if 1 <= min_token <= len(offsets) else 0
    idx = norm_line.find(norm_surf, search_from)
    if idx < 0 and search_from > 0:
        idx = norm_line.find(norm_surf)
    if idx < 0:
        return None
    end_idx = idx + len(norm_surf)

    overlapping = [
        i + 1
        for i, (_, c0, c1) in enumerate(offsets)
        if c1 > idx and c0 < end_idx
    ]
    if not overlapping:
        return None
    s_tok, e_tok = overlapping[0], overlapping[-1]
    exact = line_text[offsets[s_tok - 1][1] : offsets[e_tok - 1][2]]
    return s_tok, e_tok, exact


def assign_ids(mentions: list[EntityMention] | tuple[EntityMention, ...]) -> tuple[EntityMention, ...]:
    """Sort mentions canonically and assign stable `<start_line>.<ordinal>` IDs."""
    sorted_mentions = sorted(
        mentions,
        key=lambda m: (m.start_line, m.start_token, m.end_line, m.end_token),
    )
    ordinals: dict[int, int] = {}
    out: list[EntityMention] = []
    for m in sorted_mentions:
        ord_no = ordinals.get(m.start_line, 0) + 1
        ordinals[m.start_line] = ord_no
        out.append(replace(m, entity_id=f"{m.start_line}.{ord_no}"))
    return tuple(out)


# --- Form and scope rules (ARCHITECTURE.md §1 "Scope Rules") -------------------------
#
# Shared by `validate_entities` (soft checks), the LLM driver, and the merge that built the
# committed data. They need the `morph/` rows of the span's lines (`MorphRow`).

_PREPOSITION_POS = frozenset({"preposition", "preposition+article"})
_ARTICLE_POS = frozenset({"article"})
_POSSESSIVE_LEMMAS = frozenset({"mio", "tuo", "suo", "nostro", "vostro", "loro"})
# Possessives whose referent depends on the speaker or scene (`nostro` is often generic:
# `nostra maggior musa`, `Nostro Segnore`).
_DEICTIC_POSSESSIVE_LEMMAS = _POSSESSIVE_LEMMAS - {"nostro"}
_DEMONSTRATIVE_LEMMAS = frozenset(
    {"quello", "questo", "colui", "costui", "colei", "costei", "cotale", "tale"}
)
_NAME_WORD_POS = frozenset({"noun", "proper noun", "adjective"})
# Head nouns (lemmas, lowercase) that name a role in the scene or a soul as it appears there,
# not a person: `Maestro`, `lo buon maestro`, `dolce padre`, `la bella donna`, `l'anima santa`,
# `la benedetta fiamma`. Only for `PERSON`: elsewhere `luce etterna` (God) or `la gran luce`
# (the Sun) is a standing name or a description, not a role.
_ROLE_NOUN_LEMMAS = frozenset(
    {
        "maestro", "poeta", "padre", "signore", "donna", "madonna", "duca", "guida",
        "figlio", "figliuolo", "frate", "anima", "spirito", "ombra", "luce", "lume",
        "fiamma", "lampada", "fuoco", "splendore",
    }
)
# Singular demonyms (lemmas, lowercase; the gazetteer's demonym surfaces) that name any member
# of a people or faction. Alone as a `PERSON` periphrasis (`'l Greco`, `il Guasco`,
# `'l Mantoan`) they reach the person only through the scene, like a role noun.
_GENTILIC_LEMMAS = frozenset(
    {
        "aretino", "arabo", "assiro", "bergamasco", "bolognese", "bresciano", "caorsino",
        "carrarese", "colco", "corso", "cristiano", "ebreo", "etiopo", "etiope", "fariseo",
        "ferrarese", "fiammingo", "fiorentino", "francese", "frisone", "genovese",
        "ghibellino", "giudeo", "greco", "guasco", "guelfo", "inglese", "latino", "lombardo",
        "lucchese", "mantoano", "mantovano", "navarrese", "novarese", "padovano", "pagano",
        "pisano", "pugliese", "romagnolo", "romano", "sanese", "senese", "saracino", "sardo",
        "tartaro", "tebano", "tedesco", "toscano", "tosco", "troiano", "turco", "veneziano",
        "viniziano",
    }
)
# Adjectives that make such a noun identify its referent (`primo padre`, `l'anima primaia`).
_IDENTIFYING_ADJ_LEMMAS = frozenset({"primo", "primario"})
COSMOLOGICAL_LEMMAS = frozenset({"sole", "luna", "terra", "cielo", "mondo"})
_JOINED = re.compile(r"\s(?:e|ed)\s+[A-ZÀ-Ý]")


def _leading_strip_pos(mention_type: str) -> frozenset[str]:
    """POS values that may not open a span: prepositions always, articles for names."""
    if mention_type == "periphrasis":
        return _PREPOSITION_POS
    return _PREPOSITION_POS | _ARTICLE_POS


def span_morph_rows(
    m: EntityMention, morph_by_line: dict[int, tuple[MorphRow, ...]]
) -> list[MorphRow] | None:
    """`MorphRow`s of the span's tokens in order, or None if a line is missing or short."""
    out: list[MorphRow] = []
    for no in range(m.start_line, m.end_line + 1):
        rows = morph_by_line.get(no)
        if rows is None:
            return None
        a = m.start_token if no == m.start_line else 1
        b = m.end_token if no == m.end_line else len(rows)
        if not (1 <= a <= b <= len(rows)):
            return None
        out.extend(rows[a - 1 : b])
    return out


def trim_span(
    m: EntityMention,
    text_by_line: dict[int, str],
    morph_by_line: dict[int, tuple[MorphRow, ...]],
) -> EntityMention:
    """Drop leading prepositions (and, for `proper`/`demonym`, articles) from the start line.

    At least one token of the start line is kept. Returns `m` unchanged if nothing is dropped
    or the span cannot be aligned with `morph/`.
    """
    rows = morph_by_line.get(m.start_line, ())
    last = m.end_token if m.start_line == m.end_line else len(rows)
    strip = _leading_strip_pos(m.mention_type)
    st = m.start_token
    while st < last and st <= len(rows) and rows[st - 1].pos in strip:
        st += 1
    if st == m.start_token:
        return m
    text = expected_span_text(text_by_line, m.start_line, st, m.end_line, m.end_token)
    if text is None:
        return m
    return replace(m, start_token=st, text=text)


def is_non_name_group(
    m: EntityMention, morph_by_line: dict[int, tuple[MorphRow, ...]]
) -> bool:
    """A one-word `GROUP` name that `morph/` tags as an adverb or verb (`indi`, `perse`).

    Only `GROUP`: the gazetteer's demonym lookup matches such surfaces; names tagged as verbs
    elsewhere (`Forese`, `Delectasti`) are real.
    """
    if m.category != "GROUP" or m.mention_type == "periphrasis":
        return False
    rows = span_morph_rows(m, morph_by_line)
    return (
        rows is not None
        and len(rows) == 1
        and (rows[0].pos == "adverb" or "verb" in rows[0].pos.split("+"))
    )


def is_role_noun_phrase(m: EntityMention, rows: list[MorphRow]) -> bool:
    """A `PERSON` periphrasis of one role noun and adjectives, with no `nostro`.

    The head is one of `_ROLE_NOUN_LEMMAS` in any case (`Maestro` opens a vocative), so the
    span names the referent only through the scene: `Lo buon maestro`, `santo padre`,
    `la benedetta fiamma`. An ordinal like `primo` keeps it (`primo padre` is Adam). A lone
    demonym (`_GENTILIC_LEMMAS`: `'l Greco`, `il Guasco`) counts as a role noun too; with an
    adjective (`il gran Lombardo`) it is left to review. So does a demonstrative standing for
    a noun of the scene before one word (`quel di Spagna` is the king, `quel di Brescia` the
    bishop; `quel da Lucca`, `quella Rodopëa`).
    """
    if m.mention_type != "periphrasis" or m.category != "PERSON":
        return False
    lemmas = [r.lemma.strip().lower() for r in rows]
    if "nostro" in lemmas or any(lemma in _IDENTIFYING_ADJ_LEMMAS for lemma in lemmas):
        return False
    content = [
        (r, lemma)
        for r, lemma in zip(rows, lemmas)
        if r.pos not in _PREPOSITION_POS | _ARTICLE_POS | {"conjunction"}
        and lemma not in _POSSESSIVE_LEMMAS | _DEMONSTRATIVE_LEMMAS
    ]
    if len(content) == 1 and (
        content[0][1] in _GENTILIC_LEMMAS or lemmas[0] in _DEMONSTRATIVE_LEMMAS
    ):
        return True
    nouns = [lemma for r, lemma in content if r.pos != "adjective"]
    return (
        len(nouns) == 1
        and nouns[0] in _ROLE_NOUN_LEMMAS
        and all(r.pos in ("noun", "adjective") for r, _ in content)
    )


def mention_issues(
    m: EntityMention, morph_by_line: dict[int, tuple[MorphRow, ...]]
) -> list[str]:
    """Form and scope problems of one mention (empty if none); each item is a short reason.

    - span opens with a preposition (or, for a name, an article);
    - a one-word `GROUP` name that `morph/` tags as an adverb or verb (`indi`, `perse`);
    - a role noun or deictic description: a `periphrasis` whose only content word is a
      lowercase noun (`'l duca`, `la donna`), or a `PERSON` periphrasis of a possessive other
      than `nostro` + one noun and adjectives (`Maestro mio`, `'l mio buon duca`), or a
      `PERSON` role noun with adjectives in any case (`Maestro`, `Lo buon maestro`;
      `is_role_noun_phrase`);
    - a canonical naming more than one entity (`A / B`, `A e B`) or starting in lowercase.
    """
    issues: list[str] = []
    canon = m.canonical.strip()
    if " / " in canon or (m.category != "WORK" and _JOINED.search(canon)):
        issues.append(f"canonical {canon!r} names more than one entity")
    if canon[:1].islower():
        issues.append(f"canonical {canon!r} starts in lowercase")

    rows = span_morph_rows(m, morph_by_line)
    if not rows:
        return issues
    if rows[0].pos in _leading_strip_pos(m.mention_type):
        issues.append(f"span {m.text!r} starts with {rows[0].pos} {rows[0].word!r}")
    if m.mention_type in ("proper", "demonym"):
        if is_non_name_group(m, morph_by_line):
            issues.append(f"{m.text!r} is tagged {rows[0].pos} in morph/, not a name")
    else:
        lemmas = [r.lemma.strip().lower() for r in rows]
        content = [
            r
            for r, lemma in zip(rows, lemmas)
            if r.pos not in _PREPOSITION_POS | _ARTICLE_POS
            and lemma not in _POSSESSIVE_LEMMAS | _DEMONSTRATIVE_LEMMAS
        ]
        if len(content) == 1 and content[0].word[:1].islower():
            issues.append(f"role noun or deictic description {m.text!r}")
        elif is_role_noun_phrase(m, rows):
            issues.append(f"role noun or deictic description {m.text!r}")
        elif (
            m.category == "PERSON"
            and any(lemma in _DEICTIC_POSSESSIVE_LEMMAS for lemma in lemmas)
            and content
            and all(r.pos in _NAME_WORD_POS for r in content)
            and sum(r.pos != "adjective" for r in content) == 1
        ):
            issues.append(f"role noun with possessive {m.text!r}")
    return issues


def mention_tokens(
    m: EntityMention, line_lengths: dict[int, int]
) -> list[tuple[int, int]]:
    """The `(line, token)` positions a mention covers; `line_lengths` gives each line's
    alpha-token count (needed for the full middle and tail of a multi-line span)."""
    out: list[tuple[int, int]] = []
    for no in range(m.start_line, m.end_line + 1):
        first = m.start_token if no == m.start_line else 1
        last = m.end_token if no == m.end_line else line_lengths.get(no, 0)
        out.extend((no, tok) for tok in range(first, last + 1))
    return out


def mention_exits(
    m: EntityMention, dep_by_line: dict[int, tuple[DepRow, ...]]
) -> list[DepRow]:
    """The Layer-4 rows of a mention's tokens whose head lies outside the span. A mention
    parsed as one phrase has exactly one: its head."""
    rows = {(r.line, r.token): r for no in range(m.start_line, m.end_line + 1)
            for r in dep_by_line.get(no, ())}
    lengths = {no: len(dep_by_line.get(no, ())) for no in range(m.start_line, m.end_line + 1)}
    tokens = mention_tokens(m, lengths)
    inside = set(tokens)
    return [rows[pos] for pos in tokens
            if pos in rows and (rows[pos].head_line, rows[pos].head_token) not in inside]


def validate_entities(
    nos: list[int],
    texts: list[str],
    mentions: list[EntityMention] | tuple[EntityMention, ...],
    morph_by_line: dict[int, tuple[MorphRow, ...]] | None = None,
    dep_by_line: dict[int, tuple[DepRow, ...]] | None = None,
) -> list[Violation]:
    """Validate all `EntityMention` rows of a canto or line range (hard and soft checks).

    With `morph_by_line`, `mention_issues` are reported as soft (`tag`) violations. With
    `dep_by_line`, a mention whose tokens leave the span through more than one Layer-4 head is
    a soft violation too: either the span or the parse is wrong (the serve-time join
    `skel.arg_entity()` relies on one head per mention).
    """
    text_by_line = dict(zip(nos, texts))
    violations: list[Violation] = []
    seen_spans: set[tuple[int, int, int, int]] = set()

    for m in mentions:
        span = m.span_key()
        if span in seen_spans:
            violations.append(Violation(m.start_line, "dup", f"duplicate entity span {span}"))
        seen_spans.add(span)

        expected = expected_span_text(
            text_by_line, m.start_line, m.start_token, m.end_line, m.end_token
        )
        if expected is None:
            violations.append(
                Violation(m.start_line, "position", f"invalid entity span coordinates {span}")
            )
        elif m.text != expected:
            violations.append(
                Violation(
                    m.start_line,
                    "word",
                    f"entity span {span} text {m.text!r} != expected {expected!r}",
                )
            )
        elif dep_by_line is not None:
            exits = mention_exits(m, dep_by_line)
            if len(exits) > 1:
                heads = ", ".join(f"{r.word}/{r.deprel}" for r in exits)
                violations.append(
                    Violation(
                        m.start_line,
                        "tag",
                        f"{len(exits)} dependency heads ({heads}) in {m.text!r} at {span}",
                    )
                )

        if m.mention_type not in MENTION_TYPES:
            violations.append(
                Violation(
                    m.start_line,
                    "type",
                    f"invalid mention_type {m.mention_type!r} (expected one of {sorted(MENTION_TYPES)})",
                )
            )
        if m.category not in ENTITY_CATEGORIES:
            violations.append(
                Violation(
                    m.start_line,
                    "category",
                    f"invalid category {m.category!r} (expected one of {sorted(ENTITY_CATEGORIES)})",
                )
            )
        if not m.canonical.strip():
            violations.append(
                Violation(m.start_line, "canonical", f"empty canonical name for {m.text!r} at {span}")
            )
        elif morph_by_line is not None:
            for issue in mention_issues(m, morph_by_line):
                violations.append(Violation(m.start_line, "tag", f"{issue} at {span}"))

    return violations


def _artifact_path(canticle: str, number: int, base_dir: Path | None = None) -> Path:
    root = base_dir if base_dir is not None else ENTITY_DIR
    return root / canticle / f"{number:02d}.tsv"


artifact_path = _artifact_path


def has_entities(canticle: str, number: int, base_dir: Path | None = None) -> bool:
    return _artifact_path(canticle, number, base_dir).exists()


def write_entities(
    canticle: str,
    number: int,
    mentions: list[EntityMention] | tuple[EntityMention, ...],
    base_dir: Path | None = None,
    *,
    empty_units: Iterable[int] = (),
) -> Path:
    """Write a canto's mentions; `empty_units` are first lines of processed zero-mention units.

    Each such unit is stored as a sentinel row (`L 0 L 0` with empty text/tags), so resumption
    can tell "processed, no mentions here" from "not yet processed" by reading the TSV alone.
    """
    path = _artifact_path(canticle, number, base_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows: list[tuple[tuple[int, int, int, int], list[str]]] = [
        ((no, 0, no, 0), [str(no), "0", str(no), "0", "", "", "", ""])
        for no in sorted(set(empty_units))
    ]
    for m in assign_ids(mentions):
        rows.append(
            (
                m.span_key(),
                [
                    str(m.start_line),
                    str(m.start_token),
                    str(m.end_line),
                    str(m.end_token),
                    m.text,
                    m.mention_type,
                    m.category,
                    m.canonical,
                ],
            )
        )
    rows.sort(key=lambda r: r[0])
    out = ["\t".join(_TSV_HEADER)] + ["\t".join(cells) for _, cells in rows]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path


def _read_rows(path: Path) -> tuple[list[EntityMention], set[int]]:
    """Parse a TSV into `(mentions, row_lines)`; `row_lines` holds every row's start line,
    sentinels included. A row with `start_token == 0` is a zero-mention sentinel."""
    mentions: list[EntityMention] = []
    row_lines: set[int] = set()
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if lineno == 0 or not line.strip():
            continue
        cells = line.split("\t")
        cells += [""] * (len(_TSV_HEADER) - len(cells))
        start_line = int(cells[0])
        start_token = int(cells[1])
        row_lines.add(start_line)
        if start_token == 0:
            continue
        mentions.append(
            EntityMention(
                start_line=start_line,
                start_token=start_token,
                end_line=int(cells[2]),
                end_token=int(cells[3]),
                text=cells[4],
                mention_type=cells[5],
                category=cells[6],
                canonical=cells[7],
            )
        )
    return mentions, row_lines


def load_entities(
    canticle: str,
    number: int,
    base_dir: Path | None = None,
) -> tuple[EntityMention, ...]:
    """Load a canto's mentions (zero-mention sentinel rows are skipped)."""
    path = _artifact_path(canticle, number, base_dir)
    if not path.exists():
        raise FileNotFoundError(path)
    mentions, _ = _read_rows(path)
    return assign_ids(mentions)


def load_row_lines(
    canticle: str,
    number: int,
    base_dir: Path | None = None,
) -> frozenset[int]:
    """Start lines of every TSV row, sentinels included: the resume checkpoint.

    A unit is processed iff one of its lines appears here (it holds a mention or a sentinel).
    Returns an empty set when the artifact does not exist.
    """
    path = _artifact_path(canticle, number, base_dir)
    if not path.exists():
        return frozenset()
    _, row_lines = _read_rows(path)
    return frozenset(row_lines)

"""Serve-time propositional attributes of a predicate (never stored).

Each `SkelTuple` names a predicate token; this module reads the clause around it in the morphology,
dependency and case views and returns what the bare tuple omits:

- **composite tense / mood** — the finite carrier of the verbal chain (`aux`, `aux:pass`, `cop`
  children plus the lexical head) and whether an `avere`/`essere` perfect auxiliary is present
  (*era venuto* → pluperfect indicative, *fu detto* → remote past indicative passive);
- **voice** — `passive` (`aux:pass`, `expl:pass`), `impersonal` (`expl:impers` or a `si` morphology
  notes `impersonal`), `reflexive` (a clitic case reads `reflexive`) or `active`;
- **polarity** — `negative` when the clause carries `non` (also fused, *nol*), `né`, or a negative
  quantifier argument (*nessun*, *nulla*);
- **link** — the clause's own dependency relation to its governor (`advcl`, `parataxis`, `ccomp`,
  `conj`, ...) with its `mark` (or, for `conj`, `cc`) tokens.

Everything is read off committed annotations; nothing is guessed. A predicate with no verb in
its chain (a verbless nominal predication) gets empty mood/tense/voice.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..dep import DepRow
from ..morph import FINITE_MOODS, MorphRow
from .models import SkelTuple

Pos = tuple[int, int]

_CHAIN_DEPRELS = frozenset({"aux", "aux:pass", "cop"})
_PERFECT_AUXILIARIES = frozenset({"avere", "essere"})
MODAL_LEMMAS = frozenset({"potere", "dovere", "volere", "solere"})
_NEGATIVE_QUANTIFIERS = frozenset({"nessuno", "niente", "nulla", "neente", "neuno", "nullo"})
_QUANTIFIER_SLOTS = frozenset({
    "nsubj", "nsubj:pass", "obj", "iobj", "obl", "obl:agent", "attr", "xcomp",
})

# (mood, simple tense) -> (simple label, perfect label). The perfect is the same mood and tense
# of the auxiliary: *ho visto* present perfect, *avea visto* pluperfect, *ebbe visto* past
# anterior, *avrò visto* future perfect, *abbia visto* perfect subjunctive, ...
_TENSE_LABELS: dict[tuple[str, str], tuple[str, str]] = {
    ("indicative", "present"): ("present", "present perfect"),
    ("indicative", "imperfect"): ("imperfect", "pluperfect"),
    ("indicative", "remote past"): ("remote past", "past anterior"),
    ("indicative", "future"): ("future", "future perfect"),
    ("subjunctive", "present"): ("present", "perfect"),
    ("subjunctive", "imperfect"): ("imperfect", "pluperfect"),
    ("conditional", "present"): ("present", "perfect"),
    ("imperative", "present"): ("present", "present"),
    ("infinitive", ""): ("", "perfect"),
    ("gerund", ""): ("", "perfect"),
}


@dataclass(frozen=True)
class Marker:
    """A subordinator (`mark`) or coordinator (`cc`) of the clause."""

    line: int
    token: int
    word: str
    lemma: str

    def to_dict(self) -> dict[str, object]:
        return {"line": self.line, "token": self.token, "word": self.word, "lemma": self.lemma}


@dataclass(frozen=True)
class Proposition:
    """The propositional attributes of one predicate, derived at serve time."""

    mood: str = ""
    tense: str = ""
    perfect: bool = False
    modal: str = ""
    voice: str = ""
    polarity: str = "affirmative"
    negators: tuple[Pos, ...] = field(default_factory=tuple)
    relation: str = ""
    governor: Pos | None = None
    markers: tuple[Marker, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "mood": self.mood,
            "tense": self.tense,
            "perfect": self.perfect,
            "modal": self.modal,
            "voice": self.voice,
            "polarity": self.polarity,
            "negators": [{"line": l, "token": t} for l, t in self.negators],
            "relation": self.relation,
            "governor": None if self.governor is None
            else {"line": self.governor[0], "token": self.governor[1]},
            "markers": [m.to_dict() for m in self.markers],
        }
        return data

    def summary(self) -> str:
        """One-line rendering: `pluperfect indicative · passive · negative`."""
        parts: list[str] = []
        verbal = " ".join(x for x in (self.tense, self.mood) if x)
        if self.modal:
            verbal = f"{verbal} ({self.modal})" if verbal else f"({self.modal})"
        if verbal:
            parts.append(verbal)
        if self.voice and self.voice != "active":
            parts.append(self.voice)
        if self.polarity == "negative":
            parts.append("negative")
        return " · ".join(parts)


def _lemma_parts(row: MorphRow | None) -> list[str]:
    return row.lemma.split("+") if row is not None else []


def _notes(row: MorphRow | None) -> set[str]:
    return {f.strip() for f in row.note.split(",")} if row is not None else set()


def _host(pos: Pos, dep_idx: dict[Pos, DepRow]) -> Pos:
    """The clause's lexical head: the predicate itself, or the nominal a `cop` predicate serves."""
    row = dep_idx.get(pos)
    if row is not None and row.deprel == "cop" and (row.head_line, row.head_token) in dep_idx:
        return (row.head_line, row.head_token)
    return pos


def _is_past_participle(row: MorphRow | None) -> bool:
    return row is not None and row.mood == "participle" and row.tense == "past"


def proposition(
    pred: SkelTuple | Pos,
    dep_idx: dict[Pos, DepRow],
    children_idx: dict[Pos, list[DepRow]],
    morph_idx: dict[Pos, MorphRow],
    case_idx: dict[Pos, str] | None = None,
) -> Proposition:
    """Derive the propositional attributes of the predicate at `pred` (a tuple or a position)."""
    pos: Pos = (pred.line, pred.token) if isinstance(pred, SkelTuple) else pred
    case_idx = case_idx or {}
    host = _host(pos, dep_idx)
    kids = list(children_idx.get(host, ()))
    if host != pos:
        kids += children_idx.get(pos, ())

    # --- verbal chain: auxiliaries / copula, plus the lexical head when it is a verb -------
    chain_rows = [c for c in kids if c.deprel in _CHAIN_DEPRELS]
    chain: list[tuple[Pos, str, MorphRow | None]] = [
        ((c.line, c.token), c.deprel, morph_idx.get((c.line, c.token))) for c in chain_rows
    ]
    host_morph = morph_idx.get(host)
    if host_morph is not None and "verb" in host_morph.pos.split("+"):
        chain.append((host, "head", host_morph))
    chain.sort(key=lambda e: e[0])
    for (cp, _, _) in list(chain):  # adverbs etc. hung on an auxiliary still belong to the clause
        if cp != host:
            kids += children_idx.get(cp, ())

    mood = tense = modal = voice = ""
    perfect = False
    verbal = [e for e in chain if e[2] is not None and "verb" in e[2].pos.split("+")]
    if verbal:
        finite = [e for e in verbal if e[2].mood in FINITE_MOODS]
        if finite:
            carrier = finite[0][2]
        else:
            rest = [e for e in verbal if not _is_past_participle(e[2])]
            carrier = (rest or verbal)[0][2]
        perfect = any(
            dr == "aux" and m is not None and m.lemma in _PERFECT_AUXILIARIES
            for (_, dr, m) in chain
        ) and any(_is_past_participle(m) for (_, _, m) in chain)
        mood = carrier.mood
        simple, perfect_label = _TENSE_LABELS.get((carrier.mood, carrier.tense), (carrier.tense, ""))
        tense = perfect_label if perfect and perfect_label else simple
        modal = next((m.lemma for (_, dr, m) in chain
                      if dr == "aux" and m is not None and m.lemma in MODAL_LEMMAS), "")
        voice = _voice(host, pos, chain, kids, morph_idx, case_idx)

    negators = _negators(kids, children_idx, morph_idx)

    # --- link to the governing clause ------------------------------------------------------
    row = dep_idx.get(host)
    relation = ""
    governor: Pos | None = None
    markers: tuple[Marker, ...] = ()
    if row is not None and row.deprel != "root" and (row.head_line, row.head_token) != (0, 0):
        relation = row.deprel
        governor = (row.head_line, row.head_token)
        marker_deprels = {"mark", "cc"} if relation == "conj" else {"mark"}
        markers = tuple(
            Marker(c.line, c.token, c.word, (morph_idx.get((c.line, c.token)) or MorphRow("")).lemma)
            for c in sorted(kids, key=lambda c: (c.line, c.token))
            if c.deprel in marker_deprels
        )

    return Proposition(
        mood=mood, tense=tense, perfect=perfect, modal=modal, voice=voice,
        polarity="negative" if negators else "affirmative", negators=negators,
        relation=relation, governor=governor, markers=markers,
    )


def _voice(
    host: Pos,
    pos: Pos,
    chain: list[tuple[Pos, str, MorphRow | None]],
    kids: list[DepRow],
    morph_idx: dict[Pos, MorphRow],
    case_idx: dict[Pos, str],
) -> str:
    if any(dr == "aux:pass" for (_, dr, _) in chain) or any(c.deprel == "expl:pass" for c in kids):
        return "passive"
    heads = [morph_idx.get(host)] + ([morph_idx.get(pos)] if pos != host else [])
    for m in heads:
        if m is not None and "si" in _lemma_parts(m)[1:] and "passive" in _notes(m):
            return "passive"
    if any(c.deprel == "expl:impers" for c in kids):
        return "impersonal"
    for c in kids:
        m = morph_idx.get((c.line, c.token))
        if c.deprel.startswith("expl") and "si" in _lemma_parts(m) and "impersonal" in _notes(m):
            return "impersonal"
    for m in heads:
        if m is not None and "si" in _lemma_parts(m)[1:] and "impersonal" in _notes(m):
            return "impersonal"
    for c in kids:
        m = morph_idx.get((c.line, c.token))
        if m is not None and "pronoun" in m.pos and "reflexive" in case_idx.get((c.line, c.token), "").split("+"):
            return "reflexive"
    for p in {host, pos}:
        m = morph_idx.get(p)
        if m is not None and "verb" in m.pos and "reflexive" in case_idx.get(p, "").split("+"):
            return "reflexive"
    return "active"


def _negators(
    kids: list[DepRow],
    children_idx: dict[Pos, list[DepRow]],
    morph_idx: dict[Pos, MorphRow],
) -> tuple[Pos, ...]:
    found: set[Pos] = set()
    for c in kids:
        p = (c.line, c.token)
        parts = _lemma_parts(morph_idx.get(p))
        if "non" in parts:
            found.add(p)
        elif parts == ["né"] and c.deprel in ("cc", "advmod"):
            found.add(p)
        elif c.deprel in _QUANTIFIER_SLOTS:
            if parts and parts[0] in _NEGATIVE_QUANTIFIERS:
                found.add(p)
            else:
                for d in children_idx.get(p, ()):
                    dp = (d.line, d.token)
                    if d.deprel == "det" and _lemma_parts(morph_idx.get(dp))[:1] and \
                            _lemma_parts(morph_idx.get(dp))[0] in _NEGATIVE_QUANTIFIERS:
                        found.add(dp)
    return tuple(sorted(found))

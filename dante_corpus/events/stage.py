"""Who is somebody, and what a speaker points at: the index of a canto with what presence and graph ask of it."""
from __future__ import annotations

from functools import cached_property

import dante_corpus as dc

from ..coref.index import CantoIndex
from ..coref.tables import noun_kinds

Pos = tuple[int, int]

# Words that show a thing to the listener, and verbs that tell them to look at it.
POINTING_LEMMAS = frozenset({"questo", "esto", "cotesto", "costui", "costei", "costoro", "ecco"})
LOOKING_LEMMAS = frozenset({"vedere", "guardare", "mirare"})
THAT_LEMMAS = frozenset({"quello", "quegli", "colui", "colei", "coloro"})
HERE_LEMMAS = frozenset({"qui", "quici", "qua", "quaentro"})
NAMING_LEMMAS = frozenset({"essere", "chiamare"})
_ACTING = frozenset({"PERSON", "DEITY", "GROUP", "CREATURE"})


class Stage(CantoIndex):
    def __init__(self, canticle: str, number: int, canto: dc.Canto | None = None):
        super().__init__(canticle, number, canto)
        self.entity_head_at: dict[tuple[int, int], tuple[int, int]] = {
            (m.start_line, m.start_token): pos for pos, m in self.entity_head_ref.items()
        }

    @cached_property
    def category(self) -> dict[str, str]:
        """Canonical name -> category of the entity."""
        return {m.canonical: m.category for m in self.entities}

    def acts(self, figure: dc.Figure) -> bool:
        """Whether the figure is somebody, not a place or a thing."""
        if figure.id in ("narrator", "travellers") or figure.speaks or figure.addressed:
            return True
        if figure.name:
            return self.category.get(figure.name, "PERSON") in _ACTING
        return any(noun_kinds().get(self.morph_idx[m.pos].lemma.split("+")[0]) in ("person", "creature")
                   for m in figure.mentions)

    def is_pointed_at(self, pos: Pos) -> bool:
        """Whether the words at `pos` single out something in view: shown with *questo* / *cotesto* / *costui* / *ecco*, named
        by "that one is ...", or the object of a present-tense "see!" / "look!" ("Vedi la bestia per cu' io mi volsi").
        *Costui* for someone already spoken of does not point (*Par.* 6:79)."""
        pos = self.entity_head_at.get(pos, pos)
        lemma = self._lemma
        first = pos
        while self.dep_idx[first].deprel == "conj" and (self.dep_idx[first].head_line, self.dep_idx[first].head_token) in self.dep_idx:
            first = self.dep_idx[first].head_line, self.dep_idx[first].head_token
        if first != pos and self.dep_idx[first].deprel == "obj" and self._tells_to_look(         # *Vedi Parìs, Tristano*
                (self.dep_idx[first].head_line, self.dep_idx[first].head_token)):
            return True
        this_one = lemma(pos) in POINTING_LEMMAS or any(
            lemma((k.line, k.token)) in POINTING_LEMMAS for k in self.kids_idx.get(pos, ()))
        if this_one and not self._named_before(pos):
            return True
        for kid in self.kids_idx.get(pos, ()):
            word = lemma((kid.line, kid.token))
            if word == "quello" and kid.deprel.startswith("nsubj"):
                return True
            if kid.deprel == "acl:relcl" and self._tells_to_look((kid.line, kid.token)):     # *tutti li altri che tu vedi qui*
                return True
        dep = self.dep_idx[pos]
        head = (dep.head_line, dep.head_token)
        if head not in self.morph_idx:
            return False
        if lemma(head) == "ecco":
            return True
        return dep.deprel.split(":")[0] in ("obj", "obl") and self._tells_to_look(head)

    def _tells_to_look(self, pos: Pos) -> bool:
        verb = self.morph_idx[pos]
        return (self._lemma(pos) in LOOKING_LEMMAS and verb.person == "2" and verb.tense == "present"
                and verb.mood in ("indicative", "imperative"))

    def _lemma(self, pos: Pos) -> str:
        return self.morph_idx[pos].lemma.split("+")[0]

    def _named_before(self, pos: Pos) -> bool:
        """Whether the figure at `pos` was spoken of before: in the same quote, or in any if it is nowhere but in talk."""
        figure = next((f for f in self.canto.figures() if any(m.pos == pos for m in f.mentions)), None)
        if figure is None:
            return False
        quote = {m.pos: self.canto.enclosing_quote(m.pos) for m in figure.mentions}
        met = bool(figure.speaks) or None in quote.values()
        return any(p < pos and q is not None and (q == quote[pos] or not met) for p, q in quote.items())

    @cached_property
    def in_view(self) -> frozenset[Pos]:
        """The words by which a speaker names or places what the listener sees: both sides of *quell' altro ... è Opizzo da
        Esti*, *Colui che ... Rodolfo ... fu*, and the subjects of *Ugo ... è qui*, each with what *e* joins to it."""
        found: set[Pos] = set()
        for pos in self.dep_idx:
            if self.canto.enclosing_quote(pos) is None:
                continue
            kids = self.kids_idx.get(pos, ())
            subjects = [(k.line, k.token) for k in kids if k.deprel.startswith("nsubj")]
            lemmas = {(k.deprel.split(":")[0], self._lemma((k.line, k.token))) for k in kids}
            if any(("det", w) in lemmas for w in ("quale", "che")):         # *ma qual Gherardo è quel che ...*
                continue
            tenses = {self.morph_idx[p].tense for p in [pos, *((k.line, k.token) for k in kids if k.deprel in ("cop", "aux"))]}
            dep = self.dep_idx[pos]                                         # *Forse tu credi che qui sia ...*
            supposed = dep.deprel in ("ccomp", "advcl") and (
                self.canto.enclosing_quote((dep.head_line, dep.head_token)) == self.canto.enclosing_quote(pos))
            here = any(("advmod", w) in lemmas for w in HERE_LEMMAS) or any(       # *La divina giustizia di qua punge*
                k.deprel == "nmod" and self._lemma((k.line, k.token)) in HERE_LEMMAS for s in subjects for k in self.kids_idx.get(s, ()))
            if here and tenses <= {"present", ""} and not supposed:
                found.update(p for s in subjects for p in self._joined(s))
                found.update(q for v in self._joined(pos) for k in self.kids_idx.get(v, ())             # *punge quell' Attila*
                             if k.deprel in ("obj", "iobj") for q in self._joined((k.line, k.token)))
            verb = self.morph_idx[pos]
            if verb.mood == "subjunctive" and verb.tense == "present" and verb.person == "3" and dep.deprel in ("root", "conj", "parataxis"):
                found.update(p for s in subjects for p in self._joined(s) if self._is_creature(p))    # *Libicocco vegn' oltre*
            present = [p for p in [pos, *((k.line, k.token) for k in kids if k.deprel == "cop")]
                       if self._lemma(p) == "essere" and self.morph_idx[p].tense == "present" and self.morph_idx[p].person == "3"
                       and self.morph_idx[p].mood == "indicative"]
            if present and not supposed and pos in self.entity_head_ref and all(self.morph_idx[s].pos == "pronoun" for s in subjects):
                found.update([pos, *subjects])                              # *Ell' è Semiramìs*
            if present == [pos] and not supposed and not any(
                    k.deprel in ("xcomp", "obl", "acl") or self._lemma((k.line, k.token)) in ("ove", "dove") for k in kids):
                found.update(p for s in subjects if s > pos and s in self.entity_head_ref for p in self._joined(s))              # *poi è Cleopatràs*
            named = [pos, *((k.line, k.token) for k in kids if k.deprel.split(":")[0] in ("obj", "xcomp", "nsubj"))]
            if any(map(self._is_that_one, [*subjects, *named])) and (
                    any(k.deprel == "cop" for k in kids) or self._lemma(pos) in NAMING_LEMMAS):
                names = [p for p in named if p in self.entity_head_ref]
                if names:
                    found.update([*names, *subjects])
        return frozenset(found)

    def _is_creature(self, pos: Pos) -> bool:
        return pos in self.entity_head_ref and self.entity_head_ref[pos].category == "CREATURE"

    def _joined(self, pos: Pos) -> list[Pos]:
        return [pos, *(p for k in self.kids_idx.get(pos, ()) if k.deprel == "conj" for p in self._joined((k.line, k.token)))]

    def _is_that_one(self, pos: Pos) -> bool:
        words = [pos, *((k.line, k.token) for k in self.kids_idx.get(pos, ()) if k.deprel.startswith("det"))]
        return any(self._lemma(p) in THAT_LEMMAS for p in words) or self._lemma(pos) == "altro"

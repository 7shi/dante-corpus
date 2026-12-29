"""One canto of the corpus, indexed by position for the coreference layer.

`CantoIndex` lists what refers to something (pronouns, unexpressed subjects, the parties of quotes, adverbs of place)
and what syntax alone fixes about it: the narrator's *io*, a pronoun that heads a named entity,
and impersonal verbs. It calls no model.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from typing import Iterable

import dante_corpus as dc
from dante_corpus import case as dc_case
from dante_corpus import dep as dc_dep
from dante_corpus import glossary as dc_glossary
from dante_corpus import quotes as dc_quotes
from dante_corpus import skel as dc_skel

# Propositional, negative, interrogative ("what?"), quantifier, and Latin relative pronoun
# lemmas that never name a person/creature/place referent.
NON_REF_PRONOUN_LEMMAS = frozenset({
    "ciò", "nulla", "niente", "nullo", "nessuno",
    "che", "quanto", "quantunque", "tanto",
    "qui", "quis",
})


# Adverbs that stand for a place. Not the way from one (*quinci*, *quindi*, *indi*), nor *ci* and *vi*.
PLACE_LEMMAS = frozenset({
    "là", "colà", "qui", "quici", "quivi", "qua", "lì", "ivi", "costà", "costì",
})
_CORRELATIVES = frozenset({"là", "colà", "quivi"})
_WHERE = frozenset({"dove", "ove", "onde"})

# Pre-resolved "referent" of a verb that has no referential subject.
NON_PERSON_REF = "(non-person)"

# With a complement clause and no predicate nominal, these have only that clause as subject:
# "parea che l'aere ne tremesse", "convien che tu goda", "se non fosse che ...".
IMPERSONAL_LEMMAS = frozenset({
    "parere", "convenire", "avvenire", "addivenire", "contingere", "essere",
})


def is_impersonal(lemma: str, features: str, arg_roles: Iterable[str], markers: Iterable[str]) -> bool:
    """Whether an implicit 3sg subject is a clause (or nothing at all) rather than a referent."""
    if features != "3 sg." or lemma not in IMPERSONAL_LEMMAS:
        return False
    roles = set(arg_roles)
    if "ccomp" in roles and "attr" not in roles:
        return True
    # The set phrase `quando che sia` ("some day").
    return lemma == "essere" and {"quando", "che"} <= set(markers) and "attr" not in roles


def _quote_party(quote_id: str | None, features: str) -> str | None:
    """`speaker` / `addressee` for a 1st / 2nd person singular inside a quote, else None."""
    if quote_id is None:
        return None
    return {"1 sg.": "speaker", "2 sg.": "addressee"}.get(features)


@dataclass(frozen=True)
class CaseSlotItem:
    coord: tuple[int, int, int]   # (line, token, slot_idx)
    word: str
    lemma: str
    pos: str
    case: str
    person: str
    number: str
    gender: str
    enclosing_quote_id: str | None
    pre_ref: str | None = None    # deterministic referent when code already fixes it

    @property
    def quote_party(self) -> str | None:
        """The `speech` field of the enclosing quote that names this slot's referent, if any."""
        return None if self.pre_ref else _quote_party(
            self.enclosing_quote_id, f"{self.person} {self.number}"
        )


@dataclass(frozen=True)
class ProDropItem:
    coord: tuple[int, int]        # (line, token) of predicate with implicit finite subject
    word: str
    lemma: str
    features: str                 # e.g. "1 sg.", "3 sg."
    enclosing_quote_id: str | None
    pre_ref: str | None = None

    @property
    def quote_party(self) -> str | None:
        return None if self.pre_ref else _quote_party(self.enclosing_quote_id, self.features)


@dataclass(frozen=True)
class QuoteContext:
    span: dc.QuoteSpan
    depth: int
    frame: dc.QuoteFrame
    parent_quote_id: str | None
    resumes_quote_id: str | None  # earlier sibling quote continued after an interrupting inquit


@dataclass(frozen=True)
class SkelTerm:
    """One cited token of a predicate argument, with the widest NP it heads."""
    line: int
    token: int
    word: str
    np_text: str | None = None    # widest NP span text when it says more than `word`


@dataclass(frozen=True)
class SkelArgItem:
    role: str
    head: SkelTerm                # `(0, 0)` for an implicit argument
    antecedent: SkelTerm | None = None      # noun a relative-pronoun argument stands for
    conjuncts: tuple[SkelTerm, ...] = ()    # other members of the coordination `head` heads

    @property
    def is_implicit(self) -> bool:
        return (self.head.line, self.head.token) == (0, 0)


@dataclass(frozen=True)
class SkelItem:
    coord: tuple[int, int]        # (line, token)
    word: str
    lemma: str
    verb_classes: tuple[str, ...]
    voice: str
    mood: str
    tense: str
    negated: bool
    markers: tuple[str, ...]
    args: tuple[SkelArgItem, ...]
    enclosing_quote_id: str | None
    has_simile_cue: bool


class CantoIndex:
    """The indexes of one canto that rules, questions and checks share."""

    def __init__(self, canticle: str, number: int, canto: dc.Canto | None = None):
        """`canto` stands for annotations other than the accepted ones."""
        self.canticle = canticle
        self.number = number
        self.canto = dc.canto(canticle, number) if canto is None else canto

        self.morph = self.canto.morph()
        self.morph_idx = dc_skel.morph_index(self.morph)
        self.dep = self.canto.dep()
        self.dep_idx = dc_dep.index(self.dep)
        self.kids_idx = dc_skel.children_index(self.dep)
        self.case = self.canto.case()
        self.case_idx = dc_case.case_index(self.case)
        self.case_slots = self.canto.case_slots()
        self.widest_np_by_head = dc_skel.np_head_index(self.canto.np())
        self.skel_tuples = self.canto.skel()
        self.skel_by_pos = {(sk.line, sk.token): sk for sk in self.skel_tuples}
        self.relative_antecedent: dict[tuple[int, int], tuple[int, int]] = {
            (sl.line, sl.token): sl.antecedent
            for sl in self.case_slots
            if sl.is_relative and sl.antecedent is not None
        }
        self.entities = self.canto.entities()
        self.glossary = self.canto.glossary()
        # Foreign words that are the speaker's own are read like Italian; a quotation is not.
        self.own_foreign = {(g.line, t) for g in self.glossary.foreign() if g.use == "own"
                            for t in range(g.start_token, g.end_token + 1)}

        # Entity mentions by the syntactic head of their span, where they name what the head means.
        self.entity_head_ref: dict[tuple[int, int], dc.EntityMention] = {
            pos: e for pos, e in dc_skel.entity_head_index(self.entities, self.dep).items()
            if not self._is_one_of_a_people(e, pos)}

        # Quotes, the quote around each, and the one it resumes.
        flat = list(dc_quotes.walk_quotes(self.canto.quotes()))
        parent_map: dict[str, str | None] = {}
        for sp, _ in flat:
            parent_map.setdefault(sp.quote_id, None)
            for ch in sp.children:
                parent_map[ch.quote_id] = sp.quote_id

        span_order = {sp.quote_id: idx for idx, (sp, _) in enumerate(flat)}

        self.quote_contexts: tuple[QuoteContext, ...] = tuple(
            self._build_quote_context(sp, depth, parent_map, span_order)
            for sp, depth in flat
        )
        self.quote_by_id = {qc.span.quote_id: qc for qc in self.quote_contexts}

        # Pronouns that refer to something, and unexpressed subjects of finite verbs.
        self.case_item_by_coord: dict[tuple[int, int, int], CaseSlotItem] = {}
        self.case_items_at_pos: dict[tuple[int, int], list[CaseSlotItem]] = {}
        for slot in self.case_slots:
            if not self._is_referential_case_slot(slot):
                continue
            pos = (slot.line, slot.token)
            enc = self.canto.enclosing_quote(pos)
            enc_id = enc.quote_id if enc is not None else None
            pre_ref: str | None = None
            if enc_id is None and slot.person == "1" and slot.number == "sg.":
                pre_ref = "Dante"
            elif "+" not in slot.pos and pos in self.entity_head_ref:
                pre_ref = self.entity_head_ref[pos].canonical
            item = CaseSlotItem(
                coord=(slot.line, slot.token, slot.slot_idx),
                word=slot.word,
                lemma=slot.lemma,
                pos=slot.pos,
                case=slot.case,
                person=slot.person,
                number=slot.number,
                gender=slot.gender,
                enclosing_quote_id=enc_id,
                pre_ref=pre_ref,
            )
            self.case_item_by_coord[item.coord] = item
            self.case_items_at_pos.setdefault(pos, []).append(item)

        # Adverbs of place, and whether the next words say which place (*là dove 'l sol tace*).
        self.place_adverbs: dict[tuple[int, int], bool] = {
            pos: row.lemma in _CORRELATIVES and self._where_follows(pos)
            for pos, row in self.morph_idx.items()
            if row.pos == "adverb" and row.lemma in PLACE_LEMMAS}

        self.pro_drop_by_coord: dict[tuple[int, int], ProDropItem] = {}
        for sk in self.skel_tuples:
            pos = (sk.line, sk.token)
            mr = self.morph_idx[pos]
            if self._is_unread(pos):
                continue
            kind = dc_skel.implicit_subject_kind(
                sk, self.dep_idx, self.kids_idx, self.morph_idx, self.case_idx
            )
            if kind != "finite_pro_drop":
                continue
            feats = dc_skel.pro_drop_features(sk, self.morph_idx, self.kids_idx)
            enc = self.canto.enclosing_quote(pos)
            enc_id = enc.quote_id if enc is not None else None
            pre_ref = "Dante" if (enc_id is None and feats == "1 sg.") else None
            v_lemma = self._verb_lemma(mr)
            if pre_ref is None:
                prop = dc_skel.proposition(
                    sk, self.dep_idx, self.kids_idx, self.morph_idx, self.case_idx
                )
                if is_impersonal(
                    v_lemma, feats, (a.role for a in sk.args), (m.lemma for m in prop.markers)
                ):
                    pre_ref = NON_PERSON_REF
            item = ProDropItem(
                coord=pos,
                word=sk.word,
                lemma=v_lemma,
                features=feats,
                enclosing_quote_id=enc_id,
                pre_ref=pre_ref,
            )
            self.pro_drop_by_coord[pos] = item

        # Predicates, and those that cite each token as an argument.
        self.skel_items: tuple[SkelItem, ...] = tuple(
            self._build_skel_item(sk) for sk in self.skel_tuples
        )
        self.skel_item_by_pos = {it.coord: it for it in self.skel_items}
        self.skel_uses: dict[tuple[int, int], list[tuple[str, SkelItem]]] = {}
        for it in self.skel_items:
            for arg in it.args:
                if arg.is_implicit:
                    continue
                for term in (arg.head, *arg.conjuncts):
                    self.skel_uses.setdefault((term.line, term.token), []).append((arg.role, it))

    @cached_property
    def clause_subjects(self) -> tuple[tuple[int, int], ...]:
        """Infinitives and gerunds that are predicates and whose subject the grammar does not give. The rows of these are
        optional so far."""
        found = []
        for sk in self.skel_tuples:
            pos = sk.line, sk.token
            subjects = [(a.line, a.token) for a in sk.args if a.role == "subj"]
            if self._is_unread(pos) or pos in self.pro_drop_by_coord or any(p != (0, 0) for p in subjects):
                continue
            item = self.skel_item_by_pos[pos]
            if item.mood in ("infinitive", "gerund") and (not subjects or dc_skel.implicit_subject_kind(
                    sk, self.dep_idx, self.kids_idx, self.morph_idx, self.case_idx) == "nonfinite"):
                found.append(pos)
        return tuple(sorted(found))

    def _where_follows(self, pos: tuple[int, int]) -> bool:
        line, token = pos
        verse = self.canto.line(line)
        after = line, token + 1
        between = verse.text[verse.token_spans[token - 1][2]:]
        if after in self.morph_idx:
            between = verse.text[verse.token_spans[token - 1][2]:verse.token_spans[token][1]]
        else:
            after = line + 1, 1
        return after in self.morph_idx and self.morph_idx[after].lemma in _WHERE and not set(between) & set(".;:!?")

    def _is_one_of_a_people(self, entity: dc.EntityMention, head: tuple[int, int]) -> bool:
        """*O Tosco* is a Tuscan. The entity names his people, and he is not that people."""
        row = self.morph_idx[head]
        return (entity.category == "GROUP" and entity.mention_type == "demonym"
                and row.number == "sg." and row.lemma != "gente")

    def _is_referential_case_slot(self, slot: dc.CaseSlot) -> bool:
        if slot.is_relative or slot.is_pleonastic or slot.is_adverbial:
            return False
        if slot.lemma in NON_REF_PRONOUN_LEMMAS:
            return False
        return not self._is_unread((slot.line, slot.token))

    def _is_unread(self, pos: tuple[int, int]) -> bool:
        """A foreign word of a quotation or of no language: its *I* is nobody of the canto."""
        return dc_glossary.is_foreign(self.morph_idx[pos]) and pos not in self.own_foreign

    def _verb_lemma(self, mr: dc.MorphRow) -> str:
        for lm, pos in dc_glossary.content_lemmas(mr):
            if pos == "verb":
                return lm
        return mr.lemma.split("+")[0]

    def _build_quote_context(
        self,
        sp: dc.QuoteSpan,
        depth: int,
        parent_map: dict[str, str | None],
        span_order: dict[str, int],
    ) -> QuoteContext:
        frame = self.canto.quote_frame(sp)
        parent_id = parent_map.get(sp.quote_id)
        resumes: str | None = None
        if not frame.verbal_inquits and not frame.elliptical_speakers:
            own = self.canto.quote_tokens(sp, own=True)
            candidates: list[str] = []
            for pos in own:
                head = (self.dep_idx[pos].head_line, self.dep_idx[pos].head_token)
                target = self.canto.enclosing_quote(head) if head in self.dep_idx else None
                target_qid = target.quote_id if target is not None else None
                if (
                    target_qid
                    and target_qid != sp.quote_id
                    and parent_map.get(target_qid) == parent_id
                    and span_order[target_qid] < span_order[sp.quote_id]
                ):
                    candidates.append(target_qid)
            if candidates:
                resumes = max(set(candidates), key=lambda qid: span_order[qid])
        return QuoteContext(
            span=sp,
            depth=depth,
            frame=frame,
            parent_quote_id=parent_id,
            resumes_quote_id=resumes,
        )

    def term(self, pos: tuple[int, int]) -> SkelTerm:
        word = self.morph_idx[pos].word
        np = self.widest_np_by_head.get(pos)
        np_text = np.text if np is not None and np.text != word else None
        return SkelTerm(pos[0], pos[1], word, np_text)

    def _build_skel_arg(self, arg: dc_skel.SkelArg, pred: tuple[int, int]) -> SkelArgItem:
        pos = (arg.line, arg.token)
        if pos == (0, 0):
            return SkelArgItem(arg.role, SkelTerm(0, 0, "(implicit)"))
        if pos == pred:
            # A clitic fused into the predicate itself: the token's NP / `conj` are the verb's.
            return SkelArgItem(arg.role, SkelTerm(pos[0], pos[1], self.morph_idx[pos].word))
        ante = self.relative_antecedent.get(pos)
        return SkelArgItem(
            role=arg.role,
            head=self.term(pos),
            antecedent=self.term(ante) if ante is not None else None,
            conjuncts=tuple(
                self.term(p)
                for p in dc_skel.arg_conjuncts(arg, self.kids_idx, self.morph_idx, pred)
            ),
        )

    def _build_skel_item(self, sk: dc.SkelTuple) -> SkelItem:
        pos = (sk.line, sk.token)
        v_lemma = self._verb_lemma(self.morph_idx[pos])
        vcs = tuple(dict.fromkeys(
            vc
            for senses in self.glossary.token_senses(*pos)
            for sn in senses
            if (sn.lemma, sn.pos) == (v_lemma, "verb")
            for vc in sn.verb_classes
        ))
        prop = dc_skel.proposition(sk, self.dep_idx, self.kids_idx, self.morph_idx, self.case_idx)
        enc = self.canto.enclosing_quote(pos)
        marker_lemmas = tuple(m.lemma for m in prop.markers)
        has_simile = any(a.role in ("obl:come", "obl:quale") for a in sk.args) or any(
            m in ("come", "quale", "sì come") for m in marker_lemmas
        )
        return SkelItem(
            coord=pos,
            word=sk.word,
            lemma=v_lemma,
            verb_classes=vcs,
            voice=prop.voice,
            mood=prop.mood,
            tense=prop.tense,
            negated=(prop.polarity == "negative"),
            markers=marker_lemmas,
            args=tuple(self._build_skel_arg(a, pos) for a in sk.args),
            enclosing_quote_id=enc.quote_id if enc is not None else None,
            has_simile_cue=has_simile,
        )

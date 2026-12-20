"""Layer 4 of the grammatical stack: dependency / grammatical role.

An LLM proposes, per *parse unit* (a sentence, or a sentence fragment for long sentences — see
`sentence_groups`), a Markdown table naming a Universal-Dependencies relation (`deprel`) and a
head token for every alpha token in the unit. Unlike Layers 2-3, which align free-text model
output to source substrings, this layer gives the model an authoritative *numbered* token list
(`line.token`) up front and has it cite indices back — a dependency row names two positions, and
free-text matching two words per row (against a source full of repeated `che`/`e`) would be far
more ambiguous than Layer 2/3's single-word alignment. `Word`/`Head Word` table cells are kept
only as build-time verification anchors; they are not stored in the frozen artifact.

Attachment may cross line boundaries (PLAN.md) — a subject on one line, its predicate on the
next — which is what rejoins Layer-3's single-line noun phrases across enjambment: an NP's
clause function is *derived* at serve time as the deprel of the Layer-4 row at
`(span.line, span.head)` (see `np_role`), not stored.

Relative-pronoun antecedents are likewise not stored: UD encodes them structurally (a relative
clause's verb attaches to its antecedent noun via `acl:relcl`; the pronoun gets its own role
inside the clause), so PLAN.md's "antecedent resolves to an in-scope NP" check becomes the soft
check that every `acl:relcl` head is a nominal Layer-2 POS — or carries the `RELCL_HEAD` flag in
its Layer-2 `note` (mirroring `np.py`'s `NO_NP`/`CONT_NEXT` convention), a hand-verified exemption
for archaic substantivized adjectives/numerals/participles/adverbs (`quel`, `altri`, `due`,
`eletti`, `là dove`, …) that function as the antecedent despite a non-nominal part of speech (see
docs/history/dep/CORRECTIONS.md).

Like `dante_corpus/np.py`, this stays free of `api` (which imports it) and depends only on
`tokenizer`/`_paths`/`morph` (the generic Markdown-table parser is reused from `morph`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ._paths import DEP_DIR
from .morph import NON_FINITE_MOODS, MorphRow, Violation, read_table, strip_word_punct
from .tokenizer import has_alpha, tokenize

# --- Table columns -----------------------------------------------------------------

# The model emits `| Line | Token | Word | Deprel | Head Line | Head Token | Head Word |`.
# `line`/`token` are the authoritative indices the model must cite; `word` and `head word` are
# verification anchors only (checked at build time, never stored).
_HEADER_ALIASES = {
    "line": "line",
    "token": "token",
    "word": "word",
    "deprel": "deprel",
    "relation": "deprel",
    "head line": "head_line",
    "head token": "head_token",
    "head word": "head_word",
}


def canon_header(header: str) -> str | None:
    return _HEADER_ALIASES.get(header.strip().lower())


# Frozen vocabulary, a hard check (`vocab`) since the freeze (UD v2 universal relations plus the subtypes used by Italian UD
# treebanks; measure-then-freeze — see docs/history/dep/README.md and PLAN.md). `punct`/`goeswith`/`clf`/
# `list`/`reparandum` are excluded: punctuation is never tokenized here. `dep` is kept as the
# generic escape hatch UD itself defines for a relation that resists closed-set classification.
# Keep legacy `attr` readable. New analyses use `xcomp` for secondary predicates
# and attach copulas to their predicates (patterns 47 and 49).
DEPRELS = frozenset({
    "acl", "acl:relcl", "advcl", "advmod", "amod", "appos", "attr",
    "aux", "aux:pass", "case", "cc", "ccomp", "compound", "conj", "cop",
    "csubj", "csubj:pass", "dep", "det", "det:poss", "det:predet",
    "discourse", "dislocated", "expl", "expl:impers", "expl:pass",
    "fixed", "flat", "flat:foreign", "flat:name", "iobj", "mark",
    "nmod", "nsubj", "nsubj:pass", "nummod", "obj", "obl", "obl:agent",
    "orphan", "parataxis", "root", "vocative", "xcomp",
})


def _note_flags(note: str) -> set[str]:
    """The machine-readable flags in a Layer-2 `note` cell (comma-separated, alongside free-text
    notes like `apocope`) — the convention `np.py`'s `NO_NP`/`CONT_NEXT` established."""
    return {f.strip() for f in note.split(",")}


def _is_nominal(pos: str, note: str = "") -> bool:
    p = pos.lower()
    if "noun" in p or "pronoun" in p:
        return True
    return "RELCL_HEAD" in _note_flags(note)


# Subject relations the agreement check applies to (`csubj` is excluded: a clausal subject has no
# person/number of its own).
_NSUBJ_DEPRELS = frozenset({"nsubj", "nsubj:pass"})

# Relative and interrogative pronouns take their person from the antecedent, not from their own
# Layer-2 row (which tags them 3rd by default), so their agreement with a finite head is not
# decidable from the two rows alone — see the agreement check in `validate_unit`. `qui` is the
# Latin relative of "Benedictus qui venis" (purgatorio 30:19), 2nd person from its addressee.
_ANTECEDENT_PERSON_LEMMAS = frozenset({"che", "chi", "cui", "quale", "qui"})

# Distributive pronouns: they resume a plural subject one member at a time, so a singular one
# under a plural verb is the construction working, not a disagreement — "vanno a vicenda
# ciascuna al giudizio" (inferno 5:14). A closed function-word list, like the set above.
#
# `ambedue`/`amendue` and the distributive `uno` join them with rule CR (2026-08-16), which is
# what first asks the *person* question of a 1st/2nd plural head: all three stand in for the
# whole of a "we" the verb already carries — "A seder ci **ponemmo** ivi **ambedui**"
# (purgatorio 4:52), "e **amendue** già **mostravam**" (12:11), "**uno** innanzi altro, ce
# n'**andavamo**" (26:1) — so their 3rd person is the quantifier's, not the subject's, exactly
# the notional reading this set already names for `ciascuno`.
#
# `tutto` joins them with rule CV (2026-08-16), the first time the person test reaches a
# *coordinated* quantifier: "là 've già **tutti e cinque sedavamo**" (purgatorio 9:12), "e **tutti
# eravamo** già vòlti" (27:85). "Tutti e cinque" names the whole of the "we" the verb carries, so
# its 3rd person is the quantifier's exactly as `ambedue`'s is, and neither member of the
# coordination is a 1st-person word the person test could find.
_DISTRIBUTIVE_LEMMAS = frozenset(
    {"ciascuno", "ognuno", "catuno", "ambedue", "amendue", "uno", "tutto"}
)

# Quantity determiners that make a plural noun a single measure — "non è molt' anni"
# (inferno 19:19). Numerals are recognized structurally instead, by their `nummod` edge.
_QUANTITY_LEMMAS = frozenset({"molto"})

# Rule CV: the walk limit for collecting a coordination's members (see `subject_agreement`).
_CONJ_MEMBER_LIMIT = 16

# Layer-2 `note` flags this layer reads, hand-verified per row (see docs/history/dep/CORRECTIONS.md and
# docs/history/morph/CORRECTIONS.md), following `np.py`'s `NO_NP`/`CONT_NEXT` convention:
#   AD_SENSUM — agreement is notional rather than grammatical at this token, in either direction
#               (a collective singular under a plural verb, a plural aggregate under a singular
#               one). Stating it as a rule would need a collective-noun lexicon, which PLAN.md's
#               *Neutrality audit* rules out, so each row is read and flagged individually.
#   FOREIGN   — the token is not Italian (Arnaut's Occitan, a Latin quotation, Nimrod's
#               gibberish), so no Italian agreement rule applies to it.
_AGREEMENT_EXEMPT_FLAGS = frozenset({"AD_SENSUM", "FOREIGN"})


# --- DepRow --------------------------------------------------------------------------


@dataclass(frozen=True)
class DepRow:
    line: int
    token: int  # 1-based alpha-token index within `line` (matches Line.tokens / MorphRow order)
    word: str
    deprel: str
    head_line: int  # 0 together with head_token == 0 marks the sentence root
    head_token: int

    def to_dict(self) -> dict[str, object]:
        return {
            "line": self.line,
            "token": self.token,
            "word": self.word,
            "deprel": self.deprel,
            "head_line": self.head_line,
            "head_token": self.head_token,
        }


# --- Sentence splitting (parse units) -----------------------------------------------

# A dependency tree needs every head resolvable within its parse unit, so lines are grouped by
# sentence rather than sliced into fixed-size chunks (contrast morph/np). Measured over all 100
# cantos: sentence length (line-final `.`/`!`/`?`) is mode 3/6 lines, 99.7% <= 12; the remaining
# long sentences are sub-split at line-final `;`/`:` (with those included the corpus max is 12).
MAX_UNIT_LINES = 12

_TERMINAL = (".", "!", "?")
_SOFT_BREAK = (";", ":")


def _ends_with(text: str, chars: tuple[str, ...]) -> bool:
    return bool(text) and text[-1] in chars


def _split_long(group: list[int], texts: dict[int, str], max_lines: int) -> list[list[int]]:
    """Sub-split a too-long sentence at line-final `;`/`:`, as large as possible per piece."""
    if len(group) <= max_lines:
        return [group]
    out: list[list[int]] = []
    start = 0
    n = len(group)
    while n - start > max_lines:
        limit = start + max_lines
        split_at = None
        for i in range(start, limit):
            if _ends_with(texts[group[i]], _SOFT_BREAK):
                split_at = i
        if split_at is None:  # no soft break in range: fall back to a hard split
            split_at = limit - 1
        out.append(group[start : split_at + 1])
        start = split_at + 1
    out.append(group[start:])
    return out


def sentence_groups(
    nos: list[int], texts: list[str], max_lines: int = MAX_UNIT_LINES
) -> list[list[int]]:
    """Group line numbers into dependency parse units.

    A unit ends at a line whose *final character* is `.`/`!`/`?` (sentence-final punctuation in
    this edition follows a closing guillemet, e.g. `elegge!».` ends in `.`; a line ending in a
    bare `»`/`'` is an embedded quote transition and does not break). The final group is always
    flushed at end of input, even without terminal punctuation. Units longer than `max_lines`
    are sub-split at line-final `;`/`:` (see `_split_long`).
    """
    groups: list[list[int]] = []
    current: list[int] = []
    for no, text in zip(nos, texts):
        current.append(no)
        if _ends_with(text, _TERMINAL):
            groups.append(current)
            current = []
    if current:
        groups.append(current)

    text_by_no = dict(zip(nos, texts))
    result: list[list[int]] = []
    for group in groups:
        result.extend(_split_long(group, text_by_no, max_lines))
    return result


_QUOTE_OPEN = "«“‘"
_QUOTE_CLOSE = "»”’"


def _quote_contexts(nos: list[int], texts: list[str]) -> dict[tuple[int, int], tuple[int, int]]:
    """(line, token) -> its quote context within the unit, as (depth, span).

    Depth is relative to the unit's first character (0), so it goes negative when the unit starts
    inside a quote and then leaves it; span counts the quotes opened at that depth, so narration
    on both sides of an embedded quote shares one context while two separate quotes do not.
    """
    depth = 0
    spans: dict[int, int] = {}
    out: dict[tuple[int, int], tuple[int, int]] = {}
    for no, text in zip(nos, texts):
        ti = 0
        for tok in tokenize(text):
            if has_alpha(tok):
                ti += 1
                out[(no, ti)] = (depth, spans.get(depth, 0))
                continue
            for ch in tok:
                if ch in _QUOTE_OPEN:
                    depth += 1
                    spans[depth] = spans.get(depth, 0) + 1
                elif ch in _QUOTE_CLOSE:
                    depth -= 1
    return out


# A verb in a nominal slot heads a clause: the clausal label for each (CORRECTIONS.md pattern 26).
_VERB_CLAUSE_LABEL = {"obj": "ccomp or xcomp", "obl": "advcl or xcomp", "nmod": "acl"}

# A verb as an appositive or as a predicate nominal heads a clause, as does an adnominal verb
# with an argument of its own (CORRECTIONS.md pattern 27).
_VERB_MODIFIER_LABEL = {"appos": "acl", "attr": "ccomp"}
_VERB_ARGUMENT_DEPRELS = frozenset({
    "nsubj", "nsubj:pass", "csubj", "csubj:pass", "obj", "iobj", "attr",
    "xcomp", "ccomp", "obl", "obl:agent",
})


def _nominal_participle(row: DepRow, morph: MorphRow, children: list[DepRow]) -> bool:
    """A participle can stand for an elided noun in a PP (Par. 20:105, d'i passuri)."""
    if row.deprel != "nmod" or morph.mood != "participle":
        return False
    labels = {child.deprel for child in children}
    return {"case", "det"} <= labels and not labels.intersection(
        _VERB_ARGUMENT_DEPRELS | {"aux", "aux:pass", "mark", "cop"}
    )


def _extra_roots_tolerated(roots: list[DepRow], nos: list[int], texts: list[str]) -> bool:
    """Whether several roots in one unit are each a sentence of their own across a quote edge.

    A unit is a run of whole lines, so a line holding the last sentence of a quote opened in an
    earlier unit and then narration (*Vedi Parìs, Tristano»; e più di mille / ombre mostrommi*)
    puts two independent sentences in one unit. Each may be a root provided every root sits in
    its own context, and each context is the one the unit starts in or one reached by closing it
    (depth <= 0, span 0 at depth 0). A quote opened *and* closed inside the unit has its inquit in
    the unit too, so a root there still counts as a missed `ccomp` (CORRECTIONS.md pattern 22).
    """
    ctx = _quote_contexts(nos, texts)
    seen: set[tuple[int, int]] = set()
    for row in roots:
        c = ctx.get((row.line, row.token))
        if c is None or c in seen or c[0] > 0 or (c[0] == 0 and c[1] != 0):
            return False
        seen.add(c)
    return True


# --- Parsing / resolution ------------------------------------------------------------


def _alpha_tokens(text: str) -> list[str]:
    return [t for t in tokenize(text) if has_alpha(t)]


def _words_match(word: str, token: str) -> bool:
    return word == token or strip_word_punct(word, token) is not None


def _parse_int(value: str | None) -> int | None:
    if not value:
        return None
    digits = "".join(ch for ch in value if ch.isdigit())
    return int(digits) if digits else None


def resolve_chunk(
    nos: list[int], texts: list[str], table_text: str
) -> tuple[dict[int, list[DepRow]], list[str]]:
    """Parse a dependency table and resolve it into `DepRow`s keyed by line number.

    Returns (rows-by-line, head-word mismatch descriptions). Raises `ValueError` if no table can
    be parsed at all (mirrors `np.align_chunk`). Unlike Layer 2/3, resolution is index lookup,
    not substring search: `line`/`token` are taken as authoritative, and the `Head Word` cell is
    only cross-checked against the token actually found at `(head_line, head_token)` — a
    disagreement means the model mis-cited an index, reported here as a build-time warning that
    the driver treats as a hard violation (index citations must be trustworthy)."""
    table = read_table(table_text)
    if table is None:
        raise ValueError("no parseable dependency table found")
    keys = [canon_header(h) for h in table[0]]
    token_lists = {no: _alpha_tokens(t) for no, t in zip(nos, texts)}

    result: dict[int, list[DepRow]] = {no: [] for no in nos}
    mismatches: list[str] = []
    for raw in table[2:]:  # skip header + separator
        cells = dict(zip(keys, raw))
        line = _parse_int(cells.get("line"))
        token = _parse_int(cells.get("token"))
        word = (cells.get("word") or "").strip()
        deprel = (cells.get("deprel") or "").strip()
        head_line = _parse_int(cells.get("head_line")) or 0
        head_token = _parse_int(cells.get("head_token")) or 0
        head_word = (cells.get("head_word") or "").strip()
        if line is None or token is None or not word or not deprel or line not in result:
            continue
        result[line].append(
            DepRow(line=line, token=token, word=word, deprel=deprel,
                   head_line=head_line, head_token=head_token)
        )
        if head_line and head_token:
            head_tokens = token_lists.get(head_line)
            if head_tokens is not None and 1 <= head_token <= len(head_tokens):
                expected = head_tokens[head_token - 1]
                if head_word and not _words_match(head_word, expected):
                    mismatches.append(
                        f"{line}.{token} cites head {head_line}.{head_token} as {head_word!r}, "
                        f"actual {expected!r}"
                    )

    for rows in result.values():
        rows.sort(key=lambda r: r.token)
    return result, mismatches


# --- Validation ------------------------------------------------------------------------


def validate_unit(
    nos: list[int],
    texts: list[str],
    rows_by_line: dict[int, list[DepRow]],
    morph_rows: dict[int, list[MorphRow]] | None = None,
) -> list[Violation]:
    """Check `rows_by_line` for one parse unit against its deterministic tokens.

    Hard checks (structural bar; kinds `count`/`word`/`head`/`cycle`/`root`/`vocab`): each line has
    exactly one row per token, in order; each row's word matches its token (elision spelling
    tolerated via `morph.strip_word_punct`, as Layer 3 does); every head cites an in-unit
    `(line, token)` or is the `(0, 0)` root sentinel, consistently with `deprel == "root"`; no
    token is its own head; the head chain from every token reaches a root with no cycle; the
    unit has at least one root; every `deprel` is in the frozen `DEPRELS` vocabulary. Soft
    checks (kind `tag`): more than one root in a unit (expected
    for `;`/`:`-sub-split long sentences, see `sentence_groups`), unless each root is its own
    sentence on its own side of a quote edge the unit starts inside (see
    `_extra_roots_tolerated`); an `acl:relcl` relation whose head token is not a nominal Layer-2 POS
    (only checked when `morph_rows` is supplied, the Layer 2-aware policy PLAN.md calls for
    resolving relative-pronoun antecedents structurally rather than storing them); a predicate
    carrying more than one `obj` child, which UD does not allow — coordinated objects attach the
    later conjuncts to the first with `conj`, and an object complement is `xcomp`, so a flattened
    pair is a mis-parse rather than a convention difference (the corpus already uses the UD shape
    everywhere else: 304 `conj` children of an `obj`); and an `nsubj`/`nsubj:pass` whose Layer-2
    person or number contradicts its finite head's (also Layer 2-aware — see
    `_subject_agreement_violations`); and a coordinator off its own conjunct (see
    `_coordinator_violations`); and a `case` after its head (Italian has prepositions only,
    CORRECTIONS.md pattern 18); and a `cc` or `case` cut off from its head (see
    `_cut_function_word_violations`); and a Layer-2 verb as `advmod` (a gerund or participle is a
    clause, `advcl`, CORRECTIONS.md pattern 24; Layer 2-aware); and a Layer-2 verb as `nsubj` or
    `nsubj:pass` (a verb heading a subject is a clausal subject, `csubj`, CORRECTIONS.md
    pattern 25; Layer 2-aware); and a Layer-2 verb as `obj`, `obl` or `nmod` (a verb heading a
    complement or modifier is a clause: `ccomp`/`xcomp`, `advcl`, `acl`, CORRECTIONS.md
    pattern 26; Layer 2-aware); and a Layer-2 verb as `appos` or `attr`, or as `amod` with a
    person or an argument of its own (an appositive or predicative clause is `acl`/`ccomp`, an
    adnominal verb with arguments `acl`, CORRECTIONS.md pattern 27; Layer 2-aware); and a
    preposition on an infinitive labelled against its article (`mark` on a bare infinitive,
    `case` on a substantivized one, `_infinitive_marker_violations`, CORRECTIONS.md pattern 31;
    Layer 2-aware); and a comparative *che*/*come* as `mark` on a compared phrase with no verb
    (`_comparative_marker_violations`, CORRECTIONS.md pattern 38; Layer 2-aware); and a
    nominal relation on a token carrying a `cop` (`_copular_clause_violations`, pattern 38); and
    an `nsubj` on an infinitive complement of a causative or perception verb (the causee is
    the matrix verb's `obj`/`iobj`, `_causee_subject_violations`, pattern 39; Layer 2-aware); and
    an `nsubj` on an infinitive `xcomp` of a modal or raising verb heading it (the subject is the
    finite verb's, `_raised_subject_violations`, pattern 40; Layer 2-aware); and a personal
    clitic as `expl` on a verb of seeming, pleasing or befitting (a dative experiencer is `iobj`,
    `_experiencer_dative_violations`, pattern 42; Layer 2-aware); and a modal (*potere*,
    *dovere*, *volere*, *solere*) heading a bare infinitive as `xcomp` (a modal is the
    infinitive's `aux`, `_modal_head_violations`, pattern 45; Layer 2-aware); and an adverb in a
    core argument slot other than a quantity, a pro-sentence or an elliptical *come*
    (`_adverb_argument_violations`, pattern 46; Layer 2-aware); and an `nsubj` on an infinitive
    outside `root`/`conj`/`csubj`/`advcl`/`parataxis` with no finite `aux`
    (`_infinitive_subject_violations`, pattern 46; Layer 2-aware); and an infinitive `xcomp` of
    an impersonal *convenire*/*bisognare* (`_impersonal_infinitive_violations`, pattern 46;
    Layer 2-aware); and an *essere* heading a nominal or adjectival predicate as `attr`/`xcomp`
    (the predicate heads and *essere* is its `cop`, `_copula_head_violations`, pattern 47;
    Layer 2-aware); and an `nmod` on an adjective that is not used as a nominal (a dependent of
    an adjective is `obl`, `_adjective_nmod_violations`, pattern 47; Layer 2-aware); and an
    `obl:agent` without a *da*/*per* `case` or off a passive participle (`_agent_violations`,
    pattern 47; Layer 2-aware). Pattern 48 checks quantity adverbs, simple participles
    and personal titles on nominal heads. Pattern 49 flags legacy attr labels and
    recognizes a determined participle heading a prepositional phrase under ellipsis.
    """
    violations: list[Violation] = []
    token_lists = {no: _alpha_tokens(t) for no, t in zip(nos, texts)}
    valid_positions = {(no, i + 1) for no in nos for i in range(len(token_lists[no]))}

    for no in nos:
        tokens = token_lists[no]
        rows = sorted(rows_by_line.get(no, []), key=lambda r: r.token)
        if [r.token for r in rows] != list(range(1, len(tokens) + 1)):
            violations.append(Violation(no, "count", f"{len(rows)} rows vs {len(tokens)} tokens"))
        for row in rows:
            if 1 <= row.token <= len(tokens):
                token = tokens[row.token - 1]
                if row.word != token and strip_word_punct(row.word, token) is None:
                    violations.append(Violation(no, "word", f"{row.word!r} != token {token!r}"))

    all_rows = [row for no in nos for row in rows_by_line.get(no, [])]
    index_map = {(row.line, row.token): row for row in all_rows}
    roots: list[DepRow] = []
    for row in all_rows:
        is_root_head = row.head_line == 0 and row.head_token == 0
        if is_root_head != (row.deprel == "root"):
            violations.append(
                Violation(row.line, "head",
                          f"token {row.token} head {row.head_line}.{row.head_token} "
                          f"inconsistent with deprel {row.deprel!r}")
            )
        if is_root_head:
            roots.append(row)
            continue
        if (row.head_line, row.head_token) not in valid_positions:
            violations.append(
                Violation(row.line, "head",
                          f"token {row.token} head {row.head_line}.{row.head_token} not in unit")
            )
        elif (row.head_line, row.head_token) == (row.line, row.token):
            violations.append(Violation(row.line, "head", f"token {row.token} is its own head"))

    for row in all_rows:
        seen: set[tuple[int, int]] = set()
        cur: DepRow | None = row
        while cur is not None and not (cur.head_line == 0 and cur.head_token == 0):
            key = (cur.line, cur.token)
            if key in seen:
                violations.append(
                    Violation(row.line, "cycle", f"cycle detected from token {row.token}")
                )
                cur = None
                break
            seen.add(key)
            cur = index_map.get((cur.head_line, cur.head_token))

    if not roots:
        violations.append(Violation(nos[0], "root", f"no root token in unit {nos[0]}-{nos[-1]}"))
    elif len(roots) > 1 and not _extra_roots_tolerated(roots, nos, texts):
        violations.append(
            Violation(nos[0], "tag", f"{len(roots)} root tokens in unit {nos[0]}-{nos[-1]}")
        )

    dependents_of: dict[tuple[int, int], list[DepRow]] = {}
    for row in all_rows:
        dependents_of.setdefault((row.head_line, row.head_token), []).append(row)
    for row in all_rows:
        if row.deprel not in DEPRELS:
            violations.append(Violation(row.line, "vocab", f"deprel {row.deprel!r} not in frozen set"))
        if row.deprel == "acl:relcl" and morph_rows is not None:
            head_rows = morph_rows.get(row.head_line)
            if head_rows and 1 <= row.head_token <= len(head_rows):
                head_row = head_rows[row.head_token - 1]
                if not _is_nominal(head_row.pos, head_row.note):
                    violations.append(
                        Violation(row.line, "tag",
                                  f"acl:relcl head {row.head_line}.{row.head_token} "
                                  f"is {head_row.pos!r}, not nominal")
                    )
        if row.deprel == "advmod" and morph_rows is not None:
            own = _morph_at(morph_rows, row.line, row.token)
            if own is not None and own.pos.split("+")[0] == "verb":
                violations.append(
                    Violation(row.line, "tag",
                              f"verb {row.line}.{row.token} {row.word!r} as advmod "
                              f"(a non-finite verb is a clause: advcl)")
                )
        if row.deprel in ("nsubj", "nsubj:pass") and morph_rows is not None:
            own = _morph_at(morph_rows, row.line, row.token)
            if own is not None and own.pos.split("+")[0] == "verb":
                violations.append(
                    Violation(row.line, "tag",
                              f"verb {row.line}.{row.token} {row.word!r} as {row.deprel} "
                              f"(a verb heading a subject is a clause: c{row.deprel[1:]})")
                )
        if row.deprel == "attr":
            violations.append(Violation(
                row.line, "tag", f"legacy attr {row.line}.{row.token} {row.word!r} "
                "(use xcomp for a secondary predicate or cop on a copula)"
            ))
        if row.deprel in _VERB_CLAUSE_LABEL and morph_rows is not None:
            own = _morph_at(morph_rows, row.line, row.token)
            if (own is not None and own.pos.split("+")[0] == "verb"
                    and not _nominal_participle(row, own, dependents_of.get((row.line, row.token), []))):
                violations.append(
                    Violation(row.line, "tag",
                              f"verb {row.line}.{row.token} {row.word!r} as {row.deprel} "
                              f"(a verb heads a clause: {_VERB_CLAUSE_LABEL[row.deprel]})")
                )
        if row.deprel in _VERB_MODIFIER_LABEL and morph_rows is not None:
            own = _morph_at(morph_rows, row.line, row.token)
            if own is not None and own.pos.split("+")[0] == "verb":
                violations.append(
                    Violation(row.line, "tag",
                              f"verb {row.line}.{row.token} {row.word!r} as {row.deprel} "
                              f"(a verb heads a clause: {_VERB_MODIFIER_LABEL[row.deprel]})")
                )
        if row.deprel == "amod" and morph_rows is not None:
            own = _morph_at(morph_rows, row.line, row.token)
            if (own is not None and own.pos.split("+")[0] == "verb"
                    and (own.person or any(c.deprel in _VERB_ARGUMENT_DEPRELS
                                           for c in dependents_of.get((row.line, row.token), ())))):
                violations.append(
                    Violation(row.line, "tag",
                              f"verb {row.line}.{row.token} {row.word!r} as amod with an argument "
                              f"or a person (a verb heading a clause is acl)")
                )

    obj_children: dict[tuple[int, int], list[DepRow]] = {}
    for row in all_rows:
        if row.deprel == "obj":
            obj_children.setdefault((row.head_line, row.head_token), []).append(row)
    for (head_line, head_token), objs in sorted(obj_children.items()):
        if len(objs) < 2:
            continue
        cited = ", ".join(f"{o.line}.{o.token} {o.word!r}"
                          for o in sorted(objs, key=lambda r: (r.line, r.token)))
        violations.append(
            Violation(head_line, "tag",
                      f"predicate {head_line}.{head_token} has {len(objs)} obj children: {cited}")
        )

    violations.extend(_coordinator_violations(all_rows, morph_rows))
    violations.extend(
        Violation(row.line, "tag",
                  f"case {row.line}.{row.token} {row.word!r} after its head "
                  f"{row.head_line}.{row.head_token} (a preposition precedes its nominal)")
        for row in all_rows
        if row.deprel == "case" and (0, 0) < (row.head_line, row.head_token) < (row.line, row.token)
    )
    # A locative relative inside a clause cannot mark a nominal complement.
    # Keep other readings (advmod, mark) distinct from this repair.
    if morph_rows is not None:
        for row in all_rows:
            if row.deprel != "case":
                continue
            form = _morph_at(morph_rows, row.line, row.token)
            if form and form.lemma == "dove" and form.pos == "adverb":
                violations.append(Violation(row.line, "tag", f"locative {row.word!r} cannot be a case marker"))
    violations.extend(_cut_function_word_violations(all_rows))
    violations.extend(_subject_agreement_violations(all_rows, morph_rows))
    violations.extend(_infinitive_marker_violations(all_rows, morph_rows))
    violations.extend(_comparative_marker_violations(all_rows, morph_rows))
    violations.extend(_copular_clause_violations(all_rows))
    violations.extend(_causee_subject_violations(all_rows, morph_rows))
    violations.extend(_raised_subject_violations(all_rows, morph_rows))
    violations.extend(_experiencer_dative_violations(all_rows, morph_rows))
    violations.extend(_modal_head_violations(all_rows, morph_rows))
    violations.extend(_adverb_argument_violations(all_rows, morph_rows))
    violations.extend(_infinitive_subject_violations(all_rows, morph_rows))
    violations.extend(_impersonal_infinitive_violations(all_rows, morph_rows))
    violations.extend(_copula_head_violations(all_rows, morph_rows))
    violations.extend(_adjective_nmod_violations(all_rows, morph_rows))
    violations.extend(_nominal_modifier_violations(all_rows, morph_rows, dependents_of))
    violations.extend(_agent_violations(all_rows, morph_rows))

    return violations


def _coordinator_violations(
    all_rows: list[DepRow],
    morph_rows: dict[int, list[MorphRow]] | None,
) -> list[Violation]:
    """Soft checks (kind `tag`) for the UD coordinator conventions (CORRECTIONS.md pattern 16).

    - A Layer-2 `conjunction` in `conj` with no dependents of its own is a coordinator, so `cc`
      (only checked when `morph_rows` is supplied).
    - A `cc` attaches to the conjunct that follows it: one whose head precedes it while that
      coordination (the head's first conjunct and the `conj` dependents of both) still has a
      member after it was left behind on an earlier conjunct.
    """
    violations: list[Violation] = []
    index_map = {(row.line, row.token): row for row in all_rows}
    children: dict[tuple[int, int], list[DepRow]] = {}
    for row in all_rows:
        children.setdefault((row.head_line, row.head_token), []).append(row)
    for row in all_rows:
        pos = (row.line, row.token)
        if row.deprel == "conj" and morph_rows is not None and not children.get(pos):
            line_rows = morph_rows.get(row.line)
            if line_rows and 1 <= row.token <= len(line_rows) \
                    and line_rows[row.token - 1].pos == "conjunction":
                violations.append(
                    Violation(row.line, "tag",
                              f"conjunction {row.line}.{row.token} {row.word!r} in conj "
                              f"(a coordinator is cc)")
                )
        if row.deprel != "cc":
            continue
        head_pos = (row.head_line, row.head_token)
        head = index_map.get(head_pos)
        if head is None or head_pos > pos:
            continue
        first = (head.head_line, head.head_token) if head.deprel == "conj" else head_pos
        members = [first] + [(c.line, c.token) for c in children.get(first, ())
                             if c.deprel == "conj"]
        if first != head_pos:
            members += [(c.line, c.token) for c in children.get(head_pos, ())
                        if c.deprel == "conj"]
        later = [m for m in members if m > pos]
        if later:
            target = index_map[min(later)]
            violations.append(
                Violation(row.line, "tag",
                          f"cc {row.line}.{row.token} {row.word!r} on earlier conjunct "
                          f"{head.line}.{head.token} {head.word!r}, before "
                          f"{target.line}.{target.token} {target.word!r}")
            )
    return violations


def _cut_function_word_violations(all_rows: list[DepRow]) -> list[Violation]:
    """Soft check (kind `tag`): a `cc` or `case` separated from its head by a token outside the
    head's subtree (CORRECTIONS.md pattern 21).

    The UD shape keeps a coordinator next to its own conjunct and a preposition next to its
    nominal, so material between them that the head does not govern means the head is wrong
    (the bracket census's `cut-cc` / `cut-case`, `tools/dep/bracket_census.py`). A leaf `advmod`
    between them is tolerated (*e nondimeno èli*).
    """
    children: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for row in all_rows:
        children.setdefault((row.head_line, row.head_token), []).append((row.line, row.token))
    index_map = {(row.line, row.token): row for row in all_rows}
    order = sorted(index_map)
    rank = {pos: i for i, pos in enumerate(order)}
    violations: list[Violation] = []
    for row in all_rows:
        head_pos = (row.head_line, row.head_token)
        if row.deprel not in ("cc", "case") or head_pos not in rank:
            continue
        subtree: set[tuple[int, int]] = set()
        stack = [head_pos]
        while stack:
            cur = stack.pop()
            if cur not in subtree:
                subtree.add(cur)
                stack.extend(children.get(cur, ()))
        lo, hi = sorted((rank[(row.line, row.token)], rank[head_pos]))
        cut = [order[i] for i in range(lo + 1, hi) if order[i] not in subtree
               and not (index_map[order[i]].deprel == "advmod" and not children.get(order[i]))]
        if cut:
            words = " ".join(index_map[p].word for p in cut)
            violations.append(
                Violation(row.line, "tag",
                          f"{row.deprel} {row.line}.{row.token} {row.word!r} cut off from its head "
                          f"{head_pos[0]}.{head_pos[1]} by [{words}]")
            )
    return violations


def _infinitive_marker_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """A preposition on an infinitive is `mark` when the infinitive is bare and `case` when it is
    substantivized: an article fused into the preposition (*al*, *del*) or a `det`, `det:poss`,
    `amod` or `nummod` dependent (CORRECTIONS.md pattern 31; Layer 2-aware)."""
    if morph_rows is None:
        return []
    substantive = {(r.head_line, r.head_token) for r in all_rows if r.deprel in _SUBSTANTIVE_DEPRELS}
    out = []
    for row in all_rows:
        if row.deprel not in ("case", "mark"):
            continue
        own = _morph_at(morph_rows, row.line, row.token)
        head = _morph_at(morph_rows, row.head_line, row.head_token)
        if own is None or head is None or own.pos.split("+")[0] != "preposition":
            continue
        if head.mood != "infinitive":
            continue
        articled = "article" in own.pos or (row.head_line, row.head_token) in substantive
        expected = "case" if articled else "mark"
        if row.deprel != expected:
            kind = "a substantivized" if articled else "a bare"
            out.append(Violation(row.line, "tag",
                                 f"{row.deprel} {row.line}.{row.token} {row.word!r} on {kind} infinitive "
                                 f"{row.head_line}.{row.head_token} (expected {expected})"))
    return out


# Comparative and similative markers: `case` on a compared phrase with no verb of its own
# (docs/history/dep/CORRECTIONS.md patterns 12, 18 and 38), `mark` only on a clause.
_COMPARATIVE_MARKERS = frozenset({"che", "ch'", "come", "com'"})
_NOMINAL_SLOT_DEPRELS = frozenset({"obl", "nmod", "attr"})


def _comparative_marker_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """A comparative *che*/*come* on a compared phrase that is no clause (*più ch'altro*, *come
    colui che brama*, *come a sito decreto*) is `case`, as Layer 4 has it on 139 *come* phrases:
    `mark` on a non-verb in `obl`, `nmod` or `attr` is a violation. A gapped comparative clause
    heads its remnant as `advcl` and keeps `mark` (*Inf.* 23:18 *che 'l cane a quella lievre*)
    (CORRECTIONS.md pattern 38; Layer 2-aware)."""
    if morph_rows is None:
        return []
    index_map = {(r.line, r.token): r for r in all_rows}
    out = []
    for row in all_rows:
        if row.deprel != "mark" or row.word.lower() not in _COMPARATIVE_MARKERS:
            continue
        head_row = index_map.get((row.head_line, row.head_token))
        head = _morph_at(morph_rows, row.head_line, row.head_token)
        if head_row is None or head is None or head_row.deprel not in _NOMINAL_SLOT_DEPRELS:
            continue
        if head.pos.split("+")[0] == "verb":
            continue
        out.append(Violation(row.line, "tag",
                             f"mark {row.line}.{row.token} {row.word!r} on {head_row.deprel} "
                             f"{row.head_line}.{row.head_token} {head_row.word!r} with no verb "
                             f"(a compared phrase takes case)"))
    return out


# A copula makes its predicate a clause: in a nominal slot it is `csubj`, `ccomp` or `advcl`.
_COPULAR_CLAUSE_LABEL = {"nsubj": "csubj", "nsubj:pass": "csubj:pass", "obj": "ccomp",
                         "iobj": "ccomp", "obl": "advcl", "nmod": "acl"}


def _copular_clause_violations(all_rows: list[DepRow]) -> list[Violation]:
    """A predicate with a `cop` dependent heads a clause, so it cannot fill a nominal slot (*Inf.*
    18:117 *non parëa s'era laico o cherco*, `csubj`; *Inf.* 3:40 *per non esser men belli*,
    `advcl`; *Par.* 11:118 *Pensa … qual fu colui*, `ccomp`) (CORRECTIONS.md pattern 38)."""
    with_cop = {(r.head_line, r.head_token) for r in all_rows if r.deprel == "cop"}
    return [Violation(row.line, "tag",
                      f"{row.deprel} {row.line}.{row.token} {row.word!r} carries a cop "
                      f"(a copular predicate heads a clause: {_COPULAR_CLAUSE_LABEL[row.deprel]})")
            for row in all_rows
            if row.deprel in _COPULAR_CLAUSE_LABEL and (row.line, row.token) in with_cop]


# Causative and perception verbs whose infinitive complement takes its subject from the matrix
# verb's object (docs/history/dep/CORRECTIONS.md pattern 39).
_CAUSEE_MATRIX_LEMMAS = frozenset({"fare", "lasciare", "vedere", "udire", "sentire"})


def _causee_subject_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """The causee of an infinitive under a causative or perception verb is the matrix verb's
    `obj` (or `iobj`), the infinitive its `xcomp` (*Inf.* 1:90 *mi fa tremar le vene*, *Inf.*
    4:53 *vidi venire un possente*), never the infinitive's `nsubj`. A conjunct infinitive
    (*ode le bestie, e le frasche stormire*) and one introduced by a `mark` keep their own
    subject, and so does one whose modal is its finite `aux` (*vedi … quant' esser dee quel
    tutto*, pattern 45) (CORRECTIONS.md pattern 39; Layer 2-aware)."""
    if morph_rows is None:
        return []
    index = {(r.line, r.token): r for r in all_rows}
    marked = {(r.head_line, r.head_token) for r in all_rows if r.deprel == "mark"}
    finite_aux = {(r.head_line, r.head_token) for r in all_rows
                  if r.deprel == "aux" and (m := _morph_at(morph_rows, r.line, r.token)) is not None
                  and m.mood not in _NON_FINITE_MOODS}
    out = []
    for row in all_rows:
        if row.deprel not in ("nsubj", "nsubj:pass"):
            continue
        inf = index.get((row.head_line, row.head_token))
        if inf is None or inf.deprel not in ("xcomp", "ccomp") or (inf.line, inf.token) in marked:
            continue
        if (inf.line, inf.token) in finite_aux:
            continue
        inf_morph = _morph_at(morph_rows, inf.line, inf.token)
        matrix = _morph_at(morph_rows, inf.head_line, inf.head_token)
        if inf_morph is None or matrix is None or inf_morph.mood != "infinitive":
            continue
        if matrix.pos.split("+")[0] != "verb" or matrix.lemma.split("+")[0] not in _CAUSEE_MATRIX_LEMMAS:
            continue
        out.append(Violation(row.line, "tag",
                             f"{row.deprel} {row.line}.{row.token} {row.word!r} on infinitive "
                             f"{inf.line}.{inf.token} {inf.word!r} under {matrix.lemma!r} (the causee "
                             f"is the obj of {inf.head_line}.{inf.head_token})"))
    return out


# Raising verbs that head their infinitive: the subject is theirs (docs/history/dep/CORRECTIONS.md pattern
# 40). Since pattern 45 the modals head only an infinitive introduced by a `mark`.
_RAISING_MATRIX_LEMMAS = frozenset({"dovere", "potere", "volere", "solere", "parere", "sembrare"})


def _raised_subject_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """When a modal or raising verb heads its infinitive as `xcomp`, the shared subject is the
    head's `nsubj`, as in the majority (*Inf.* 13:38 *ben dovrebb' esser la tua man più pia*,
    *Purg.* 1:25 *Goder pareva 'l ciel*), not the infinitive's; an impersonal *parere* takes the
    infinitive clause as `csubj` instead (*parvemi … sussistenze cominciare*) (CORRECTIONS.md
    pattern 40; Layer 2-aware)."""
    if morph_rows is None:
        return []
    index = {(r.line, r.token): r for r in all_rows}
    marked = {(r.head_line, r.head_token) for r in all_rows if r.deprel == "mark"}
    out = []
    for row in all_rows:
        if row.deprel not in ("nsubj", "nsubj:pass"):
            continue
        inf = index.get((row.head_line, row.head_token))
        if inf is None or inf.deprel != "xcomp" or (inf.line, inf.token) in marked:
            continue
        inf_morph = _morph_at(morph_rows, inf.line, inf.token)
        matrix = _morph_at(morph_rows, inf.head_line, inf.head_token)
        if inf_morph is None or matrix is None or inf_morph.mood != "infinitive":
            continue
        if matrix.pos.split("+")[0] != "verb" or matrix.lemma.split("+")[0] not in _RAISING_MATRIX_LEMMAS:
            continue
        out.append(Violation(row.line, "tag",
                             f"{row.deprel} {row.line}.{row.token} {row.word!r} on infinitive "
                             f"{inf.line}.{inf.token} {inf.word!r} under {matrix.lemma!r} (the subject "
                             f"is {inf.head_line}.{inf.head_token}'s)"))
    return out


_NON_FINITE_MOODS = frozenset({"", "infinitive", "gerund", "participle"})

# Modals stand as the `aux` of their bare infinitive (docs/history/dep/CORRECTIONS.md pattern 45); the same
# lemmas as `skel/props.py` MODAL_LEMMAS.
_MODAL_LEMMAS = frozenset({"potere", "dovere", "volere", "solere"})


def _modal_head_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """*potere*, *dovere*, *volere* and *solere* are the `aux` of a bare infinitive (*può l'omo
    usare*, *quel può surgere*), attached, like a copula, to the predicate an infinitive `cop` or
    `aux`/`aux:pass` serves (*può esser vero*); they do not head it as `xcomp`. An infinitive
    introduced by a `mark` stays an `xcomp` (*vorrebbe di vedere*, *vorresti a 'nvitar*)
    (CORRECTIONS.md pattern 45; Layer 2-aware)."""
    if morph_rows is None:
        return []
    marked = {(r.head_line, r.head_token) for r in all_rows if r.deprel == "mark"}
    inf_chain = {(r.head_line, r.head_token) for r in all_rows
                 if r.deprel in ("cop", "aux", "aux:pass")
                 and (m := _morph_at(morph_rows, r.line, r.token)) is not None and m.mood == "infinitive"}
    out = []
    for row in all_rows:
        if row.deprel != "xcomp" or (row.line, row.token) in marked:
            continue
        head = _morph_at(morph_rows, row.head_line, row.head_token)
        if head is None or head.pos.split("+")[0] != "verb" or head.lemma.split("+")[0] not in _MODAL_LEMMAS:
            continue
        m = _morph_at(morph_rows, row.line, row.token)
        if m is None or (m.mood != "infinitive" and (row.line, row.token) not in inf_chain):
            continue
        out.append(Violation(row.line, "tag",
                             f"modal {row.head_line}.{row.head_token} {head.lemma!r} heads xcomp "
                             f"{row.line}.{row.token} {row.word!r} (a modal is the aux of its infinitive)"))
    return out



# Impersonal verbs whose infinitive is their clausal subject (docs/history/dep/CORRECTIONS.md pattern 46).
_IMPERSONAL_INFINITIVE_LEMMAS = frozenset({"convenire", "bisognare"})


def _impersonal_infinitive_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """The infinitive of an impersonal *convenire*/*bisognare* is its subject, `csubj` (*A te
    convien tenere altro vïaggio*, *esser conviene un termine*), not an `xcomp`; with a subject of
    its own the verb is personal (*che convene esser alcun de' raggi*) (CORRECTIONS.md pattern 46;
    Layer 2-aware)."""
    if morph_rows is None:
        return []
    with_subject = {(r.head_line, r.head_token) for r in all_rows
                    if r.deprel.startswith(("nsubj", "csubj"))}
    out = []
    for row in all_rows:
        if row.deprel != "xcomp":
            continue
        hp = (row.head_line, row.head_token)
        head = _morph_at(morph_rows, *hp)
        m = _morph_at(morph_rows, row.line, row.token)
        if head is None or m is None or m.mood != "infinitive" or hp in with_subject:
            continue
        if head.pos.split("+")[0] != "verb" or head.lemma.split("+")[0] not in _IMPERSONAL_INFINITIVE_LEMMAS:
            continue
        out.append(Violation(row.line, "tag",
                             f"xcomp {row.line}.{row.token} {row.word!r} under impersonal "
                             f"{head.lemma!r} {hp[0]}.{hp[1]} (its infinitive is its csubj)"))
    return out


# Layer-2 POS heads of a predicate that *essere* serves as `cop` (docs/history/dep/CORRECTIONS.md pattern 47).
_COPULA_PREDICATE_POS = frozenset({"adjective", "noun", "pronoun", "proper", "numeral", "relative", "adverb"})


def _copula_head_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """A nominal or adjectival predicate of *essere* heads its clause with *essere* as its `cop`
    (*è cosa dura*, *qual era*, *furon ribelli*); *essere* does not head it as `attr` or `xcomp`.
    An articled infinitive (*l'esser più bella*) is a substantivized verb and keeps heading its
    predicate (CORRECTIONS.md pattern 47; Layer 2-aware)."""
    if morph_rows is None:
        return []
    articled = {(r.head_line, r.head_token) for r in all_rows if r.deprel in ("det", "case")}
    out = []
    for row in all_rows:
        if row.deprel not in ("attr", "xcomp"):
            continue
        hp = (row.head_line, row.head_token)
        head = _morph_at(morph_rows, *hp)
        m = _morph_at(morph_rows, row.line, row.token)
        if head is None or m is None or hp in articled or head.lemma.split("+")[0] != "essere":
            continue
        if re.split(r"[^a-z]+", m.pos.lower())[0] not in _COPULA_PREDICATE_POS:
            continue
        out.append(Violation(row.line, "tag",
                             f"{row.deprel} {row.line}.{row.token} {row.word!r} under essere "
                             f"{hp[0]}.{hp[1]} (the predicate heads, essere is its cop)"))
    return out


# Relations in which an adjective stands as a nominal and may take an `nmod` (docs/history/dep/CORRECTIONS.md
# pattern 47).
_NOMINAL_SLOT_RELATIONS = frozenset({"nsubj", "nsubj:pass", "obj", "iobj", "obl", "obl:agent", "nmod",
                                     "appos", "vocative", "orphan", "dislocated"})


_QUANTITY_ADVERBS = frozenset({"più", "meno", "assai", "troppo", "tanto"})
_PERSONAL_TITLES = frozenset({
    "ser", "frate", "fra", "messer", "mastro", "conte", "giudice", "donna",
    "metropolitano", "suora",
})


def _nominal_modifier_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None,
    children: dict[tuple[int, int], list[DepRow]],
) -> list[Violation]:
    """Check adnominal modifiers and preposed personal titles (pattern 48)."""
    if morph_rows is None:
        return []
    out = []
    for row in all_rows:
        if row.deprel not in {"amod", "acl", "flat", "appos"}:
            continue
        pos = row.line, row.token
        hp = row.head_line, row.head_token
        own = _morph_at(morph_rows, *pos)
        head = _morph_at(morph_rows, *hp)
        if not own or not head or head.pos not in {"noun", "proper noun"}:
            continue
        expected = None
        if row.deprel == "amod" and own.pos == "adverb" and own.lemma in _QUANTITY_ADVERBS:
            expected = "advmod"
        elif (own.pos == "noun" and row.word.lower() in _PERSONAL_TITLES
              and pos < hp and head.word[:1].isupper()):
            expected = "nmod"
        elif row.deprel == "acl" and own.pos == "verb" and own.mood == "participle":
            # A degree modifier may itself introduce a comparison (più che l'altre).
            if all(c.deprel == "conj" or (c.deprel == "advmod" and
                   not children.get((c.line, c.token))) for c in children.get(pos, ())):
                expected = "amod"
        if expected:
            out.append(Violation(row.line, "tag",
                                 f"{row.deprel} {row.line}.{row.token} {row.word!r} "
                                 f"on {head.word!r} should be {expected}"))
    return out


def _adjective_nmod_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """A nominal dependent of an adjective is `obl` (UD: *pien di sonno*, *tinte di sangue*,
    *armati di saette*); `nmod` only where the adjective stands as a nominal, with a determiner
    or in a nominal slot, directly or as a conjunct (*un altro di quelli splendori*, *quel di
    Brescia*, *O eletti di Dio*) (CORRECTIONS.md pattern 47; Layer 2-aware)."""
    if morph_rows is None:
        return []
    by_pos = {(r.line, r.token): r for r in all_rows}
    determined = {(r.head_line, r.head_token) for r in all_rows if r.deprel in ("det", "det:poss")}

    def nominal(pos: tuple[int, int]) -> bool:
        seen = set()
        while pos in by_pos and pos not in seen:
            seen.add(pos)
            row = by_pos[pos]
            if pos in determined or row.deprel in _NOMINAL_SLOT_RELATIONS:
                return True
            if row.deprel != "conj":
                return False
            pos = (row.head_line, row.head_token)
        return False

    out = []
    for row in all_rows:
        if row.deprel != "nmod":
            continue
        hp = (row.head_line, row.head_token)
        head = _morph_at(morph_rows, *hp)
        if head is None or re.split(r"[^a-z]+", head.pos.lower())[0] != "adjective" or nominal(hp):
            continue
        out.append(Violation(row.line, "tag",
                             f"nmod {row.line}.{row.token} {row.word!r} on adjective "
                             f"{hp[0]}.{hp[1]} {head.word!r} (a dependent of an adjective is obl)"))
    return out


# Prepositions that introduce the agent of a passive (docs/history/dep/CORRECTIONS.md pattern 47).
_AGENT_PREPOSITIONS = frozenset({"da", "per"})


def _agent_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """The doer of a passive is `obl:agent`, introduced by *da* or *per* (*ombre portate da la
    detta briga*, *vinto dal sonno*, *per me udita*), on a participle or a verb with
    `aux:pass`, whether or not an auxiliary is present; a source or place with *da* stays `obl`
    (*da ciel messo*, *partito da costoro*). Agent and source are told apart by reading; this
    check holds the form (CORRECTIONS.md pattern 47; Layer 2-aware)."""
    if morph_rows is None:
        return []
    passive = {(r.head_line, r.head_token) for r in all_rows if r.deprel == "aux:pass"}
    case_of: dict[tuple[int, int], set[str]] = {}
    for r in all_rows:
        if r.deprel == "case" and (m := _morph_at(morph_rows, r.line, r.token)) is not None:
            case_of.setdefault((r.head_line, r.head_token), set()).add(m.lemma.split("+")[0].lower())
    out = []
    for row in all_rows:
        if row.deprel != "obl:agent":
            continue
        hp = (row.head_line, row.head_token)
        head = _morph_at(morph_rows, *hp)
        verbal = head is not None and head.pos.split("+")[0] == "verb" and (
            head.mood == "participle" or hp in passive)
        if verbal and case_of.get((row.line, row.token), set()) & _AGENT_PREPOSITIONS:
            continue
        out.append(Violation(row.line, "tag",
                             f"obl:agent {row.line}.{row.token} {row.word!r} needs a da/per case "
                             f"on a passive participle (head {hp[0]}.{hp[1]})"))
    return out


# Relations in which an infinitive may carry a subject of its own (docs/history/dep/CORRECTIONS.md pattern 46).
_SUBJECT_INFINITIVE_DEPRELS = frozenset({"root", "conj", "csubj", "csubj:pass", "advcl", "parataxis"})


def _infinitive_subject_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """An infinitive carries an `nsubj` of its own only as a clause that is not controlled: a
    historic infinitive or one under *ecco* (`root`), conjoined infinitives each with its subject
    (`conj`), a clausal subject (*la visïon crescer convene*, `csubj`), an adverbial clause (*per
    esser … le genti crude*, `advcl`), or one whose modal is its finite `aux`. A controlled
    `xcomp`/`ccomp` takes its subject from the matrix (the causee as the matrix `obj`, the subject
    of a passive matrix, pattern 39), and an `acl` is not an infinitive (CORRECTIONS.md pattern
    46; Layer 2-aware)."""
    if morph_rows is None:
        return []
    index = {(r.line, r.token): r for r in all_rows}
    finite_aux = {(r.head_line, r.head_token) for r in all_rows
                  if r.deprel == "aux" and (m := _morph_at(morph_rows, r.line, r.token)) is not None
                  and m.mood not in _NON_FINITE_MOODS}
    out = []
    for row in all_rows:
        if row.deprel not in ("nsubj", "nsubj:pass"):
            continue
        hp = (row.head_line, row.head_token)
        inf = index.get(hp)
        m = _morph_at(morph_rows, *hp)
        if inf is None or m is None or m.mood != "infinitive" or hp in finite_aux:
            continue
        if inf.deprel in _SUBJECT_INFINITIVE_DEPRELS:
            continue
        out.append(Violation(row.line, "tag",
                             f"{row.deprel} {row.line}.{row.token} {row.word!r} on infinitive "
                             f"{inf.line}.{inf.token} {inf.word!r} as {inf.deprel} (a controlled "
                             f"infinitive takes its subject from the matrix)"))
    return out


# Adverbs that stand for a nominal (docs/history/dep/CORRECTIONS.md pattern 46): quantities (*poco è più
# morte*, *tanto poss' io ridire*), the pro-sentences *sì*/*no*/*così* (*fa sì che*, *dir ‘No’*)
# and an elliptical *come* ("how", *attesi come*).
_NOMINAL_ADVERB_LEMMAS = frozenset({
    "poco", "più", "meno", "molto", "tanto", "quanto", "cotanto", "altrettanto", "assai",
    "troppo", "alquanto", "sì", "no", "così", "come",
})


def _adverb_argument_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """An adverb fills a core argument slot (`nsubj`, `obj`, `iobj`) only as a quantity, a
    pro-sentence or an elliptical *come* (`_NOMINAL_ADVERB_LEMMAS`); an adverb of degree or
    manner is `advmod`, a word mentioned as a word is a noun (*‘mo’ e ‘issa’*, *ogne ubi*), and a
    quoted utterance is `ccomp` (CORRECTIONS.md patterns 43, 46; Layer 2-aware)."""
    if morph_rows is None:
        return []
    out = []
    for row in all_rows:
        if row.deprel not in ("nsubj", "nsubj:pass", "obj", "iobj"):
            continue
        m = _morph_at(morph_rows, row.line, row.token)
        if m is None:
            continue
        comps = re.split(r"[^a-z]+", m.pos.lower())
        if comps[0] != "adverb" or "pronoun" in comps or m.lemma in _NOMINAL_ADVERB_LEMMAS:
            continue
        out.append(Violation(row.line, "tag",
                             f"adverb {row.line}.{row.token} {row.word!r} ({m.lemma!r}) as {row.deprel} "
                             f"(only a quantity, a pro-sentence or an elliptical come stands for a nominal)"))
    return out


def _morph_at(
    morph_rows: dict[int, list[MorphRow]], line: int, token: int
) -> MorphRow | None:
    rows = morph_rows.get(line)
    if not rows or not 1 <= token <= len(rows):
        return None
    return rows[token - 1]


def _is_fused_non_finite(row: MorphRow) -> bool:
    """Whether a `person` on this row is the enclitic's rather than a verb's own: a fused token
    (`verb+pronoun`, `adverb+pronoun`, ...) whose verb part is non-finite (`mood` infinitive,
    gerund, or participle) or carries neither tense nor mood (a non-verbal fused token)."""
    return "+" in row.pos and (row.mood in NON_FINITE_MOODS or (not row.tense and not row.mood))


def _case_lemma(
    row: DepRow, children: dict[tuple[int, int], list[DepRow]],
    morph_rows: dict[int, list[MorphRow]],
) -> str:
    """The lemma of the preposition introducing an oblique/nominal token — its `case` child."""
    for child in children.get((row.line, row.token), ()):
        if child.deprel == "case":
            child_morph = _morph_at(morph_rows, child.line, child.token)
            if child_morph is not None:
                return child_morph.lemma
    return ""


def subject_agreement(
    subj: tuple[int, int], head: tuple[int, int],
    morph_rows: dict[int, list[MorphRow]] | None,
    children: dict[tuple[int, int], list[DepRow]],
) -> tuple[str, str]:
    """Whether Layer 2 says a subject token agrees with a (finite) predicate token.

    Returns `("agree", "")`, `("disagree", <feature>)`, or `("undecidable", <reason>)`. The
    exclusions that yield "undecidable" are the twelve enumerated in
    `_subject_agreement_violations`, which is the check this function was extracted from — it is
    the *only* implementation of the test, so a caller asking the positive question (does this
    pair agree?) and the checker asking the negative one cannot drift apart.

    "undecidable" is not a weak "disagree": it means the two frozen rows genuinely do not have to
    match, so nothing may be concluded either way. `skel._find_repairs` relies on that
    distinction — it repairs only on "agree".
    """
    if morph_rows is None:
        return ("undecidable", "no morph")
    head_morph = _morph_at(morph_rows, *head)
    if head_morph is None or not head_morph.person or "verb" not in head_morph.pos:
        return ("undecidable", "head is not a finite verb")
    subj_morph = _morph_at(morph_rows, *subj)
    if subj_morph is None:
        return ("undecidable", "no morph row for the subject")
    if _is_fused_non_finite(head_morph) or _is_fused_non_finite(subj_morph):
        return ("undecidable", "fused non-finite token")
    # A verb heading the subject is a clausal subject (`csubj`), which has no person/number of
    # its own: "convien che tu **porti**" (inferno 3:93). The test is on the first `pos`
    # component, so `adverb` is no verb and a fused `pronoun+verb` keeps its pronoun's features.
    if re.split(r"[^a-z]+", subj_morph.pos.lower())[0] == "verb":
        return ("undecidable", "clausal subject")
    # A conjunct whose verb is gapped heads its `orphan` remnants, and rule D15 gives it to the
    # full predicate as a second subject: "si mosse, e **io** di rietro" (purgatorio 9:69). The
    # elided verb has the remnant's person, not the full predicate's.
    if any(c.deprel == "orphan" for c in children.get(subj, ())):
        return ("undecidable", "remnant of a gapped conjunct")
    if subj_morph.lemma in _ANTECEDENT_PERSON_LEMMAS:
        return ("undecidable", "person comes from the antecedent")
    # Rule CV: a coordination is a **chain**, not a fan. Layer 4 writes "La bella donna … e
    # Stazio e io" (purgatorio 32:28) as `donna` <- `Stazio` <- `io`, so the members are reached
    # by walking `conj` transitively; taking only the direct children would lose the `io` that
    # carries the coordination's person.
    conjuncts: list[DepRow] = []
    frontier = [subj]
    while frontier and len(conjuncts) < _CONJ_MEMBER_LIMIT:
        for c in children.get(frontier.pop(), ()):
            if c.deprel == "conj":
                conjuncts.append(c)
                frontier.append((c.line, c.token))
    if head_morph.person in ("1", "2") and head_morph.number == "pl.":
        # A 1st/2nd person plural verb may be written with only one member of its subject in the
        # tree — "io e tu" reduced to "io" — so *number* is undecidable here. **Person** is not,
        # and only for a subject that could be such a member: a 1st or 2nd person word, or a
        # coordination (whose own person the conjunct branch below tests member by member). A
        # lone third-person subject cannot be a member of a "we"/"you" at all, and Layer 4
        # attaching one to a 1/2 plural verb is the same real question the rest of this check
        # asks — "Ciò ch'io dicea … tanto è risposto … ma … contrario suon **prendemo**"
        # (purgatorio 20:102), where `Ciò` is the subject of the *first* conjunct and the second
        # is the pilgrims' own "we". Rule CR; before it, this exclusion swallowed the person
        # test along with the number test.
        #
        # **Rule CV** is the ordering half of the same reading. Rule CR delegated the coordinate
        # case to "the conjunct branch below", which tests person member by member — but
        # returning here is what *stops* that branch from running, so a coordination reached this
        # exclusion and left with no person test at all. "**Né 'l dir l'andar**, né l'andar lui
        # più lento / facea, ma ragionando **andavam** forte" (purgatorio 24:2): step 3 of
        # `derive_unit` inherits the two third-person nouns onto the 1st-plural `andavam`, and
        # the person test the conjunct branch would have run says no member of that coordination
        # is a "we". So only the lone-member case returns here; a coordinated subject falls
        # through to the branch this comment already named as its judge.
        if (subj_morph.person or "3") in ("1", "2") and not conjuncts:
            return ("undecidable", "1/2 plural head admits a singular member")
    if len([c for c in children.get(head, ()) if c.deprel in _NSUBJ_DEPRELS]) > 1:
        return ("undecidable", "head carries more than one subject")
    if _AGREEMENT_EXEMPT_FLAGS & (_note_flags(subj_morph.note) | _note_flags(head_morph.note)):
        return ("undecidable", "hand-verified Layer-2 exemption flag")

    subj_children = children.get(subj, ())
    head_children = children.get(head, ())
    sg_subj_pl_head = subj_morph.number == "sg." and head_morph.number == "pl."
    pl_subj_sg_head = subj_morph.number == "pl." and head_morph.number == "sg."

    if subj_morph.lemma in _DISTRIBUTIVE_LEMMAS and head_morph.number == "pl.":
        return ("undecidable", "distributive subject resuming a plural")

    # **Rule CV**: the five exclusions below are about *number* only — each names a construction
    # in which a singular and a plural may legitimately stand together — and returning from them
    # took the **person** test down with them, the very confusion rule CR found in the 1/2-plural
    # exclusion one batch earlier. "Né 'l dir l'andar, né l'andar lui più lento / facea, ma
    # ragionando **andavam** forte" (purgatorio 24:2) left through *coordination inside the
    # subject phrase*, a number exclusion, with its 3-vs-1 person clash never asked. So they now
    # record that the number half is undecidable and let the person test run first; a pair that
    # clears the person test and holds one of these number licences comes out "undecidable" from
    # exactly the reason it did before.
    number_undecidable = ""
    if sg_subj_pl_head and any(c.deprel == "cc" for c in subj_children) and any(
            c.deprel in ("nmod", "conj", "appos") for c in subj_children):
        number_undecidable = "coordination inside the subject phrase"
    elif sg_subj_pl_head and any(
            c.deprel in ("obl", "nmod") and _case_lemma(c, children, morph_rows) == "con"
            for c in head_children):
        number_undecidable = "comitative phrase on a plural head"
    elif pl_subj_sg_head and (
            any(c.deprel == "nummod" for c in subj_children)
            or any(c.deprel in ("det", "amod")
                   and (m := _morph_at(morph_rows, c.line, c.token)) is not None
                   and m.lemma in _QUANTITY_LEMMAS
                   for c in subj_children)):
        number_undecidable = "quantified subject read as one measure"
    elif (subj_morph.number and head_morph.number
            and subj_morph.number != head_morph.number
            and any(c.deprel in ("attr", "xcomp")
                    and (m := _morph_at(morph_rows, c.line, c.token)) is not None
                    and (c.deprel == "attr" or _is_nominal(m.pos))
                    and m.number == head_morph.number
                    for c in head_children)):
        # Also a verb of seeming with its predicate nominal as `xcomp` (pattern 47): "quel ch'io
        # veggio … non mi **sembian** persone" (purgatorio 10:112).
        number_undecidable = "copula agreeing with its predicate nominal"
    elif (subj_morph.number and head_morph.number
            and subj_morph.number != head_morph.number
            and any(c.deprel == "cop" and (c.line, c.token) == head
                    and (m := _morph_at(morph_rows, *host)) is not None
                    and m.number == head_morph.number
                    for host, kids in children.items() for c in kids)):
        # The same licence when the predicate is the copula itself (rule D3): "la sua scrittura
        # **fian** lettere mozze" (paradiso 19:134).
        number_undecidable = "copula agreeing with its predicate nominal"
    elif pl_subj_sg_head and any(
            c.deprel == "expl:impers"
            or (c.deprel == "expl"
                and (m := _morph_at(morph_rows, c.line, c.token)) is not None
                and "impersonal" in _note_flags(m.note))
            for c in head_children):
        number_undecidable = "impersonal `si` with a postposed notional subject"

    # A nominal with no `person` of its own is 3rd person by default.
    subj_person = subj_morph.person or "3"
    if conjuncts:
        # A **coordinated** subject leaves the number test undecidable — "'l duca e io" is two
        # singulars governing a plural verb, and Italian lets the verb take either — but not the
        # person test: a coordination has a person, and the finite verb agrees with *one* of its
        # members. Dante uses last/nearest-conjunct agreement freely in both directions ("Tosto
        # che 'l duca e io nel legno **fui**", inferno 8:28, 1sg on the second conjunct; "né io né
        # altri 'l **crede**", 2:33, 3sg on the second), so the test is satisfied by any member.
        # It fails only when no conjunct carries the head's person at all, which is a real
        # question about the attachment.
        persons = {subj_person} | {
            (m.person or "3") for c in conjuncts
            if (m := _morph_at(morph_rows, c.line, c.token)) is not None
        }
        if head_morph.person not in persons:
            return ("disagree",
                    f"person {'/'.join(sorted(persons))} vs {head_morph.person}")
        return ("undecidable", "coordinated subject")
    if subj_person != head_morph.person:
        return ("disagree", f"person {subj_person} vs {head_morph.person}")
    if number_undecidable:
        return ("undecidable", number_undecidable)
    if subj_morph.number and head_morph.number and subj_morph.number != head_morph.number:
        return ("disagree", f"number {subj_morph.number} vs {head_morph.number}")
    return ("agree", "")


def _subject_agreement_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """Soft check: an `nsubj`/`nsubj:pass` whose Layer-2 person or number contradicts the person
    or number of its **finite** head.

    Italian agreement is obligatory, so the two frozen layers cannot both be right here: either
    the attachment is a mis-parse (the token is a predicate nominal, a vocative, a dislocated
    topic or the subject of a *different* clause) or one of the two Layer-2 rows carries the wrong
    feature (Dante's `quei`/`altri` are singular despite the plural-looking ending). Which side
    is wrong is not mechanically decidable, so this reports the position rather than repairing it.

    Twelve exclusions, all cases where the two rows genuinely do not have to match. The first six
    were established when the rule opened (2026-08-07); the rest closed its 18-position residue
    (2026-08-14), each measured corpus-wide before it was written — none of them touches a pair
    the rule currently calls "agree", so `skel`'s Tier-B repairs keep every position they had.

    - the head is not a finite verb — no Layer-2 `person`, or not a verb at all (the corpus makes
      the *predicate* the head of a copular clause, so a subject can hang off a noun, an adjective
      or a fused `vosco` = "con voi", none of which conjugates);
    - either side is a **fused** token whose verb part is non-finite (`pos` containing `+`, with no
      tense or mood): there the `person` cell is the enclitic's, not a subject-agreement feature —
      `aprirmi` = *aprire* + *mi* is tagged 1sg for the clitic. A finite fused token
      (`parvemi`, `Presemi`) carries the verb's own person and stays in scope;
    - the subject is a relative/interrogative pronoun (`_ANTECEDENT_PERSON_LEMMAS`), whose person
      comes from its antecedent — "tu che *onori* scïenza e arte" is 2nd person on a `che` Layer 2
      tags 3rd;
    - the subject is coordinated (it carries a `conj` child, or its head carries more than one
      subject child), where agreement is with the whole coordination:
      "superbia, invidia e avarizia **sono**";
    - the head is 1st or 2nd person **plural**, where a singular or 3rd-person nominal regularly
      names one member of the group the verb agrees with — comitative "e io con lui / **volgemmo**
      i passi", inclusive "e amendue / **mostravam**", "uno innanzi altro **andavamo**". Only the
      plural allows this, so a singular head stays in scope;
    - either row carries a hand-verified `_AGREEMENT_EXEMPT_FLAGS` flag in its Layer-2 `note`
      (`AD_SENSUM`, `FOREIGN`) — the two classes no structural rule can state without importing a
      lexicon or a language identifier;
    - the subject is a **distributive** pronoun (`_DISTRIBUTIVE_LEMMAS`) under a plural head, which
      resumes the plural one member at a time: "vanno a vicenda **ciascuna** al giudizio";
    - the subject phrase **coordinates internally** — a `cc` child alongside an `nmod`/`conj`/
      `appos` child — under a plural head: "e l'uno e l'altro **coro**" is two choirs on one noun;
    - the plural head carries a **comitative** `con`-phrase and the subject is singular: "necesse
      con contingente … **fenno**". The third-person case of the 1/2-plural exclusion above;
    - the plural subject is **quantified** into a single measure — a `nummod` child, or a
      `_QUANTITY_LEMMAS` determiner — under a singular head: "cento miglia di corso nol **sazia**",
      "mille dugento con sessanta sei / anni **compié**", "non **è** molt' anni";
    - the head carries an `attr` **predicate nominal** agreeing with it while the subject does not,
      the attraction of a copula to its complement: "La prova … **son** l'opere seguite";
    - the head carries an **impersonal `si`** (`expl:impers`, or an `expl` Layer 2 notes as
      `impersonal`) with a plural subject postposed after it: "non si **convenia** più dolci salmi".
    """
    if morph_rows is None:
        return []

    children: dict[tuple[int, int], list[DepRow]] = {}
    for row in all_rows:
        children.setdefault((row.head_line, row.head_token), []).append(row)

    violations: list[Violation] = []
    for row in all_rows:
        if row.deprel not in _NSUBJ_DEPRELS:
            continue
        head = (row.head_line, row.head_token)
        verdict, feature = subject_agreement(
            (row.line, row.token), head, morph_rows, children)
        if verdict != "disagree":
            continue
        head_morph = _morph_at(morph_rows, *head)
        violations.append(
            Violation(row.line, "tag",
                      f"{row.deprel} {row.line}.{row.token} {row.word!r} disagrees with head "
                      f"{head[0]}.{head[1]} {head_morph.word!r}: {feature}")
        )
    return violations


# --- Noun-phrase role join (serve-time; Layer 3 <-> Layer 4) ------------------------


def index(data: dict[int, tuple[DepRow, ...]]) -> dict[tuple[int, int], DepRow]:
    """Flatten a loaded canto's rows into a `(line, token) -> DepRow` lookup."""
    return {(row.line, row.token): row for rows in data.values() for row in rows}


def np_role(span: Any, idx: dict[tuple[int, int], DepRow]) -> str:
    """A Layer-3 NP's clause function: the deprel of the Layer-4 row at its head token.

    Derived, not stored — `span` need only expose `.line`/`.head` (an `np.NPSpan`). Returns ""
    when no Layer-4 artifact covers that token."""
    row = idx.get((span.line, span.head))
    return row.deprel if row else ""


# An infinitive heads a noun phrase only when substantivized, with an article, a possessive, an
# adjective or a numeral of its own (`lo sperar`, `suo campare`, `falso veder`). A bare one heads
# a clause, labeled as one since patterns 25-26, so a Layer-3 span on it reads a clause as a
# noun phrase (docs/history/np/CORRECTIONS.md pattern 19).
_SUBSTANTIVE_DEPRELS = frozenset({"det", "det:poss", "amod", "nummod"})


def np_head_violations(
    spans_by_line: dict[int, Any],
    rows_by_line: dict[int, "list[DepRow] | tuple[DepRow, ...]"],
    morph_rows: dict[int, list[MorphRow]],
) -> list[Violation]:
    """Soft (`tag`) violations for Layer-3 spans headed by a bare infinitive.

    `spans_by_line` holds `np.NPSpan`s (anything with `.head`/`.text`); clitic mentions
    (`+lemma`) are skipped. A head is bare when no Layer-4 row hangs on it with a deprel in
    `_SUBSTANTIVE_DEPRELS`."""
    substantive = {
        (row.head_line, row.head_token)
        for rows in rows_by_line.values() for row in rows
        if row.deprel in _SUBSTANTIVE_DEPRELS
    }
    violations: list[Violation] = []
    for no, spans in sorted(spans_by_line.items()):
        rows = morph_rows.get(no) or []
        for span in spans:
            if span.text.startswith("+") or not (1 <= span.head <= len(rows)):
                continue
            if rows[span.head - 1].mood != "infinitive" or (no, span.head) in substantive:
                continue
            violations.append(Violation(
                no, "tag",
                f"NP {span.text!r} headed by the bare infinitive {rows[span.head - 1].word!r} "
                "(a clause; an NP needs an article, possessive, adjective or numeral on it)",
            ))
    return violations


# --- Artifact I/O --------------------------------------------------------------------

# Tab-separated: one row per alpha token. Rectangular and free of tabs/newlines, so plain TSV
# round-trips without quoting and keeps git diffs token-granular, exactly like Layer 2. No
# sentinel is needed (contrast Layer 3): every source line has >= 1 alpha token, so "rows
# present for this line" already means "processed".
_TSV_HEADER = ("line", "token", "word", "deprel", "head_line", "head_token")


def _artifact_path(canticle: str, number: int) -> Path:
    return DEP_DIR / canticle / f"{number:02d}.tsv"


artifact_path = _artifact_path


def write_dep(canticle: str, number: int, lines: list[tuple[int, list[DepRow]]]) -> Path:
    path = _artifact_path(canticle, number)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = ["\t".join(_TSV_HEADER)]
    for no, rows in lines:
        for row in sorted(rows, key=lambda r: r.token):
            out.append(
                "\t".join((str(no), str(row.token), row.word, row.deprel,
                           str(row.head_line), str(row.head_token)))
            )
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path


def has_dep(canticle: str, number: int) -> bool:
    return _artifact_path(canticle, number).exists()


def load_dep(canticle: str, number: int) -> dict[int, tuple[DepRow, ...]]:
    """Load a frozen dependency artifact: line-number -> DepRows (no model call)."""
    path = _artifact_path(canticle, number)
    if not path.exists():
        raise FileNotFoundError(path)
    grouped: dict[int, list[DepRow]] = {}
    for lineno, text in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if lineno == 0 or not text:  # header / blank
            continue
        cells = text.split("\t")
        cells += [""] * (len(_TSV_HEADER) - len(cells))  # tolerate dropped trailing blanks
        no = int(cells[0])
        grouped.setdefault(no, []).append(
            DepRow(line=no, token=int(cells[1]), word=cells[2], deprel=cells[3],
                   head_line=int(cells[4]), head_token=int(cells[5]))
        )
    return {no: tuple(rows) for no, rows in grouped.items()}


# Verbs whose personal clitic is a dative experiencer, not a reflexive (docs/history/dep/CORRECTIONS.md
# pattern 42): *mi parve*, *ti piace*, *mi convien*, *ti rimembra*. Their *si* (impersonal or
# passive) and a pleonastic *el* stay `expl`.
_EXPERIENCER_LEMMAS = frozenset({"parere", "sembrare", "piacere", "spiacere", "convenire",
                                 "rimembrare", "calere", "bisognare", "increscere", "giovare"})
_PERSONAL_CLITIC_LEMMAS = frozenset({"mi", "ti", "ci", "vi", "gli", "le", "li", "lo", "la", "me", "te"})


def _experiencer_dative_violations(
    all_rows: list[DepRow], morph_rows: dict[int, list[MorphRow]] | None
) -> list[Violation]:
    """A personal clitic on a verb of seeming, pleasing or befitting is its dative experiencer,
    `iobj` (*Inf.* 34:7 *veder mi parve*, *Par.* 24:38 *come ti piace*), as it is 75 times
    against 11 `expl` before pattern 42; `expl` is for reflexives, ethical datives and
    pronominal verbs (CORRECTIONS.md pattern 42; Layer 2-aware)."""
    if morph_rows is None:
        return []
    out = []
    for row in all_rows:
        if row.deprel != "expl":
            continue
        clitic = _morph_at(morph_rows, row.line, row.token)
        head = _morph_at(morph_rows, row.head_line, row.head_token)
        if clitic is None or head is None or "pronoun" not in clitic.pos:
            continue
        if clitic.lemma not in _PERSONAL_CLITIC_LEMMAS:
            continue
        if head.pos.split("+")[0] != "verb" or head.lemma.split("+")[0] not in _EXPERIENCER_LEMMAS:
            continue
        # Personal rimembrarsi (Inf. 16:12, i' me ne rimembri) contrasts
        # with the dative experiencer in ti rimembra (Inf. 11:79).
        if (head.lemma == "rimembrare" and head.person in {"1", "2"}
                and head.person == clitic.person and head.number
                and head.number == clitic.number):
            continue
        out.append(Violation(row.line, "tag",
                             f"expl {row.line}.{row.token} {row.word!r} on {head.lemma!r} "
                             f"{row.head_line}.{row.head_token} (a dative experiencer is iobj)"))
    return out


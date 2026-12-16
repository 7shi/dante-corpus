"""Layer-5 Canonical Rule Registry and live firing metrics."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    """A registered Layer-5 canonical derivation, normalization, or integrity rule."""

    id: str
    name: str
    kind: str
    description: str
    branch: str = ""
    ud_formulation: str = ""
    ja_name: str = ""
    ja_description: str = ""


class RuleRegistry:
    """Registry managing Layer-5 rules, active status, firing counts, and corpus samples."""

    def __init__(self, max_samples: int = 12) -> None:
        self._rules: dict[str, Rule] = {}
        self._disabled: set[str] = set()
        self._hits: Counter[str] = Counter()
        self._samples: dict[str, list[tuple[str, int, int, int]]] = {}
        self._context: tuple[str, int] | None = None
        self._max_samples = max_samples

    def register(
        self,
        id: str,
        name: str,
        kind: str,
        description: str,
        *,
        branch: str = "",
        ud_formulation: str = "",
        ja_name: str = "",
        ja_description: str = "",
    ) -> Rule:
        rule = Rule(
            id=id,
            name=name,
            kind=kind,
            description=description,
            branch=branch,
            ud_formulation=ud_formulation,
            ja_name=ja_name,
            ja_description=ja_description,
        )
        self._rules[id] = rule
        return rule

    def set_context(self, canticle: str, canto: int) -> None:
        self._context = (canticle, canto)

    def clear_context(self) -> None:
        self._context = None

    def is_enabled(self, id: str) -> bool:
        if id not in self._rules:
            raise KeyError(f"unregistered rule id: {id!r}")
        return id not in self._disabled

    def disable(self, id: str) -> None:
        if id not in self._rules:
            raise KeyError(f"unregistered rule id: {id!r}")
        self._disabled.add(id)

    def enable(self, id: str) -> None:
        self._disabled.discard(id)

    def reset_disabled(self) -> None:
        self._disabled.clear()

    def record_hit(self, id: str, pos: tuple[int, int] | None = None) -> None:
        if id not in self._rules:
            raise KeyError(f"unregistered rule id: {id!r}")
        self._hits[id] += 1
        if self._context is not None and pos is not None and pos != (0, 0):
            bucket = self._samples.setdefault(id, [])
            if len(bucket) < self._max_samples:
                entry = (self._context[0], self._context[1], pos[0], pos[1])
                if entry not in bucket:
                    bucket.append(entry)

    def hit_count(self, id: str) -> int:
        return self._hits[id]

    def samples(self, id: str) -> list[tuple[str, int, int, int]]:
        return list(self._samples.get(id, ()))

    def reset_hits(self) -> None:
        self._hits.clear()
        self._samples.clear()

    def get(self, id: str) -> Rule | None:
        return self._rules.get(id)

    def all_rules(self) -> list[Rule]:
        return list(self._rules.values())

    def rule(self, id: str, name: str, kind: str, description: str) -> Callable:
        """Decorator for registering a rule function."""
        rule = self.register(id, name, kind, description)

        def decorator(fn: Callable) -> Callable:
            fn._rule = rule  # type: ignore[attr-defined]
            return fn

        return decorator


RULES = RuleRegistry()


def rule_active(id: str, pos: tuple[int, int] | None = None) -> bool:
    """Check if rule `id` is enabled and record an actual firing event at `pos`."""
    if not RULES.is_enabled(id):
        return False
    RULES.record_hit(id, pos)
    return True


# Canonical Layer-5 Rule Catalog (28 rules across 3 Parts / 7 Sub-branches)
_RULES_CATALOG: list[dict[str, str]] = [
    # --- Part 1: Canonical Skeleton Schema & Derivation (1.1 - 1.3) ---
    {
        "id": "D1",
        "name": "clause_head_predicate",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "deprel in {root, ccomp, xcomp, csubj, csubj:pass, advcl, acl, acl:relcl, parataxis}",
        "description": "Clause-head token initiates a predicate tuple unless filtered or redirected to an overt copula verb.",
        "ja_name": "節主要部の述語認定",
        "ja_description": "節主要部ラベル（root, ccomp, xcomp, csubj, advcl, acl, acl:relcl, parataxis）を持つトークンを述語として認定する。",
    },
    {
        "id": "D2",
        "name": "verb_with_argument_predicate",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "is_verb_pos(pos) and deprel not in {aux, aux:pass, cop} and has child in ARG_DEPRELS",
        "description": "Non-auxiliary verb outside clause-head deprels that governs at least one core or oblique argument is promoted as a predicate.",
        "ja_name": "項を支配する非助動詞の述語昇格",
        "ja_description": "節主要部ラベルを持たない動詞であっても、助動詞・繋辞以外で中核項または斜格項を支配する場合は述語に昇格する。",
    },
    {
        "id": "D3",
        "name": "copular_verb_promotion",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "not is_verb_pos(head) and child.deprel == 'cop' and is_verb_pos(child) -> pred=child, attr=head",
        "description": "When a non-verbal predicate head carries an overt verbal copula (`cop`), the copula verb becomes the canonical predicate and takes the nominal/adjectival head as `attr`.",
        "ja_name": "繋辞動詞の正規述語昇格（コピュラ構文統一）",
        "ja_description": "名詞・形容詞等の非動詞主要部が動詞の繋辞（cop）を伴う場合、繋辞動詞を正規述語に昇格させ、補語を attr 項として統一表現する。",
    },
    {
        "id": "D4",
        "name": "secondary_xcomp_filter",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "deprel == 'xcomp' and not is_verb_pos(pos) and no ARG_DEPRELS / _AUX_DEPRELS children",
        "description": "Bare non-verbal `xcomp` complements (`parea fioco`) remain predicative complements of their matrix verb rather than minting redundant empty predicate tuples.",
        "ja_name": "二次述語形容詞・名詞（裸の xcomp）の重複述語抑止",
        "ja_description": "独自の項や助動詞を持たない非動詞の xcomp 補語（parea fioco の fioco 等）は主節動詞の補語に留め、空の重複述語タプルを生成しない。",
    },
    {
        "id": "D5",
        "name": "connective_and_orphan_filter",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "(pos == conjunction without args) or (non-verb head of 'orphan' child)",
        "description": "Argument-less conjunctions attached in clause-head slots and non-verbal heads of gapped `orphan` clauses are excluded from false predicate promotion.",
        "ja_name": "無項接続詞・空所化残余主要部の述語除外",
        "ja_description": "節主要部位置に置かれた項を持たない接続詞や、動詞省略節（orphan）の非動詞主要部が誤って述語化されるのを防ぐ。",
    },
    {
        "id": "D6",
        "name": "coordinate_predicate_promotion",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "deprel == 'conj' resolving to predicate and (is_verb_pos or has arg/aux child)",
        "description": "Coordinate `conj` dependents resolving to a clause predicate are promoted when verbal (including pass-2 finite verb conjuncts) or when governing arguments/auxiliaries.",
        "ja_name": "等位接続された述語の昇格",
        "ja_description": "述語に連なる等位要素（conj）のうち、動詞（第2パスの定形動詞を含む）または独自の項・繋辞を持つ要素を述語として昇格させる。",
    },
    {
        "id": "D7",
        "name": "core_and_clausal_arguments",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "nsubj/csubj -> subj; obj -> obj; iobj -> iobj; attr -> attr; xcomp -> xcomp; ccomp -> ccomp",
        "description": "Direct UD core and clausal dependents map onto canonical skeleton roles, redirecting clausal targets through `D3` copula promotion.",
        "ja_name": "中核項および節補部のロール導出",
        "ja_description": "UDの中核項（nsubj/csubj→subj, obj, iobj, attr）および節補部（xcomp, ccomp）を正規ロールへ写像し、節補部の参照先は D3 の繋辞昇格に連動させる。",
    },
    {
        "id": "D8",
        "name": "prepositional_oblique_qualification",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "deprel in {obl, obl:agent} -> obl:<prep_lemma> (via case child) or bare obl",
        "description": "Oblique dependents (`obl`, `obl:agent`) carry `obl:<prep>` qualified by their governing preposition lemma, or bare `obl` when preposition-less.",
        "ja_name": "前置詞斜格のレンマ修飾と裸斜格の導出",
        "ja_description": "斜格項（obl, obl:agent）に前置詞（case 子ノード）がある場合は正規化レンマ付きの obl:<prep> とし、前置詞がない場合は裸の obl とする。",
    },
    {
        "id": "D9",
        "name": "auxiliary_stranded_arguments",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "non-subj ARG_DEPRELS attached to aux/cop child (or inverted non-verb cop child)",
        "description": "Arguments attached to an auxiliary/copula token in periphrasis (and inverted non-verbal `cop` complements) are collected onto the governing predicate.",
        "ja_name": "助動詞・繋辞側に付着した項の回収",
        "ja_description": "迂言形の助動詞・繋辞トークンに付着した非主語項（および逆向きに cop 付与された名詞・形容詞補語）を述語本体へ回収する。",
    },
    {
        "id": "D10",
        "name": "fused_enclitic_arguments",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "verb+pronoun with case in {accusative->obj, dative->iobj, ablative/locative->obl}",
        "description": "Distinct-participant enclitic pronouns fused onto a verb (`Rispuosemi`, `dipartilla`, `faccel`) are derived as self-positioned arguments from the `case/` annex, excluding `reflexive` voice markers; one fused onto an `aux`/`aux:pass` (`averlo visto`, `potert' … far`) is an argument of the predicate the auxiliary serves.",
        "ja_name": "動詞接合代名詞（エンクリティック）項の導出",
        "ja_description": "動詞に融合した接合代名詞（Rispuosemi, dipartilla, faccel 等）について、case アネックスの格に基づき独立参与者の項（obj, iobj, obl）を導出する（再帰態マーカー reflexive は除外）。助動詞（aux/aux:pass）に融合した接語（averlo visto, potert' … far 等）は、その助動詞が仕える述語の項とする。",
    },
    {
        "id": "D11",
        "name": "expletive_clitic_participants",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "deprel == 'expl' with non-reflexive case in {dative->iobj, accusative->obj, ablative/locative->obl}",
        "description": "Separate `expl`-tagged clitics that `case/` identifies as distinct participants (`sen`, ethical dative `mi`, locative `ci`/`vi`) become arguments, while inherent `reflexive` clitics (`mi ritrovai`) are excluded.",
        "ja_name": "分離接語（expl）における独立参与者の抽出と再帰接語の統一除外",
        "ja_description": "Layer 4 で expl とされた接語のうち、case アネックスが独立参加者（与格・対格・奪格・処格）と判定したものを項として復元し、純粋な再帰マーカー（reflexive）は一貫して除外する。",
    },
    {
        "id": "D12",
        "name": "case_corroborated_clitic_role",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "pronoun in {obj, iobj} disambiguated by case/ in {accusative->obj, dative->iobj}",
        "description": "Single-slot pronoun arguments attached as `obj` or `iobj` take their definitive `obj`/`iobj` role from `case/` when Layer 4's accusative/dative label disagrees.",
        "ja_name": "代名詞格アネックスによる直接・間接目的語ロールの確定",
        "ja_description": "代名詞の obj / iobj について、Layer 4 の依存ラベルと case アネックスの単一格（accusative / dative）が食い違う場合、格アネックスに従ってロールを確定する。",
    },
    {
        "id": "D13",
        "name": "coordinate_subject_inheritance",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "unsubordinated verbal conj takes the overt subj of the nearest earlier conjunct (earlier sibling conj nearest first, then the first conjunct, then outward through nested coordination; cut at a mark-bearing conjunct or, for an asyndetic conj, at a non-verbal donor; none for an impersonal-si conj or an impersonal predicate with a clausal complement)",
        "description": "An unsubordinated verbal `conj` predicate without its own subject inherits the overt subject of the nearest earlier conjunct: the earlier sibling conjuncts nearest first, then the first conjunct (every conjunct attaches to the first), then outward through a nested coordination; a subordinated (`mark`-bearing) conjunct stops the search. A conjunct with an impersonal `si` (`expl:impers`, or `expl` flagged `impersonal` in Layer 2), or an impersonal predicate (`convenire`, `bisognare`, `occorrere`) with a clausal complement, inherits nothing; a conjunct without its own `cc` stops at a non-verbal donor.",
        "ja_name": "等位動詞間の主語継承と境界遮断",
        "ja_description": "主語を持たない非従属の等位動詞（conj）は、直前の等位項から顕在主語を継承する。探す順は、手前の兄弟の等位項（近い順）、次に第1等位項（等位項はすべて第1等位項に付く）、さらに入れ子の等位構造の外側である。従属接続詞（mark）を持つ等位項に当たれば継承を遮断する。非人称の si（expl:impers、または Layer 2 で impersonal 指定の expl）を持つ等位動詞や、節補語を持つ非人称述語（convenire、bisognare、occorrere）は継承しない。自身の cc を持たない等位項は、非動詞の供給元で探索を止める。",
    },
    {
        "id": "D14",
        "name": "finite_pro_drop_subject",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "finite verb (own person or finite aux/cop) without overt/inherited subj -> subj=(0, 0)",
        "description": "Every finite predicate still lacking an overt or inherited subject receives an explicit pro-drop null subject `subj = (0, 0)` (`∅`).",
        "ja_name": "定形述語におけるゼロ主語（Pro-Drop ∅）の付与",
        "ja_description": "顕在主語も継承主語も持たない定形述語（自身の活用または定形助動詞により人称を持つもの）に対し、明示的なゼロ主語 subj = (0, 0)（∅）を付与する。",
    },
    {
        "id": "D15",
        "name": "gapped_conjunct_remnants",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "gapped conj + orphan children paired onto matrix argument slots (pro-drop ∅ queued last); a gapped first conjunct fills the slots of its nearest full conj predicate only; a gapped conj of an argument takes that argument's role",
        "description": "Coordinate gapped clauses (`conj` governing `orphan` remnants) fill the matrix predicate's argument slots a second time, matching prepositional slots first and placing `∅` behind overt slots. When the gapped clause comes first it heads the coordination, and its remnants fill the slots of the nearest full predicate among its `conj` children, not of later conjuncts or of the predicate it hangs on. When the gapped conjunct hangs on the argument it parallels, it takes that argument's role and only its orphans are paired, never onto the subject. A prepositional remnant with no parallel slot is an oblique of its own; a verbal remnant pairs only with a clausal slot of its own mood (an article makes it nominal); an adverbial remnant fills no slot.",
        "ja_name": "動詞省略（Gapping）等位節の残余項スロット割り当て",
        "ja_description": "動詞が省略された等位節（orphan 子ノードを持つ conj）の残余要素を主節述語の項スロットへ再割り当てする（前置詞一致を優先し、ゼロ主語スロットは末尾に回す）。動詞省略節が先に来て等位構造の主要部になる場合は、その conj のうち最も近い完全な述語の項スロットへだけ割り当てる（後続の conj や、省略節が付く述語には割り当てない）。動詞省略節が並行する項に conj として付く場合は、その項の役割を引き継ぎ、orphan だけを（主語以外の）スロットへ割り当てる。対応するスロットのない前置詞付き残余は独自の斜格とし、動詞の残余は同じ法の節スロットとだけ組み（冠詞が付けば名詞扱い）、副詞の残余はスロットを埋めない。",
    },
    {
        "id": "D16",
        "name": "gapped_remnant_case_claim",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "gapped remnant with case/ in {nominative->subj, accusative->obj, dative->iobj}",
        "description": "Before positional slot pairing in `D15`, any gapped remnant with a pronoun `case/` value claims its matching core slot regardless of surface word order.",
        "ja_name": "格アネックスによる省略節残余項のスロット優先確定",
        "ja_description": "交差配列や倒置を含む動詞省略節において、語順による割り当ての前に case アネックスの格（主格・対格・与格）を用いて残余代名詞のスロットを確定する。",
    },
    # --- Part 2: Subject Resolution & Cross-Layer Normalization (2.1 - 2.2) ---
    {
        "id": "S1",
        "name": "pro_drop_referent_resolution",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "derived subj == (0, 0) licensed to resolve to concrete in-unit nominal/pronoun unless subject_agreement == 'disagree'",
        "description": "Where mechanical derivation yields only pro-drop `∅`, the skeleton licenses a concrete in-unit subject token when grammatically resolved, but not one that Layer 2 says disagrees with the verb in person or number (a vocative addressee, the speaker of a quoted imperative), nor one that Layer 4 attaches as a function word (`mark`, `advmod`, `cc`, `case`, `det`, `aux`: a conjunction *che*, a comparative *tal*); a clausal subject is not tested for agreement.",
        "ja_name": "ゼロ主語（∅）の文内具体主語への解決認可",
        "ja_description": "機械導出がゼロ主語（0, 0）となる箇所において、同一ユニット内に文脈・統語上特定可能な具体主語トークンがある場合はその解決値を認可する。ただし Layer 2 で動詞と人称・数が一致しない主語（命令形の呼びかけ相手、引用された命令の話者など）や、Layer 4 が機能語（`mark`・`advmod`・`cc`・`case`・`det`・`aux`。接続詞の che、比較の tal など）として付ける語は認可しない。節主語は一致を判定しない。",
    },
    {
        "id": "S2",
        "name": "non_finite_control_resolution",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "non-finite xcomp/advcl/ccomp inherits controller from matrix {subj, obj, iobj, obl, +pronoun}",
        "description": "Non-finite predicates (infinitives, gerunds, participles) lacking a local `nsubj` resolve their subject along the governing control/raising chain (including fused-clitic controllers).",
        "ja_name": "非定形述語のコントロール・繰り上げ主語解決",
        "ja_description": "局所主語を持たない不定詞・ジェルンディオ・分詞について、主節側のコントロール連鎖（主語・目的語・斜格・接合代名詞）から主語を解決する。",
    },
    {
        "id": "S3",
        "name": "adnominal_participle_subject",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "deprel in {acl, acl:relcl} -> modified head nominal or co-indexed relative pronoun",
        "description": "Adnominal participles and reduced relative predicates (`acl`, `acl:relcl`) resolve their subject to the modified head nominal or its co-indexed relative pronoun.",
        "ja_name": "連体分詞・縮約関係節の被修飾名詞主語解決",
        "ja_description": "名詞を修飾する分詞節・関係節（acl, acl:relcl）において、被修飾主要部名詞（または同一指標の関係代名詞）を主語として解決する。",
    },
    {
        "id": "S4",
        "name": "coordinate_agreement_override",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "subject_agreement == 'disagree' or donor_predicate_disagrees -> drop D13 inherited subj",
        "description": "When a coordinate inherited subject (`D13`) clashes in person or number with the target verb or donor verb, the clashing subject is dropped in favor of `∅` or control resolution, whether or not the stored row repeats it; the stored row keeps the same subject only where the target verb itself agrees, and control resolution and the coordination-head match accept only a subject that agrees.",
        "ja_name": "人称・数不一致による等位継承主語の棄却と再解決",
        "ja_description": "等位継承された主語（D13）が対象動詞または供給元動詞と人称・数で矛盾する場合、保存行が同じ主語を持つかどうかにかかわらず、誤った継承主語を棄却してゼロ主語（∅）またはコントロール主語へ切り替える。保存行が同じ主語を保てるのは対象動詞自身と一致する場合だけで、コントロール解決と等位主要部の主語一致も一致する主語だけを認める。",
    },
    {
        "id": "N1",
        "name": "coordination_head_collapse",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "walk {conj, appos, flat, compound} within nominal domain to coordination head",
        "description": "Citations of coordinate conjuncts, appositions, or multi-token proper names (`flat`) normalize onto the primary coordination head without crossing into clausal verb chains.",
        "ja_name": "等位項・同格・複合固有名詞の主要部正規化",
        "ja_description": "等位接続された名詞項（conj）、同格（appos）、複数語固有名詞（flat）への引用を、節境界を越えない範囲で等位構造の先頭主要部へ正規化する。",
    },
    {
        "id": "N2",
        "name": "np_head_equivalence",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "Layer-3 NPSpan(start..end, head) unifies modifier/determiner attachment with NP head",
        "description": "When Layer 4's dependency edge and Layer 3's `NPSpan.head` land on different tokens of the same noun phrase, citations normalize onto a single canonical head.",
        "ja_name": "Layer 3 名詞句主要部と Layer 4 依存付着点の等価正規化",
        "ja_description": "同一の名詞句スパン内で Layer 3 の句主要部（head）と Layer 4 の依存付着トークンが異なる場合、同一項への引用として正規化する。",
    },
    {
        "id": "N3",
        "name": "multiword_preposition_stack",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "case head with fixed child (e.g. dinanzi a, in su, dietro a) -> governing nominal & head lemma",
        "description": "Complex multi-word prepositions connected via `fixed` edges resolve through the preposition stack to the governing nominal argument and primary preposition lemma.",
        "ja_name": "複合前置詞スタック（fixed 連鎖）の正規化",
        "ja_description": "fixed 関係で結ばれた複合前置詞（dinanzi a, in su, dietro a 等）を束ね、支配される名詞主要部と先頭前置詞レンマへ正規化する。",
    },
    {
        "id": "N4",
        "name": "preposition_lemma_canonicalization",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "articulated/archaic prepositions (nel->in, pel->per, sanza->senza, fra->tra, inver'->verso)",
        "description": "Articulated contractions and archaic poetic preposition spellings normalize onto a closed canonical `obl:<prep>` lemma vocabulary.",
        "ja_name": "冠詞融合・古語前置詞レンマの標準形正規化",
        "ja_description": "冠詞融合形（nel→in, del→di, pel→per）や詩的異表記（sanza→senza, inver'→verso, fra→tra）を統一された標準 obl:<prep> ロール名へ正規化する。",
    },
    # --- Part 3: Structural Integrity & Admissibility Gates (3.1) ---
    {
        "id": "V1",
        "name": "token_and_clausal_integrity",
        "kind": "integrity",
        "branch": "3.1",
        "ud_formulation": "in-unit bounds & word match; (0,0) only for subj/empty; arg==pred only for verb+pronoun; ccomp/xcomp in preds",
        "description": "Hard structural gate verifying token coordinates, surface word anchors, `(0, 0)` sentinel placement, fused-verb-only self-citation, and clausal target existence.",
        "ja_name": "トークン座標・語形一致・節補部参照先のハード整合性検証",
        "ja_description": "ユニット内のトークン範囲、表層語形の一致、ゼロ番地 (0,0) の主語限定、自己参照の接合代名詞動詞への限定、および ccomp/xcomp 参照先の述語実在性を厳格に検証する。",
    },
    {
        "id": "V2",
        "name": "nominal_and_adverbial_admissibility",
        "kind": "membership",
        "branch": "3.1",
        "ud_formulation": "arg in NP_heads | pronouns | predicates | adverbial_obl | ARG_DEPRELS",
        "description": "Every non-null core or oblique argument must head a Layer-3 NP, be a pronoun/relativizer, be an in-unit predicate, or occupy a licensed adverbial/UD argument position.",
        "ja_name": "項スロットの名詞句・代名詞・述語・副詞的斜格認容性ゲート",
        "ja_description": "すべての非ゼロ項が、Layer 3 名詞句主要部・代名詞・ユニット内述語・副詞的斜格・UD項位置のいずれかとして文法的に認容される位置にあることを検証する。",
    },
    {
        "id": "V3",
        "name": "single_role_per_argument_gate",
        "kind": "dual_role",
        "branch": "3.1",
        "ud_formulation": "|roles(pred, arg)| <= 1 unless licensed by V4 multi-slot fused clitic",
        "description": "Artifact self-consistency gate forbidding a single argument token from filling two distinct roles of the same predicate unless licensed by `V4`.",
        "ja_name": "同一述語における同一トークンの二重ロール禁止ゲート",
        "ja_description": "V4 で認可される複数代名詞融合形を除き、1つのトークンが同一述語に対して複数の異なる役割（subj と obj 等）を同時に担う自己矛盾を禁止する。",
    },
    {
        "id": "V4",
        "name": "multi_slot_fused_clitic_license",
        "kind": "dual_role",
        "branch": "3.1",
        "ud_formulation": "pos.count('pronoun') >= 2 with distinct supporting case/ slots (e.g. dative+accusative)",
        "description": "Tokens fusing two distinct-participant pronouns (`gliel'`, `faccel`, `dammelo`) corroborated by multi-slot `case/` values legitimately fill two argument roles on one predicate.",
        "ja_name": "複数代名詞融合トークン（二重接語）の複数ロール認可",
        "ja_description": "2つの代名詞が融合したトークン（gliel', faccel 等）について、case アネックスの複数スロット（dative+accusative 等）が裏付ける場合に限り同一述語での2ロール充足を認可する。",
    },
    {
        "id": "V5",
        "name": "reflexive_clitic_subject_gate",
        "kind": "membership",
        "branch": "3.1",
        "ud_formulation": "role == subj and arg != (0,0) => not (deprel(arg) ~ expl* and case(arg) ~ reflexive*)",
        "description": "An overt subject never cites a reflexive `expl` clitic (*si*, *mi*, *ti*): the clitic stays out of argument slots, and the subject is overt elsewhere or pro-dropped. A clitic fused onto an infinitive that is itself a clausal subject (`nsubj`) is not affected.",
        "ja_name": "再帰接語の主語化禁止ゲート",
        "ja_description": "顕在主語（subj）は再帰の expl 接語（si, mi, ti）を指してはならない。接語は項スロットに入らず、主語は別に顕在するかゼロ主語となる。接語が融合した不定詞そのものが節主語（nsubj）となる場合は対象外。",
    },
]

for _entry in _RULES_CATALOG:
    RULES.register(
        _entry["id"],
        _entry["name"],
        _entry["kind"],
        _entry["description"],
        branch=_entry["branch"],
        ud_formulation=_entry["ud_formulation"],
        ja_name=_entry["ja_name"],
        ja_description=_entry["ja_description"],
    )

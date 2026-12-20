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
        "description": "Admit a clause head after D5 and D4. Use its promoted copulas when D3 supplies them.",
        "ja_name": "節主要部の述語認定",
        "ja_description": "D5 と D4 の除外条件を適用した後、節主要部を述語にする。D3 で繋辞が昇格していれば、その繋辞を述語にする。",
    },
    {
        "id": "D2",
        "name": "verb_with_argument_predicate",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "is_verb_pos(pos) and deprel not in {aux, aux:pass, cop} and has child in ARG_DEPRELS",
        "description": "After the first coordination pass, add any remaining verb with an argument child unless its relation is auxiliary or copular.",
        "ja_name": "項を支配する非助動詞の述語昇格",
        "ja_description": "最初の等位関係の判定後、項を子に持つ未採用の動詞を加える。助動詞・繋辞の依存関係を持つものは除く。",
    },
    {
        "id": "D3",
        "name": "copular_verb_promotion",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "not is_verb_pos(head) and child.deprel == 'cop' and is_verb_pos(child) -> pred=child, attr=head",
        "description": "Promote each verbal copula of a nonverbal host and cite the host as attr. Redirect clausal links to the last copula. Its own subject takes precedence over the host’s subject.",
        "ja_name": "繋辞動詞の正規述語昇格（コピュラ構文統一）",
        "ja_description": "非動詞の主要部に付く各繋辞動詞を昇格させ、主要部を attr とする。節への参照は最後の繋辞に向ける。その繋辞自身の主語を主要部の主語より優先する。",
    },
    {
        "id": "D4",
        "name": "secondary_xcomp_filter",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "xcomp + no verbal tag + no child in ARG_DEPRELS or _AUX_DEPRELS -> skip D1",
        "description": "Skip clause-head promotion for a nonverbal or untagged xcomp without argument or auxiliary children. D7 assigns the final role after copula redirection.",
        "ja_name": "二次述語形容詞・名詞（裸の xcomp）の重複述語抑止",
        "ja_description": "非動詞または形態情報のない xcomp が項・助動詞・繋辞を子に持たなければ、節主要部としての昇格を見送る。繋辞への参照の振り替え後に D7 が最終的な役割を決める。",
    },
    {
        "id": "D5",
        "name": "connective_and_orphan_filter",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "(pos == conjunction without args) or (non-verb head of 'orphan' child)",
        "description": "Skip conjunctions without argument children and nonverbal or untagged heads of orphan dependents in the clause-head pass.",
        "ja_name": "無項接続詞・空所化残余主要部の述語除外",
        "ja_description": "項を持たない接続詞と、orphan の主要部で非動詞または形態情報のないものを節主要部の候補から除く。",
    },
    {
        "id": "D6",
        "name": "coordinate_predicate_promotion",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "deprel == 'conj' resolving to predicate and (is_verb_pos or has arg/aux child)",
        "description": "Follow the coordination chain to a predicate, copular host or clause head. Exclude conjunctions and gapped conjuncts. Nonverbs need an argument or auxiliary child. The second pass admits only person-marked verbs.",
        "ja_name": "等位接続された述語の昇格",
        "ja_description": "等位関係を述語・繋辞の主要部・節主要部までたどる。接続詞と動詞省略節の等位項は除く。非動詞には項・助動詞・繋辞のいずれかの子が必要。2回目は人称情報のある動詞に限る。",
    },
    {
        "id": "D7",
        "name": "core_and_clausal_arguments",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "xcomp -> xcomp if predicate else attr, ccomp -> ccomp if predicate else obj",
        "description": "Map nominal and clausal subjects to subj, including passive variants. Preserve obj and iobj subject to D12. Read legacy attr directly. Redirect clausal targets via D3 before testing membership in the predicate set.",
        "ja_name": "中核項および節補部のロール導出",
        "ja_description": "受動を含む名詞主語・節主語を subj とする。obj と iobj は D12 の補正を除き維持し、旧形式の attr はそのまま読む。D3 で参照先を振り替えた後、述語なら xcomp・ccomp を維持し、述語集合の外ならそれぞれ attr・obj とする。",
    },
    {
        "id": "D8",
        "name": "prepositional_oblique_qualification",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "deprel in {obl, obl:agent} -> obl:<prep_lemma> (via case child) or bare obl",
        "description": "Use the first case child by token index. Take the first lemma component before + and normalize it. Use plain obl when no lemma is available.",
        "ja_name": "前置詞斜格のレンマ修飾と裸斜格の導出",
        "ja_description": "トークン番号順で最初の case の子から、+ より前の見出し語を取り出して正規化する。見出し語がなければ単独の obl とする。",
    },
    {
        "id": "D9",
        "name": "auxiliary_stranded_arguments",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "non-subj ARG_DEPRELS attached to aux/cop child (or inverted non-verb cop child)",
        "description": "For a predicate outside the promoted copula path, recover non-subject argument relations absent from its direct children. An inverted nonverbal cop child supplies attr.",
        "ja_name": "助動詞・繋辞側に付着した項の回収",
        "ja_description": "昇格した繋辞以外の述語では、直属の子に同じ依存関係がない主語以外の項を助動詞などから回収する。逆向きに付いた非動詞の cop の子は attr とする。",
    },
    {
        "id": "D10",
        "name": "fused_enclitic_arguments",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "verb+pronoun with case in {accusative->obj, dative->iobj, ablative/locative->obl}",
        "description": "Read participant slots on a verb fused with pronouns. Cite the verb itself or the attached auxiliary carrying the pronouns. Skip auxiliaries promoted by D3.",
        "ja_name": "動詞接合代名詞（エンクリティック）項の導出",
        "ja_description": "代名詞と融合した動詞の格スロットを読み、述語自身または代名詞を含む助動詞を参照する。D3 で昇格した繋辞は助動詞として扱わない。",
    },
    {
        "id": "D11",
        "name": "expletive_clitic_participants",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "deprel == 'expl' with non-reflexive case in {dative->iobj, accusative->obj, ablative/locative->obl}",
        "description": "For an expl child, add one argument per recognized participant slot. Reflexive and vocative slots contribute none.",
        "ja_name": "分離接語（expl）における独立参与者の抽出と再帰接語の統一除外",
        "ja_description": "expl の子について、参与者を示す格スロットごとに項を加える。再帰と呼格のスロットからは項を作らない。",
    },
    {
        "id": "D12",
        "name": "case_corroborated_clitic_role",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "direct object role conflicts with one accusative or dative slot",
        "description": "Switch obj to iobj for a single dative slot or iobj to obj for a single accusative slot. Multi-slot tokens bypass this correction.",
        "ja_name": "代名詞格アネックスによる直接・間接目的語ロールの確定",
        "ja_description": "格スロットが1つだけなら、与格の obj を iobj に、対格の iobj を obj に直す。複数スロットには適用しない。",
    },
    {
        "id": "D13",
        "name": "coordinate_subject_inheritance",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "unsubordinated verbal conj takes the overt subj of the nearest earlier conjunct (earlier sibling conj nearest first, then the first conjunct, then outward through nested coordination; cut at a mark-bearing conjunct or, for an asyndetic conj, at a non-verbal donor; none for an impersonal-si conj or an impersonal predicate with a clausal complement)",
        "description": "A subjectless verbal conjunct searches earlier siblings before the coordination head. A marked donor stops the search. Exclude marked and impersonal recipients and restrict asyndetic inheritance from nominal donors.",
        "ja_name": "等位動詞間の主語継承と境界遮断",
        "ja_description": "主語を欠く等位動詞では、先行する兄弟を近い順に調べてから等位構造の主要部を調べる。mark のある供給元で探索を打ち切る。mark を持つ述語や非人称述語は継承せず、接続詞のない場合は名詞述語からの継承を制限する。",
    },
    {
        "id": "D14",
        "name": "finite_pro_drop_subject",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "finite verb (own person or finite aux/cop) without overt/inherited subj -> subj=(0, 0)",
        "description": "If no subject was found, a person feature on the predicate or an auxiliary or copula child of the predicate or host licenses subj at (0, 0).",
        "ja_name": "定形述語におけるゼロ主語（Pro-Drop ∅）の付与",
        "ja_description": "主語が見つからず、述語自身、または述語かその主要部に付く助動詞・繋辞に人称情報があれば、subj に (0, 0) を与える。",
    },
    {
        "id": "D15",
        "name": "gapped_conjunct_remnants",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "gapped conj + orphan children paired onto matrix argument slots (pro-drop ∅ queued last); a gapped first conjunct fills the slots of its nearest full conj predicate only; a gapped conj of an argument takes that argument's role",
        "description": "Coordinate gapped clauses (`conj` governing `orphan` remnants) fill the matrix predicate's argument slots a second time, matching prepositional slots first and placing `∅` behind overt slots. When the gapped clause comes first it heads the coordination, and its remnants fill the slots of the nearest full predicate among its `conj` children, not of later conjuncts or of the predicate it hangs on. When the gapped conjunct hangs on the argument it parallels, it takes that argument's role and only its orphans are paired, never onto the subject. A prepositional remnant with no parallel slot is an oblique of its own; a verbal remnant pairs only with a clausal slot of its own mood (an article makes it nominal); an adverbial remnant fills no slot.",
        "ja_name": "動詞省略（Gapping）等位節の残余項スロット割り当て",
        "ja_description": "動詞省略節の残余要素を主節の項に対応させる。前置詞の一致を優先しゼロ主語を最後に回す。省略節が先頭なら最も近い完全な等位述語を使う。対応する項に直接付く等位項はその役割を引き継ぎ、残りの orphan は主語以外に割り当てる。対応のない前置詞句は独立した斜格とする。動詞は同じ法の節に合わせ、冠詞付きなら名詞扱いとし、副詞は割り当てない。",
    },
    {
        "id": "D16",
        "name": "gapped_remnant_case_claim",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "single slot: ablative or locative -> obl, otherwise unique matching subj, obj or iobj",
        "description": "Before positional pairing, ignore multi-slot case values. Assign ablative and locative remnants to bare obl. For other values, claim a core slot only if exactly one remaining slot matches.",
        "ja_name": "格アネックスによる省略節残余項のスロット優先確定",
        "ja_description": "語順による割り当ての前に単一格の残余要素を調べる。奪格・処格は単独の obl とする。それ以外は適合する中核項の空きがちょうど1つの場合に限り割り当てる。",
    },
    # --- Part 2: Subject Resolution & Cross-Layer Normalization (2.1 - 2.2) ---
    {
        "id": "S1",
        "name": "pro_drop_referent_resolution",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "derived subj == (0, 0) licensed to resolve to concrete in-unit nominal/pronoun unless subject_agreement == 'disagree'",
        "description": "Compare a derived null subject with an omitted, null or concrete subject. A concrete citation must pass the nominal and agreement checks. Unknown agreement alone does not exclude it.",
        "ja_name": "ゼロ主語（∅）の文内具体主語への解決認可",
        "ja_description": "導出したゼロ主語に対して、主語の記載なし、ゼロ主語、具体的な参照先を許容する。具体的な参照先には名詞性と一致の検査を行う。一致が不明というだけでは除外しない。",
    },
    {
        "id": "S2",
        "name": "non_finite_control_resolution",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "non-finite xcomp/advcl/ccomp inherits controller from matrix {subj, obj, iobj, obl, +pronoun}",
        "description": "When derivation supplies no subject, test a proposed subject against reachable controllers or the null coordinate. An unresolved search leaves the candidate set open. N1 and N2 can license equivalent citations.",
        "ja_name": "非定形述語のコントロール・繰り上げ主語解決",
        "ja_description": "導出に主語がなければ、提案された主語を到達可能な制御元とゼロ座標に照らす。探索で解決できない場合は候補集合を限定しない。N1・N2 による等価な参照も認める。",
    },
    {
        "id": "S3",
        "name": "adnominal_participle_subject",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "deprel in {acl, acl:relcl} -> modified head nominal or co-indexed relative pronoun",
        "description": "Use the adnominal control search for acl and acl:relcl, looking through a promoted copula to its host. Check a proposed subject against the resulting candidates.",
        "ja_name": "連体分詞・縮約関係節の被修飾名詞主語解決",
        "ja_description": "acl・acl:relcl では連体修飾の主語候補を探索する。昇格した繋辞からは主要部に戻り、提案された主語を候補と照合する。",
    },
    {
        "id": "S4",
        "name": "coordinate_agreement_override",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "subject_agreement == 'disagree' or donor_predicate_disagrees -> drop D13 inherited subj",
        "description": "On an agreement clash, allow a null or absent subject. Retain the inherited citation if only the donor clashes and the target does not disagree.",
        "ja_name": "人称・数不一致による等位継承主語の棄却と再解決",
        "ja_description": "一致に矛盾があればゼロ主語または主語の記載なしを認める。供給元だけに矛盾があり、対象述語とは矛盾しなければ、継承した参照先を維持できる。",
    },
    {
        "id": "N1",
        "name": "coordination_head_collapse",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "walk {conj, appos, flat, compound} within nominal domain to coordination head",
        "description": "Citations of coordinate conjuncts, appositions, or multi-token proper names (`flat`) normalize onto the primary coordination head without crossing into clausal verb chains.",
        "ja_name": "等位項・同格・複合固有名詞の主要部正規化",
        "ja_description": "名詞の等位関係・同格・flat・compound を主要部までたどり、節の動詞連鎖に踏み込まない範囲で参照先を正規化する。",
    },
    {
        "id": "N2",
        "name": "np_head_equivalence",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "both citations in [start, end] and one equals NPSpan.head",
        "description": "Compare two distinct token citations inside a single nominal span on the same line. One citation must be the head of that span.",
        "ja_name": "Layer 3 名詞句主要部と Layer 4 依存付着点の等価正規化",
        "ja_description": "同じ行の1つの名詞句に含まれる異なる2位置を比較する。どちらかがその名詞句の主要部である場合に限り等価とする。",
    },
    {
        "id": "N3",
        "name": "multiword_preposition_stack",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "first case marker has a fixed child -> record event only",
        "description": "Record a fixed child of the selected case marker. D8 still uses the marker lemma when this counter is disabled.",
        "ja_name": "前置詞標識に付く fixed の計測",
        "ja_description": "選択した case 標識に fixed の子があることを記録する。この計測を無効にしても D8 は標識の見出し語を使う。",
    },
    {
        "id": "N4",
        "name": "preposition_lemma_canonicalization",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "articulated/archaic prepositions (nel->in, pel->per, sanza->senza, fra->tra, inver'->verso)",
        "description": "Normalize preposition variants using the lemma table. Count changed spellings and compound lemmas. D8 splits off the first component independently.",
        "ja_name": "冠詞融合・古語前置詞レンマの標準形正規化",
        "ja_description": "対応表で前置詞の異形を正規化する。表記が変わった場合と複合見出し語を数える。先頭成分の切り出しは D8 が独立して行う。",
    },
    # --- Part 3: Structural Integrity & Admissibility Gates (3.1) ---
    {
        "id": "V1",
        "name": "token_and_clausal_integrity",
        "kind": "integrity",
        "branch": "3.1",
        "ud_formulation": "in-unit bounds & word match; (0,0) only for subj/empty; arg==pred only for verb+pronoun; ccomp/xcomp in preds",
        "description": "Check sentinel placement, predicate spelling, duplicate rows, self-reference and argument bounds. Require xcomp and ccomp targets to be predicates. Role vocabulary is checked separately.",
        "ja_name": "トークン座標・語形一致・節補部参照先のハード整合性検証",
        "ja_description": "番兵行の配置、述語の語形、重複行、自己参照、項の座標範囲を検査する。xcomp と ccomp は述語を指す必要がある。役割の語彙は別に検査する。",
    },
    {
        "id": "V2",
        "name": "nominal_and_adverbial_admissibility",
        "kind": "membership",
        "branch": "3.1",
        "ud_formulation": "arg in NP_heads | pronouns | predicates | adverbial_obl | ARG_DEPRELS",
        "description": "Check non-null subject, object and oblique citations against nominal heads, pronouns, predicates and dependency arguments. Allow supported adverbs, fused forms, auxiliary and coordination links and eligible marker slots. Skip attr and clausal complements.",
        "ja_name": "項スロットの名詞句・代名詞・述語・副詞的斜格認容性ゲート",
        "ja_description": "ゼロ座標以外の主語・目的語・斜格を、名詞句主要部、代名詞、述語、依存関係上の項と照合する。条件を満たす副詞、融合形、助動詞・等位関係経由の参照、節標識位置の項も認める。attr と節補部は対象外。",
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
        "ud_formulation": "multiple pronoun components + compatible role pair and slot evidence when available",
        "description": "Require at least two pronoun components. Check distinct supporting slots when case data exists. Without a case entry, allow obj paired with iobj or obl:a.",
        "ja_name": "複数代名詞融合トークン（二重接語）の複数ロール認可",
        "ja_description": "代名詞成分が2つ以上あることを要求する。格情報があれば異なるスロットによる裏付けを調べる。格の記載がなければ obj と iobj または obl:a の組を認める。",
    },
    {
        "id": "V5",
        "name": "reflexive_clitic_subject_gate",
        "kind": "membership",
        "branch": "3.1",
        "ud_formulation": "overt subject + expl prefix + (missing case table or reflexive prefix) -> violation",
        "description": "Reject a subject on an expl-prefixed dependency with a reflexive case prefix. Without a case table, reject all expl-prefixed subject citations.",
        "ja_name": "再帰接語の主語化禁止ゲート",
        "ja_description": "依存関係が expl で始まり格が reflexive で始まるトークンを主語として認めない。格の表自体がなければ expl で始まるすべての主語参照を退ける。",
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

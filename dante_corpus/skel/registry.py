"""Canonical Rule Registry and live firing metrics."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    """A registered canonical derivation, normalization, or integrity rule."""

    id: str
    name: str
    kind: str
    description: str
    branch: str = ""
    ud_formulation: str = ""
    ja_name: str = ""
    ja_description: str = ""


class RuleRegistry:
    """Registry managing predicate rules, active status, firing counts, and corpus samples."""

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


# Canonical predicate rules
_RULES_CATALOG: list[dict[str, str]] = [
    # --- Part 1: Canonical Skeleton Schema & Derivation (1.1 - 1.3) ---
    {
        "id": "D1",
        "name": "clause_head_predicate",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "deprel in {root, ccomp, xcomp, csubj, csubj:pass, advcl, acl, acl:relcl, parataxis}",
        "description": "Admit any token bearing a UD clause-head relation (main root, clausal complement ccomp/xcomp, clausal subject csubj/csubj:pass, adverbial clause advcl, adnominal/relative clause acl/acl:relcl, or side-by-side parataxis) as a predicate once it passes filters D5 and D4; if the token is a nonverbal host with promoted copula verbs from D3, admit those copula verbs instead.",
        "ja_name": "節主要部の述語認定",
        "ja_description": "UD で節の主要部を表す依存関係（文の根 root、節補部 ccomp/xcomp、節主語 csubj/csubj:pass、副詞節 advcl、連体・関係節 acl/acl:relcl、並置節 parataxis）を持つトークンについて、D5 と D4 の除外条件を通過したものを述語として採用する。ただし非動詞の主要部に D3 で昇格した繋辞動詞がある場合は、非動詞ではなくその繋辞動詞を述語とする。",
    },
    {
        "id": "D2",
        "name": "verb_with_argument_predicate",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "is_verb_pos(pos) and deprel not in {aux, aux:pass, cop} and has child in ARG_DEPRELS",
        "description": "After the first coordination pass, promote any remaining lexical verb (excluding auxiliary aux/aux:pass and copula cop tokens) that directly governs at least one argument dependent, even when UD attached the verb itself under a non-clausal relation such as conj or an elliptical orphan.",
        "ja_name": "項を支配する非助動詞の述語昇格",
        "ja_description": "1回目の等位昇格（D6）の後、まだ述語に入っていない本動詞（助動詞 aux/aux:pass と繋辞 cop を除く）が自身の項（主語・目的語・補部・斜格）を子に持っていれば、その動詞自身の依存ラベルが conj や省略節の orphan 等であっても述語に加える。",
    },
    {
        "id": "D3",
        "name": "copular_verb_promotion",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "not is_verb_pos(head) and child.deprel == 'cop' and is_verb_pos(child) -> pred=child, attr=head",
        "description": "In UD, a copular clause like 'è cosa dura' makes the noun or adjective ('cosa') the head and hangs the verb 'essere' ('è') under it as cop. D3 reverses this for the skeleton: promote each verbal cop of a nonverbal host to predicate status, record the nonverbal host as its attr argument, redirect incoming clausal links and shared dependents to the last copula in text order, and let a copula's own subject override the host's subject.",
        "ja_name": "繋辞動詞の正規述語昇格（コピュラ構文統一）",
        "ja_description": "UD では『è cosa dura（つらいことだ）』のようなコピュラ文で名詞・形容詞（cosa）を親とし、動詞 essere（è）をその下に cop としてぶら下げる。D3 はこれを骨格用に反転させ、非動詞の親に付く各繋辞動詞を述語へ昇格させて元の親を attr 項とし、外から節へ向かう参照と共有の子を語順で最後の繋辞に引き継がせる（繋辞自身が主語を持つ場合は親の主語より優先する）。",
    },
    {
        "id": "D4",
        "name": "secondary_xcomp_filter",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "xcomp + no verbal tag + no child in ARG_DEPRELS or _AUX_DEPRELS -> skip D1",
        "description": "UD uses xcomp both for controlled verb clauses ('fé ... viver') and for bare secondary-predicate adjectives or nouns ('viver grame' = 'live miserable'). When an xcomp token is nonverbal (or untagged) and governs no argument or auxiliary/copula children of its own, D4 blocks it from becoming a separate predicate so D7 can attach it simply as attr on the governing verb.",
        "ja_name": "二次述語形容詞・名詞（裸の xcomp）の重複述語抑止",
        "ja_description": "UD は主語が外から制御される不定詞補部（fé ... viver）だけでなく、裸の二次述語形容詞・名詞（viver grame「惨めに暮らす」の grame）にも xcomp を使う。xcomp トークンが非動詞（または品詞未付与）で、かつ自身の項も助動詞・繋辞も子に持たない場合、D4 は別述語への昇格を抑止し、D7 で親述語の単なる attr（属性補語）として扱わせる。",
    },
    {
        "id": "D5",
        "name": "connective_and_orphan_filter",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "(pos == conjunction without args) or (non-verb head of 'orphan' child)",
        "description": "Filter out two non-predicates that can occupy clause-head positions in UD: pure conjunctions without argument children, and nonverbal (or untagged) tokens that UD promoted to stand for a verbless gapped clause governing orphan remnants (such as 'elli' in 'elli [orate] uno' at Inferno 19:114, whose remnants D15 later pairs onto the full verb).",
        "ja_name": "無項接続詞・空所化残余主要部の述語除外",
        "ja_description": "UD の木で節主要部のラベルを持ちながら実際には述語ではない2つのケースを除外する。(1) 項の子を持たない純粋な接続詞、(2) 動詞省略節（gapping）で空の動詞ノードを作らない UD の規約により節の代表位置へ繰り上げられ、orphan（残余要素）を子に従えている非動詞トークン（地獄篇 19:114 の elli など。残余要素は後で D15 が本動詞へ割り当てる）。",
    },
    {
        "id": "D6",
        "name": "coordinate_predicate_promotion",
        "kind": "derivation",
        "branch": "1.1",
        "ud_formulation": "deprel == 'conj' resolving to predicate and (is_verb_pos or has arg/aux child)",
        "description": "In UD, coordinated clauses ('guardai ... e vidi') attach the second and later predicates to the first via conj. D6 walks conj chains back to an admitted predicate, copular host, or clause head and promotes eligible conjuncts (excluding pure conjunctions, verbless gapped conjuncts with orphan children, and bare nonverbs lacking argument/auxiliary children; the post-D2 pass restricts promotion to person-marked finite verbs).",
        "ja_name": "等位接続された述語の昇格",
        "ja_description": "UD では並列された節（guardai ... e vidi「見上げて、そして見た」）の2番目以降の述語が先頭述語の下に conj として結ばれる。D6 は conj の連鎖をたどって既存の述語・繋辞主要部・節主要部に到達する等位要素を述語に昇格させる（接続詞、orphan を持つ動詞省略節、項や助動詞を持たない裸の非動詞は除外し、D2 後の2回目の走査では人称素性を持つ定形動詞のみを対象とする）。",
    },
    {
        "id": "D7",
        "name": "core_and_clausal_arguments",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "xcomp -> xcomp if predicate else attr, ccomp -> ccomp if predicate else obj",
        "description": "Map core and clausal UD dependents onto skeleton roles: merge active, passive, and clausal subjects (nsubj, nsubj:pass, csubj, csubj:pass) into subj; keep obj and iobj (subject to D12 case check) and legacy attr; and after redirecting clausal targets to promoted copulas via D3, keep xcomp/ccomp when the target is in the unit's predicate set or demote non-predicate targets from xcomp to attr and from ccomp to obj.",
        "ja_name": "中核項および節補部のロール導出",
        "ja_description": "UD の中核項・節補部を骨格のロールに写像する。能動・受動の名詞主語および節主語（nsubj, nsubj:pass, csubj, csubj:pass）はすべて subj に統合し、obj と iobj（D12 の格補正対象）および旧形式の attr は維持する。節補部は D3 による繋辞への参照振り替えを行った後、参照先が文内の述語集合に含まれれば xcomp・ccomp を維持し、述語集合の外なら xcomp を attr に、ccomp を obj に降格する。",
    },
    {
        "id": "D8",
        "name": "prepositional_oblique_qualification",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "deprel in {obl, obl:agent} -> obl:<prep_lemma> (via case child) or bare obl",
        "description": "Turn UD oblique dependents (obl and passive agent obl:agent) into preposition-qualified skeleton roles: inspect the oblique token's earliest preposition child (deprel=case), take its base lemma before '+' (e.g., articulated 'Nel' = 'in+il' -> 'in') normalized via N4 to produce obl:<lemma> (such as obl:in or obl:per), or emit bare obl when no case preposition is attached.",
        "ja_name": "前置詞斜格のレンマ修飾と裸斜格の導出",
        "ja_description": "UD の斜格従属語（obl および受動動作主 obl:agent）から前置詞付きの斜格ロールを作る。対象トークンに付く最初の前置詞の子（deprel=case）を見つけ、'+' より前の基本見出し語を取り出して N4 で正規化し（例: 冠詞融合形 Nel = in+il → obl:in）、前置詞の子が付いていなければ裸の obl とする。",
    },
    {
        "id": "D9",
        "name": "auxiliary_stranded_arguments",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "non-subj ARG_DEPRELS attached to aux/cop child (or inverted non-verb cop child)",
        "description": "For a lexical predicate outside D3 copula promotion, recover non-subject arguments that poetic word order or upstream parsing stranded on an auxiliary/copula child (aux, aux:pass, cop) whenever the main verb does not already have that relation, and record any inverted nonverbal cop dependent as attr.",
        "ja_name": "助動詞・繋辞側に付着した項の回収",
        "ja_description": "D3 の繋辞昇格以外の述語において、詩的語順などの影響で本動詞ではなく助動詞・繋辞の子（aux, aux:pass, cop）の側にぶら下がってしまった主語以外の項を（本動詞直下に同じ依存関係がまだない限り）本動詞の項として回収する。また依存方向が逆向きに付いた非動詞の cop 子があれば attr とする。",
    },
    {
        "id": "D10",
        "name": "fused_enclitic_arguments",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "verb+pronoun with case in {accusative->obj, dative->iobj, ablative/locative->obl}",
        "description": "Extract arguments from unstressed pronouns fused directly onto the end of a verb ('Rispuosemi' = rispondere+mi, 'venendomi' = venire+mi) or onto an unpromoted auxiliary serving the verb ('averlo visto'). Because the verb and pronoun share one token coordinate, D10 reads the token's pronoun case slots (accusative -> obj, dative -> iobj, ablative/locative -> obl) and cites that verb or auxiliary token itself.",
        "ja_name": "動詞接合代名詞（エンクリティック）項の導出",
        "ja_description": "動詞の語末に直接融合した接語代名詞（Rispuosemi = rispondere+mi、venendomi = venire+mi）や、述語を支える助動詞に融合した接語（averlo visto 等、ただし D3 で別述語に昇格した繋辞は除く）から項を抽出する。動詞と代名詞が1つのトークン座標を共有するため、代名詞の格スロット（対格 → obj、与格 → iobj、奪格・処格 → obl）を読み取ってその融合トークン自身を参照先とする。",
    },
    {
        "id": "D11",
        "name": "expletive_clitic_participants",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "deprel in {expl, expl:pass, expl:impers} with non-reflexive case in {dative->iobj, accusative->obj, ablative/locative->obl}",
        "description": "UD groups inherent reflexive markers ('mi ritrovai'), passive/impersonal 'si', and fused clitic clusters like 'sen' (si+ne in 'sen vanno') under expl, expl:pass, or expl:impers. D11 checks their pronoun case slots: reflexive and vocative slots add no argument, while each non-reflexive participant slot (such as ablative '+ne' = 'from there' -> obl) adds an explicit argument.",
        "ja_name": "分離接語（expl）における独立参与者の抽出と再帰接語の統一除外",
        "ja_description": "UD では本質的再帰接語（mi ritrovai の mi）、受動・非人称の si、および sen（si+ne）のような複合接語が expl・expl:pass・expl:impers にまとめられる。D11 はその代名詞格スロットを調べ、再帰格と呼格は項から除外する一方、独立した参与者を表す非再帰スロット（sen vanno に含まれる奪格 +ne「そこから」→ obl など）を項として追加する。",
    },
    {
        "id": "D12",
        "name": "case_corroborated_clitic_role",
        "kind": "derivation",
        "branch": "1.2",
        "ud_formulation": "direct object role conflicts with one accusative or dative slot",
        "description": "Safety cross-check for single-pronoun object clitics: if a token carries a single pronoun case slot that contradicts its dependency object label, switch obj with a dative slot to iobj or iobj with an accusative slot to obj (multi-pronoun fused tokens bypass this rule; 0 conflicts remain in the accepted corpus).",
        "ja_name": "代名詞格アネックスによる直接・間接目的語ロールの確定",
        "ja_description": "単一代名詞の目的語接語に対する整合性補正規則。格スロットが1つだけのトークンで依存ラベルと格が食い違う場合、与格（dative）の obj を iobj に、対格（accusative）の iobj を obj に補正する（複数代名詞の融合語は対象外。現在の採用済みコーパスでは該当箇所 0 件）。",
    },
    {
        "id": "D13",
        "name": "coordinate_subject_inheritance",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "unsubordinated verbal conj takes the overt subj of the nearest earlier conjunct (earlier sibling conj nearest first, then the first conjunct, then outward through nested coordination; cut at a mark-bearing conjunct or, for an asyndetic conj, at a non-verbal donor; none for an impersonal-si conj or an impersonal predicate with a clausal complement)",
        "description": "In coordinated verb sequences ('si volge ... e guata'), UD attaches the overt subject only to an earlier verb while chaining later verbs via conj. When a coordinated verb lacks its own subject, is not introduced by a subordinating mark, and is not impersonal, D13 inherits the overt subject from the nearest earlier sibling conjunct or coordination head (stopping at any mark boundary, or at a nonverbal donor when there is no coordinating conjunction cc).",
        "ja_name": "等位動詞間の主語継承と境界遮断",
        "ja_description": "並列された動詞連鎖（si volge ... e guata「振り返り、そして見つめる」など）では、UD の主語は先行する動詞にだけ付き、後続の動詞は conj で繋がれる。自身の主語を持たず、従属標識（mark）も非人称標識も伴わない等位動詞について、D13 は先行する兄弟 conj を近い順に、次いで等位構造の先頭述語を探索して明示的主語を継承する（途中に mark を持つ節や、接続詞 cc なしの非動詞述語があれば探索を打ち切る）。",
    },
    {
        "id": "D14",
        "name": "finite_pro_drop_subject",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "finite verb (own person or finite aux/cop) without overt/inherited subj -> subj=(0, 0)",
        "description": "Italian is a pro-drop language that routinely omits subject pronouns ('mi ritrovai' = '[I] found myself') because person and number are inflected on the finite verb. When a predicate still has no overt or D13-inherited subject, D14 assigns an explicit implicit subject subj=(0, 0) (shown as subj=∅) whenever the predicate itself or an attached aux/cop carries a morphological person feature.",
        "ja_name": "定形述語におけるゼロ主語（Pro-Drop ∅）の付与",
        "ja_description": "イタリア語は動詞の屈折で人称・数がわかるため主語代名詞を頻繁に省略する（mi ritrovai「［私は］自分を見いだした」などの pro-drop）。明示的な主語も D13 による継承主語も見つからない場合、述語自身または述語（もしくは繋辞の元主要部）に付く助動詞・繋辞に人称素性があれば、D14 が座標 (0, 0) のゼロ主語（タプル表記 subj=∅）を付与する。",
    },
    {
        "id": "D15",
        "name": "gapped_conjunct_remnants",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "gapped conj + orphan children paired onto matrix argument slots (pro-drop ∅ queued last); a gapped first conjunct fills the slots of its nearest full conj predicate only; a gapped conj of an argument takes that argument's role",
        "description": "Recover participants from coordinated clauses that omit a repeated verb (gapping, represented in UD by a conj remnant governing orphan dependents). D15 pairs those remnants onto the full predicate's argument slots a second time — matching prepositional obliques first and queuing null pro-drop ∅ slots behind overt slots. In backward gapping (Inferno 25:91 'Elli 'l serpente e quei lui riguardava'), the gapped first clause fills only the nearest full conj verb; when a gapped conjunct attaches directly to the parallel argument, it inherits that argument's role and pairs its orphans onto non-subject slots; unmatched prepositional remnants become obliques, bare verbal remnants match only same-mood clausal slots, and adverbs fill no slot.",
        "ja_name": "動詞省略（Gapping）等位節の残余項スロット割り当て",
        "ja_description": "反復する動詞を省略した等位節（UD で orphan の子を持つ conj 残余構造）から参与者を復元し、完全な述語の項スロットへ2組目の項として割り当てる。前置詞付き斜格の一致を最優先し、ゼロ主語 ∅ のスロットは明示的スロットの後ろに回す。前半の節で動詞が省略される後方空所化（地獄篇 25:91 Elli 'l serpente e quei lui riguardava）では直近の完全な conj 動詞のみを使い、対応する項に直接 conj で付く省略節はその項のロールを引き継いで残りの orphan を主語以外に割り当てる（対応スロットのない前置詞句は独立斜格、冠詞なし動詞は同じ法の節スロットのみに一致、副詞はスロット非割り当て）。",
    },
    {
        "id": "D16",
        "name": "gapped_remnant_case_claim",
        "kind": "derivation",
        "branch": "1.3",
        "ud_formulation": "single slot: ablative or locative -> obl, otherwise unique matching subj, obj or iobj",
        "description": "Before D15 falls back to word-order pairing on gapped remnants, consult single-pronoun case slots: assign prepositionless ablative or locative pronouns (such as 'teco' = 'with you') directly to bare obl, and let nominative, accusative, or dative pronouns claim a core slot (subj, obj, or iobj) whenever exactly one compatible slot remains open.",
        "ja_name": "格アネックスによる省略節残余項のスロット優先確定",
        "ja_description": "D15 が語順だけで動詞省略節の残余要素を割り当てる前に、単一スロットの代名詞格情報を使って役割を確定させる。前置詞を持たない奪格・処格代名詞（teco「汝とともに」など）は裸の obl とし、主格・対格・与格の残余要素は適合する中核スロット（subj, obj, iobj）の空きがちょうど1つだけ残っている場合にそのスロットを優先取得する。",
    },
    # --- Part 2: Subject Resolution & Cross-Layer Normalization (2.1 - 2.2) ---
    {
        "id": "S1",
        "name": "pro_drop_referent_resolution",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "derived subj == (0, 0) licensed to resolve to concrete in-unit nominal/pronoun unless subject_agreement == 'disagree'",
        "description": "When mechanical derivation yields a finite pro-drop null subject subj=(0, 0) (via D14), S1 licenses the accepted annotation to leave it omitted/null or to resolve it to a concrete nominal or pronoun token in the same parse unit, provided that token is not a function word (such as mark, det, or advmod) and does not clash in person or number agreement with the finite verb.",
        "ja_name": "ゼロ主語（∅）の文内具体主語への解決認可",
        "ja_description": "機械的導出（D14）が定形動詞にゼロ主語 subj=(0, 0) を与えた箇所について、採用済み注釈ではゼロ主語（または省略）のままにすることも、同一解析単位内の具体的な名詞・代名詞トークンを主語として指定することも許容する。ただし機能語（mark, det, advmod 等）は不可とし、動詞との人称・数の一致に明確な矛盾がないことを条件とする。",
    },
    {
        "id": "S2",
        "name": "non_finite_control_resolution",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "non-finite xcomp/advcl/ccomp inherits controller from matrix {subj, obj, iobj, obl, +pronoun}",
        "description": "Non-finite predicates (infinitives, gerunds, adverbial participles in xcomp, advcl, or ccomp) normally carry no overt subject child and receive no D14 pro-drop slot. S2 walks upward through governing matrix predicates to collect potential controllers (matrix subj, obj, iobj, obliques, and fused verb+pronoun hosts) and licenses a curated subject matching any reachable controller (or equivalent under N1/N2, or left open when the matrix controller itself is an unresolved null subject).",
        "ja_name": "非定形述語のコントロール・繰り上げ主語解決",
        "ja_description": "非定形述語（xcomp・advcl・ccomp の不定詞・ジェルンディオ・分詞構文など）は通常、自身の主語子を持たず D14 のゼロ主語も付かない。S2 は依存木を親述語へとたどって制御元（コントローラ）となりうる主節の項（subj, obj, iobj, obl および融合代名詞を含む親動詞）を収集し、到達可能な制御元（N1・N2 による等価座標を含む）またはゼロ座標と一致する主語指定を認可する（親の制御元自体が未解決のゼロ主語であれば候補を限定しない）。",
    },
    {
        "id": "S3",
        "name": "adnominal_participle_subject",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "deprel in {acl, acl:relcl} -> modified head nominal or co-indexed relative pronoun",
        "description": "For an adnominal clause or participial modifier attached to a noun via acl or acl:relcl (looking through a D3-promoted copula back to its nonverbal host), S3 licenses resolving an unexpressed subject to the modified head noun itself ('le sue spalle vestite...' -> subj=spalle) or to a co-indexed relative pronoun serving that antecedent.",
        "ja_name": "連体分詞・縮約関係節の被修飾名詞主語解決",
        "ja_description": "名詞を修飾する連体分詞や関係節（acl または acl:relcl。D3 で昇格した繋辞の場合は元の非動詞主要部からたどる）に明示的な主語がない場合、S3 は被修飾名詞そのもの（地獄篇 1:16–17 le sue spalle vestite... における spalle など）または同じ先行詞を受ける関係代名詞を主語として指定することを認可する。",
    },
    {
        "id": "S4",
        "name": "coordinate_agreement_override",
        "kind": "subject_authority",
        "branch": "2.1",
        "ud_formulation": "subject_agreement == 'disagree' or donor_predicate_disagrees -> drop D13 inherited subj",
        "description": "Coordinated clauses in Dante frequently switch grammatical person or number mid-sentence without repeating a pronoun ('e cominciommi a dir [3sg] ... e temo [1sg]' at Inferno 2:56–64). When D13 mechanically propagates an earlier subject onto a conj verb whose person/number clashes with that subject or with the donor verb, S4 cancels the inherited subject and licenses a null/omitted subject (or keeps the citation if only the donor verb clashed while the target verb agrees).",
        "ja_name": "人称・数不一致による等位継承主語の棄却と再解決",
        "ja_description": "ダンテの等位節では、主語代名詞を補わないまま文の途中で人称や数が切り替わることが少なくない（地獄篇 2:56–64 の3人称単数 cominciommi から1人称単数 temo への転換など）。D13 が機械的に引き継いだ主語が対象動詞と人称・数で矛盾するか、供給元の動詞と対象動詞の間で人称・数が食い違う場合、S4 は継承主語を取り消してゼロ主語（または主語記載なし）を認める（供給元だけが不一致で対象動詞とは一致する場合には継承参照の維持も認める）。",
    },
    {
        "id": "N1",
        "name": "coordination_head_collapse",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "walk {conj, appos, flat, compound} within nominal domain to coordination head",
        "description": "During comparison between accepted and derived arguments, walk nominal coordination (conj), apposition (appos, renaming the same referent), headless multi-word names (flat, e.g., 'Vanni Fucci'), and compounds (compound) back to the opening nominal head — without crossing from a nominal argument into a clausal verb chain — so citing a coordinated or appositive member matches citing the head.",
        "ja_name": "等位項・同格・複合固有名詞の主要部正規化",
        "ja_description": "採用済み注釈と機械的導出の項を比較する際、名詞領域内の等位接続（conj）、同格（appos：同一対象の言い換え）、複数語固有名詞（flat：Vanni Fucci など）、複合語（compound）の連鎖を先頭の主要部トークンまでたどって正規化する（ただし名詞項から節の動詞連鎖へは踏み込まない）。これにより並列メンバーや同格語の参照と先頭主要部の参照が等価として照合される。",
    },
    {
        "id": "N2",
        "name": "np_head_equivalence",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "both citations in [start, end] and one equals NPSpan.head",
        "description": "In quantified or complex noun phrases, the syntactic token attached in UD can occasionally differ from the semantic/phrasal head recorded in the nominal-span (np) layer on the same verse. N2 treats two distinct token coordinates in the same role as equivalent if and only if both lie inside one NP span on that line and at least one of them is that span's declared head.",
        "ja_name": "名詞句主要部と依存付着点の等価正規化",
        "ja_description": "数量表現を含む名詞句などでは、UD の依存木で親に結ばれるトークンと名詞句（np）レイヤーが記録する句主要部が同一詩行内でずれることがある。N2 は、同じ役割を担う異なる2つのトークン座標が同一行の1つの名詞句スパン内に収まり、かつ少なくとも一方がそのスパンの主要部（NPSpan.head）である場合に限り両者を等価とみなす。",
    },
    {
        "id": "N3",
        "name": "multiword_preposition_stack",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "first case marker has a fixed child -> record event only",
        "description": "Track and normalize multi-word prepositions such as 'in su' or ''n su' (Inferno 4:7), which UD analyzes by attaching the first word to the noun as case and the second word to the first as a grammaticalized fixed dependent: N3 records fixed children on the leading case marker during derivation (while D8 still extracts the leading lemma) and resolves citations placed on the preposition stack onto its nominal during comparison.",
        "ja_name": "前置詞標識に付く fixed の計測",
        "ja_description": "『in su』『'n su』（地獄篇 4:7）のような複合前置詞を計測・正規化する。UD では1語目が名詞に case として付き、2語目が1語目に固定表現 fixed として付く。N3 は導出時に先頭 case 標識が fixed の子を持つ事象を記録し（無効化しても D8 は先頭標識の見出し語を使用）、比較時には複合前置詞トークン上に置かれた参照を名詞主要部へと正規化する。",
    },
    {
        "id": "N4",
        "name": "preposition_lemma_canonicalization",
        "kind": "normalization",
        "branch": "2.2",
        "ud_formulation": "articulated/archaic prepositions (nel->in, pel->per, sanza->senza, fra->tra, inver'->verso)",
        "description": "Canonicalize Dante's articulated preposition-article contractions ('nel' = in+il -> 'in', 'pel' -> 'per') and archaic or poetic variants ('sanza' -> 'senza', 'fra' -> 'tra', 'inver'' -> 'verso') onto standard Italian preposition lemmas when forming obl:<lemma> roles, counting every compound or normalized spelling.",
        "ja_name": "冠詞融合・古語前置詞レンマの標準形正規化",
        "ja_description": "obl:<見出し語> ロールを生成する際、前置詞と冠詞の融合形（nel = in+il → in、pel → per など）およびダンテ特有の古語・詩語異形（sanza → senza、fra → tra、inver' → verso など）を標準イタリア語の前置詞見出し語へ正規化し、複合見出し語や表記変換が生じた回数を記録する（'+' 先頭成分の切り出し自体は D8 が独立して行う）。",
    },
    # --- Part 3: Structural Integrity & Admissibility Gates (3.1) ---
    {
        "id": "V1",
        "name": "token_and_clausal_integrity",
        "kind": "integrity",
        "branch": "3.1",
        "ud_formulation": "in-unit bounds & word match; (0,0) only for subj/empty; arg==pred only for verb+pronoun; ccomp/xcomp in preds",
        "description": "Hard structural gate on every accepted row: empty-line token-0 sentinels cannot coexist with predicates on the same line; predicate coordinates must lie in range and match the verse's surface word; duplicate rows are forbidden; an argument may cite its own predicate token only when morphology marks a fused verb+pronoun; (0, 0) is reserved for subj or empty roles; every non-null argument must lie inside the parse unit; and every xcomp or ccomp target must itself be a predicate in the unit.",
        "ja_name": "トークン座標・語形一致・節補部参照先のハード整合性検証",
        "ja_description": "採用済みの全骨格行に対する基本構造ゲート。述語なしの番兵行（token=0）と通常述語行の同一行混在禁止、述語座標の範囲と原文語形の一致、重複行の禁止、自己参照の禁止（verb+pronoun 融合語のみ例外）、ゼロ座標 (0, 0) の subj または空ロール以外での使用禁止、全非ゼロ項の同一解析単位内存在、および xcomp・ccomp の参照先が同一単位内の述語であること（ロール語彙チェックは別途実施）を検証する。",
    },
    {
        "id": "V2",
        "name": "nominal_and_adverbial_admissibility",
        "kind": "membership",
        "branch": "3.1",
        "ud_formulation": "arg in NP_heads | pronouns | predicates | adverbial_obl | ARG_DEPRELS",
        "description": "Check that every non-null core or oblique argument (skipping attr, xcomp, and ccomp) cites an admissible participant token: an NP-layer head, a pronoun, a predicate, a UD argument dependent, an adverb when filling obl/obl:<lemma>, a self-cited verb+pronoun fusion, a link resolvable through an auxiliary or nominal coordination head, or a non-conjunction pronoun/adjective/adverb parked in the predicate's mark slot.",
        "ja_name": "項スロットの名詞句・代名詞・述語・副詞的斜格認容性ゲート",
        "ja_description": "ゼロ座標以外のすべての主語・目的語・斜格項（attr・xcomp・ccomp は対象外）が、項として妥当なトークンを指しているかを検査する。名詞句（NP）主要部、代名詞、述語、UD で項ラベルを持つ語のほか、斜格（obl/obl:<lemma>）における副詞、verb+pronoun 融合語の自己参照、助動詞や等位主要部経由で解決できる語、および接続詞以外で述語の mark 位置に置かれた代名詞・形容詞・副詞を認める。",
    },
    {
        "id": "V3",
        "name": "single_role_per_argument_gate",
        "kind": "dual_role",
        "branch": "3.1",
        "ud_formulation": "|roles(pred, arg)| <= 1 unless licensed by V4 multi-slot fused clitic",
        "description": "Self-consistency gate forbidding a single argument token coordinate from simultaneously filling two different roles (such as both subj and obj) of the same predicate, unless explicitly licensed as a multi-pronoun fusion by V4.",
        "ja_name": "同一述語における同一トークンの二重ロール禁止ゲート",
        "ja_description": "V4 によって複数代名詞の融合語として明示的に認可される場合を除き、1つの項トークン座標が同一の述語に対して2つ以上の異なる役割（subj と obj の兼任など）を同時に担う自己矛盾を禁止する。",
    },
    {
        "id": "V4",
        "name": "multi_slot_fused_clitic_license",
        "kind": "dual_role",
        "branch": "3.1",
        "ud_formulation": "multiple pronoun components + compatible role pair and slot evidence when available",
        "description": "Exception to V3 for single orthographic tokens containing two or more fused pronouns — such as 'porsila' (porre+si+la, dative+accusative -> iobj and obj at 111.1) or 'fermalvi' (fermare+lo+vi, accusative+locative -> obj and obl at 41.2). V4 requires at least two pronoun POS components and verifies that distinct case slots support the two roles (or, if case data is absent, allows obj paired with iobj or obl:a).",
        "ja_name": "複数代名詞融合トークン（二重接語）の複数ロール認可",
        "ja_description": "1つのトークン内に2つ以上の代名詞が融合している語形——たとえば porsila（porre+si+la、与格＋対格 → 同一座標 111.1 で iobj と obj）や fermalvi（fermare+lo+vi、対格＋処格 → 同一座標 41.2 で obj と obl）——に対する V3 の例外認可規則。品詞に代名詞成分が2つ以上含まれることを要求し、格情報がある場合は別々の格スロットがそれぞれの役割を裏付けていることを確認する（格情報がない場合は obj と iobj または obl:a のペアのみ許容）。",
    },
    {
        "id": "V5",
        "name": "reflexive_clitic_subject_gate",
        "kind": "membership",
        "branch": "3.1",
        "ud_formulation": "overt subject + expl prefix + (missing case table or reflexive prefix) -> violation",
        "description": "Forbid citing a reflexive clitic token (attached in UD as expl, expl:pass, or expl:impers with a reflexive case slot, such as 'mi', 'ti', or passive/impersonal 'si') as an overt grammatical subject; if no case table is provided, reject all expl-prefixed tokens as subjects.",
        "ja_name": "再帰接語の主語化禁止ゲート",
        "ja_description": "UD で expl・expl:pass・expl:impers として付着し、かつ格スロットが再帰（reflexive）で始まる接語トークン（mi, ti や受動・非人称の si など）を明示的な主語（subj）として参照することを禁止する（格テーブル自体が与えられていない場合は expl 系トークンの主語参照をすべて退ける）。",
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

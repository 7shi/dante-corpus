# 第5層 正規文法・述語項構造スケルトン仕様書 (`skel/RULES-ja.md`)

**ダンテ『神曲』コーパス — 翻訳・解釈向け正規化述語・項構造仕様**

> **コーパス検証状態**: 『神曲』全100歌において **ハード違反 0 件 / ソフト違反 0 件** を達成。
> **正規ルールカタログ**: **全 29 規則**（実コーパス発火確認済 29/29 件・**休眠ルール 0 件**・全例文原文自動抽出）。

---

## 正規出力スキーマ規約（翻訳・解釈コンシューマ向け契約）

第5層（`Canto.skel()` / `dante-corpus text skel`）は、全100歌・14,233行にわたって表記揺れのない**単一の正規化された述語・項構造**を提供します。

1. **閉じたロール語彙**: `subj`（主語）, `obj`（直接目的語）, `iobj`（間接目的語）, `attr`（述語補語・属性）, `xcomp`（非定形節補部）, `ccomp`（定形節補部）, `obl:<prep>`（前置詞レンマ付き斜格、前置詞なしは `obl`）。
2. **コピュラ（繋辞）構文の一本化（`D3`, `D4`）**: 繋辞動詞（`essere`: *è*, *era*, *fui*, *furon* 等）が存在する文はすべて**繋辞動詞を述語**（時制・法・人称を保持）とし、名詞・形容詞補語を `attr` 項に取る形式へ統一しています（例：*omo già fui* → `fui(subj=∅, attr=[omo])`、*Poeta fui* → `fui(subj=∅, attr=[Poeta])`）。二重述語出力は存在せず、非動詞が述語になるのは動詞が完全に省略された無動詞節のみです。
3. **接合代名詞・分離接語の参加者項の完全保持（`D10`, `D11`）**: 動詞に融合した接合代名詞（*Rispuosemi* → `iobj=[+mi]`, *dipartilla* → `obj` 等）および `expl` 中の独立参加者接語（*sen* → `obl` 等）を `case/` アネックスに基づき漏れなく項として出力し、純粋な再帰態マーカー（`case=reflexive`: *mi ritrovai*, *si volse* 等）は一貫して項スロットから除外します。
4. **節補部リンクの完備（`D7`）**: 発話動詞や思考・知覚動詞が支配する節補部（`ccomp`, `xcomp`）はすべて同一ユニット内の述語へ欠落なく接続されます（例：*Rispuosemi: «... fui»* → `ccomp=fui`）。
5. **ゼロ主語と非定形主語の解決（`S1`–`S4`）**: 顕在主語のない定形動詞は `subj=(0, 0)`（`∅`、`skel.pro_drop_features` で人称・数を復元可能）または検証済みの文内具体主語を持ち、不定詞・分詞・ジェルンディオはコントロール連鎖または被修飾名詞から解決された主語を持ちます。

---

## アーキテクチャと規則階層ツリー

```mermaid
flowchart TD
    ROOT["第5層 正規ルールエンジン（全29稼働規則）"]
    ROOT --> P1["第1部：正規骨格導出規則 (D1-D16)"]
    ROOT --> P2["第2部：主語解決・レイヤー間正規化 (S1-S4, N1-N4)"]
    ROOT --> P3["第3部：構造整合性・認容性ゲート (V1-V5)"]
    P1 --> B11["1.1 述語同定とコピュラ統一: D1, D2, D3, D4, D5, D6"]
    P1 --> B12["1.2 中核項・斜格・接語代名詞項: D7, D8, D9, D10, D11, D12"]
    P1 --> B13["1.3 等位主語継承・ゼロ主語・省略節: D13, D14, D15, D16"]
    P2 --> B21["2.1 ゼロ主語・コントロール・分詞主語解決: S1, S2, S3, S4"]
    P2 --> B22["2.2 名詞句・等位構造・複合前置詞正規化: N1, N2, N3, N4"]
    P3 --> B31["3.1 座標・認容性・二重ロール検証: V1, V2, V3, V4, V5"]
```

---

## 第1部：正規スケルトンスキーマと骨格導出規則

第2層（`morph`）・代名詞格アネックス（`case/`）・第4層（`dep`）から、翻訳・解釈コンシューマ向けの正規化された第5層述語・項構造を決定論的に構築する導出規則群。

### 1.1 述語同定とコピュラ（繋辞）構文の統一

節述語の認定、顕在する繋辞動詞（`essere`）の正規述語昇格（`動詞 + attr` 形式への一本化）、および空の二次述語や無項接続詞の重複生成抑止。

#### 規則 `D1`: 節主要部の述語認定 (`clause_head_predicate`)

- **種別**: `derivation` | **コーパス実発火数**: **14,764 件** | **無効化時の違反増加**: 2,303 件
- **形式条件**: `deprel in {root, ccomp, xcomp, csubj, csubj:pass, advcl, acl, acl:relcl, parataxis}`
- **仕様解説**: 節主要部ラベル（root, ccomp, xcomp, csubj, advcl, acl, acl:relcl, parataxis）を持つトークンを述語として認定する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### 規則 `D2`: 項を支配する非助動詞の述語昇格 (`verb_with_argument_predicate`)

- **種別**: `derivation` | **コーパス実発火数**: **13 件** | **無効化時の違反増加**: 13 件
- **形式条件**: `is_verb_pos(pos) and deprel not in {aux, aux:pass, cop} and has child in ARG_DEPRELS`
- **仕様解説**: 節主要部ラベルを持たない動詞であっても、助動詞・繋辞以外で中核項または斜格項を支配する場合は述語に昇格する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 5:137 `Galeotto fu 'l libro e chi lo scrisse:`  
  Token `137.8` **`scrisse`** (lemma=`scrivere`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `137.8 scrisse(subj=[chi lo scrisse] (137.6), obj=lo (137.7))`
  - *地獄篇 (Inferno)* 13:114 `ch'ode le bestie, e le frasche stormire.`  
  Token `114.8` **`stormire`** (lemma=`stormire`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `114.8 stormire(subj=[le frasche stormire] (114.7))`

#### 規則 `D3`: 繋辞動詞の正規述語昇格（コピュラ構文統一） (`copular_verb_promotion`)

- **種別**: `derivation` | **コーパス実発火数**: **994 件** | **無効化時の違反増加**: 2,347 件
- **形式条件**: `not is_verb_pos(head) and child.deprel == 'cop' and is_verb_pos(child) -> pred=child, attr=head`
- **仕様解説**: 名詞・形容詞等の非動詞主要部が動詞の繋辞（cop）を伴う場合、繋辞動詞を正規述語に昇格させ、補語を attr 項として統一表現する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:7 `Tant' è amara che poco è più morte;`  
  Token `7.2` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `7.2 è(subj=∅, attr=amara (7.3))`
  - *地獄篇 (Inferno)* 1:7 `Tant' è amara che poco è più morte;`  
  Token `7.6` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `7.6 è(subj=[poco] (7.5), attr=[morte] (7.8))`

#### 規則 `D4`: 二次述語形容詞・名詞（裸の xcomp）の重複述語抑止 (`secondary_xcomp_filter`)

- **種別**: `derivation` | **コーパス実発火数**: **513 件** | **無効化時の違反増加**: 516 件
- **形式条件**: `deprel == 'xcomp' and not is_verb_pos(pos) and no ARG_DEPRELS / _AUX_DEPRELS children`
- **仕様解説**: 独自の項や助動詞を持たない非動詞の xcomp 補語（parea fioco の fioco 等）は主節動詞の補語に留め、空の重複述語タプルを生成しない。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:51 `e molte genti fé già viver grame,`  
  Token `51.7` **`grame`** (lemma=`grame`, pos=`adjective`, deprel=`xcomp`) — 正規出力タプル: `51.6 viver(attr=grame (51.7))`
  - *地獄篇 (Inferno)* 1:63 `chi per lungo silenzio parea fioco.`  
  Token `63.6` **`fioco`** (lemma=`fioco`, pos=`adjective`, deprel=`xcomp`) — 正規出力タプル: `63.5 parea(subj=∅, attr=fioco (63.6), obl:per=[lungo silenzio] (63.4))`

#### 規則 `D5`: 無項接続詞・空所化残余主要部の述語除外 (`connective_and_orphan_filter`)

- **種別**: `derivation` | **コーパス実発火数**: **9 件** | **無効化時の違反増加**: 1 件
- **形式条件**: `(pos == conjunction without args) or (non-verb head of 'orphan' child)`
- **仕様解説**: 節主要部位置に置かれた項を持たない接続詞や、動詞省略節（orphan）の非動詞主要部が誤って述語化されるのを防ぐ。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — 正規出力タプル: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *地獄篇 (Inferno)* 25:91 `Elli 'l serpente e quei lui riguardava;`  
  Token `91.1` **`Elli`** (lemma=`elli`, pos=`pronoun`, deprel=`root`, case=`nominative`) — 正規出力タプル: `91.7 riguardava(subj=[Elli] (91.1), subj=[quei] (91.5), obj=['l serpente e quei] (91.3), obj=[lui] (91.6))`

#### 規則 `D6`: 等位接続された述語の昇格 (`coordinate_predicate_promotion`)

- **種別**: `derivation` | **コーパス実発火数**: **3,084 件** | **無効化時の違反増加**: 392 件
- **形式条件**: `deprel == 'conj' resolving to predicate and (is_verb_pos or has arg/aux child)`
- **仕様解説**: 述語に連なる等位要素（conj）のうち、動詞（第2パスの定形動詞を含む）または独自の項・繋辞を持つ要素を述語として昇格させる。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:9 `dirò de l'altre cose ch'i' v'ho scorte.`  
  Token `9.1` **`dirò`** (lemma=`dire`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `9.1 dirò(subj=∅, obl:di=[l'altre cose ch'i' v'ho scorte] (9.5))`
  - *地獄篇 (Inferno)* 1:16 `guardai in alto e vidi le sue spalle`  
  Token `16.5` **`vidi`** (lemma=`vedere`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `16.5 vidi(subj=∅, obj=[le sue spalle] (16.8))`

### 1.2 中核項・前置詞斜格・接語代名詞項の導出

UD中核項・節補部・前置詞斜格のロール写像、および `case/` アネックスに基づく動詞接合代名詞（`verb+pronoun`）と分離接語（`expl`）の独立参加者項の完全復元。

#### 規則 `D7`: 中核項および節補部のロール導出 (`core_and_clausal_arguments`)

- **種別**: `derivation` | **コーパス実発火数**: **20,793 件** | **無効化時の違反増加**: 12,804 件
- **形式条件**: `nsubj/csubj -> subj; obj -> obj; iobj -> iobj; attr -> attr; xcomp -> xcomp; ccomp -> ccomp`
- **仕様解説**: UDの中核項（nsubj/csubj→subj, obj, iobj, attr）および節補部（xcomp, ccomp）を正規ロールへ写像し、節補部の参照先は D3 の繋辞昇格に連動させる。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *地獄篇 (Inferno)* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`ccomp`) — 正規出力タプル: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

#### 規則 `D8`: 前置詞斜格のレンマ修飾と裸斜格の導出 (`prepositional_oblique_qualification`)

- **種別**: `derivation` | **コーパス実発火数**: **9,117 件** | **無効化時の違反増加**: 9,118 件
- **形式条件**: `deprel in {obl, obl:agent} -> obl:<prep_lemma> (via case child) or bare obl`
- **仕様解説**: 斜格項（obl, obl:agent）に前置詞（case 子ノード）がある場合は正規化レンマ付きの obl:<prep> とし、前置詞がない場合は裸の obl とする。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### 規則 `D9`: 助動詞・繋辞側に付着した項の回収 (`auxiliary_stranded_arguments`)

- **種別**: `derivation` | **コーパス実発火数**: **13 件** | **無効化時の違反増加**: 13 件
- **形式条件**: `non-subj ARG_DEPRELS attached to aux/cop child (or inverted non-verb cop child)`
- **仕様解説**: 迂言形の助動詞・繋辞トークンに付着した非主語項（および逆向きに cop 付与された名詞・形容詞補語）を述語本体へ回収する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 16:105 `sì che 'n poc' ora avria l'orecchia offesa.`  
  Token `105.4` **`poc'`** (lemma=`poco`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `105.9 offesa(subj=∅, obj=[l'orecchia offesa] (105.8), obl:in=[poc'] (105.4))`
  - *地獄篇 (Inferno)* 24:103 `e poi che fu a terra sì distrutto,`  
  Token `103.8` **`distrutto`** (lemma=`distrutto`, pos=`adjective`, deprel=`cop`) — 正規出力タプル: `103.4 fu(subj=∅, attr=distrutto (103.8), obl:a=[terra] (103.6))`

#### 規則 `D10`: 動詞接合代名詞（エンクリティック）項の導出 (`fused_enclitic_arguments`)

- **種別**: `derivation` | **コーパス実発火数**: **392 件** | **無効化時の違反増加**: 395 件
- **形式条件**: `verb+pronoun with case in {accusative->obj, dative->iobj, ablative/locative->obl}`
- **仕様解説**: 動詞に融合した接合代名詞（Rispuosemi, dipartilla, faccel 等）について、case アネックスの格に基づき独立参与者の項（obj, iobj, obl）を導出する（再帰態マーカー reflexive は除外）。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:59 `che, venendomi 'ncontro, a poco a poco`  
  Token `59.2` **`venendomi`** (lemma=`venire+mi`, pos=`verb+pronoun`, deprel=`advcl`, case=`dative`) — 正規出力タプル: `59.2 venendomi(subj=∅, iobj=[+mi] (59.2))`
  - *地獄篇 (Inferno)* 1:67 `Rispuosemi: «Non omo, omo già fui,`  
  Token `67.1` **`Rispuosemi`** (lemma=`rispondere+mi`, pos=`verb+pronoun`, deprel=`root`, case=`dative`) — 正規出力タプル: `67.1 Rispuosemi(subj=∅, iobj=[+mi] (67.1), ccomp=fui (67.6))`

#### 規則 `D11`: 分離接語（expl）における独立参与者の抽出と再帰接語の統一除外 (`expletive_clitic_participants`)

- **種別**: `derivation` | **コーパス実発火数**: **65 件** | **無効化時の違反増加**: 65 件
- **形式条件**: `deprel == 'expl' with non-reflexive case in {dative->iobj, accusative->obj, ablative/locative->obl}`
- **仕様解説**: Layer 4 で expl とされた接語のうち、case アネックスが独立参加者（与格・対格・奪格・処格）と判定したものを項として復元し、純粋な再帰マーカー（reflexive）は一貫して除外する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 2:40 `tal mi fec' ïo 'n quella oscura costa,`  
  Token `40.2` **`mi`** (lemma=`mi`, pos=`pronoun`, deprel=`expl`, case=`accusative`) — 正規出力タプル: `40.3 fec'(subj=[ïo] (40.4), obj=mi (40.2), attr=[tal] (40.1), obl:in=[quella oscura costa] (40.8))`
  - *地獄篇 (Inferno)* 3:118 `Così sen vanno su per l'onda bruna,`  
  Token `118.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — 正規出力タプル: `118.3 vanno(subj=∅, obl=[+si] (118.2), obl:per=[l'onda bruna] (118.7))`

#### 規則 `D12`: 代名詞格アネックスによる直接・間接目的語ロールの確定 (`case_corroborated_clitic_role`)

- **種別**: `derivation` | **コーパス実発火数**: **2 件** | **無効化時の違反増加**: 2 件
- **形式条件**: `pronoun in {obj, iobj} disambiguated by case/ in {accusative->obj, dative->iobj}`
- **仕様解説**: 代名詞の obj / iobj について、Layer 4 の依存ラベルと case アネックスの単一格（accusative / dative）が食い違う場合、格アネックスに従ってロールを確定する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 19:33 `diss' io, «e cui più roggia fiamma succia?».`  
  Token `33.4` **`cui`** (lemma=`cui`, pos=`relative pronoun`, deprel=`obj`, case=`dative`) — 正規出力タプル: `33.8 succia(subj=[più roggia fiamma] (33.7), iobj=[cui] (33.4))`
  - *天国篇 (Paradiso)* 32:12 `del fallo disse ‘Miserere mei’,`  
  Token `12.5` **`mei`** (lemma=`ego`, pos=`pronoun`, deprel=`obj`, case=`dative`) — 正規出力タプル: `12.4 Miserere(subj=∅, iobj=[mei] (12.5))`

### 1.3 等位主語継承・ゼロ主語（Pro-Drop）・動詞省略（Gapping）

等位接続された動詞間の主語継承、定形動詞への明示的ゼロ主語 `∅` (`(0, 0)`) 付与、および動詞省略節（`orphan` 残余）の項スロット再割り当て。

#### 規則 `D13`: 等位動詞間の主語継承と境界遮断 (`coordinate_subject_inheritance`)

- **種別**: `derivation` | **コーパス実発火数**: **1,129 件** | **無効化時の違反増加**: 2 件
- **形式条件**: `unsubordinated verbal conj takes the overt subj of the nearest earlier conjunct (earlier sibling conj nearest first, then the first conjunct, then outward through nested coordination; cut at a mark-bearing conjunct or, for an asyndetic conj, at a non-verbal donor; none for an impersonal-si conj or an impersonal predicate with a clausal complement)`
- **仕様解説**: 主語を持たない非従属の等位動詞（conj）は、直前の等位項から顕在主語を継承する。探す順は、手前の兄弟の等位項（近い順）、次に第1等位項（等位項はすべて第1等位項に付く）、さらに入れ子の等位構造の外側である。従属接続詞（mark）を持つ等位項に当たれば継承を遮断する。非人称の si（expl:impers、または Layer 2 で impersonal 指定の expl）を持つ等位動詞や、節補語を持つ非人称述語（convenire、bisognare、occorrere）は継承しない。自身の cc を持たない等位項は、非動詞の供給元で探索を止める。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:24 `si volge a l'acqua perigliosa e guata,`  
  Token `24.8` **`guata`** (lemma=`guatare`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `24.8 guata(subj=che (22.4))`
  - *地獄篇 (Inferno)* 1:34 `e non mi si partia dinanzi al volto,`  
  Token `34.5` **`partia`** (lemma=`partire`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `34.5 partia(subj=[una lonza leggera e presta molto] (32.2), obl=[mi] (34.3), obl:dinanzi=[al volto] (34.8))`

#### 規則 `D14`: 定形述語におけるゼロ主語（Pro-Drop ∅）の付与 (`finite_pro_drop_subject`)

- **種別**: `derivation` | **コーパス実発火数**: **4,124 件** | **無効化時の違反増加**: 179 件
- **形式条件**: `finite verb (own person or finite aux/cop) without overt/inherited subj -> subj=(0, 0)`
- **仕様解説**: 顕在主語も継承主語も持たない定形述語（自身の活用または定形助動詞により人称を持つもの）に対し、明示的なゼロ主語 subj = (0, 0)（∅）を付与する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:7 `Tant' è amara che poco è più morte;`  
  Token `7.2` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `7.2 è(subj=∅, attr=amara (7.3))`

#### 規則 `D15`: 動詞省略（Gapping）等位節の残余項スロット割り当て (`gapped_conjunct_remnants`)

- **種別**: `derivation` | **コーパス実発火数**: **23 件** | **無効化時の違反増加**: 33 件
- **形式条件**: `gapped conj + orphan children paired onto matrix argument slots (pro-drop ∅ queued last); a gapped first conjunct fills the slots of its nearest full conj predicate only; a gapped conj of an argument takes that argument's role`
- **仕様解説**: 動詞が省略された等位節（orphan 子ノードを持つ conj）の残余要素を主節述語の項スロットへ再割り当てする（前置詞一致を優先し、ゼロ主語スロットは末尾に回す）。動詞省略節が先に来て等位構造の主要部になる場合は、その conj のうち最も近い完全な述語の項スロットへだけ割り当てる（後続の conj や、省略節が付く述語には割り当てない）。動詞省略節が並行する項に conj として付く場合は、その項の役割を引き継ぎ、orphan だけを（主語以外の）スロットへ割り当てる。対応するスロットのない前置詞付き残余は独自の斜格とし、動詞の残余は同じ法の節スロットとだけ組み（冠詞が付けば名詞扱い）、副詞の残余はスロットを埋めない。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 11:36 `ruine, incendi e tollette dannose;`  
  Token `36.1` **`ruine`** (lemma=`ruina`, pos=`noun`, deprel=`conj`) — 正規出力タプル: `35.4 danno(subj=∅, obj=[Morte per forza e ferute dogliose] (34.1), obj=[ruine, incendi e tollette dannose] (36.1), iobj=si (35.3), obl:in=[prossimo] (35.2), obl:in=[suo avere] (35.8))`
  - *地獄篇 (Inferno)* 14:26 `e quella men che giacëa al tormento,`  
  Token `26.2` **`quella`** (lemma=`quello`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — 正規出力タプル: `25.5 era(subj=[Quella che giva 'ntorno] (25.1), subj=[quella men che giacëa al tormento] (26.2), attr=molta (25.7))`

#### 規則 `D16`: 格アネックスによる省略節残余項のスロット優先確定 (`gapped_remnant_case_claim`)

- **種別**: `derivation` | **コーパス実発火数**: **7 件** | **無効化時の違反増加**: 4 件
- **形式条件**: `gapped remnant with case/ in {nominative->subj, accusative->obj, dative->iobj}`
- **仕様解説**: 交差配列や倒置を含む動詞省略節において、語順による割り当ての前に case アネックスの格（主格・対格・与格）を用いて残余代名詞のスロットを確定する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — 正規出力タプル: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *地獄篇 (Inferno)* 25:91 `Elli 'l serpente e quei lui riguardava;`  
  Token `91.1` **`Elli`** (lemma=`elli`, pos=`pronoun`, deprel=`root`, case=`nominative`) — 正規出力タプル: `91.7 riguardava(subj=[Elli] (91.1), subj=[quei] (91.5), obj=['l serpente e quei] (91.3), obj=[lui] (91.6))`

---

## 第2部：主語解決とレイヤー間正規化規則

ゼロ主語や非定形述語（不定詞・分詞・ジェルンディオ）における具体主語の解決、人称・数不一致による誤継承の棄却、および名詞句・複合前置詞のレイヤー間正規化を司る規則群。

### 2.1 ゼロ主語・コントロール・分詞主語の解決と一致検証

ゼロ主語 `∅` の文内具体主語への解決、非定形コントロール連鎖・連体分詞の主語特定、および形態素（人称・数）矛盾時の等位継承主語オーバーライド。

#### 規則 `S1`: ゼロ主語（∅）の文内具体主語への解決認可 (`pro_drop_referent_resolution`)

- **種別**: `subject_authority` | **コーパス実発火数**: **400 件** | **無効化時の違反増加**: 800 件
- **形式条件**: `derived subj == (0, 0) licensed to resolve to concrete in-unit nominal/pronoun unless subject_agreement == 'disagree'`
- **仕様解説**: 機械導出がゼロ主語（0, 0）となる箇所において、同一ユニット内に文脈・統語上特定可能な具体主語トークンがある場合はその解決値を認可する。ただし Layer 2 で動詞と人称・数が一致しない主語（命令形の呼びかけ相手、引用された命令の話者など）は認可しない。節主語は判定しない。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:121 `A le quai poi se tu vorrai salire,`  
  Token `121.8` **`salire`** (lemma=`salire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `121.8 salire(subj=[tu] (121.6), obl:a=[le quai] (121.3))`
  - *地獄篇 (Inferno)* 2:63 `sì nel cammin, che vòlt' è per paura;`  
  Token `63.5` **`vòlt'`** (lemma=`volgere`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `63.5 vòlt'(subj=[l'amico mio] (61.2), obl:in=[cammin] (63.3), obl:per=[paura] (63.8))`

#### 規則 `S2`: 非定形述語のコントロール・繰り上げ主語解決 (`non_finite_control_resolution`)

- **種別**: `subject_authority` | **コーパス実発火数**: **568 件** | **無効化時の違反増加**: 1,656 件
- **形式条件**: `non-finite xcomp/advcl/ccomp inherits controller from matrix {subj, obj, iobj, obl, +pronoun}`
- **仕様解説**: 局所主語を持たない不定詞・ジェルンディオ・分詞について、主節側のコントロール連鎖（主語・目的語・斜格・接合代名詞）から主語を解決する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:23 `uscito fuor del pelago a la riva,`  
  Token `23.1` **`uscito`** (lemma=`uscire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `23.1 uscito(subj=che (22.4), obl:con=[lena affannata] (22.6), obl:di=[pelago] (23.4), obl:a=[la riva] (23.7))`
  - *地獄篇 (Inferno)* 1:26 `si volse a retro a rimirar lo passo`  
  Token `26.6` **`rimirar`** (lemma=`rimirare`, pos=`verb`, deprel=`xcomp`) — 正規出力タプル: `26.6 rimirar(subj=[l'animo mio] (25.3), obj=[lo passo] (26.8))`

#### 規則 `S3`: 連体分詞・縮約関係節の被修飾名詞主語解決 (`adnominal_participle_subject`)

- **種別**: `subject_authority` | **コーパス実発火数**: **161 件** | **無効化時の違反増加**: 222 件
- **形式条件**: `deprel in {acl, acl:relcl} -> modified head nominal or co-indexed relative pronoun`
- **仕様解説**: 名詞を修飾する分詞節・関係節（acl, acl:relcl）において、被修飾主要部名詞（または同一指標の関係代名詞）を主語として解決する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:17 `vestite già de' raggi del pianeta`  
  Token `17.1` **`vestite`** (lemma=`vestire`, pos=`adjective`, deprel=`acl`) — 正規出力タプル: `17.1 vestite(subj=[le sue spalle] (16.8), obl:di=[raggi del pianeta] (17.4))`
  - *地獄篇 (Inferno)* 2:128 `chinati e chiusi, poi che 'l sol li 'mbianca,`  
  Token `128.1` **`chinati`** (lemma=`chinare`, pos=`adjective`, deprel=`acl`) — 正規出力タプル: `128.1 chinati(subj=[Quali fioretti dal notturno gelo] (127.2), obl=[notturno gelo] (127.5))`

#### 規則 `S4`: 人称・数不一致による等位継承主語の棄却と再解決 (`coordinate_agreement_override`)

- **種別**: `subject_authority` | **コーパス実発火数**: **241 件** | **無効化時の違反増加**: 418 件
- **形式条件**: `subject_agreement == 'disagree' or donor_predicate_disagrees -> drop D13 inherited subj`
- **仕様解説**: 等位継承された主語（D13）が対象動詞または供給元動詞と人称・数で矛盾する場合、保存行が同じ主語を持つかどうかにかかわらず、誤った継承主語を棄却してゼロ主語（∅）またはコントロール主語へ切り替える。保存行が同じ主語を保てるのは対象動詞自身と一致する場合だけで、コントロール解決と等位主要部の主語一致も一致する主語だけを認める。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 2:56 `e cominciommi a dir soave e piana,`  
  Token `56.2` **`cominciommi`** (lemma=`cominciare+mi`, pos=`verb+pronoun`, deprel=`conj`, case=`dative`) — 正規出力タプル: `56.2 cominciommi(subj=∅, iobj=[+mi] (56.2), xcomp=dir (56.4))`
  - *地獄篇 (Inferno)* 2:64 `e temo che non sia già sì smarrito,`  
  Token `64.2` **`temo`** (lemma=`temere`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `64.2 temo(subj=∅, ccomp=smarrito (64.8))`

### 2.2 名詞句スパン・等位構造・複合前置詞の正規化

等位項・同格・複数語固有名詞の主要部集約、Layer 3 名詞句主要部との等価対応、複合前置詞スタック（`fixed`）および冠詞融合・古語前置詞レンマの標準形正規化。

#### 規則 `N1`: 等位項・同格・複合固有名詞の主要部正規化 (`coordination_head_collapse`)

- **種別**: `normalization` | **コーパス実発火数**: **405 件** | **無効化時の違反増加**: 6 件
- **形式条件**: `walk {conj, appos, flat, compound} within nominal domain to coordination head`
- **仕様解説**: 等位接続された名詞項（conj）、同格（appos）、複数語固有名詞（flat）への引用を、節境界を越えない範囲で等位構造の先頭主要部へ正規化する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:86 `tu se' solo colui da cu' io tolsi`  
  Token `86.4` **`colui`** (lemma=`colui`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — 正規出力タプル: `86.2 se'(subj=[tu] (86.1), attr=[colui] (86.4))`
  - *地獄篇 (Inferno)* 1:89 `aiutami da lei, famoso saggio,`  
  Token `89.1` **`aiutami`** (lemma=`aiutare+mi`, pos=`verb+pronoun`, deprel=`conj`, case=`accusative`) — 正規出力タプル: `89.1 aiutami(subj=∅, obj=[+mi] (89.1), obl:da=[lei] (89.3))`

#### 規則 `N2`: Layer 3 名詞句主要部と Layer 4 依存付着点の等価正規化 (`np_head_equivalence`)

- **種別**: `normalization` | **コーパス実発火数**: **4 件** | **無効化時の違反増加**: 4 件
- **形式条件**: `Layer-3 NPSpan(start..end, head) unifies modifier/determiner attachment with NP head`
- **仕様解説**: 同一の名詞句スパン内で Layer 3 の句主要部（head）と Layer 4 の依存付着トークンが異なる場合、同一項への引用として正規化する。
- **実コーパス発火例（原文自動抽出）**:
  - *煉獄篇 (Purgatorio)* 30:25 `e la faccia del sol nascere ombrata,`  
  Token `25.5` **`sol`** (lemma=`sole`, pos=`noun`, deprel=`nmod`) — 正規出力タプル: `25.6 nascere(subj=[sol nascere] (25.5))`
  - *煉獄篇 (Purgatorio)* 31:131 `ne li atti, l'altre tre si fero avanti,`  
  Token `131.6` **`tre`** (lemma=`tre`, pos=`numeral`, deprel=`nummod`) — 正規出力タプル: `132.1 danzando(subj=[l'altre tre] (131.6), obl:a=[loro angelico caribo] (132.5))`

#### 規則 `N3`: 複合前置詞スタック（fixed 連鎖）の正規化 (`multiword_preposition_stack`)

- **種別**: `normalization` | **コーパス実発火数**: **156 件** | **無効化時の違反増加**: 0 件
- **形式条件**: `case head with fixed child (e.g. dinanzi a, in su, dietro a) -> governing nominal & head lemma`
- **仕様解説**: fixed 関係で結ばれた複合前置詞（dinanzi a, in su, dietro a 等）を束ね、支配される名詞主要部と先頭前置詞レンマへ正規化する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 4:7 `Vero è che 'n su la proda mi trovai`  
  Token `7.4` **`'n`** (lemma=`in`, pos=`preposition`, deprel=`case`)
  - *地獄篇 (Inferno)* 8:82 `Io vidi più di mille in su le porte`  
  Token `82.6` **`in`** (lemma=`in`, pos=`preposition`, deprel=`case`)

#### 規則 `N4`: 冠詞融合・古語前置詞レンマの標準形正規化 (`preposition_lemma_canonicalization`)

- **種別**: `normalization` | **コーパス実発火数**: **1,391 件** | **無効化時の違反増加**: 0 件
- **形式条件**: `articulated/archaic prepositions (nel->in, pel->per, sanza->senza, fra->tra, inver'->verso)`
- **仕様解説**: 冠詞融合形（nel→in, del→di, pel→per）や詩的異表記（sanza→senza, inver'→verso, fra→tra）を統一された標準 obl:<prep> ロール名へ正規化する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.1` **`Nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)
  - *地獄篇 (Inferno)* 1:6 `che nel pensier rinova la paura!`  
  Token `6.2` **`nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)

---

## 第3部：構造整合性・スロット認容性ゲート

提供される全タプルがトークン座標・語形・節参照・品詞認容性・役割一意性のすべてにおいて無矛盾であることを保証する検証ゲート群。

### 3.1 座標整合性・項スロット認容性・二重ロール検証

トークン境界と語形一致、節補部参照先の実在性、名詞句・代名詞・副詞的斜格の認容性、および単一トークンの二重役割禁止（二重接語融合トークンの認可を含む）。

#### 規則 `V1`: トークン座標・語形一致・節補部参照先のハード整合性検証 (`token_and_clausal_integrity`)

- **種別**: `integrity` | **コーパス実発火数**: **17,891 件** | **無効化時の違反増加**: 0 件
- **形式条件**: `in-unit bounds & word match; (0,0) only for subj/empty; arg==pred only for verb+pronoun; ccomp/xcomp in preds`
- **仕様解説**: ユニット内のトークン範囲、表層語形の一致、ゼロ番地 (0,0) の主語限定、自己参照の接合代名詞動詞への限定、および ccomp/xcomp 参照先の述語実在性を厳格に検証する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### 規則 `V2`: 項スロットの名詞句・代名詞・述語・副詞的斜格認容性ゲート (`nominal_and_adverbial_admissibility`)

- **種別**: `membership` | **コーパス実発火数**: **28,403 件** | **無効化時の違反増加**: 0 件
- **形式条件**: `arg in NP_heads | pronouns | predicates | adverbial_obl | ARG_DEPRELS`
- **仕様解説**: すべての非ゼロ項が、Layer 3 名詞句主要部・代名詞・ユニット内述語・副詞的斜格・UD項位置のいずれかとして文法的に認容される位置にあることを検証する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### 規則 `V3`: 同一述語における同一トークンの二重ロール禁止ゲート (`single_role_per_argument_gate`)

- **種別**: `dual_role` | **コーパス実発火数**: **33,440 件** | **無効化時の違反増加**: 0 件
- **形式条件**: `|roles(pred, arg)| <= 1 unless licensed by V4 multi-slot fused clitic`
- **仕様解説**: V4 で認可される複数代名詞融合形を除き、1つのトークンが同一述語に対して複数の異なる役割（subj と obj 等）を同時に担う自己矛盾を禁止する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### 規則 `V4`: 複数代名詞融合トークン（二重接語）の複数ロール認可 (`multi_slot_fused_clitic_license`)

- **種別**: `dual_role` | **コーパス実発火数**: **4 件** | **無効化時の違反増加**: 4 件
- **形式条件**: `pos.count('pronoun') >= 2 with distinct supporting case/ slots (e.g. dative+accusative)`
- **仕様解説**: 2つの代名詞が融合したトークン（gliel', faccel 等）について、case アネックスの複数スロット（dative+accusative 等）が裏付ける場合に限り同一述語での2ロール充足を認可する。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 16:111 `porsila a lui aggroppata e ravvolta.`  
  Token `111.1` **`porsila`** (lemma=`porre+si+la`, pos=`verb+pronoun+pronoun`, deprel=`root`, case=`dative+accusative`) — 正規出力タプル: `111.1 porsila(subj=∅, obj=[+si] (111.1), obj=aggroppata (111.4), iobj=[+si] (111.1), obl:a=[lui] (111.3))`
  - *天国篇 (Paradiso)* 5:41 `e fermalvi entro; ché non fa scïenza,`  
  Token `41.2` **`fermalvi`** (lemma=`fermare+lo+vi`, pos=`verb+pronoun+pronoun`, deprel=`conj`, case=`accusative+locative`) — 正規出力タプル: `41.2 fermalvi(subj=∅, obj=[+lo] (41.2), obl=[+lo] (41.2))`

#### 規則 `V5`: 再帰接語の主語化禁止ゲート (`reflexive_clitic_subject_gate`)

- **種別**: `membership` | **コーパス実発火数**: **11,864 件** | **無効化時の違反増加**: 0 件
- **形式条件**: `role == subj and arg != (0,0) => not (deprel(arg) ~ expl* and case(arg) ~ reflexive*)`
- **仕様解説**: 顕在主語（subj）は再帰の expl 接語（si, mi, ti）を指してはならない。接語は項スロットに入らず、主語は別に顕在するかゼロ主語となる。接語が融合した不定詞そのものが節主語（nsubj）となる場合は対象外。
- **実コーパス発火例（原文自動抽出）**:
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *地獄篇 (Inferno)* 1:5 `esta selva selvaggia e aspra e forte`  
  Token `5.2` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`nsubj`) — 正規出力タプル: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

---

## 総合規則索引 (Master Rule Index)

| ID | 規則名 | コード名 | 種別 | 節 | 実発火数 | 無効化影響 | 代表発火箇所 | 概要 |
| :--- | :--- | :--- | :--- | :---: | ---: | ---: | :--- | :--- |
| `D1` | 節主要部の述語認定 | `clause_head_predicate` | `derivation` | 1.1 | 14,764 | 2,303 | `inferno 1:2.2` | 節主要部ラベル（root, ccomp, xcomp, csubj, advcl, acl, acl:relcl, parataxis）を持つトークンを述語として認定する。 |
| `D2` | 項を支配する非助動詞の述語昇格 | `verb_with_argument_predicate` | `derivation` | 1.1 | 13 | 13 | `inferno 5:137.8` | 節主要部ラベルを持たない動詞であっても、助動詞・繋辞以外で中核項または斜格項を支配する場合は述語に昇格する。 |
| `D3` | 繋辞動詞の正規述語昇格（コピュラ構文統一） | `copular_verb_promotion` | `derivation` | 1.1 | 994 | 2,347 | `inferno 1:7.2` | 名詞・形容詞等の非動詞主要部が動詞の繋辞（cop）を伴う場合、繋辞動詞を正規述語に昇格させ、補語を attr 項として統一表現する。 |
| `D4` | 二次述語形容詞・名詞（裸の xcomp）の重複述語抑止 | `secondary_xcomp_filter` | `derivation` | 1.1 | 513 | 516 | `inferno 1:51.7` | 独自の項や助動詞を持たない非動詞の xcomp 補語（parea fioco の fioco 等）は主節動詞の補語に留め、空の重複述語タプルを生成しない。 |
| `D5` | 無項接続詞・空所化残余主要部の述語除外 | `connective_and_orphan_filter` | `derivation` | 1.1 | 9 | 1 | `inferno 19:114.4` | 節主要部位置に置かれた項を持たない接続詞や、動詞省略節（orphan）の非動詞主要部が誤って述語化されるのを防ぐ。 |
| `D6` | 等位接続された述語の昇格 | `coordinate_predicate_promotion` | `derivation` | 1.1 | 3,084 | 392 | `inferno 1:9.1` | 述語に連なる等位要素（conj）のうち、動詞（第2パスの定形動詞を含む）または独自の項・繋辞を持つ要素を述語として昇格させる。 |
| `D7` | 中核項および節補部のロール導出 | `core_and_clausal_arguments` | `derivation` | 1.2 | 20,793 | 12,804 | `inferno 1:3.4` | UDの中核項（nsubj/csubj→subj, obj, iobj, attr）および節補部（xcomp, ccomp）を正規ロールへ写像し、節補部の参照先は D3 の繋辞昇格に連動させる。 |
| `D8` | 前置詞斜格のレンマ修飾と裸斜格の導出 | `prepositional_oblique_qualification` | `derivation` | 1.2 | 9,117 | 9,118 | `inferno 1:1.2` | 斜格項（obl, obl:agent）に前置詞（case 子ノード）がある場合は正規化レンマ付きの obl:<prep> とし、前置詞がない場合は裸の obl とする。 |
| `D9` | 助動詞・繋辞側に付着した項の回収 | `auxiliary_stranded_arguments` | `derivation` | 1.2 | 13 | 13 | `inferno 16:105.4` | 迂言形の助動詞・繋辞トークンに付着した非主語項（および逆向きに cop 付与された名詞・形容詞補語）を述語本体へ回収する。 |
| `D10` | 動詞接合代名詞（エンクリティック）項の導出 | `fused_enclitic_arguments` | `derivation` | 1.2 | 392 | 395 | `inferno 1:59.2` | 動詞に融合した接合代名詞（Rispuosemi, dipartilla, faccel 等）について、case アネックスの格に基づき独立参与者の項（obj, iobj, obl）を導出する（再帰態マーカー reflexive は除外）。 |
| `D11` | 分離接語（expl）における独立参与者の抽出と再帰接語の統一除外 | `expletive_clitic_participants` | `derivation` | 1.2 | 65 | 65 | `inferno 2:40.2` | Layer 4 で expl とされた接語のうち、case アネックスが独立参加者（与格・対格・奪格・処格）と判定したものを項として復元し、純粋な再帰マーカー（reflexive）は一貫して除外する。 |
| `D12` | 代名詞格アネックスによる直接・間接目的語ロールの確定 | `case_corroborated_clitic_role` | `derivation` | 1.2 | 2 | 2 | `inferno 19:33.4` | 代名詞の obj / iobj について、Layer 4 の依存ラベルと case アネックスの単一格（accusative / dative）が食い違う場合、格アネックスに従ってロールを確定する。 |
| `D13` | 等位動詞間の主語継承と境界遮断 | `coordinate_subject_inheritance` | `derivation` | 1.3 | 1,129 | 2 | `inferno 1:24.8` | 主語を持たない非従属の等位動詞（conj）は、直前の等位項から顕在主語を継承する。探す順は、手前の兄弟の等位項（近い順）、次に第1等位項（等位項はすべて第1等位項に付く）、さらに入れ子の等位構造の外側である。従属接続詞（mark）を持つ等位項に当たれば継承を遮断する。非人称の si（expl:impers、または Layer 2 で impersonal 指定の expl）を持つ等位動詞や、節補語を持つ非人称述語（convenire、bisognare、occorrere）は継承しない。自身の cc を持たない等位項は、非動詞の供給元で探索を止める。 |
| `D14` | 定形述語におけるゼロ主語（Pro-Drop ∅）の付与 | `finite_pro_drop_subject` | `derivation` | 1.3 | 4,124 | 179 | `inferno 1:2.2` | 顕在主語も継承主語も持たない定形述語（自身の活用または定形助動詞により人称を持つもの）に対し、明示的なゼロ主語 subj = (0, 0)（∅）を付与する。 |
| `D15` | 動詞省略（Gapping）等位節の残余項スロット割り当て | `gapped_conjunct_remnants` | `derivation` | 1.3 | 23 | 33 | `inferno 11:36.1` | 動詞が省略された等位節（orphan 子ノードを持つ conj）の残余要素を主節述語の項スロットへ再割り当てする（前置詞一致を優先し、ゼロ主語スロットは末尾に回す）。動詞省略節が先に来て等位構造の主要部になる場合は、その conj のうち最も近い完全な述語の項スロットへだけ割り当てる（後続の conj や、省略節が付く述語には割り当てない）。動詞省略節が並行する項に conj として付く場合は、その項の役割を引き継ぎ、orphan だけを（主語以外の）スロットへ割り当てる。対応するスロットのない前置詞付き残余は独自の斜格とし、動詞の残余は同じ法の節スロットとだけ組み（冠詞が付けば名詞扱い）、副詞の残余はスロットを埋めない。 |
| `D16` | 格アネックスによる省略節残余項のスロット優先確定 | `gapped_remnant_case_claim` | `derivation` | 1.3 | 7 | 4 | `inferno 19:114.4` | 交差配列や倒置を含む動詞省略節において、語順による割り当ての前に case アネックスの格（主格・対格・与格）を用いて残余代名詞のスロットを確定する。 |
| `S1` | ゼロ主語（∅）の文内具体主語への解決認可 | `pro_drop_referent_resolution` | `subject_authority` | 2.1 | 400 | 800 | `inferno 1:121.8` | 機械導出がゼロ主語（0, 0）となる箇所において、同一ユニット内に文脈・統語上特定可能な具体主語トークンがある場合はその解決値を認可する。ただし Layer 2 で動詞と人称・数が一致しない主語（命令形の呼びかけ相手、引用された命令の話者など）は認可しない。節主語は判定しない。 |
| `S2` | 非定形述語のコントロール・繰り上げ主語解決 | `non_finite_control_resolution` | `subject_authority` | 2.1 | 568 | 1,656 | `inferno 1:23.1` | 局所主語を持たない不定詞・ジェルンディオ・分詞について、主節側のコントロール連鎖（主語・目的語・斜格・接合代名詞）から主語を解決する。 |
| `S3` | 連体分詞・縮約関係節の被修飾名詞主語解決 | `adnominal_participle_subject` | `subject_authority` | 2.1 | 161 | 222 | `inferno 1:17.1` | 名詞を修飾する分詞節・関係節（acl, acl:relcl）において、被修飾主要部名詞（または同一指標の関係代名詞）を主語として解決する。 |
| `S4` | 人称・数不一致による等位継承主語の棄却と再解決 | `coordinate_agreement_override` | `subject_authority` | 2.1 | 241 | 418 | `inferno 2:56.2` | 等位継承された主語（D13）が対象動詞または供給元動詞と人称・数で矛盾する場合、保存行が同じ主語を持つかどうかにかかわらず、誤った継承主語を棄却してゼロ主語（∅）またはコントロール主語へ切り替える。保存行が同じ主語を保てるのは対象動詞自身と一致する場合だけで、コントロール解決と等位主要部の主語一致も一致する主語だけを認める。 |
| `N1` | 等位項・同格・複合固有名詞の主要部正規化 | `coordination_head_collapse` | `normalization` | 2.2 | 405 | 6 | `inferno 1:86.4` | 等位接続された名詞項（conj）、同格（appos）、複数語固有名詞（flat）への引用を、節境界を越えない範囲で等位構造の先頭主要部へ正規化する。 |
| `N2` | Layer 3 名詞句主要部と Layer 4 依存付着点の等価正規化 | `np_head_equivalence` | `normalization` | 2.2 | 4 | 4 | `purgatorio 30:25.5` | 同一の名詞句スパン内で Layer 3 の句主要部（head）と Layer 4 の依存付着トークンが異なる場合、同一項への引用として正規化する。 |
| `N3` | 複合前置詞スタック（fixed 連鎖）の正規化 | `multiword_preposition_stack` | `normalization` | 2.2 | 156 | 0 | `inferno 4:7.4` | fixed 関係で結ばれた複合前置詞（dinanzi a, in su, dietro a 等）を束ね、支配される名詞主要部と先頭前置詞レンマへ正規化する。 |
| `N4` | 冠詞融合・古語前置詞レンマの標準形正規化 | `preposition_lemma_canonicalization` | `normalization` | 2.2 | 1,391 | 0 | `inferno 1:1.1` | 冠詞融合形（nel→in, del→di, pel→per）や詩的異表記（sanza→senza, inver'→verso, fra→tra）を統一された標準 obl:<prep> ロール名へ正規化する。 |
| `V1` | トークン座標・語形一致・節補部参照先のハード整合性検証 | `token_and_clausal_integrity` | `integrity` | 3.1 | 17,891 | 0 | `inferno 1:2.2` | ユニット内のトークン範囲、表層語形の一致、ゼロ番地 (0,0) の主語限定、自己参照の接合代名詞動詞への限定、および ccomp/xcomp 参照先の述語実在性を厳格に検証する。 |
| `V2` | 項スロットの名詞句・代名詞・述語・副詞的斜格認容性ゲート | `nominal_and_adverbial_admissibility` | `membership` | 3.1 | 28,403 | 0 | `inferno 1:1.2` | すべての非ゼロ項が、Layer 3 名詞句主要部・代名詞・ユニット内述語・副詞的斜格・UD項位置のいずれかとして文法的に認容される位置にあることを検証する。 |
| `V3` | 同一述語における同一トークンの二重ロール禁止ゲート | `single_role_per_argument_gate` | `dual_role` | 3.1 | 33,440 | 0 | `inferno 1:1.2` | V4 で認可される複数代名詞融合形を除き、1つのトークンが同一述語に対して複数の異なる役割（subj と obj 等）を同時に担う自己矛盾を禁止する。 |
| `V4` | 複数代名詞融合トークン（二重接語）の複数ロール認可 | `multi_slot_fused_clitic_license` | `dual_role` | 3.1 | 4 | 4 | `inferno 16:111.1` | 2つの代名詞が融合したトークン（gliel', faccel 等）について、case アネックスの複数スロット（dative+accusative 等）が裏付ける場合に限り同一述語での2ロール充足を認可する。 |
| `V5` | 再帰接語の主語化禁止ゲート | `reflexive_clitic_subject_gate` | `membership` | 3.1 | 11,864 | 0 | `inferno 1:3.4` | 顕在主語（subj）は再帰の expl 接語（si, mi, ti）を指してはならない。接語は項スロットに入らず、主語は別に顕在するかゼロ主語となる。接語が融合した不定詞そのものが節主語（nsubj）となる場合は対象外。 |

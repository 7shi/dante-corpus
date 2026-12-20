# 『神曲』の述語と項の規則

> 100歌、3,477解析単位、検証違反0件。登録29規則、有効29規則、発火を記録した規則は28件、有効で発火の記録がない規則は1件。

---

## 述語と項の読み方

`Canto.skel()` は[統合注釈](../../annotations)に保存された採用済みの項を述語ごとにまとめる。
[導出処理](../../dante_corpus/skel/derive.py)は、解析単位内の形態情報・代名詞の格スロット・依存関係から比較用の分析を組み立てる。
[検証処理](../../dante_corpus/skel/validate.py)では名詞句の範囲も参照する。項が詩行をまたぐときは解析単位全体を確認する。

`51.7` は同じ歌の第51行、第7トークンを表す。各項には役割と参照先の座標がある。
役割は `subj`、`obj`、`iobj`、`attr`、`xcomp`、`ccomp`、`obl`、`obl:<lemma>`。行形式では次の3つを区別する。

| 表記 | 意味 |
| --- | --- |
| 述語のトークン番号が 0 | この詩行に述語がないことを示す番兵行。 |
| 述語のトークン番号が正で、役割が空 | 述語はあるが、項は記載されていない。 |
| 述語のトークン番号が正で、`subj` の参照先が `(0, 0)` | ゼロ主語。特定のトークンを指さない。 |

## 依存関係から述語を決める手順

1. 非動詞の主要部に従属する繋辞動詞を調べる（D3）。昇格した各繋辞は主要部を `attr` とする。
   繋辞が複数あれば、本文で最後の繋辞に節への参照を向け、主要部の子も引き継がせる。
2. 節の主要部を調べる（D1）。述語として採用する前に、接続詞と省略節の除外条件（D5）、二次述語の除外条件（D4）を適用する。
3. 条件を満たす等位項を昇格させ（D6）、項を持つ動詞を加え（D2）、人称情報のある動詞に限って再び等位関係を調べる。
   通常の節主要部の範囲外にある昇格済みの繋辞も加える。
4. 助動詞などに付いた項を含めて子を集め（D9）、確定した述語集合に基づいて役割を決める（D7–D8）。
   接語の格スロット（D10–D12）、主語の継承と省略（D13–D14）、動詞省略節の残余要素（D15–D16）の順に調べる。

### 依存関係の xcomp が attr になる条件

D4 で**項に当たる子**の依存関係は `nsubj`、`nsubj:pass`、`csubj`、`csubj:pass`、`obj`、`iobj`、旧形式の `attr`、`xcomp`、`ccomp`、`obl`、`obl:agent`。
**助動詞・繋辞に当たる子**は `aux`、`aux:pass`、`cop`。直属の子だけを調べる。修飾語だけでは条件を満たさない。

D4 は、`xcomp` の形態情報が欠けているか非動詞であり、かつ上記のどちらの子も持たない場合に、節主要部としての昇格を見送る。
D7 は D3 に従って節の参照先を繋辞に振り替えてから、参照先が述語集合に含まれるかを判定する。

| 依存関係 | 参照先が述語 | 参照先が述語集合の外 |
| --- | --- | --- |
| `xcomp` | `xcomp` | `attr` |
| `ccomp` | `ccomp` | `obj` |
| `csubj`、`csubj:pass` | `subj` | `subj` |

- **地獄篇 1:51** — *grame*（51.7）には条件を満たす子がない。
  *viver*（51.6）は `attr=51.7` を取り、51.7 自体は述語にならない。
- **地獄篇 2:33** — *degno*（33.2）には斜格項がある。
  *crede*（33.10）は `xcomp=33.2` を取り、*degno* は `obl:a=33.4` を取る。

どちらも依存関係は `xcomp` のままにする。骨格では、昇格した繋辞の主要部（D3）や、依存方向が逆の非動詞の繋辞子（D9）にも `attr` を使う。
旧形式の依存関係 `attr` も読み込める。[対照テスト](../../tests/test_knowledge_inventory.py)は採用済みの行と導出した行の両方を検査する。

## 差異を検討する手順

まず述語の座標を照合し、次に各項の参照先と役割を確認する。目的語を加える前に、述語と助動詞の代名詞スロットを調べる。
主語については、機械的に導出した候補と S1–S4 が許容する別の読みを区別する。
参照先を直す前に名詞句の範囲と前置詞の等価性を確認する。
[比較処理](../../dante_corpus/skel/rules.py)は前置詞の異形を正規化するが、`attr` と `xcomp` を一律に同一視しない。
V1 は、節補部として残る項が同じ解析単位内の述語を指すことを要求する。

## 規則一覧の読み方

[規則台帳](../../dante_corpus/skel/registry.py)に識別子と条件がある。
[集計処理](../../tools/skel/census_rules.py)は正常な行の検査を含め、規則ごとに記録された回数を数える。
違反数の変化は、該当規則だけを無効にしたときの検証違反数から通常時の違反数を引いた値である。
差がゼロでも導出結果が変わる場合がある。用例には記録位置と、取得できた場合はその位置を含む採用済みのタプルを示す。
同じ位置が複数のタプルに現れることもある。詳しくは[監査記録](../SKELETON_AUDIT.md)を参照。

この導入部は [predicate_spec-ja.md](predicate_spec-ja.md)、各規則は台帳で編集する。
リポジトリのルートで `uv run tools/skel/generate_rules_doc.py` を実行すると英語版と日本語版を同時に更新できる。

---

## アーキテクチャと規則階層ツリー

```mermaid
flowchart TD
    ROOT["述語と項の規則"]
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

依存木、形態情報、代名詞の格スロットから述語と項を導出する。

### 1.1 述語同定とコピュラ（繋辞）構文の統一

節主要部の確定前に D3・D5・D4 を適用し、D2 の前後で D6 を実行する。

#### 規則 `D1`: 節主要部の述語認定 (`clause_head_predicate`)

- **種別**: `derivation` | **コーパス実発火数**: **14,500 件** | **無効化による違反数の変化**: 2,283 件
- **形式条件**: `deprel in {root, ccomp, xcomp, csubj, csubj:pass, advcl, acl, acl:relcl, parataxis}`
- **仕様解説**: D5 と D4 の除外条件を適用した後、節主要部を述語にする。D3 で繋辞が昇格していれば、その繋辞を述語にする。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### 規則 `D2`: 項を支配する非助動詞の述語昇格 (`verb_with_argument_predicate`)

- **種別**: `derivation` | **コーパス実発火数**: **12 件** | **無効化による違反数の変化**: 12 件
- **形式条件**: `is_verb_pos(pos) and deprel not in {aux, aux:pass, cop} and has child in ARG_DEPRELS`
- **仕様解説**: 最初の等位関係の判定後、項を子に持つ未採用の動詞を加える。助動詞・繋辞の依存関係を持つものは除く。
- **記録された用例**
  - *地獄篇 (Inferno)* 5:137 `Galeotto fu 'l libro e chi lo scrisse:`  
  Token `137.8` **`scrisse`** (lemma=`scrivere`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `137.8 scrisse(subj=[chi lo scrisse] (137.6), obj=lo (137.7))`
  - *煉獄篇 (Purgatorio)* 5:39 `né, sol calando, nuvole d'agosto,`  
  Token `39.3` **`calando`** (lemma=`calare`, pos=`verb`, deprel=`orphan`) — 正規出力タプル: `39.3 calando(subj=[sol] (39.2))`

#### 規則 `D3`: 繋辞動詞の正規述語昇格（コピュラ構文統一） (`copular_verb_promotion`)

- **種別**: `derivation` | **コーパス実発火数**: **1,473 件** | **無効化による違反数の変化**: 3,485 件
- **形式条件**: `not is_verb_pos(head) and child.deprel == 'cop' and is_verb_pos(child) -> pred=child, attr=head`
- **仕様解説**: 非動詞の主要部に付く各繋辞動詞を昇格させ、主要部を attr とする。節への参照は最後の繋辞に向ける。その繋辞自身の主語を主要部の主語より優先する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`
  - *地獄篇 (Inferno)* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.7` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `4.7 è(subj=dir (4.4), attr=[cosa dura] (4.8))`

#### 規則 `D4`: 二次述語形容詞・名詞（裸の xcomp）の重複述語抑止 (`secondary_xcomp_filter`)

- **種別**: `derivation` | **コーパス実発火数**: **509 件** | **無効化による違反数の変化**: 511 件
- **形式条件**: `xcomp + no verbal tag + no child in ARG_DEPRELS or _AUX_DEPRELS -> skip D1`
- **仕様解説**: 非動詞または形態情報のない xcomp が項・助動詞・繋辞を子に持たなければ、節主要部としての昇格を見送る。繋辞への参照の振り替え後に D7 が最終的な役割を決める。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:51 `e molte genti fé già viver grame,`  
  Token `51.7` **`grame`** (lemma=`grame`, pos=`adjective`, deprel=`xcomp`) — 正規出力タプル: `51.6 viver(attr=grame (51.7))`
  - *地獄篇 (Inferno)* 1:58 `tal mi fece la bestia sanza pace,`  
  Token `58.1` **`tal`** (lemma=`tale`, pos=`adjective`, deprel=`xcomp`) — 正規出力タプル: `58.3 fece(subj=[la bestia sanza pace] (58.5), obj=mi (58.2), attr=[tal] (58.1))`

#### 規則 `D5`: 無項接続詞・空所化残余主要部の述語除外 (`connective_and_orphan_filter`)

- **種別**: `derivation` | **コーパス実発火数**: **11 件** | **無効化による違反数の変化**: 1 件
- **形式条件**: `(pos == conjunction without args) or (non-verb head of 'orphan' child)`
- **仕様解説**: 項を持たない接続詞と、orphan の主要部で非動詞または形態情報のないものを節主要部の候補から除く。
- **記録された用例**
  - *地獄篇 (Inferno)* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — 正規出力タプル: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *地獄篇 (Inferno)* 23:18 `che 'l cane a quella lievre ch'elli acceffa’.`  
  Token `18.3` **`cane`** (lemma=`cane`, pos=`noun`, deprel=`advcl`)

#### 規則 `D6`: 等位接続された述語の昇格 (`coordinate_predicate_promotion`)

- **種別**: `derivation` | **コーパス実発火数**: **2,995 件** | **無効化による違反数の変化**: 415 件
- **形式条件**: `deprel == 'conj' resolving to predicate and (is_verb_pos or has arg/aux child)`
- **仕様解説**: 等位関係を述語・繋辞の主要部・節主要部までたどる。接続詞と動詞省略節の等位項は除く。非動詞には項・助動詞・繋辞のいずれかの子が必要。2回目は人称情報のある動詞に限る。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:9 `dirò de l'altre cose ch'i' v'ho scorte.`  
  Token `9.1` **`dirò`** (lemma=`dire`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `9.1 dirò(subj=∅, obl:di=[l'altre cose ch'i' v'ho scorte] (9.5))`
  - *地獄篇 (Inferno)* 1:16 `guardai in alto e vidi le sue spalle`  
  Token `16.5` **`vidi`** (lemma=`vedere`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `16.5 vidi(subj=∅, obj=[le sue spalle] (16.8))`

### 1.2 中核項・前置詞斜格・接語代名詞項の導出

参照先を決めてから役割を割り当てる。独立した接語と融合した接語の両方を調べる。

#### 規則 `D7`: 中核項および節補部のロール導出 (`core_and_clausal_arguments`)

- **種別**: `derivation` | **コーパス実発火数**: **19,797 件** | **無効化による違反数の変化**: 11,804 件
- **形式条件**: `xcomp -> xcomp if predicate else attr, ccomp -> ccomp if predicate else obj`
- **仕様解説**: 受動を含む名詞主語・節主語を subj とする。obj と iobj は D12 の補正を除き維持し、旧形式の attr はそのまま読む。D3 で参照先を振り替えた後、述語なら xcomp・ccomp を維持し、述語集合の外ならそれぞれ attr・obj とする。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *地獄篇 (Inferno)* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

#### 規則 `D8`: 前置詞斜格のレンマ修飾と裸斜格の導出 (`prepositional_oblique_qualification`)

- **種別**: `derivation` | **コーパス実発火数**: **9,226 件** | **無効化による違反数の変化**: 9,227 件
- **形式条件**: `deprel in {obl, obl:agent} -> obl:<prep_lemma> (via case child) or bare obl`
- **仕様解説**: トークン番号順で最初の case の子から、+ より前の見出し語を取り出して正規化する。見出し語がなければ単独の obl とする。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### 規則 `D9`: 助動詞・繋辞側に付着した項の回収 (`auxiliary_stranded_arguments`)

- **種別**: `derivation` | **コーパス実発火数**: **2 件** | **無効化による違反数の変化**: 2 件
- **形式条件**: `non-subj ARG_DEPRELS attached to aux/cop child (or inverted non-verb cop child)`
- **仕様解説**: 昇格した繋辞以外の述語では、直属の子に同じ依存関係がない主語以外の項を助動詞などから回収する。逆向きに付いた非動詞の cop の子は attr とする。
- **記録された用例**
  - *地獄篇 (Inferno)* 16:105 `sì che 'n poc' ora avria l'orecchia offesa.`  
  Token `105.4` **`poc'`** (lemma=`poco`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `105.9 offesa(subj=∅, obj=[l'orecchia offesa] (105.8), obl:in=[poc'] (105.4))`
  - *煉獄篇 (Purgatorio)* 16:15 `pur: «Guarda che da me tu non sia mozzo».`  
  Token `15.5` **`me`** (lemma=`me`, pos=`pronoun`, deprel=`obl`, case=`ablative`) — 正規出力タプル: `15.9 mozzo(subj=[tu] (15.6), obl:da=[me] (15.5))`

#### 規則 `D10`: 動詞接合代名詞（エンクリティック）項の導出 (`fused_enclitic_arguments`)

- **種別**: `derivation` | **コーパス実発火数**: **402 件** | **無効化による違反数の変化**: 403 件
- **形式条件**: `verb+pronoun with case in {accusative->obj, dative->iobj, ablative/locative->obl}`
- **仕様解説**: 代名詞と融合した動詞の格スロットを読み、述語自身または代名詞を含む助動詞を参照する。D3 で昇格した繋辞は助動詞として扱わない。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:59 `che, venendomi 'ncontro, a poco a poco`  
  Token `59.2` **`venendomi`** (lemma=`venire+mi`, pos=`verb+pronoun`, deprel=`advcl`, case=`dative`) — 正規出力タプル: `59.2 venendomi(subj=∅, iobj=[+mi] (59.2))`
  - *地獄篇 (Inferno)* 1:67 `Rispuosemi: «Non omo, omo già fui,`  
  Token `67.1` **`Rispuosemi`** (lemma=`rispondere+mi`, pos=`verb+pronoun`, deprel=`root`, case=`dative`) — 正規出力タプル: `67.1 Rispuosemi(subj=∅, iobj=[+mi] (67.1), ccomp=fui (67.6))`

#### 規則 `D11`: 分離接語（expl）における独立参与者の抽出と再帰接語の統一除外 (`expletive_clitic_participants`)

- **種別**: `derivation` | **コーパス実発火数**: **46 件** | **無効化による違反数の変化**: 46 件
- **形式条件**: `deprel in {expl, expl:pass, expl:impers} with non-reflexive case in {dative->iobj, accusative->obj, ablative/locative->obl}`
- **仕様解説**: expl・expl:pass・expl:impers の子について、参与者を示す格スロットごとに項を加える。再帰と呼格のスロットからは項を作らない。
- **記録された用例**
  - *地獄篇 (Inferno)* 3:118 `Così sen vanno su per l'onda bruna,`  
  Token `118.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — 正規出力タプル: `118.3 vanno(subj=∅, obl=[+ne] (118.2), obl:per=[l'onda bruna] (118.7))`
  - *地獄篇 (Inferno)* 8:109 `Così sen va, e quivi m'abbandona`  
  Token `109.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — 正規出力タプル: `109.3 va(subj=[lo dolce padre] (110.3), obl=[+ne] (109.2))`

#### 規則 `D12`: 代名詞格アネックスによる直接・間接目的語ロールの確定 (`case_corroborated_clitic_role`)

- **種別**: `derivation` | **コーパス実発火数**: **0 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `direct object role conflicts with one accusative or dative slot`
- **仕様解説**: 格スロットが1つだけなら、与格の obj を iobj に、対格の iobj を obj に直す。複数スロットには適用しない。
- 今回の集計では用例なし。

### 1.3 等位主語継承・ゼロ主語（Pro-Drop）・動詞省略（Gapping）

ゼロ主語を置く前に共有主語を探す。主節の項を組み立てた後で省略節の残余要素を対応させる。

#### 規則 `D13`: 等位動詞間の主語継承と境界遮断 (`coordinate_subject_inheritance`)

- **種別**: `derivation` | **コーパス実発火数**: **1,110 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `unsubordinated verbal conj takes the overt subj of the nearest earlier conjunct (earlier sibling conj nearest first, then the first conjunct, then outward through nested coordination; cut at a mark-bearing conjunct or, for an asyndetic conj, at a non-verbal donor; none for an impersonal-si conj or an impersonal predicate with a clausal complement)`
- **仕様解説**: 主語を欠く等位動詞では、先行する兄弟を近い順に調べてから等位構造の主要部を調べる。mark のある供給元で探索を打ち切る。mark を持つ述語や非人称述語は継承せず、接続詞のない場合は名詞述語からの継承を制限する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:24 `si volge a l'acqua perigliosa e guata,`  
  Token `24.8` **`guata`** (lemma=`guatare`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `24.8 guata(subj=che (22.4))`
  - *地獄篇 (Inferno)* 1:34 `e non mi si partia dinanzi al volto,`  
  Token `34.5` **`partia`** (lemma=`partire`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `34.5 partia(subj=[una lonza leggera e presta molto] (32.2), obl=[mi] (34.3), obl:dinanzi=[al volto] (34.8))`

#### 規則 `D14`: 定形述語におけるゼロ主語（Pro-Drop ∅）の付与 (`finite_pro_drop_subject`)

- **種別**: `derivation` | **コーパス実発火数**: **4,104 件** | **無効化による違反数の変化**: 92 件
- **形式条件**: `finite verb (own person or finite aux/cop) without overt/inherited subj -> subj=(0, 0)`
- **仕様解説**: 主語が見つからず、述語自身、または述語かその主要部に付く助動詞・繋辞に人称情報があれば、subj に (0, 0) を与える。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:7 `Tant' è amara che poco è più morte;`  
  Token `7.2` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `7.2 è(subj=∅, attr=amara (7.3))`

#### 規則 `D15`: 動詞省略（Gapping）等位節の残余項スロット割り当て (`gapped_conjunct_remnants`)

- **種別**: `derivation` | **コーパス実発火数**: **25 件** | **無効化による違反数の変化**: 34 件
- **形式条件**: `gapped conj + orphan children paired onto matrix argument slots (pro-drop ∅ queued last); a gapped first conjunct fills the slots of its nearest full conj predicate only; a gapped conj of an argument takes that argument's role`
- **仕様解説**: 動詞省略節の残余要素を主節の項に対応させる。前置詞の一致を優先しゼロ主語を最後に回す。省略節が先頭なら最も近い完全な等位述語を使う。対応する項に直接付く等位項はその役割を引き継ぎ、残りの orphan は主語以外に割り当てる。対応のない前置詞句は独立した斜格とする。動詞は同じ法の節に合わせ、冠詞付きなら名詞扱いとし、副詞は割り当てない。
- **記録された用例**
  - *地獄篇 (Inferno)* 11:36 `ruine, incendi e tollette dannose;`  
  Token `36.1` **`ruine`** (lemma=`ruina`, pos=`noun`, deprel=`conj`) — 正規出力タプル: `35.4 danno(subj=[Morte per forza e ferute dogliose] (34.1), subj=[ruine, incendi e tollette dannose] (36.1), obl:in=[prossimo] (35.2), obl:in=[suo avere] (35.8))`
  - *地獄篇 (Inferno)* 14:26 `e quella men che giacëa al tormento,`  
  Token `26.2` **`quella`** (lemma=`quello`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — 正規出力タプル: `25.5 era(subj=[Quella che giva 'ntorno] (25.1), subj=[quella men che giacëa al tormento] (26.2), attr=molta (25.7))`

#### 規則 `D16`: 格アネックスによる省略節残余項のスロット優先確定 (`gapped_remnant_case_claim`)

- **種別**: `derivation` | **コーパス実発火数**: **8 件** | **無効化による違反数の変化**: 4 件
- **形式条件**: `single slot: ablative or locative -> obl, otherwise unique matching subj, obj or iobj`
- **仕様解説**: 語順による割り当ての前に単一格の残余要素を調べる。奪格・処格は単独の obl とする。それ以外は適合する中核項の空きがちょうど1つの場合に限り割り当てる。
- **記録された用例**
  - *地獄篇 (Inferno)* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — 正規出力タプル: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *地獄篇 (Inferno)* 25:91 `Elli 'l serpente e quei lui riguardava;`  
  Token `91.1` **`Elli`** (lemma=`elli`, pos=`pronoun`, deprel=`root`, case=`nominative`) — 正規出力タプル: `91.7 riguardava(subj=[Elli] (91.1), subj=[quei] (91.5), obj=['l serpente e quei] (91.3), obj=[lui] (91.6))`

---

## 第2部：主語解決とレイヤー間正規化規則

比較時に許容する別の読みと、導出時の前置詞の扱いを定める。

### 2.1 ゼロ主語・コントロール・分詞主語の解決と一致検証

まず導出された主語を調べる。ゼロ座標、主語の記載なし、継承した参照先では検査が異なる。

#### 規則 `S1`: ゼロ主語（∅）の文内具体主語への解決認可 (`pro_drop_referent_resolution`)

- **種別**: `subject_authority` | **コーパス実発火数**: **358 件** | **無効化による違反数の変化**: 716 件
- **形式条件**: `derived subj == (0, 0) licensed to resolve to concrete in-unit nominal/pronoun unless subject_agreement == 'disagree'`
- **仕様解説**: 導出したゼロ主語に対して、主語の記載なし、ゼロ主語、具体的な参照先を許容する。具体的な参照先には名詞性と一致の検査を行う。一致が不明というだけでは除外しない。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:121 `A le quai poi se tu vorrai salire,`  
  Token `121.8` **`salire`** (lemma=`salire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `121.8 salire(subj=[tu] (121.6), obl:a=[le quai] (121.3))`
  - *地獄篇 (Inferno)* 2:63 `sì nel cammin, che vòlt' è per paura;`  
  Token `63.5` **`vòlt'`** (lemma=`volgere`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `63.5 vòlt'(subj=[l'amico mio] (61.2), obl:in=[cammin] (63.3), obl:per=[paura] (63.8))`

#### 規則 `S2`: 非定形述語のコントロール・繰り上げ主語解決 (`non_finite_control_resolution`)

- **種別**: `subject_authority` | **コーパス実発火数**: **580 件** | **無効化による違反数の変化**: 1,557 件
- **形式条件**: `non-finite xcomp/advcl/ccomp inherits controller from matrix {subj, obj, iobj, obl, +pronoun}`
- **仕様解説**: 導出に主語がなければ、提案された主語を到達可能な制御元とゼロ座標に照らす。探索で解決できない場合は候補集合を限定しない。N1・N2 による等価な参照も認める。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:23 `uscito fuor del pelago a la riva,`  
  Token `23.1` **`uscito`** (lemma=`uscire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `23.1 uscito(subj=che (22.4), obl:con=[lena affannata] (22.6), obl:di=[pelago] (23.4), obl:a=[la riva] (23.7))`
  - *地獄篇 (Inferno)* 1:26 `si volse a retro a rimirar lo passo`  
  Token `26.6` **`rimirar`** (lemma=`rimirare`, pos=`verb`, deprel=`xcomp`) — 正規出力タプル: `26.6 rimirar(subj=[l'animo mio] (25.3), obj=[lo passo] (26.8))`

#### 規則 `S3`: 連体分詞・縮約関係節の被修飾名詞主語解決 (`adnominal_participle_subject`)

- **種別**: `subject_authority` | **コーパス実発火数**: **151 件** | **無効化による違反数の変化**: 208 件
- **形式条件**: `deprel in {acl, acl:relcl} -> modified head nominal or co-indexed relative pronoun`
- **仕様解説**: acl・acl:relcl では連体修飾の主語候補を探索する。昇格した繋辞からは主要部に戻り、提案された主語を候補と照合する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:17 `vestite già de' raggi del pianeta`  
  Token `17.1` **`vestite`** (lemma=`vestire`, pos=`adjective`, deprel=`acl`) — 正規出力タプル: `17.1 vestite(subj=[le sue spalle] (16.8), obl:di=[raggi del pianeta] (17.4))`
  - *地獄篇 (Inferno)* 2:128 `chinati e chiusi, poi che 'l sol li 'mbianca,`  
  Token `128.1` **`chinati`** (lemma=`chinare`, pos=`adjective`, deprel=`acl`) — 正規出力タプル: `128.1 chinati(subj=[Quali fioretti dal notturno gelo] (127.2), obl=[notturno gelo] (127.5))`

#### 規則 `S4`: 人称・数不一致による等位継承主語の棄却と再解決 (`coordinate_agreement_override`)

- **種別**: `subject_authority` | **コーパス実発火数**: **234 件** | **無効化による違反数の変化**: 398 件
- **形式条件**: `subject_agreement == 'disagree' or donor_predicate_disagrees -> drop D13 inherited subj`
- **仕様解説**: 一致に矛盾があればゼロ主語または主語の記載なしを認める。供給元だけに矛盾があり、対象述語とは矛盾しなければ、継承した参照先を維持できる。
- **記録された用例**
  - *地獄篇 (Inferno)* 2:56 `e cominciommi a dir soave e piana,`  
  Token `56.2` **`cominciommi`** (lemma=`cominciare+mi`, pos=`verb+pronoun`, deprel=`conj`, case=`dative`) — 正規出力タプル: `56.2 cominciommi(subj=∅, iobj=[+mi] (56.2), xcomp=dir (56.4))`
  - *地獄篇 (Inferno)* 2:64 `e temo che non sia già sì smarrito,`  
  Token `64.2` **`temo`** (lemma=`temere`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `64.2 temo(subj=∅, ccomp=smarrito (64.8))`

### 2.2 名詞句スパン・等位構造・複合前置詞の正規化

N1・N2 は参照先を比較し、N3 は fixed の子を計測し、N4 は見出し語を正規化する。

#### 規則 `N1`: 等位項・同格・複合固有名詞の主要部正規化 (`coordination_head_collapse`)

- **種別**: `normalization` | **コーパス実発火数**: **503 件** | **無効化による違反数の変化**: 7 件
- **形式条件**: `walk {conj, appos, flat, compound} within nominal domain to coordination head`
- **仕様解説**: 名詞の等位関係・同格・flat・compound を主要部までたどり、節の動詞連鎖に踏み込まない範囲で参照先を正規化する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:68 `e li parenti miei furon lombardi,`  
  Token `68.6` **`lombardi`** (lemma=`lombardo`, pos=`adjective`, deprel=`conj`) — 正規出力タプル: `68.5 furon(subj=[li parenti miei] (68.3), attr=[lombardi] (68.6))`
  - *地獄篇 (Inferno)* 1:86 `tu se' solo colui da cu' io tolsi`  
  Token `86.4` **`colui`** (lemma=`colui`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — 正規出力タプル: `86.2 se'(subj=[tu] (86.1), attr=[colui] (86.4))`

#### 規則 `N2`: 名詞句主要部と依存付着点の等価正規化 (`np_head_equivalence`)

- **種別**: `normalization` | **コーパス実発火数**: **3 件** | **無効化による違反数の変化**: 3 件
- **形式条件**: `both citations in [start, end] and one equals NPSpan.head`
- **仕様解説**: 同じ行の1つの名詞句に含まれる異なる2位置を比較する。どちらかがその名詞句の主要部である場合に限り等価とする。
- **記録された用例**
  - *煉獄篇 (Purgatorio)* 30:25 `e la faccia del sol nascere ombrata,`  
  Token `25.5` **`sol`** (lemma=`sole`, pos=`noun`, deprel=`nmod`) — 正規出力タプル: `25.6 nascere(subj=[sol nascere] (25.5))`
  - *煉獄篇 (Purgatorio)* 31:131 `ne li atti, l'altre tre si fero avanti,`  
  Token `131.6` **`tre`** (lemma=`tre`, pos=`numeral`, deprel=`nummod`) — 正規出力タプル: `132.1 danzando(subj=[l'altre tre] (131.6), obl:a=[loro angelico caribo] (132.5))`

#### 規則 `N3`: 前置詞標識に付く fixed の計測 (`multiword_preposition_stack`)

- **種別**: `normalization` | **コーパス実発火数**: **158 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `first case marker has a fixed child -> record event only`
- **仕様解説**: 選択した case 標識に fixed の子があることを記録する。この計測を無効にしても D8 は標識の見出し語を使う。
- **記録された用例**
  - *地獄篇 (Inferno)* 4:7 `Vero è che 'n su la proda mi trovai`  
  Token `7.4` **`'n`** (lemma=`in`, pos=`preposition`, deprel=`case`)
  - *地獄篇 (Inferno)* 8:82 `Io vidi più di mille in su le porte`  
  Token `82.6` **`in`** (lemma=`in`, pos=`preposition`, deprel=`case`)

#### 規則 `N4`: 冠詞融合・古語前置詞レンマの標準形正規化 (`preposition_lemma_canonicalization`)

- **種別**: `normalization` | **コーパス実発火数**: **1,409 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `articulated/archaic prepositions (nel->in, pel->per, sanza->senza, fra->tra, inver'->verso)`
- **仕様解説**: 対応表で前置詞の異形を正規化する。表記が変わった場合と複合見出し語を数える。先頭成分の切り出しは D8 が独立して行う。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.1` **`Nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)
  - *地獄篇 (Inferno)* 1:6 `che nel pensier rinova la paura!`  
  Token `6.2` **`nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)

---

## 第3部：構造整合性・スロット認容性ゲート

採用済みの行とその参照先を同一解析単位内で検査する。

### 3.1 座標整合性・項スロット認容性・二重ロール検証

導出結果との差を解釈する前に構造上の整合性を検査する。

#### 規則 `V1`: トークン座標・語形一致・節補部参照先のハード整合性検証 (`token_and_clausal_integrity`)

- **種別**: `integrity` | **コーパス実発火数**: **17,628 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `in-unit bounds & word match; (0,0) only for subj/empty; arg==pred only for verb+pronoun; ccomp/xcomp in preds`
- **仕様解説**: 番兵行の配置、述語の語形、重複行、自己参照、項の座標範囲を検査する。xcomp と ccomp は述語を指す必要がある。役割の語彙は別に検査する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### 規則 `V2`: 項スロットの名詞句・代名詞・述語・副詞的斜格認容性ゲート (`nominal_and_adverbial_admissibility`)

- **種別**: `membership` | **コーパス実発火数**: **28,206 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `arg in NP_heads | pronouns | predicates | adverbial_obl | ARG_DEPRELS`
- **仕様解説**: ゼロ座標以外の主語・目的語・斜格を、名詞句主要部、代名詞、述語、依存関係上の項と照合する。条件を満たす副詞、融合形、助動詞・等位関係経由の参照、節標識位置の項も認める。attr と節補部は対象外。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### 規則 `V3`: 同一述語における同一トークンの二重ロール禁止ゲート (`single_role_per_argument_gate`)

- **種別**: `dual_role` | **コーパス実発火数**: **32,959 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `|roles(pred, arg)| <= 1 unless licensed by V4 multi-slot fused clitic`
- **仕様解説**: V4 で認可される複数代名詞融合形を除き、1つのトークンが同一述語に対して複数の異なる役割（subj と obj 等）を同時に担う自己矛盾を禁止する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### 規則 `V4`: 複数代名詞融合トークン（二重接語）の複数ロール認可 (`multi_slot_fused_clitic_license`)

- **種別**: `dual_role` | **コーパス実発火数**: **3 件** | **無効化による違反数の変化**: 3 件
- **形式条件**: `multiple pronoun components + compatible role pair and slot evidence when available`
- **仕様解説**: 代名詞成分が2つ以上あることを要求する。格情報があれば異なるスロットによる裏付けを調べる。格の記載がなければ obj と iobj または obl:a の組を認める。
- **記録された用例**
  - *地獄篇 (Inferno)* 16:111 `porsila a lui aggroppata e ravvolta.`  
  Token `111.1` **`porsila`** (lemma=`porre+si+la`, pos=`verb+pronoun+pronoun`, deprel=`root`, case=`dative+accusative`) — 正規出力タプル: `111.1 porsila(subj=∅, obj=[+la] (111.1), obj=aggroppata (111.4), iobj=[+si] (111.1), obl:a=[lui] (111.3))`
  - *天国篇 (Paradiso)* 5:41 `e fermalvi entro; ché non fa scïenza,`  
  Token `41.2` **`fermalvi`** (lemma=`fermare+lo+vi`, pos=`verb+pronoun+pronoun`, deprel=`conj`, case=`accusative+locative`) — 正規出力タプル: `41.2 fermalvi(subj=∅, obj=[+lo] (41.2), obl=[+vi] (41.2))`

#### 規則 `V5`: 再帰接語の主語化禁止ゲート (`reflexive_clitic_subject_gate`)

- **種別**: `membership` | **コーパス実発火数**: **11,766 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `overt subject + expl prefix + (missing case table or reflexive prefix) -> violation`
- **仕様解説**: 依存関係が expl で始まり格が reflexive で始まるトークンを主語として認めない。格の表自体がなければ expl で始まるすべての主語参照を退ける。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *地獄篇 (Inferno)* 1:5 `esta selva selvaggia e aspra e forte`  
  Token `5.2` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`nsubj`) — 正規出力タプル: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

---

## 総合規則索引 (Master Rule Index)

| ID | 規則名 | コード名 | 種別 | 節 | 実発火数 | 違反数の変化 | 代表発火箇所 | 概要 |
| :--- | :--- | :--- | :--- | :---: | ---: | ---: | :--- | :--- |
| `D1` | 節主要部の述語認定 | `clause_head_predicate` | `derivation` | 1.1 | 14,500 | 2,283 | `inferno 1:2.2` | D5 と D4 の除外条件を適用した後、節主要部を述語にする。D3 で繋辞が昇格していれば、その繋辞を述語にする。 |
| `D2` | 項を支配する非助動詞の述語昇格 | `verb_with_argument_predicate` | `derivation` | 1.1 | 12 | 12 | `inferno 5:137.8` | 最初の等位関係の判定後、項を子に持つ未採用の動詞を加える。助動詞・繋辞の依存関係を持つものは除く。 |
| `D3` | 繋辞動詞の正規述語昇格（コピュラ構文統一） | `copular_verb_promotion` | `derivation` | 1.1 | 1,473 | 3,485 | `inferno 1:4.6` | 非動詞の主要部に付く各繋辞動詞を昇格させ、主要部を attr とする。節への参照は最後の繋辞に向ける。その繋辞自身の主語を主要部の主語より優先する。 |
| `D4` | 二次述語形容詞・名詞（裸の xcomp）の重複述語抑止 | `secondary_xcomp_filter` | `derivation` | 1.1 | 509 | 511 | `inferno 1:51.7` | 非動詞または形態情報のない xcomp が項・助動詞・繋辞を子に持たなければ、節主要部としての昇格を見送る。繋辞への参照の振り替え後に D7 が最終的な役割を決める。 |
| `D5` | 無項接続詞・空所化残余主要部の述語除外 | `connective_and_orphan_filter` | `derivation` | 1.1 | 11 | 1 | `inferno 19:114.4` | 項を持たない接続詞と、orphan の主要部で非動詞または形態情報のないものを節主要部の候補から除く。 |
| `D6` | 等位接続された述語の昇格 | `coordinate_predicate_promotion` | `derivation` | 1.1 | 2,995 | 415 | `inferno 1:9.1` | 等位関係を述語・繋辞の主要部・節主要部までたどる。接続詞と動詞省略節の等位項は除く。非動詞には項・助動詞・繋辞のいずれかの子が必要。2回目は人称情報のある動詞に限る。 |
| `D7` | 中核項および節補部のロール導出 | `core_and_clausal_arguments` | `derivation` | 1.2 | 19,797 | 11,804 | `inferno 1:3.4` | 受動を含む名詞主語・節主語を subj とする。obj と iobj は D12 の補正を除き維持し、旧形式の attr はそのまま読む。D3 で参照先を振り替えた後、述語なら xcomp・ccomp を維持し、述語集合の外ならそれぞれ attr・obj とする。 |
| `D8` | 前置詞斜格のレンマ修飾と裸斜格の導出 | `prepositional_oblique_qualification` | `derivation` | 1.2 | 9,226 | 9,227 | `inferno 1:1.2` | トークン番号順で最初の case の子から、+ より前の見出し語を取り出して正規化する。見出し語がなければ単独の obl とする。 |
| `D9` | 助動詞・繋辞側に付着した項の回収 | `auxiliary_stranded_arguments` | `derivation` | 1.2 | 2 | 2 | `inferno 16:105.4` | 昇格した繋辞以外の述語では、直属の子に同じ依存関係がない主語以外の項を助動詞などから回収する。逆向きに付いた非動詞の cop の子は attr とする。 |
| `D10` | 動詞接合代名詞（エンクリティック）項の導出 | `fused_enclitic_arguments` | `derivation` | 1.2 | 402 | 403 | `inferno 1:59.2` | 代名詞と融合した動詞の格スロットを読み、述語自身または代名詞を含む助動詞を参照する。D3 で昇格した繋辞は助動詞として扱わない。 |
| `D11` | 分離接語（expl）における独立参与者の抽出と再帰接語の統一除外 | `expletive_clitic_participants` | `derivation` | 1.2 | 46 | 46 | `inferno 3:118.2` | expl・expl:pass・expl:impers の子について、参与者を示す格スロットごとに項を加える。再帰と呼格のスロットからは項を作らない。 |
| `D12` | 代名詞格アネックスによる直接・間接目的語ロールの確定 | `case_corroborated_clitic_role` | `derivation` | 1.2 | 0 | 0 | `-` | 格スロットが1つだけなら、与格の obj を iobj に、対格の iobj を obj に直す。複数スロットには適用しない。 |
| `D13` | 等位動詞間の主語継承と境界遮断 | `coordinate_subject_inheritance` | `derivation` | 1.3 | 1,110 | 0 | `inferno 1:24.8` | 主語を欠く等位動詞では、先行する兄弟を近い順に調べてから等位構造の主要部を調べる。mark のある供給元で探索を打ち切る。mark を持つ述語や非人称述語は継承せず、接続詞のない場合は名詞述語からの継承を制限する。 |
| `D14` | 定形述語におけるゼロ主語（Pro-Drop ∅）の付与 | `finite_pro_drop_subject` | `derivation` | 1.3 | 4,104 | 92 | `inferno 1:2.2` | 主語が見つからず、述語自身、または述語かその主要部に付く助動詞・繋辞に人称情報があれば、subj に (0, 0) を与える。 |
| `D15` | 動詞省略（Gapping）等位節の残余項スロット割り当て | `gapped_conjunct_remnants` | `derivation` | 1.3 | 25 | 34 | `inferno 11:36.1` | 動詞省略節の残余要素を主節の項に対応させる。前置詞の一致を優先しゼロ主語を最後に回す。省略節が先頭なら最も近い完全な等位述語を使う。対応する項に直接付く等位項はその役割を引き継ぎ、残りの orphan は主語以外に割り当てる。対応のない前置詞句は独立した斜格とする。動詞は同じ法の節に合わせ、冠詞付きなら名詞扱いとし、副詞は割り当てない。 |
| `D16` | 格アネックスによる省略節残余項のスロット優先確定 | `gapped_remnant_case_claim` | `derivation` | 1.3 | 8 | 4 | `inferno 19:114.4` | 語順による割り当ての前に単一格の残余要素を調べる。奪格・処格は単独の obl とする。それ以外は適合する中核項の空きがちょうど1つの場合に限り割り当てる。 |
| `S1` | ゼロ主語（∅）の文内具体主語への解決認可 | `pro_drop_referent_resolution` | `subject_authority` | 2.1 | 358 | 716 | `inferno 1:121.8` | 導出したゼロ主語に対して、主語の記載なし、ゼロ主語、具体的な参照先を許容する。具体的な参照先には名詞性と一致の検査を行う。一致が不明というだけでは除外しない。 |
| `S2` | 非定形述語のコントロール・繰り上げ主語解決 | `non_finite_control_resolution` | `subject_authority` | 2.1 | 580 | 1,557 | `inferno 1:23.1` | 導出に主語がなければ、提案された主語を到達可能な制御元とゼロ座標に照らす。探索で解決できない場合は候補集合を限定しない。N1・N2 による等価な参照も認める。 |
| `S3` | 連体分詞・縮約関係節の被修飾名詞主語解決 | `adnominal_participle_subject` | `subject_authority` | 2.1 | 151 | 208 | `inferno 1:17.1` | acl・acl:relcl では連体修飾の主語候補を探索する。昇格した繋辞からは主要部に戻り、提案された主語を候補と照合する。 |
| `S4` | 人称・数不一致による等位継承主語の棄却と再解決 | `coordinate_agreement_override` | `subject_authority` | 2.1 | 234 | 398 | `inferno 2:56.2` | 一致に矛盾があればゼロ主語または主語の記載なしを認める。供給元だけに矛盾があり、対象述語とは矛盾しなければ、継承した参照先を維持できる。 |
| `N1` | 等位項・同格・複合固有名詞の主要部正規化 | `coordination_head_collapse` | `normalization` | 2.2 | 503 | 7 | `inferno 1:68.6` | 名詞の等位関係・同格・flat・compound を主要部までたどり、節の動詞連鎖に踏み込まない範囲で参照先を正規化する。 |
| `N2` | 名詞句主要部と依存付着点の等価正規化 | `np_head_equivalence` | `normalization` | 2.2 | 3 | 3 | `purgatorio 30:25.5` | 同じ行の1つの名詞句に含まれる異なる2位置を比較する。どちらかがその名詞句の主要部である場合に限り等価とする。 |
| `N3` | 前置詞標識に付く fixed の計測 | `multiword_preposition_stack` | `normalization` | 2.2 | 158 | 0 | `inferno 4:7.4` | 選択した case 標識に fixed の子があることを記録する。この計測を無効にしても D8 は標識の見出し語を使う。 |
| `N4` | 冠詞融合・古語前置詞レンマの標準形正規化 | `preposition_lemma_canonicalization` | `normalization` | 2.2 | 1,409 | 0 | `inferno 1:1.1` | 対応表で前置詞の異形を正規化する。表記が変わった場合と複合見出し語を数える。先頭成分の切り出しは D8 が独立して行う。 |
| `V1` | トークン座標・語形一致・節補部参照先のハード整合性検証 | `token_and_clausal_integrity` | `integrity` | 3.1 | 17,628 | 0 | `inferno 1:2.2` | 番兵行の配置、述語の語形、重複行、自己参照、項の座標範囲を検査する。xcomp と ccomp は述語を指す必要がある。役割の語彙は別に検査する。 |
| `V2` | 項スロットの名詞句・代名詞・述語・副詞的斜格認容性ゲート | `nominal_and_adverbial_admissibility` | `membership` | 3.1 | 28,206 | 0 | `inferno 1:1.2` | ゼロ座標以外の主語・目的語・斜格を、名詞句主要部、代名詞、述語、依存関係上の項と照合する。条件を満たす副詞、融合形、助動詞・等位関係経由の参照、節標識位置の項も認める。attr と節補部は対象外。 |
| `V3` | 同一述語における同一トークンの二重ロール禁止ゲート | `single_role_per_argument_gate` | `dual_role` | 3.1 | 32,959 | 0 | `inferno 1:1.2` | V4 で認可される複数代名詞融合形を除き、1つのトークンが同一述語に対して複数の異なる役割（subj と obj 等）を同時に担う自己矛盾を禁止する。 |
| `V4` | 複数代名詞融合トークン（二重接語）の複数ロール認可 | `multi_slot_fused_clitic_license` | `dual_role` | 3.1 | 3 | 3 | `inferno 16:111.1` | 代名詞成分が2つ以上あることを要求する。格情報があれば異なるスロットによる裏付けを調べる。格の記載がなければ obj と iobj または obl:a の組を認める。 |
| `V5` | 再帰接語の主語化禁止ゲート | `reflexive_clitic_subject_gate` | `membership` | 3.1 | 11,766 | 0 | `inferno 1:3.4` | 依存関係が expl で始まり格が reflexive で始まるトークンを主語として認めない。格の表自体がなければ expl で始まるすべての主語参照を退ける。 |

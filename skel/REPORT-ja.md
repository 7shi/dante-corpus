# 作業報告書：コーパス統合、第5層正規化、およびエンティティ層の導入

**日付**: 2026-12-07  
**対象範囲**: リポジトリの統合整理、第5層（`skel/`）コーパスの正規化、`skel/RULES.md` および `skel/RULES-ja.md` 仕様書の全面刷新、複数行対応エンティティ言及層（`entity/`）の導入。

---

## 1. エグゼクティブサマリーとプロジェクトの再編

`dante-corpus` の開発は、相互に連携を欠いた4つのトラックに分断され停滞していた。
1. **凍結された第1世代レイヤー（`morph/`, `case/`, `np/`, `dep/`, `skel/`）**: 全100歌で `ハード違反 0 件 / ソフト違反 0 件` を達成していたものの、`skel/*.tsv` が提供する述語・項構造データの内部に不整合を抱えていた。
2. **終了した再構築ハーネス（`harness/`）**: 第5層の再構築における残存差分がモデル能力ではなく上流の曖昧さに起因することを示したのち Stage 10 で終了。汎用実行エンジン部分はすでに `dante_corpus/harness/` へと抽出済みだった。
3. **停滞した第2世代の全面書き直し（`layers/`）**: トークン番号の振り直しと分割・品詞付与パスの統合から全レイヤーをゼロから再構築しようと試みたが、LLM のサンプリング揺らぎとスコープ膨張により『地獄篇』第1歌の途中で停滞していた。
4. **独立した固有名詞サンプル（`proper_noun/`）**: 全100歌から文字通りの固有名詞出現 2,017 件を行単位の未インデックス文字列として抽出したものの、トークン座標および `dante_corpus` パッケージ API から切り離されていた。

プロジェクトの主目的――**下流の翻訳・文学解釈向けに、信頼性とクエリ可能性を備えた文法・エンティティコーパスを提供すること**――から再評価した結果、全100歌分の第1世代アノテーションを破棄するのは不要かつ逆効果であると判断した。既存の第1世代アセットには必要な言語シグナルがすべて揃っており、それらを**決定論的に正規化**し、**トークン座標付き・複数行対応のエンティティ言及層**と組み合わせることで目的を達成できる。

---

## 2. 診断結果

### 2.1 `0 hard / 0 soft` が `skel/*.tsv` 内の表現上の欠陥を覆い隠していた理由

全100歌にわたる `Canto.skel()` の提供タプル（旧タプル 19,051 件）を精査したところ、従来のチェッカー規則が LLM 生テーブルと `derive_unit` との差異を免責する**許容パッチ（tolerance patches）**として書かれており、構造的不整合がそのまま確定コーパスに固定化されていたことが判明した。

| 旧 `skel/*.tsv` の欠陥クラス | 旧コーパスでの計測値 | 具体例（『地獄篇』第1歌） |
| :--- | :---: | :--- |
| **コピュラ＋補語の二重述語出力** | **871 組の重複ペア** | `1:4 è cosa dura` で `(4.3) è` と `(4.4) cosa` の両方を出力、`1:63 parea fioco` で `parea` と `fioco` の両方を出力 |
| **コピュラ主要部規約の分裂** | 動詞主要部 **1,335 件** vs. 非動詞主要部 **2,827 件** | `1:67 omo già fui` は `fui(attr=omo)` を主要部とする一方、6行後の `1:73 Poeta fui` は `Poeta` を主要部として `fui` を脱落 |
| **接合代名詞（`verb+pronoun`）の項脱落** | **0 / 496** 件しか項出力されず（`case/` には **496 / 496** 件保持） | `1:67 Rispuosemi` で `case/` が `dative`、`np/` が `[+mi]` を保持しているにもかかわらず間接目的語 `+mi`（`iobj`）が脱落 |
| **`expl` 接語の不統一な扱い** | 収録 **147 件** vs. 除外 **1,319 件** | 再帰態マーカー（*mi ritrovai*）と真の参加者接語（*sen*、与格 *mi*）の間で恣意的な 10% / 90% の分裂 |
| **節補部（`ccomp` / `xcomp`）の脱落** | **820 件**の補部脱落 | `1:4 dir` が `ccomp -> era` を喪失、`1:67 Rispuosemi` が発話補部 `ccomp -> fui` を喪失 |

### 2.2 旧 `skel/RULES.md` における5つの構造的欠陥

旧 [`RULES.md`](RULES.md) および [`generate_rules_doc.py`](generate_rules_doc.py) を `dante_corpus/skel/` と突き合わせて監査した結果、5つの重大な問題が明らかになった。
1. **文法仕様と許容ハックの混同**: 登録された 130 エントリ（`1`, `2`, `A`–`EI`）のうち、`derivation`（導出）規則はわずか 12 件であり、**84 規則（65%）**は未正規化 TSV のノイズを免責するための差分抑止パッチ（`extra_arg`, `missing_arg`, `role_mismatch`, `extra_tuple`, `missing_tuple`）であった。
2. **未接続ルールの「休眠（Dormant）」誤報告**: `dormant (0 hits | 0 violations)` と表示されていた全 **43 規則**は、単にソースコード内に `rule_active(...)` 呼び出しが欠落していただけだった。これには、全ユニットで実行されながら `0 hits` と報告されていた基盤規則 `1`（`clause_head_predicate`）および `2`（`verb_with_dependent_predicate`）も含まれる。
3. **ループゲートによるヒット数の水増し**: 正規化・構造規則（`C`, `D`, `AI`, `AQ`, `BJ`, `BV`, `EI`, `BZ`, `EG`）が、条件の適用有無を確認する前に無条件で `rule_active()` を呼び出していたため、実際の発火回数ではなく全述語タプル数（`18,323`）や全解析ユニット数（`3,477`）が報告されていた。
4. **未検証・ハルシネーションによるコーパス引用**: `RULE_DETAILS` 内のハードコードされた 92 件の引用を `src/<canticle>/NN.txt` と照合したところ、**39 件（42%）**が指定行と一致しないか、存在しないテキストを捏造していた（例：`*Inferno* 1:4 puote aver vita` や `*Inferno* 1:102 porta di giunchi` の引用）。
5. **分類体系の欠落と潜在バグ**: 3つの登録済み規則（`AM`, `BY`, `CI`）が `TAXONOMY` から漏れており（`Branch: -`）、規則 `BZ` の説明文は実装と矛盾していた。さらにセンサス実行により、`dante_corpus/skel/rules.py` の `_secondary_predicate_over_argument` における演算子優先順位の `AttributeError`（`a == (0, 0)` 時に `None` に対して `and` と `or` が評価されるバグ）が顕在化した。

---

## 3. 実施した再構築

### 3.1 Phase 0：リポジトリの整理と計画の整合

- 停滞していたプロトタイプディレクトリ `layers/` と、終了済みのトップレベル実験ツリー `harness/` を削除した（自己完結した汎用ライブラリ `dante_corpus/harness/` および `tests/` 内の境界・装置テストは維持）。
- 2つの本番成果物（正規文法スタックとエンティティ言及層）を中心に、[`../PLAN.md`](../PLAN.md) を全面改訂し、[`../README.md`](../README.md)、[`../ARCHITECTURE.md`](../ARCHITECTURE.md)、および [`../dante_corpus/README.md`](../dante_corpus/README.md) を更新した。

### 3.2 Phase 1：第5層の正規化と 28 規則仕様への刷新

#### 正規スケルトンエンジンと全100歌の正規化
- `dante_corpus/skel/derive.py` に統一コピュラ動詞昇格（`D3`）および裸の非動詞 `xcomp -> attr` 正規化（`D4`）を実装し、昇格したコピュラを跨いでシームレスに読み取れるよう `dante_corpus/skel/io.py` の `antecedent()` と `pro_drop_features()` を更新した。
- `case/` アネックスから参加者接語を決定論的に導出する処理を実装した。動詞に融合した接合代名詞 `verb+pronoun`（`D10`: `accusative -> obj`, `dative -> iobj`, `ablative/locative -> obl`、例：`Rispuosemi -> iobj=[+mi]`, `porsila -> iobj + obj`）および独立した `expl` 参加者接語（`D11`）の双方を扱い、`case=reflexive` の再帰態マーカーは一律に項スロットから除外した。
- 正規化された `derive_unit` 構造と既存アノテーション由来の検証済みゼロ主語・コントロール主語解決を統合する `skel.canonicalize_unit()` を追加し、全100個の `skel/<canticle>/NN.tsv` 成果物を再生成した（**正規タプル 17,840 件**、**コピュラ＋補語の重複ペア 0 件**、**ハード違反 0 件 / ソフト違反 0 件**）。
- `dante_corpus/skel/rules.py` の演算子優先順位バグと [`census_rules.py`](census_rules.py) のユニット単位 `CachedCorpus` を修正し、全100歌のルールセンサス実行時間を 60 秒未満に短縮した。

#### 正規化前後の比較（『地獄篇』第1歌 67–78行）

```text
# BEFORE (旧 skel/inferno/01.tsv)                   # AFTER (正規化後 skel/inferno/01.tsv)
67: Rispuosemi: «Non omo, omo già fui,            67: Rispuosemi: «Non omo, omo già fui,
    (67.1) Rispuosemi                                 (67.1) Rispuosemi
        subj     ∅ (3 sg.)                                subj     ∅ (3 sg.)
    (67.2) omo                                            iobj     [+mi] (67.1)
        subj     ∅                                        ccomp    67.6
    (67.3) fui                                        (67.2) fui
        subj     ∅ (1 sg.)                                subj     ∅ (1 sg.)
        attr     [omo] (67.3)                             attr     [omo] (67.3)
69: mantoani per patrïa ambedui.                  69: mantoani per patrïa ambedui.
    (69.1) mantoani                                   (誤った自己言及述語なし)
        subj     [mantoani per patrïa ambedui]
73: Poeta fui, e cantai di quel giusto            73: Poeta fui, e cantai di quel giusto
    (73.1) Poeta                                      (73.1) fui
        subj     ∅ (1 sg.)                                subj     ∅ (1 sg.)
                                                          attr     [Poeta] (73.1)
78: ch'è principio e cagion di tutta gioia?».     78: ch'è principio e cagion di tutta gioia?».
    (78.1) principio                                  (78.1) è (antecedent [il dilettoso monte] (77.1))
        subj     78.1                                     subj     78.1
    (78.2) cagion                                         attr     [principio e cagion di tutta gioia] (78.1)
        subj     78.1
```

#### 実コーパス駆動の日英ルール仕様書（[`RULES.md`](RULES.md) & [`RULES-ja.md`](RULES-ja.md)）
- `dante_corpus/skel/registry.py` の旧 130 エントリ一覧を、3部構成・**全配線済み 28 規則**へと置き換えた：
  - **第1部 — 正規骨格導出規則（`D1`–`D16`）**: 述語主要部選定、コピュラ動詞昇格（`D3`, 973回発火）、二次述語 `xcomp` フィルタリング（`D4`, 511回発火）、中核項・節補部・斜格導出（`D7`–`D9`）、接合代名詞および `expl` 参加者接語（`D10` 377回発火, `D11` 58回発火, `D12` 2回発火）、等位主語継承（`D13`, 1,134回発火）、ゼロ主語 `∅`（`D14`, 4,196回発火）、省略節残余（`D15`–`D16`）。
  - **第2部 — 主語解決・レイヤー間正規化（`S1`–`S4`, `N1`–`N4`）**: ゼロ主語の具体指示対象ライセンス（`S1`, 507回発火）、非定形節コントロール（`S2`, 566回発火）、連体修飾分詞（`S3`, 155回発火）、一致衝突の上書き（`S4`, 100回発火）、等位構造の縮約（`N1`, 369回発火）、名詞句主要部の等価性（`N2`, 4回発火）、複数語 `fixed` 前置詞スタック（`N3`, 156回発火）、前置詞レンマの正規化（`N4`, 1,419回発火）。
  - **第3部 — 構造整合性・認容性ゲート（`V1`–`V4`）**: トークン・節境界（`V1`, 17,840タプル）、名詞・副詞スロット認容性（`V2`, 29,055項）、単一ロール自己整合性（`V3`, 33,977ペア）、複スロット接合代名詞ライセンス（`V4`, 3回発火: *porsila*, *fermalvi* 等）。
- [`generate_rules_doc.py`](generate_rules_doc.py) を全面書き直しし、すべての発火回数、除去インパクト、詩行引用、形態素解析内訳、および提供スケルトンタプルを実コーパス実行から直接抽出するようにして、ハードコードされた引用を一切含まない [`RULES.md`](RULES.md) および [`RULES-ja.md`](RULES-ja.md) を生成した。

### 3.3 Phase 2：複数行対応エンティティ言及層（`entity/`）と API/CLI 統合

- `dante_corpus/entity.py`、`entity/gazetteer.py`、`entity/entity.py`、`entity/Makefile`、および [`../entity/README.md`](../entity/README.md) を作成した。
- 行跨ぎのトークン座標 `(start_line, start_token) .. (end_line, end_token)` を持つ `EntityMention` を設計し、文字通りの固有名詞や住民呼称（demonym）と並んで行跨ぎ（enjambment）を含むダンテ特有の迂言表現（periphrasis）を表現できるようにした：
  - 全100歌で **2,171 件の検証済み言及**（`ハード違反 0 件 / ソフト違反 0 件`）を構築し、`entity/index.tsv` に **1,092 件の固有正規エンティティ**をインデックス化した。
  - `mention_type` 別内訳：`proper`（1,911件）、`demonym`（208件）、`periphrasis`（52件：『地獄篇』1:73.6–74.3 `quel giusto figliuol d'Anchise` → `Enea`、『煉獄篇』20:97.6–98.4 `quell' unica sposa de lo Spirito Santo` → `Maria Vergine`、『天国篇』11:89.3–6 `fi' di Pietro Bernardone` → `San Francesco d'Assisi`、『天国篇』20:38.2–7 `il cantor de lo Spirito Santo` → `Davide` などの複数行スパンを含む）。
  - 閉じた `category` 別内訳：`PERSON`（828）、`PLACE`（547）、`DEITY`（349）、`GROUP`（265）、`CREATURE`（91）、`ASTRONOMY`（54）、`WORK`（35）、`OTHER`（2）。
  - 将来の迂言表現拡充に向けて、`entity.validate_entities` によりゲート制御されるユニット単位の `llm7shi` 抽出・洗練モード（`uv run entity/entity.py ... -m MODEL`）を備えている。
- `dante_corpus` 全体へ統合した：
  - **Python SDK**: `EntityMention`、`Canto.entities()`、および `Canto.hashes()` の `"entity"` SHA-256 コンテンツハッシュ。
  - **CLI**: `dante-corpus text entity <canticle> <reference> [--format text|json]`。

---

## 4. 検証サマリー

すべてのコーパス層および自動回帰テストはオフラインで正常にパスしている。

- **レイヤーチェックゲート（全100歌）**:
  - `morph/morph.py --check`: **0 hard, 0 soft**
  - `case/case.py --check`: **0 hard**
  - `np/np.py --check`: **0 hard, 0 soft**
  - `dep/dep.py --check`: **0 hard, 0 soft**
  - `skel/skel.py --check`: **0 hard, 0 soft**
  - `entity/entity.py --check`: **0 hard, 0 soft**
- **テストスイート（`uv run --no-sync pytest`）**: **587 passed**
  - `tests/test_skel_canonical.py` を追加し、未配線ルール 0 件、`skel/RULES.md` および `skel/RULES-ja.md` 内の全詩行引用の 100% 原文一致、コピュラ＋名詞ペア重複 0 件、全100歌での違反 0 件を検証した。
  - `tests/test_entity.py` を追加し、単一行・複数行スパン抽出、バリデータのエラー検出、往復 I/O、`Canto.entities()`、`dante-corpus text entity` CLI 出力、および全100歌での無違反整合性を網羅した。
  - `tests/test_docs_links.py` を更新して `skel/RULES.md`、`skel/RULES-ja.md`、および `entity/README.md` を走査対象に加え、リポジトリ内の全相対 Markdown リンクがリンク切れ 0 件で解決されることを確認した。

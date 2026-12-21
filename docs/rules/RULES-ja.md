# 『神曲』の述語と項の規則

> 100歌、3,477解析単位、検証違反0件。登録29規則、有効29規則、発火を記録した規則は28件、有効で発火の記録がない規則は1件。

---

## Universal Dependencies (UD) とは何か —— なぜその上に「述語と項の骨格」を築くのか

本ドキュメントは、ダンテ『神曲（Divina Commedia）』全100歌にわたって**述語項構造**（Predicate-Argument Structure：「誰が・誰に・何を・どうしたか」）を導出・検証する全29規則の仕様書であると同時に、**Universal Dependencies (UD)** に初めて触れる読者（言語学者・文献学者・ソフトウェアエンジニアを含む）が『神曲』の実例を通して UD の仕組みを基礎から学べる実践的な入門ガイドでもあります。

学校文法や生成文法では、文を名詞句（`NP`）・動詞句（`VP`）・前置詞句（`PP`）・補文標識句（`CP`）といった入れ子の「句構造（構成素ツリー）」で表すのが一般的です。これに対して **Universal Dependencies (UD)** は、句という中間ノードを置かず、文中の単語と単語を直接「**主要部（head）→ 従属語（dependent）**」のラベル付き矢印で結ぶ**依存文法**（Dependency Grammar）の国際標準フレームワークです（文全体の中心となる主節述語だけを `root` と呼び、親座標を `0.0` とします）。

イタリア語文献学やラテン語文法、生成統語論に精通した言語学者であっても、**UD の木構造を初めて見ると、矢印の向きが直感と逆に見える箇所がいくつもあります**。UD は「イタリア語の前置詞句とラテン語の格語尾」「イタリア語の繋辞 *essere*（〜である）とロシア語などのコピュラ省略文」のように、表面的な文法手段が異なるあらゆる言語を同じトポロジーで比較できるよう、徹底した**内容語中心主義**（content-word heads）を採っているからです。

- 前置詞（`nel`, `per`, `di`）は前置詞句の親にはなりません。**名詞**が親になり、前置詞はその下に機能語としてぶら下がります（`case`）。
- 助動詞（*era smarrita* の `era` など）は動詞句の親にはなりません。意味を担う**本動詞（分詞・不定詞）**（`smarrita`）が親になり、助動詞はその下にぶら下がります（`aux` / `aux:pass`）。
- 最も驚くべき点として、*è cosa dura*（「つらいことだ」）や *Tant' è amara*（「それほどまでに苦い」）のようなコピュラ（繋辞）文では、動詞 *essere*（`è`）は節の親になりません。**述語名詞・述語形容詞**（`cosa`, `amara`）が節の親となり、動詞 *è* はその下に `cop` としてぶら下がります。

UD の内容語中心ツリーは多言語の統語解析には極めて強力ですが、文学・語学分析や翻訳支援などで「どの述語が、どの項（主語・目的語・補語・斜格）を取っているか」を問い合わせたい場面では、動詞を中心とする一貫した**命題（proposition）の骨格**が必要になります。そこで本コーパスでは、次の2段階の構成を採っています。

1. **入力注釈レイヤー**：各トークンの**形態情報**（`morph`：見出し語・品詞・屈折素性。融合語は `+` で連結）、**代名詞の格スロット**（`case`：`nominative` 主格、`accusative` 対格、`dative` 与格、`genitive` 属格、`ablative` 奪格、`locative` 処格、`vocative` 呼格、`reflexive` 再帰）、**UD 依存木**（`dep`）、**名詞句の範囲**（`np`）を記録します。
2. **述語と項の骨格（`Canto.skel()`）**：[統合注釈データ](../../annotations)から採用済みの述語項タプルを読み出します。[導出処理](../../dante_corpus/skel/derive.py)は1つの解析単位（文）内の `dep`・`morph`・`case` から機械的な比較用の骨格を組み立て、[検証処理](../../dante_corpus/skel/validate.py)は `np`（名詞句スパン）も参照しながら構造上の不変条件とレイヤー間の整合性を検査します。

---

## 実例で学ぶ Universal Dependencies 入門 ——『地獄篇』冒頭を読む

本書の座標 `51.7` は、その歌の「第51行・第7トークン」（どちらも1始まり）を表します。句読点はトークンに数えず、1語に融合した縮約形や接語融合動詞（`Nel`, `Rispuosemi`, `sen`）は原文のまま1つのトークン座標を占め、形態層で内部成分を `+` で結びます（`in+il`, `rispondere+mi`, `si+ne`）。

### 1. 内容語中心主義・動詞の斜格と名詞修飾・再帰接語（地獄篇 1:1–3）

『神曲』全体の冒頭を飾る3行1文（地獄篇 第1歌 1〜3行）を見てみましょう。

- *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita` （われらの人生の道の半ばで）
- *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,` （私は暗い森のなかに自分を見いだした［迷い込んでいた］、）
- *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.` （というのも、まっすぐな道が見失われていたからだ。）

```mermaid
flowchart TD
    ROOT["0.0 (文の根)"] -->|"root"| RIT["2.2 ritrovai (動詞・1人称単数)"]
    RIT -->|"obl"| MEZ["1.2 mezzo (名詞)"]
    MEZ -->|"case"| NEL["1.1 Nel (in+il)"]
    MEZ -->|"nmod"| CAM["1.4 cammin (名詞)"]
    CAM -->|"case"| DEL["1.3 del (di+il)"]
    CAM -->|"nmod"| VIT["1.7 vita (名詞)"]
    VIT -->|"case"| DI["1.5 di"]
    VIT -->|"det:poss"| NOS["1.6 nostra"]
    RIT -->|"expl (再帰)"| MI["2.1 mi (代名詞)"]
    RIT -->|"obl"| SEL["2.5 selva (名詞)"]
    SEL -->|"case"| PER["2.3 per"]
    SEL -->|"det"| UNA["2.4 una"]
    SEL -->|"amod"| OSC["2.6 oscura (形容詞)"]
    RIT -->|"advcl"| SMA["3.6 smarrita (過去分詞)"]
    SMA -->|"mark"| CHE["3.1 ché (接続詞)"]
    SMA -->|"nsubj:pass"| VIA["3.4 via (名詞)"]
    VIA -->|"det"| LA["3.2 la"]
    VIA -->|"amod"| DIR["3.3 diritta (形容詞)"]
    SMA -->|"aux:pass"| ERA["3.5 era (受動助動詞)"]
```

このわずか19トークンの文に、UD を読むための5つの基本原則がすべて詰まっています。

1. **機能語は内容語の下に付く（`case`, `det`, `aux:pass`, `mark`）**：
   前置詞は名詞の下に **`case`**（格標識）として付きます（`1.1 Nel → 1.2 mezzo`、`2.3 per → 2.5 selva`）。冠詞や所有限定詞は名詞の下に **`det`** / **`det:poss`** として付きます（`2.4 una → 2.5 selva`、`1.6 nostra → 1.7 vita`）。受動態 *era smarrita*（「見失われていた」）では過去分詞 `3.6 smarrita` が節の親となり、助動詞 `3.5 era` は **`aux:pass`** としてその下に付きます。従属接続詞 `3.1 ché`（「〜なので」）も `3.6 smarrita` の下に **`mark`**（節標識）として付きます。
2. **動詞に掛かる斜格（`obl`）と、名詞に掛かる修飾語（`nmod`, `amod`）の峻別**：
   同じ「前置詞＋名詞」なのに、なぜ *Nel mezzo* は **`obl`** で、*del cammin* や *di nostra vita* は **`nmod`** なのでしょうか？ UD は**掛かり先が述語か名詞か**でラベルを明確に分けます。
   - `1.2 mezzo`（「半ばで」）と `2.5 selva`（「森を通って／森のなかに」）は**述語** `2.2 ritrovai` に掛かるため、**斜格項・付加詞**（`obl`）になります。骨格導出では規則 **D8** が名詞の子にある `case` 前置詞（`Nel` = `in+il`, `per`）を読み取り、規則 **N4** で標準形に正規化して `obl:in`・`obl:per` を作ります。
   - 一方、`1.4 cammin`（「道の」）は名詞 `1.2 mezzo` を修飾し、`1.7 vita`（「人生の」）は名詞 `1.4 cammin` を修飾するため、**名詞修飾語**（`nmod`）になります（形容詞 `2.6 oscura` や `3.3 diritta` が **`amod`** になるのと同様です）。これらは名詞句スパン `[mezzo del cammin di nostra vita]` の内部要素であり、動詞 `ritrovai` の独立した項にはなりません。
3. **能動・受動の主語（`nsubj`, `nsubj:pass`）とゼロ主語（Pro-Drop `∅`）**：
   3行目の `3.4 via` は受動述語 `3.6 smarrita` の受動名詞主語（**`nsubj:pass`**）です。骨格では規則 **D7** により、能動・受動・節主語（`nsubj`, `nsubj:pass`, `csubj`, `csubj:pass`）をすべて統一ロール **`subj`** に写像します（態は節の属性から別途取得できます）。一方、`2.2 ritrovai` には主語代名詞 *io* が書かれていません（イタリア語の**主語省略 / pro-drop**）。動詞の活用に1人称単数の人称情報があるため、規則 **D14** が座標 `(0, 0)` のゼロ主語 `subj=∅` を付与します。
4. **本質的再帰代名詞と `expl`**：
   `mi ritrovai` の `2.1 mi` は形態的には再帰格（`case=reflexive`）ですが、主語自身と別個の対象を導入する他動詞目的語ではなく、再帰動詞 *ritrovarsi*（「気づくと〜にいる」）の文法標識です。UD はこうした非中核の再帰接語や受動・非人称の *si* を `obj` ではなく **`expl`**（`expl:pass`, `expl:impers`）とラベル付けし、骨格でも規則 **D11**・**V5** によって再帰標識を項リストから除外します。
5. **副詞節（`advcl`）**：
   理由を表す従属節 *ché la diritta via era smarrita* の主要部 `3.6 smarrita` は主節動詞 `2.2 ritrovai` に **`advcl`**（副詞節）として掛かり、規則 **D1** によって独立した述語として認定されます。

この結果、冒頭3行から次の2つの骨格タプルが得られます（角括弧 `[...]` は名詞句レイヤーから引いた句全体の範囲、丸括弧は主要部トークンの座標です）。

- `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
- `3.6 smarrita(subj=[la diritta via] (3.4))`

### 2. コピュラ（繋辞 `cop`）・節の役割（`csubj`, `ccomp`, `acl:relcl`, `acl`）・等位構造（`conj`, `cc`）（地獄篇 1:4–6）

続いて第2連（4〜6行）を見てみましょう。

- *地獄篇 (Inferno)* 1:4 `Ahi quanto a dir qual era è cosa dura` （ああ、それがどのようなものであったかを語るのは、なんとつらいことか、）
- *地獄篇 (Inferno)* 1:5 `esta selva selvaggia e aspra e forte` （この荒涼として険しく鬱蒼とした森は——）
- *地獄篇 (Inferno)* 1:6 `che nel pensier rinova la paura!` （思い返すだけでも恐怖がよみがえる！）

```mermaid
flowchart TD
    ROOT2["0.0 (文の根)"] -->|"root"| COS["4.8 cosa (名詞)"]
    COS -->|"cop"| E["4.7 è (繋辞動詞)"]
    COS -->|"amod"| DUR["4.9 dura (形容詞)"]
    COS -->|"csubj"| DIR2["4.4 dir (不定詞)"]
    DIR2 -->|"mark"| A["4.3 a"]
    DIR2 -->|"ccomp"| QUAL["4.5 qual (形容詞)"]
    QUAL -->|"cop"| ERA2["4.6 era (繋辞動詞)"]
    QUAL -->|"nsubj"| SEL2["5.2 selva (名詞)"]
    SEL2 -->|"amod"| SELV["5.3 selvaggia"]
    SELV -->|"conj"| ASP["5.5 aspra"]
    ASP -->|"cc"| E1["5.4 e"]
    SELV -->|"conj"| FOR["5.7 forte"]
    FOR -->|"cc"| E2["5.6 e"]
    SEL2 -->|"acl:relcl"| RIN["6.4 rinova (動詞)"]
    RIN -->|"nsubj"| CHE2["6.1 che (関係代名詞)"]
    RIN -->|"obl"| PEN["6.3 pensier (名詞)"]
    PEN -->|"case"| NEL2["6.2 nel"]
    RIN -->|"obj"| PAU["6.6 paura (名詞)"]
```

ここには、さらに重要な3つの UD の仕組みが現れています。

1. **なぜ UD では名詞・形容詞が *essere* の親になるのか（`cop`）——そして規則 D3 によるコピュラ統一**：
   UD では「〜はつらいことだ（*è cosa dura*）」の文全体の根（`root`）は名詞 `4.8 cosa` であり、動詞 `4.7 è` はその下に **`cop`**（繋辞）としてぶら下がります。同様に「［この森が］どのようなものであったか（*qual era esta selva*）」でも疑問述語 `4.5 qual` が節の親（`ccomp`）となり、動詞 `4.6 era` が `cop`、主語 `5.2 selva` が `qual` の `nsubj` として付きます。
   もし UD の親をそのまま骨格の述語にすると、名詞 `cosa` や形容詞 `qual` が述語になってしまい、動詞述語との一貫性が崩れます。そこで**規則 D3**（繋辞動詞の正規述語昇格）が非動詞に付く繋辞動詞（`4.7 è`, `4.6 era`）を正規の述語へ昇格させ、元の名詞・形容詞を **`attr`**（述語属性・補語）として引き取り、外から節へ向かう参照も繋辞動詞へ振り替えます（`4.4 dir` の `ccomp` は `4.5 qual` から `4.6 era` に振り替わります）。
   - `4.4 dir(subj=∅, ccomp=era (4.6))`
   - `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`
   - `4.7 è(subj=dir (4.4), attr=[cosa dura] (4.8))`
2. **主語・補語・連体修飾として働く節（`csubj`, `ccomp`, `acl:relcl`, `acl`）**：
   - **`csubj`**（節主語）：不定詞 `4.4 dir`（「語ること」）が *è cosa dura* の主語になっています（なお、名詞の前の前置詞 `a` は **`case`** ですが、冠詞を伴わない裸の不定詞の前の `4.3 a` は節を導入する **`mark`** になります）。
   - **`ccomp`**（閉じた節補部）：`qual era` は `4.4 dir` の内容をなす節補部です。独自の主語や定形動詞を持つ引用発話や *che* 節も同じく `ccomp` になります（地獄篇 1:67 `Rispuosemi: «... omo già fui»` では `ccomp=fui (67.6)`）。
   - **`acl:relcl` と `acl`**（連体節・名詞修飾節）：6行目の関係節 *che nel pensier rinova la paura* は先行詞 `5.2 selva` を修飾します。UD では関係節の述語動詞 `6.4 rinova` が先行詞 `5.2 selva` に **`acl:relcl`** として掛かり、関係代名詞 `6.1 che` は関係節の**内部で** `rinova` の主語（`nsubj`）になります（`6.6 paura` は直接目的語 **`obj`**）。関係代名詞を使わず分詞が直接名詞を修飾する場合——たとえば地獄篇 1:16–17 *vidi le sue spalle / vestite già de' raggi*（「すでに光線をまとったその肩を見た」）——では分詞 `17.1 vestite` が `16.8 spalle` に **`acl`** として掛かり、規則 **S3** が被修飾名詞 `spalle` を `vestite` の意味上の主語として認可します。
3. **非対称な等位構造（`conj` と `cc`）**：
   5行目の `selvaggia e aspra e forte` のように要素を並列するとき、UD は接続詞 `e` を頂点に置きません。**最初の要素**（`5.3 selvaggia`）が等位構造全体の代表（親）となり、2番目以降の要素（`5.5 aspra`, `5.7 forte`）が最初の要素に **`conj`** として掛かり、各接続詞 `e` は直後の要素に **`cc`** として付きます。動詞・節の並列もまったく同じ構造です（地獄篇 1:16 `guardai in alto e vidi le sue spalle` では `16.5 vidi` が `16.1 guardai` に `conj` として掛かります）。骨格では規則 **D6** が並列された述語（`vidi`）を述語に昇格させ、規則 **D13** が先行する等位動詞の主語を継承させ、規則 **N1** が並列された名詞項の参照先を先頭要素へ正規化します。

### 3. 開いた補部と二次述語（`xcomp` と `attr`）・融合接語・動詞省略（`orphan`）

残る3つの UD 構文を押さえると、規則 `D4`, `D10`–`D12`, `D15`–`D16`, `V4` の役割が一目でわかるようになります。

1. **開いた補部と裸の二次述語形容詞（`xcomp` が `xcomp` のまま残るか `attr` になるか）**：
   UD の **`xcomp`**（開いた節補部）は、「自身の節のなかに独立した主語を持たず、外（主節の主語や目的語）から主語が制御（コントロール）される補部」を広く指します。そのため、制御される不定詞（地獄篇 1:26 `si volse a retro a rimirar lo passo` の `26.6 rimirar`。規則 **S2** により主節主語 `25.3 animo` を主語として解決可能）だけでなく、**二次述語の形容詞・名詞**にも同じ `xcomp` が使われます（地獄篇 1:51 `e molte genti fé già viver grame,`「すでに多くの人々を惨めに暮らさせた」では、使役動詞 `51.4 fé` に対する不定詞 `51.6 viver` も `xcomp`、`51.6 viver` に対する形容詞 `51.7 grame`「惨めに」も `xcomp` です）。
   本コーパスの骨格では、`xcomp` や `ccomp` の参照先はそれ自身が同じ文内の「述語」でなければなりません（規則 **V1**）。そこで規則 **D4** と **D7** は、非動詞の `xcomp` が**自身の項または助動詞・繋辞を子に持つかどうか**で扱いを二分します（後述「[依存関係の xcomp が attr になる条件](#依存関係の-xcomp-が-attr-になる条件)」参照）。子を持たない裸の形容詞 `51.7 grame` は別述語にせず `51.6 viver(attr=grame (51.7))` にまとめ、逆に地獄篇 2:33 `me degno a ciò né io né altri 'l crede.` の形容詞 `33.2 degno`（「それにふさわしい」）のように自身の斜格項 `obl:a=ciò (33.4)` を支配する場合は `degno` を述語に昇格させ、`33.10 crede` から `xcomp=degno (33.2)` で結びます。
2. **動詞に融合した接語代名詞（エンクリティック）と複合接語（`D10`–`D12`, `V4`）**：
   ダンテのイタリア語では、弱形代名詞が動詞末尾に融合した語形（地獄篇 1:67 `Rispuosemi: «Non omo, omo già fui,` の `67.1 Rispuosemi` = `rispondere+mi`「私に答えた」, `pos=verb+pronoun`, `case=dative`；地獄篇 16:111 `porsila a lui aggroppata e ravvolta.` の `111.1 porsila` = `porre+si+la`, `case=dative+accusative`）や、2つの接語が1語に融合した語形（地獄篇 3:118 `Così sen vanno su per l'onda bruna,` の `118.2 sen` = `si+ne`, `deprel=expl`, `case=reflexive+ablative`）が頻出します。`67.1 Rispuosemi` は1トークンなので UD の依存ラベルは節としての `root` しか持てませんが、規則 **D10** が動詞（および *averlo* のような助動詞）の代名詞格スロットを読み取り、`67.1 Rispuosemi` 自身を指す間接目的語 `iobj=[+mi] (67.1)` を導出します（さらに `111.1 porsila` のような2代名詞融合語では、規則 **V4** が同一座標に対する `obj=[+la]` と `iobj=[+si]` の二重ロールを認可します）。同様に規則 **D11** は `118.2 sen`（`si+ne`）のような `expl` トークンから再帰の `+si` を無視しつつ、奪格 `+ne`（「そこから」）だけを `obl=[+ne] (118.2)` として抽出します。
3. **動詞省略節（Gapping）と `orphan`（`D5`, `D15`, `D16`）**：
   地獄篇 25:91 `Elli 'l serpente e quei lui riguardava;`（「彼はその蛇を［見つめ］、あちらは彼を見つめていた」）を見てみましょう。前半の節では動詞 *riguardava* が省略されています（**gapping / 動詞空所化**）。UD の基本木は目に見えない空の動詞ノードを作ることを禁じているため、残された要素の1つ（`91.1 Elli`、主格代名詞）を節の代表（`root`）に繰り上げ、もう1つの残余要素（`91.3 serpente`）を省略専用のラベル **`orphan`**（孤児要素）として `Elli` にぶら下げ、後半の動詞 `91.7 riguardava` を `Elli` からの `conj` として繋ぎます。
   骨格導出では、規則 **D5** が `orphan` を従える非動詞 `Elli` を述語候補から除外し、規則 **D6** が本物の動詞 `91.7 riguardava` を述語に昇格させ、規則 **D15**・**D16** が前置詞と格スロット（主格 → `subj` など）を手がかりに残余要素 `Elli` と `serpente` を `riguardava` の項スロットにペアリングします。その結果、1つの述語タプルに両節の対応する参与者がきれいに揃います：
   `91.7 riguardava(subj=[Elli] (91.1), subj=[quei] (91.5), obj=['l serpente e quei] (91.3), obj=[lui] (91.6))`

### クイックリファレンス：本規則に登場する UD 依存関係ラベル一覧

| 分類 | UD ラベル (`deprel`) | 平易な意味 | 『神曲』での実例 | 骨格（`skel`）での扱い |
| --- | --- | --- | --- | --- |
| **節の主要部** | `root` | 解析単位（文）の主節主要部（親座標 `0.0`） | 地獄篇 1:2 `ritrovai`（1:4 では `cosa`） | 述語（`D1`）。`cop` があれば繋辞動詞へ移動（`D3`）、動詞省略の残余なら除外（`D5`） |
| | `ccomp` | 閉じた節補部（独自の主語を持つ補文・引用発話など） | 地獄篇 1:67 `Rispuosemi` の下の `omo già fui` | 述語（`D1`）かつ親述語の `ccomp` 項（`D7`；非述語なら `obj`） |
| | `xcomp` | 開いた補部（外から主語が制御される不定詞）または二次述語 | 地獄篇 1:26 `rimirar`；1:51 `grame` | 動詞または項・助動詞持ちなら述語＋`xcomp`、裸の非動詞なら `attr`（`D4`, `D7`） |
| | `csubj`, `csubj:pass` | 節主語（能動・受動の主語となる節） | 地獄篇 1:4 `cosa` の下の `a dir qual era` | 述語（`D1`）かつ主節述語の `subj` 項（`D7`） |
| | `advcl` | 副詞節（理由・時・条件・分詞構文など） | 地獄篇 1:3 `ché ... era smarrita` | 述語（`D1`）；非定形節の意味上の主語は `S2` で解決認可 |
| | `acl`, `acl:relcl` | 名詞を修飾する連体節（分詞節 `acl`・関係節 `acl:relcl`） | 地獄篇 1:17 `vestite`；1:6 `rinova` | 述語（`D1`）；被修飾名詞または関係代名詞を主語候補として認可（`S3`） |
| | `parataxis` | 並置節・挿入節・従属標識なしの並列発話 | 地獄篇 1:67 `Non omo`（`omo già fui` に並置） | `D5` で除外されない限り述語（`D1`） |
| **中核項・斜格項** | `nsubj`, `nsubj:pass` | 名詞主語（能動・受動） | 地獄篇 1:3 `via`；1:6 `che` | `subj`（`D7`） |
| | `obj` | 直接目的語 | 地獄篇 1:6 `paura`；1:16 `spalle` | `obj`（`D7`；単一与格スロットと衝突時は `D12` で `iobj`） |
| | `iobj` | 間接目的語（主に与格代名詞・接語） | 地獄篇 2:94 `mi` | `iobj`（`D7`；単一対格スロットと衝突時は `D12` で `obj`） |
| | `obl`, `obl:agent` | 述語に掛かる斜格の名詞・副詞、および受動動作主 | 地獄篇 1:1 `Nel mezzo`；1:2 `per ... selva` | `case` 前置詞があれば `obl:<前置詞見出し語>`、なければ裸の `obl`（`D8`, `N4`） |
| | `attr` *(旧形式)* | 旧形式の述語名詞・属性ラベル | 後方互換のため読み込み対応 | そのまま `attr` として解釈（`D7`） |
| **助動詞・繋辞・接語** | `cop` | 非動詞述語の下に付く繋辞動詞（*essere* など） | 地獄篇 1:4 `era`, `è`；1:7 `è` | 述語へ昇格し、元の主要部を `attr` に取る（`D3`；逆向きの非動詞 `cop` は `D9` で `attr`） |
| | `aux`, `aux:pass` | 本動詞の下に付く時制・法・受動の助動詞 | 地獄篇 1:3 `smarrita` の下の `era` | 定形性判定（`D14`）、融合接語抽出（`D10`）、助動詞側の項回収（`D9`）に利用 |
| | `expl`, `expl:pass`, `expl:impers` | 再帰・受動 *si*・非人称 *si*・複合接語 | 地獄篇 1:2 `mi`；3:118 `sen`（`si+ne`） | 再帰スロットは除外・主語化禁止（`V5`）；非再帰の参与者スロットのみ項として抽出（`D11`） |
| **機能語・修飾語** | `case` | 名詞（または名詞化した語）に付く前置詞標識 | 地獄篇 1:1 `Nel`, `del`, `di` | `obl:<見出し語>` の前置詞名を供給（`D8`, `N4`） |
| | `mark` | 従属接続詞、または裸の不定詞の前の前置詞標識 | 地獄篇 1:3 `ché`；1:26 `rimirar` の前の `a` | 従属節の境界を示す（`D13` の等位主語継承を遮断） |
| | `det`, `det:poss`, `amod`, `nmod`, `advmod` | 限定詞・冠詞、名詞に掛かる形容詞・前置詞句、副詞修飾語 | 地獄篇 1:1 `nostra`, `cammin`；1:2 `oscura` | 名詞句スパン（`np`）の内部要素であり独立項ではない（一部の副詞的斜格のみ `V2` で認可） |
| | `fixed` | 複合機能語（複合前置詞など）の2語目以降の固定要素 | 地獄篇 4:7 `'n su`（`su` が `'n` に `fixed`） | 複合前置詞の計測および比較時の名詞主要部への正規化に利用（`N3`） |
| **等位接続・省略** | `conj`, `cc` | 先頭要素に結ばれる並列要素（`conj`）と等位接続詞（`cc`） | 地獄篇 1:5 `e aspra`；1:16 `e vidi` | 節の `conj` は述語昇格（`D6`）と主語共有（`D13`）；名詞の `conj` は先頭へ正規化（`N1`） |
| | `orphan` | 動詞省略節（gapping）で代表残余要素にぶら下がる残余要素 | 地獄篇 25:91 `Elli` の下の `serpente` | 非動詞の親を述語から除外（`D5`）し、残余要素を主節述語の項スロットに対応付け（`D15`, `D16`） |
| | `appos`, `flat`, `compound` | 同格（言い換え）、複数語固有名詞（*Vanni Fucci*）、複合語 | 地獄篇 2:33 `me`；複数トークン人名 | 比較時に先頭の主要部座標へ正規化（`N1`） |

---

## 述語と項の読み方

`Canto.skel()` は[統合注釈](../../annotations)に保存された採用済みの項を述語ごとにまとめる。
[導出処理](../../dante_corpus/skel/derive.py)は、解析単位内の形態情報・代名詞の格スロット・依存関係から比較用の分析を組み立てる。
[検証処理](../../dante_corpus/skel/validate.py)では名詞句の範囲も参照する。項が詩行をまたぐときは解析単位全体を確認する。

`51.7` は同じ歌の第51行、第7トークンを表す。各項には役割と参照先の座標がある。骨格で用いる役割（ロール）は次の閉じた集合からなる。

- **`subj`** — 主語（能動主語・受動主語・節主語を統一したもの。座標 `(0, 0)` のゼロ主語 `∅` や、`S1`–`S3` で解決された具体的な主語も含む）。
- **`obj`** — 直接目的語。
- **`iobj`** — 間接目的語（与格の接語代名詞など、受け手・経験者を表す項）。
- **`attr`** — 非動詞の述語補語・属性（`D3` で昇格した繋辞動詞の元の名詞・形容詞主要部、または `D4`/`D7` で別述語にならない裸の二次述語）。
- **`xcomp`** — 同じ解析単位内の別の述語を指す開いた補部（主語が外から制御される非定形動詞、または自身の項・助動詞を従える二次述語）。
- **`ccomp`** — 同じ解析単位内の別の述語を指す閉じた節補部（定形の補文や直接話法の引用節など）。
- **`obl` および `obl:<lemma>`** — 斜格項・前置詞補語／付加詞。`case` 前置詞を伴う場合は正規化された前置詞見出し語を添え（`obl:in`, `obl:per`, `obl:da`, `obl:a` など）、前置詞を伴わない斜格（接語 `ne`/`vi` や場所副詞など）は裸の `obl` とする。

平坦な行形式（`SkelRow`）では次の3つの特殊表記を区別する。

| 表記 | 意味 |
| --- | --- |
| 述語のトークン番号が 0 | この詩行に述語がないことを示す番兵行（sentinel）。 |
| 述語のトークン番号が正で、役割が空 | 述語はあるが、項は記載されていない。 |
| 述語のトークン番号が正で、`subj` の参照先が `(0, 0)` | ゼロ主語（タプル表記では `subj=∅`）。特定のトークンを指さない。 |

### 補足：具格を設けずに道具をどう記録するか

地獄篇 3:111 の *batte col remo qualunque s'adagia*（「遅れる者を誰であれ櫂で打つ」）では、*col remo* は打つための道具を表す。[この行の注釈](../../annotations/inferno/03.jsonl#L776-L781)では、*remo*（櫂）が `obl` として *batte*（打つ）に掛かり、*col*（`con+il`）が UD の `case` として *remo* に掛かる。規則 D8・N4 により、骨格には *batte* の項 `obl:con=remo (111.3)` が残る。

UD の依存関係 `case` とは別に、本コーパスの `case` レイヤーが記録するのは代名詞の格機能であり、名詞 *remo* は対象外である。ラテン語では具格の機能が奪格に合流し、イタリア語の代名詞にも独立した具格形はない。そこで[代名詞の格体系](../../dante_corpus/case.py)には `instrumental` を設けず、同伴を表す古形 *meco*（私とともに）なども `ablative`（奪格）に分類する。

ただし、`obl:con` が示すのは前置詞であって、意味役割ではない。地獄篇 1:22–23 で *uscito*（出た）に掛かる *con lena affannata*（息を切らして）も `obl:con` だが、こちらは様態を表す。したがって、道具の用例だけを抽出するには、文脈を読むか、別途意味役割を注釈する必要がある。

## 依存関係から述語を決める手順

機械的な骨格導出（`derive_unit`）は、1つの解析単位に対して次の4段階を順番に実行する。

1. **コピュラ（繋辞）の統一（D3）**：非動詞の主要部に従属する繋辞動詞（`deprel=cop`、*essere* など）を調べる。昇格した各繋辞動詞を述語とし、元の非動詞主要部を `attr` とする。1つの主要部に繋辞が複数あれば、語順で最後の繋辞に節への参照を振り替え、主要部の子も引き継がせる。
2. **節主要部の選別（D1, D4, D5）**：節主要部の依存関係（`root`, `ccomp`, `xcomp`, `csubj`, `csubj:pass`, `advcl`, `acl`, `acl:relcl`, `parataxis`）を持つトークンを調べる。述語として採用する前に、無項の接続詞と動詞省略節の残余主要部の除外条件（D5）、および裸の二次述語の除外条件（D4）を適用する。手順1で昇格した繋辞がある主要部では、非動詞主要部ではなくその繋辞動詞を述語集合に入れる。
3. **等位接続と残余動詞への拡張（D6, D2）**：条件を満たす等位項（`conj`）を述語に昇格させ（D6）、通常の節主要部ラベルを持たないが項を子に持つ非助動詞の動詞を加え（D2）、人称情報のある定形動詞に限って2回目の等位昇格を行う。最後に、通常の節主要部以外の位置にある昇格済みの繋辞もすべて述語集合に加える。
4. **項・接語・主語・省略残余の収集（D7–D16, N3–N4）**：助動詞側に付着した主語以外の項（D9）を含めて各述語の子を集め、確定した述語集合に基づいて中核項・節補部・前置詞付き斜格の役割を決める（D7–D8, N3–N4）。続いて融合接語の格スロット（D10）と非再帰の分離接語（D11–D12）、等位動詞間の主語継承と定形ゼロ主語 `subj=(0, 0)`（D13–D14）、最後に動詞省略節（`orphan`）の残余要素のペアリング（D15–D16）の順に処理する。

### 依存関係の xcomp が attr になる条件

D4 で**項に当たる子**の依存関係は `nsubj`、`nsubj:pass`、`csubj`、`csubj:pass`、`obj`、`iobj`、旧形式の `attr`、`xcomp`、`ccomp`、`obl`、`obl:agent`。
**助動詞・繋辞に当たる子**は `aux`、`aux:pass`、`cop`。直属の子だけを調べる。修飾語（`advmod` や `amod` など）だけでは条件を満たさない。

D4 は、`xcomp` の形態情報が欠けているか非動詞であり、かつ上記のどちらの子も持たない場合に、節主要部としての昇格を見送る。
D7 は D3 に従って節の参照先を繋辞に振り替えてから、参照先が述語集合に含まれるかを判定する。

| 依存関係 | 参照先が述語 | 参照先が述語集合の外 |
| --- | --- | --- |
| `xcomp` | `xcomp` | `attr` |
| `ccomp` | `ccomp` | `obj` |
| `csubj`、`csubj:pass` | `subj` | `subj` |

- **地獄篇 1:51**（`e molte genti fé già viver grame,`）— 形容詞 *grame*（`51.7`）は *viver*（`51.6`）に `xcomp` として掛かるが、項や助動詞の子を持たない。D4 が `51.7` の昇格を見送るため、*viver*（`51.6`）は `attr=grame (51.7)` を取り、`51.7` 自体は述語にならない。
- **地獄篇 2:33**（`me degno a ciò né io né altri 'l crede.`）— 形容詞 *degno*（`33.2`）は *crede*（`33.10`）に `xcomp` として掛かり、**かつ**自身の斜格項 *a ciò*（`33.4`, `obl`）を子に持つ。そのため `33.2` は述語に昇格し、*crede*（`33.10`）は `xcomp=degno (33.2)` を取り、*degno*（`33.2`）は `obl:a=ciò (33.4)` を取る。

どちらも依存関係は `xcomp` のままにする。骨格では、昇格した繋辞の主要部（D3）や、依存方向が逆の非動詞の繋辞子（D9）にも `attr` を使う。
旧形式の依存関係 `attr` も読み込める。[対照テスト](../../tests/test_knowledge_inventory.py)は採用済みの行と導出した行の両方を検査する。

## 差異を検討する手順

コーパスに保存された採用済みの注釈は、機械的な導出（`derive_unit`）に対して「省略された主語や非定形動詞の意味上の主語を文脈内の具体的なトークンに解決する」などの妥当な精緻化を含みうる。採用済みの行と機械的導出との差異を検討するときは、次の順で確認する。

1. まず述語の座標を照合し、次に各項の参照先座標と役割を確認する。
2. 目的語を加除する前に、述語自身および助動詞に付いた代名詞の格スロット（`D10`–`D12`）を調べる。
3. 主語については、機械的に導出した候補（`D13`–`D14`）と、`S1`–`S4` が許容する具体的な主語解決・一致優先の読みを区別する。
4. 参照先を修正する前に、等位構造・名詞句スパンの等価性（`N1`–`N2`）と前置詞の正規化（`N3`–`N4`）を確認する。[比較処理](../../dante_corpus/skel/rules.py)は前置詞の異形（`nel → in`, `sanza → senza` など）を正規化するが、`attr` と `xcomp` を一律に同一視することはない。規則 `V1` は、節補部（`xcomp`・`ccomp`）として残るすべての項が同じ解析単位内の実在する述語を指すことを要求する。

## 規則一覧の読み方

[規則台帳](../../dante_corpus/skel/registry.py)に全29規則の識別子・形式条件・解説が定義されている。
[集計処理](../../tools/skel/census_rules.py)は全100歌（3,477解析単位）に対してライブ検証を実行し、各規則について次の2つの実証値を記録する。

- **コーパス実発火数（Corpus Firing Count）**：全100歌の導出・検証中にその規則が発火した回数（正常な行に対する構造整合性チェックを含む）。
- **無効化による違反数の変化（Change in Violations When Disabled）**：その規則**だけ**を無効化したときのコーパス全体の検証違反数から、通常時の違反数（`0` 件）を引いた差。この値が `0` であっても「使われていない規則」を意味しない点に注意されたい。
  - 検証ゲート（`V1`–`V3`, `V5`）は採用済みの行が構造制約を満たすことを検査する規則であり、現在のコーパスには違反が `0` 件であるため、検査を外しても違反は `0` 件のまま変わらない（一方、*porsila* のような正当な二重ロール融合接語を**認可**する `V4` を無効化すると `3` 件の違反が生じる）。
  - `D13`（1,110回発火）や `N4`（1,409回発火）のような導出・正規化規則でも、無効化した結果が `S1` の主語認可や正規化後の役割比較の範囲内に収まる場合は違反数の差が `0` になりうる。

各規則の「記録された用例」には、ライブ集計で記録されたトークン位置（最大2件）と、取得できた場合はその位置を含む採用済みの正規出力タプルを示す（1つのトークン座標が複数のタプルに関わることもある）。解釈の詳細は[監査記録](../SKELETON_AUDIT.md)を参照。

この導入部は英語版を [predicate_spec.md](predicate_spec.md)、日本語版を [predicate_spec-ja.md](predicate_spec-ja.md) で編集し、各規則の定義は [registry.py](../../dante_corpus/skel/registry.py) で編集する。
リポジトリのルートで `uv run tools/skel/generate_rules_doc.py` を実行すると、`RULES.md` と `RULES-ja.md` を同じライブ集計から同時に再生成できる（`--english-only` を付けると `RULES.md` のみを更新する）。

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

1つの解析単位（文）内の UD 依存木・形態素タグ・代名詞の格スロットのみから、文脈推測を交えずに基準となる述語と項の組み合わせを機械的に導出する。

### 1.1 述語同定とコピュラ（繋辞）構文の統一

文中のどのトークンを述語とするかを決める。UD では繋辞動詞（`cop`）の上に名詞・形容詞が置かれ、裸の二次述語形容詞にも `xcomp` が付き、動詞省略節の残余要素（`orphan` の親）が節位置に立ち、並列された節が先頭動詞の下に `conj` で繋がれる。そこで節主要部（D1）の確定前に D3・D5・D4 を適用し、D2 の前後で D6 を実行して等位述語と項を持つ動詞を漏れなく拾い上げる。

#### 規則 `D1`: 節主要部の述語認定 (`clause_head_predicate`)

- **種別**: `derivation` | **コーパス実発火数**: **14,500 件** | **無効化による違反数の変化**: 2,283 件
- **形式条件**: `deprel in {root, ccomp, xcomp, csubj, csubj:pass, advcl, acl, acl:relcl, parataxis}`
- **仕様解説**: UD で節の主要部を表す依存関係（文の根 root、節補部 ccomp/xcomp、節主語 csubj/csubj:pass、副詞節 advcl、連体・関係節 acl/acl:relcl、並置節 parataxis）を持つトークンについて、D5 と D4 の除外条件を通過したものを述語として採用する。ただし非動詞の主要部に D3 で昇格した繋辞動詞がある場合は、非動詞ではなくその繋辞動詞を述語とする。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### 規則 `D2`: 項を支配する非助動詞の述語昇格 (`verb_with_argument_predicate`)

- **種別**: `derivation` | **コーパス実発火数**: **12 件** | **無効化による違反数の変化**: 12 件
- **形式条件**: `is_verb_pos(pos) and deprel not in {aux, aux:pass, cop} and has child in ARG_DEPRELS`
- **仕様解説**: 1回目の等位昇格（D6）の後、まだ述語に入っていない本動詞（助動詞 aux/aux:pass と繋辞 cop を除く）が自身の項（主語・目的語・補部・斜格）を子に持っていれば、その動詞自身の依存ラベルが conj や省略節の orphan 等であっても述語に加える。
- **記録された用例**
  - *地獄篇 (Inferno)* 5:137 `Galeotto fu 'l libro e chi lo scrisse:`  
  Token `137.8` **`scrisse`** (lemma=`scrivere`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `137.8 scrisse(subj=[chi lo scrisse] (137.6), obj=lo (137.7))`
  - *煉獄篇 (Purgatorio)* 5:39 `né, sol calando, nuvole d'agosto,`  
  Token `39.3` **`calando`** (lemma=`calare`, pos=`verb`, deprel=`orphan`) — 正規出力タプル: `39.3 calando(subj=[sol] (39.2))`

#### 規則 `D3`: 繋辞動詞の正規述語昇格（コピュラ構文統一） (`copular_verb_promotion`)

- **種別**: `derivation` | **コーパス実発火数**: **1,473 件** | **無効化による違反数の変化**: 3,485 件
- **形式条件**: `not is_verb_pos(head) and child.deprel == 'cop' and is_verb_pos(child) -> pred=child, attr=head`
- **仕様解説**: UD では『è cosa dura（つらいことだ）』のようなコピュラ文で名詞・形容詞（cosa）を親とし、動詞 essere（è）をその下に cop としてぶら下げる。D3 はこれを骨格用に反転させ、非動詞の親に付く各繋辞動詞を述語へ昇格させて元の親を attr 項とし、外から節へ向かう参照と共有の子を語順で最後の繋辞に引き継がせる（繋辞自身が主語を持つ場合は親の主語より優先する）。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`
  - *地獄篇 (Inferno)* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.7` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `4.7 è(subj=dir (4.4), attr=[cosa dura] (4.8))`

#### 規則 `D4`: 二次述語形容詞・名詞（裸の xcomp）の重複述語抑止 (`secondary_xcomp_filter`)

- **種別**: `derivation` | **コーパス実発火数**: **509 件** | **無効化による違反数の変化**: 511 件
- **形式条件**: `xcomp + no verbal tag + no child in ARG_DEPRELS or _AUX_DEPRELS -> skip D1`
- **仕様解説**: UD は主語が外から制御される不定詞補部（fé ... viver）だけでなく、裸の二次述語形容詞・名詞（viver grame「惨めに暮らす」の grame）にも xcomp を使う。xcomp トークンが非動詞（または品詞未付与）で、かつ自身の項も助動詞・繋辞も子に持たない場合、D4 は別述語への昇格を抑止し、D7 で親述語の単なる attr（属性補語）として扱わせる。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:51 `e molte genti fé già viver grame,`  
  Token `51.7` **`grame`** (lemma=`grame`, pos=`adjective`, deprel=`xcomp`) — 正規出力タプル: `51.6 viver(attr=grame (51.7))`
  - *地獄篇 (Inferno)* 1:58 `tal mi fece la bestia sanza pace,`  
  Token `58.1` **`tal`** (lemma=`tale`, pos=`adjective`, deprel=`xcomp`) — 正規出力タプル: `58.3 fece(subj=[la bestia sanza pace] (58.5), obj=mi (58.2), attr=[tal] (58.1))`

#### 規則 `D5`: 無項接続詞・空所化残余主要部の述語除外 (`connective_and_orphan_filter`)

- **種別**: `derivation` | **コーパス実発火数**: **11 件** | **無効化による違反数の変化**: 1 件
- **形式条件**: `(pos == conjunction without args) or (non-verb head of 'orphan' child)`
- **仕様解説**: UD の木で節主要部のラベルを持ちながら実際には述語ではない2つのケースを除外する。(1) 項の子を持たない純粋な接続詞、(2) 動詞省略節（gapping）で空の動詞ノードを作らない UD の規約により節の代表位置へ繰り上げられ、orphan（残余要素）を子に従えている非動詞トークン（地獄篇 19:114 の elli など。残余要素は後で D15 が本動詞へ割り当てる）。
- **記録された用例**
  - *地獄篇 (Inferno)* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — 正規出力タプル: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *地獄篇 (Inferno)* 23:18 `che 'l cane a quella lievre ch'elli acceffa’.`  
  Token `18.3` **`cane`** (lemma=`cane`, pos=`noun`, deprel=`advcl`)

#### 規則 `D6`: 等位接続された述語の昇格 (`coordinate_predicate_promotion`)

- **種別**: `derivation` | **コーパス実発火数**: **2,995 件** | **無効化による違反数の変化**: 415 件
- **形式条件**: `deprel == 'conj' resolving to predicate and (is_verb_pos or has arg/aux child)`
- **仕様解説**: UD では並列された節（guardai ... e vidi「見上げて、そして見た」）の2番目以降の述語が先頭述語の下に conj として結ばれる。D6 は conj の連鎖をたどって既存の述語・繋辞主要部・節主要部に到達する等位要素を述語に昇格させる（接続詞、orphan を持つ動詞省略節、項や助動詞を持たない裸の非動詞は除外し、D2 後の2回目の走査では人称素性を持つ定形動詞のみを対象とする）。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:9 `dirò de l'altre cose ch'i' v'ho scorte.`  
  Token `9.1` **`dirò`** (lemma=`dire`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `9.1 dirò(subj=∅, obl:di=[l'altre cose ch'i' v'ho scorte] (9.5))`
  - *地獄篇 (Inferno)* 1:16 `guardai in alto e vidi le sue spalle`  
  Token `16.5` **`vidi`** (lemma=`vedere`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `16.5 vidi(subj=∅, obj=[le sue spalle] (16.8))`

### 1.2 中核項・前置詞斜格・接語代名詞項の導出

文内の述語集合が確定した後、3つの経路から各述語の項を集める。(1) 直属の子および助動詞側に付着した依存関係上の項（D7–D9。節補部の参照先は先に昇格済み繋辞へ振り替える）、(2) 動詞や助動詞の語末に融合した接語代名詞（D10）、(3) UD で `expl` とラベル付けされた独立接語のうち再帰以外の参与者を表す格スロット（D11–D12）。

#### 規則 `D7`: 中核項および節補部のロール導出 (`core_and_clausal_arguments`)

- **種別**: `derivation` | **コーパス実発火数**: **19,797 件** | **無効化による違反数の変化**: 11,804 件
- **形式条件**: `xcomp -> xcomp if predicate else attr, ccomp -> ccomp if predicate else obj`
- **仕様解説**: UD の中核項・節補部を骨格のロールに写像する。能動・受動の名詞主語および節主語（nsubj, nsubj:pass, csubj, csubj:pass）はすべて subj に統合し、obj と iobj（D12 の格補正対象）および旧形式の attr は維持する。節補部は D3 による繋辞への参照振り替えを行った後、参照先が文内の述語集合に含まれれば xcomp・ccomp を維持し、述語集合の外なら xcomp を attr に、ccomp を obj に降格する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *地獄篇 (Inferno)* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

#### 規則 `D8`: 前置詞斜格のレンマ修飾と裸斜格の導出 (`prepositional_oblique_qualification`)

- **種別**: `derivation` | **コーパス実発火数**: **9,226 件** | **無効化による違反数の変化**: 9,227 件
- **形式条件**: `deprel in {obl, obl:agent} -> obl:<prep_lemma> (via case child) or bare obl`
- **仕様解説**: UD の斜格従属語（obl および受動動作主 obl:agent）から前置詞付きの斜格ロールを作る。対象トークンに付く最初の前置詞の子（deprel=case）を見つけ、'+' より前の基本見出し語を取り出して N4 で正規化し（例: 冠詞融合形 Nel = in+il → obl:in）、前置詞の子が付いていなければ裸の obl とする。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### 規則 `D9`: 助動詞・繋辞側に付着した項の回収 (`auxiliary_stranded_arguments`)

- **種別**: `derivation` | **コーパス実発火数**: **2 件** | **無効化による違反数の変化**: 2 件
- **形式条件**: `non-subj ARG_DEPRELS attached to aux/cop child (or inverted non-verb cop child)`
- **仕様解説**: D3 の繋辞昇格以外の述語において、詩的語順などの影響で本動詞ではなく助動詞・繋辞の子（aux, aux:pass, cop）の側にぶら下がってしまった主語以外の項を（本動詞直下に同じ依存関係がまだない限り）本動詞の項として回収する。また依存方向が逆向きに付いた非動詞の cop 子があれば attr とする。
- **記録された用例**
  - *地獄篇 (Inferno)* 16:105 `sì che 'n poc' ora avria l'orecchia offesa.`  
  Token `105.4` **`poc'`** (lemma=`poco`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `105.9 offesa(subj=∅, obj=[l'orecchia offesa] (105.8), obl:in=[poc'] (105.4))`
  - *煉獄篇 (Purgatorio)* 16:15 `pur: «Guarda che da me tu non sia mozzo».`  
  Token `15.5` **`me`** (lemma=`me`, pos=`pronoun`, deprel=`obl`, case=`ablative`) — 正規出力タプル: `15.9 mozzo(subj=[tu] (15.6), obl:da=[me] (15.5))`

#### 規則 `D10`: 動詞接合代名詞（エンクリティック）項の導出 (`fused_enclitic_arguments`)

- **種別**: `derivation` | **コーパス実発火数**: **402 件** | **無効化による違反数の変化**: 403 件
- **形式条件**: `verb+pronoun with case in {accusative->obj, dative->iobj, ablative/locative->obl}`
- **仕様解説**: 動詞の語末に直接融合した接語代名詞（Rispuosemi = rispondere+mi、venendomi = venire+mi）や、述語を支える助動詞に融合した接語（averlo visto 等、ただし D3 で別述語に昇格した繋辞は除く）から項を抽出する。動詞と代名詞が1つのトークン座標を共有するため、代名詞の格スロット（対格 → obj、与格 → iobj、奪格・処格 → obl）を読み取ってその融合トークン自身を参照先とする。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:59 `che, venendomi 'ncontro, a poco a poco`  
  Token `59.2` **`venendomi`** (lemma=`venire+mi`, pos=`verb+pronoun`, deprel=`advcl`, case=`dative`) — 正規出力タプル: `59.2 venendomi(subj=∅, iobj=[+mi] (59.2))`
  - *地獄篇 (Inferno)* 1:67 `Rispuosemi: «Non omo, omo già fui,`  
  Token `67.1` **`Rispuosemi`** (lemma=`rispondere+mi`, pos=`verb+pronoun`, deprel=`root`, case=`dative`) — 正規出力タプル: `67.1 Rispuosemi(subj=∅, iobj=[+mi] (67.1), ccomp=fui (67.6))`

#### 規則 `D11`: 分離接語（expl）における独立参与者の抽出と再帰接語の統一除外 (`expletive_clitic_participants`)

- **種別**: `derivation` | **コーパス実発火数**: **46 件** | **無効化による違反数の変化**: 46 件
- **形式条件**: `deprel in {expl, expl:pass, expl:impers} with non-reflexive case in {dative->iobj, accusative->obj, ablative/locative->obl}`
- **仕様解説**: UD では本質的再帰接語（mi ritrovai の mi）、受動・非人称の si、および sen（si+ne）のような複合接語が expl・expl:pass・expl:impers にまとめられる。D11 はその代名詞格スロットを調べ、再帰格と呼格は項から除外する一方、独立した参与者を表す非再帰スロット（sen vanno に含まれる奪格 +ne「そこから」→ obl など）を項として追加する。
- **記録された用例**
  - *地獄篇 (Inferno)* 3:118 `Così sen vanno su per l'onda bruna,`  
  Token `118.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — 正規出力タプル: `118.3 vanno(subj=∅, obl=[+ne] (118.2), obl:per=[l'onda bruna] (118.7))`
  - *地獄篇 (Inferno)* 8:109 `Così sen va, e quivi m'abbandona`  
  Token `109.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — 正規出力タプル: `109.3 va(subj=[lo dolce padre] (110.3), obl=[+ne] (109.2))`

#### 規則 `D12`: 代名詞格アネックスによる直接・間接目的語ロールの確定 (`case_corroborated_clitic_role`)

- **種別**: `derivation` | **コーパス実発火数**: **0 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `direct object role conflicts with one accusative or dative slot`
- **仕様解説**: 単一代名詞の目的語接語に対する整合性補正規則。格スロットが1つだけのトークンで依存ラベルと格が食い違う場合、与格（dative）の obj を iobj に、対格（accusative）の iobj を obj に補正する（複数代名詞の融合語は対象外。現在の採用済みコーパスでは該当箇所 0 件）。
- 今回の集計では用例なし。

### 1.3 等位主語継承・ゼロ主語（Pro-Drop）・動詞省略（Gapping）

省略された主語と動詞省略節の項構造を補う。主語を持たない並列動詞は、ゼロ主語 `subj=∅` `(0, 0)` を置く前に先行する等位動詞の明示的主語を探索して継承する（D13–D14）。最後に、動詞が省略されて UD で `orphan`（残余要素）として表された並列節を、前置詞と代名詞格を手がかりに主節述語の項スロットへ対応付ける（D15–D16）。

#### 規則 `D13`: 等位動詞間の主語継承と境界遮断 (`coordinate_subject_inheritance`)

- **種別**: `derivation` | **コーパス実発火数**: **1,110 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `unsubordinated verbal conj takes the overt subj of the nearest earlier conjunct (earlier sibling conj nearest first, then the first conjunct, then outward through nested coordination; cut at a mark-bearing conjunct or, for an asyndetic conj, at a non-verbal donor; none for an impersonal-si conj or an impersonal predicate with a clausal complement)`
- **仕様解説**: 並列された動詞連鎖（si volge ... e guata「振り返り、そして見つめる」など）では、UD の主語は先行する動詞にだけ付き、後続の動詞は conj で繋がれる。自身の主語を持たず、従属標識（mark）も非人称標識も伴わない等位動詞について、D13 は先行する兄弟 conj を近い順に、次いで等位構造の先頭述語を探索して明示的主語を継承する（途中に mark を持つ節や、接続詞 cc なしの非動詞述語があれば探索を打ち切る）。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:24 `si volge a l'acqua perigliosa e guata,`  
  Token `24.8` **`guata`** (lemma=`guatare`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `24.8 guata(subj=che (22.4))`
  - *地獄篇 (Inferno)* 1:34 `e non mi si partia dinanzi al volto,`  
  Token `34.5` **`partia`** (lemma=`partire`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `34.5 partia(subj=[una lonza leggera e presta molto] (32.2), obl=[mi] (34.3), obl:dinanzi=[al volto] (34.8))`

#### 規則 `D14`: 定形述語におけるゼロ主語（Pro-Drop ∅）の付与 (`finite_pro_drop_subject`)

- **種別**: `derivation` | **コーパス実発火数**: **4,104 件** | **無効化による違反数の変化**: 92 件
- **形式条件**: `finite verb (own person or finite aux/cop) without overt/inherited subj -> subj=(0, 0)`
- **仕様解説**: イタリア語は動詞の屈折で人称・数がわかるため主語代名詞を頻繁に省略する（mi ritrovai「［私は］自分を見いだした」などの pro-drop）。明示的な主語も D13 による継承主語も見つからない場合、述語自身または述語（もしくは繋辞の元主要部）に付く助動詞・繋辞に人称素性があれば、D14 が座標 (0, 0) のゼロ主語（タプル表記 subj=∅）を付与する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:7 `Tant' è amara che poco è più morte;`  
  Token `7.2` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — 正規出力タプル: `7.2 è(subj=∅, attr=amara (7.3))`

#### 規則 `D15`: 動詞省略（Gapping）等位節の残余項スロット割り当て (`gapped_conjunct_remnants`)

- **種別**: `derivation` | **コーパス実発火数**: **25 件** | **無効化による違反数の変化**: 34 件
- **形式条件**: `gapped conj + orphan children paired onto matrix argument slots (pro-drop ∅ queued last); a gapped first conjunct fills the slots of its nearest full conj predicate only; a gapped conj of an argument takes that argument's role`
- **仕様解説**: 反復する動詞を省略した等位節（UD で orphan の子を持つ conj 残余構造）から参与者を復元し、完全な述語の項スロットへ2組目の項として割り当てる。前置詞付き斜格の一致を最優先し、ゼロ主語 ∅ のスロットは明示的スロットの後ろに回す。前半の節で動詞が省略される後方空所化（地獄篇 25:91 Elli 'l serpente e quei lui riguardava）では直近の完全な conj 動詞のみを使い、対応する項に直接 conj で付く省略節はその項のロールを引き継いで残りの orphan を主語以外に割り当てる（対応スロットのない前置詞句は独立斜格、冠詞なし動詞は同じ法の節スロットのみに一致、副詞はスロット非割り当て）。
- **記録された用例**
  - *地獄篇 (Inferno)* 11:36 `ruine, incendi e tollette dannose;`  
  Token `36.1` **`ruine`** (lemma=`ruina`, pos=`noun`, deprel=`conj`) — 正規出力タプル: `35.4 danno(subj=[Morte per forza e ferute dogliose] (34.1), subj=[ruine, incendi e tollette dannose] (36.1), obl:in=[prossimo] (35.2), obl:in=[suo avere] (35.8))`
  - *地獄篇 (Inferno)* 14:26 `e quella men che giacëa al tormento,`  
  Token `26.2` **`quella`** (lemma=`quello`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — 正規出力タプル: `25.5 era(subj=[Quella che giva 'ntorno] (25.1), subj=[quella men che giacëa al tormento] (26.2), attr=molta (25.7))`

#### 規則 `D16`: 格アネックスによる省略節残余項のスロット優先確定 (`gapped_remnant_case_claim`)

- **種別**: `derivation` | **コーパス実発火数**: **8 件** | **無効化による違反数の変化**: 4 件
- **形式条件**: `single slot: ablative or locative -> obl, otherwise unique matching subj, obj or iobj`
- **仕様解説**: D15 が語順だけで動詞省略節の残余要素を割り当てる前に、単一スロットの代名詞格情報を使って役割を確定させる。前置詞を持たない奪格・処格代名詞（teco「汝とともに」など）は裸の obl とし、主格・対格・与格の残余要素は適合する中核スロット（subj, obj, iobj）の空きがちょうど1つだけ残っている場合にそのスロットを優先取得する。
- **記録された用例**
  - *地獄篇 (Inferno)* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — 正規出力タプル: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *地獄篇 (Inferno)* 25:91 `Elli 'l serpente e quei lui riguardava;`  
  Token `91.1` **`Elli`** (lemma=`elli`, pos=`pronoun`, deprel=`root`, case=`nominative`) — 正規出力タプル: `91.7 riguardava(subj=[Elli] (91.1), subj=[quei] (91.5), obj=['l serpente e quei] (91.3), obj=[lui] (91.6))`

---

## 第2部：主語解決とレイヤー間正規化規則

機械的導出と校訂済みの読解を橋渡しする。統語構造だけではゼロ主語や制御主語にとどまる箇所に対して文法的に妥当な具体主語の解決を認可し、等価な名詞句座標やイタリア語の前置詞異形を正規化する。

### 2.1 ゼロ主語・コントロール・分詞主語の解決と一致検証

採用済み注釈では、定形動詞のゼロ主語（S1）、主節から意味上の主語を受け継ぐ非定形補部・副詞節（S2）、名詞を修飾する分詞・関係節（S3）に対して文内の具体的な主語トークンを指定でき、また等位動詞間で人称・数が不一致を起こして主語が切り替わる場合には機械的な主語継承を棄却する（S4）。

#### 規則 `S1`: ゼロ主語（∅）の文内具体主語への解決認可 (`pro_drop_referent_resolution`)

- **種別**: `subject_authority` | **コーパス実発火数**: **358 件** | **無効化による違反数の変化**: 716 件
- **形式条件**: `derived subj == (0, 0) licensed to resolve to concrete in-unit nominal/pronoun unless subject_agreement == 'disagree'`
- **仕様解説**: 機械的導出（D14）が定形動詞にゼロ主語 subj=(0, 0) を与えた箇所について、採用済み注釈ではゼロ主語（または省略）のままにすることも、同一解析単位内の具体的な名詞・代名詞トークンを主語として指定することも許容する。ただし機能語（mark, det, advmod 等）は不可とし、動詞との人称・数の一致に明確な矛盾がないことを条件とする。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:121 `A le quai poi se tu vorrai salire,`  
  Token `121.8` **`salire`** (lemma=`salire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `121.8 salire(subj=[tu] (121.6), obl:a=[le quai] (121.3))`
  - *地獄篇 (Inferno)* 2:63 `sì nel cammin, che vòlt' è per paura;`  
  Token `63.5` **`vòlt'`** (lemma=`volgere`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `63.5 vòlt'(subj=[l'amico mio] (61.2), obl:in=[cammin] (63.3), obl:per=[paura] (63.8))`

#### 規則 `S2`: 非定形述語のコントロール・繰り上げ主語解決 (`non_finite_control_resolution`)

- **種別**: `subject_authority` | **コーパス実発火数**: **580 件** | **無効化による違反数の変化**: 1,557 件
- **形式条件**: `non-finite xcomp/advcl/ccomp inherits controller from matrix {subj, obj, iobj, obl, +pronoun}`
- **仕様解説**: 非定形述語（xcomp・advcl・ccomp の不定詞・ジェルンディオ・分詞構文など）は通常、自身の主語子を持たず D14 のゼロ主語も付かない。S2 は依存木を親述語へとたどって制御元（コントローラ）となりうる主節の項（subj, obj, iobj, obl および融合代名詞を含む親動詞）を収集し、到達可能な制御元（N1・N2 による等価座標を含む）またはゼロ座標と一致する主語指定を認可する（親の制御元自体が未解決のゼロ主語であれば候補を限定しない）。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:23 `uscito fuor del pelago a la riva,`  
  Token `23.1` **`uscito`** (lemma=`uscire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `23.1 uscito(subj=che (22.4), obl:con=[lena affannata] (22.6), obl:di=[pelago] (23.4), obl:a=[la riva] (23.7))`
  - *地獄篇 (Inferno)* 1:26 `si volse a retro a rimirar lo passo`  
  Token `26.6` **`rimirar`** (lemma=`rimirare`, pos=`verb`, deprel=`xcomp`) — 正規出力タプル: `26.6 rimirar(subj=[l'animo mio] (25.3), obj=[lo passo] (26.8))`

#### 規則 `S3`: 連体分詞・縮約関係節の被修飾名詞主語解決 (`adnominal_participle_subject`)

- **種別**: `subject_authority` | **コーパス実発火数**: **151 件** | **無効化による違反数の変化**: 208 件
- **形式条件**: `deprel in {acl, acl:relcl} -> modified head nominal or co-indexed relative pronoun`
- **仕様解説**: 名詞を修飾する連体分詞や関係節（acl または acl:relcl。D3 で昇格した繋辞の場合は元の非動詞主要部からたどる）に明示的な主語がない場合、S3 は被修飾名詞そのもの（地獄篇 1:16–17 le sue spalle vestite... における spalle など）または同じ先行詞を受ける関係代名詞を主語として指定することを認可する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:17 `vestite già de' raggi del pianeta`  
  Token `17.1` **`vestite`** (lemma=`vestire`, pos=`adjective`, deprel=`acl`) — 正規出力タプル: `17.1 vestite(subj=[le sue spalle] (16.8), obl:di=[raggi del pianeta] (17.4))`
  - *地獄篇 (Inferno)* 2:128 `chinati e chiusi, poi che 'l sol li 'mbianca,`  
  Token `128.1` **`chinati`** (lemma=`chinare`, pos=`adjective`, deprel=`acl`) — 正規出力タプル: `128.1 chinati(subj=[Quali fioretti dal notturno gelo] (127.2), obl=[notturno gelo] (127.5))`

#### 規則 `S4`: 人称・数不一致による等位継承主語の棄却と再解決 (`coordinate_agreement_override`)

- **種別**: `subject_authority` | **コーパス実発火数**: **234 件** | **無効化による違反数の変化**: 398 件
- **形式条件**: `subject_agreement == 'disagree' or donor_predicate_disagrees -> drop D13 inherited subj`
- **仕様解説**: ダンテの等位節では、主語代名詞を補わないまま文の途中で人称や数が切り替わることが少なくない（地獄篇 2:56–64 の3人称単数 cominciommi から1人称単数 temo への転換など）。D13 が機械的に引き継いだ主語が対象動詞と人称・数で矛盾するか、供給元の動詞と対象動詞の間で人称・数が食い違う場合、S4 は継承主語を取り消してゼロ主語（または主語記載なし）を認める（供給元だけが不一致で対象動詞とは一致する場合には継承参照の維持も認める）。
- **記録された用例**
  - *地獄篇 (Inferno)* 2:56 `e cominciommi a dir soave e piana,`  
  Token `56.2` **`cominciommi`** (lemma=`cominciare+mi`, pos=`verb+pronoun`, deprel=`conj`, case=`dative`) — 正規出力タプル: `56.2 cominciommi(subj=∅, iobj=[+mi] (56.2), xcomp=dir (56.4))`
  - *地獄篇 (Inferno)* 2:64 `e temo che non sia già sì smarrito,`  
  Token `64.2` **`temo`** (lemma=`temere`, pos=`verb`, deprel=`conj`) — 正規出力タプル: `64.2 temo(subj=∅, ccomp=smarrito (64.8))`

### 2.2 名詞句スパン・等位構造・複合前置詞の正規化

等位構造・同格・複数語固有名詞（N1）や、名詞句層の主要部と UD 依存木の付着点が異なる名詞句（N2）では、同じ項を指す2通りの妥当な座標参照を等価として扱う。また N3 は複合前置詞（`in su` など）の `fixed` 構造を記録・正規化し、N4 は冠詞融合形やダンテ特有の古語前置詞（`nel`, `pel`, `sanza`, `inver'` など）を標準見出し語へ統一する。

#### 規則 `N1`: 等位項・同格・複合固有名詞の主要部正規化 (`coordination_head_collapse`)

- **種別**: `normalization` | **コーパス実発火数**: **503 件** | **無効化による違反数の変化**: 7 件
- **形式条件**: `walk {conj, appos, flat, compound} within nominal domain to coordination head`
- **仕様解説**: 採用済み注釈と機械的導出の項を比較する際、名詞領域内の等位接続（conj）、同格（appos：同一対象の言い換え）、複数語固有名詞（flat：Vanni Fucci など）、複合語（compound）の連鎖を先頭の主要部トークンまでたどって正規化する（ただし名詞項から節の動詞連鎖へは踏み込まない）。これにより並列メンバーや同格語の参照と先頭主要部の参照が等価として照合される。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:68 `e li parenti miei furon lombardi,`  
  Token `68.6` **`lombardi`** (lemma=`lombardo`, pos=`adjective`, deprel=`conj`) — 正規出力タプル: `68.5 furon(subj=[li parenti miei] (68.3), attr=[lombardi] (68.6))`
  - *地獄篇 (Inferno)* 1:86 `tu se' solo colui da cu' io tolsi`  
  Token `86.4` **`colui`** (lemma=`colui`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — 正規出力タプル: `86.2 se'(subj=[tu] (86.1), attr=[colui] (86.4))`

#### 規則 `N2`: 名詞句主要部と依存付着点の等価正規化 (`np_head_equivalence`)

- **種別**: `normalization` | **コーパス実発火数**: **3 件** | **無効化による違反数の変化**: 3 件
- **形式条件**: `both citations in [start, end] and one equals NPSpan.head`
- **仕様解説**: 数量表現を含む名詞句などでは、UD の依存木で親に結ばれるトークンと名詞句（np）レイヤーが記録する句主要部が同一詩行内でずれることがある。N2 は、同じ役割を担う異なる2つのトークン座標が同一行の1つの名詞句スパン内に収まり、かつ少なくとも一方がそのスパンの主要部（NPSpan.head）である場合に限り両者を等価とみなす。
- **記録された用例**
  - *煉獄篇 (Purgatorio)* 30:25 `e la faccia del sol nascere ombrata,`  
  Token `25.5` **`sol`** (lemma=`sole`, pos=`noun`, deprel=`nmod`) — 正規出力タプル: `25.6 nascere(subj=[sol nascere] (25.5))`
  - *煉獄篇 (Purgatorio)* 31:131 `ne li atti, l'altre tre si fero avanti,`  
  Token `131.6` **`tre`** (lemma=`tre`, pos=`numeral`, deprel=`nummod`) — 正規出力タプル: `132.1 danzando(subj=[l'altre tre] (131.6), obl:a=[loro angelico caribo] (132.5))`

#### 規則 `N3`: 前置詞標識に付く fixed の計測 (`multiword_preposition_stack`)

- **種別**: `normalization` | **コーパス実発火数**: **158 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `first case marker has a fixed child -> record event only`
- **仕様解説**: 『in su』『'n su』（地獄篇 4:7）のような複合前置詞を計測・正規化する。UD では1語目が名詞に case として付き、2語目が1語目に固定表現 fixed として付く。N3 は導出時に先頭 case 標識が fixed の子を持つ事象を記録し（無効化しても D8 は先頭標識の見出し語を使用）、比較時には複合前置詞トークン上に置かれた参照を名詞主要部へと正規化する。
- **記録された用例**
  - *地獄篇 (Inferno)* 4:7 `Vero è che 'n su la proda mi trovai`  
  Token `7.4` **`'n`** (lemma=`in`, pos=`preposition`, deprel=`case`)
  - *地獄篇 (Inferno)* 8:82 `Io vidi più di mille in su le porte`  
  Token `82.6` **`in`** (lemma=`in`, pos=`preposition`, deprel=`case`)

#### 規則 `N4`: 冠詞融合・古語前置詞レンマの標準形正規化 (`preposition_lemma_canonicalization`)

- **種別**: `normalization` | **コーパス実発火数**: **1,409 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `articulated/archaic prepositions (nel->in, pel->per, sanza->senza, fra->tra, inver'->verso)`
- **仕様解説**: obl:<見出し語> ロールを生成する際、前置詞と冠詞の融合形（nel = in+il → in、pel → per など）およびダンテ特有の古語・詩語異形（sanza → senza、fra → tra、inver' → verso など）を標準イタリア語の前置詞見出し語へ正規化し、複合見出し語や表記変換が生じた回数を記録する（'+' 先頭成分の切り出し自体は D8 が独立して行う）。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.1` **`Nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)
  - *地獄篇 (Inferno)* 1:6 `che nel pensier rinova la paura!`  
  Token `6.2` **`nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)

---

## 第3部：構造整合性・スロット認容性ゲート

機械的導出との差異を比較する前に、採用済みのすべての骨格行が同一解析単位内で満たすべき構造上の不変条件を検証する。

### 3.1 座標整合性・項スロット認容性・二重ロール検証

トークン座標・語形一致・節補部の述語参照制約（V1）、主語・目的語・斜格に指定できる品詞・主要部の認容性（V2）、同一述語に対する同一トークンの二重ロール禁止（V3）と二重接語融合形（`porsila` 等）の例外認可（V4）、および再帰標識接語の主語化禁止（V5）を検査する。

#### 規則 `V1`: トークン座標・語形一致・節補部参照先のハード整合性検証 (`token_and_clausal_integrity`)

- **種別**: `integrity` | **コーパス実発火数**: **17,628 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `in-unit bounds & word match; (0,0) only for subj/empty; arg==pred only for verb+pronoun; ccomp/xcomp in preds`
- **仕様解説**: 採用済みの全骨格行に対する基本構造ゲート。述語なしの番兵行（token=0）と通常述語行の同一行混在禁止、述語座標の範囲と原文語形の一致、重複行の禁止、自己参照の禁止（verb+pronoun 融合語のみ例外）、ゼロ座標 (0, 0) の subj または空ロール以外での使用禁止、全非ゼロ項の同一解析単位内存在、および xcomp・ccomp の参照先が同一単位内の述語であること（ロール語彙チェックは別途実施）を検証する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### 規則 `V2`: 項スロットの名詞句・代名詞・述語・副詞的斜格認容性ゲート (`nominal_and_adverbial_admissibility`)

- **種別**: `membership` | **コーパス実発火数**: **28,206 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `arg in NP_heads | pronouns | predicates | adverbial_obl | ARG_DEPRELS`
- **仕様解説**: ゼロ座標以外のすべての主語・目的語・斜格項（attr・xcomp・ccomp は対象外）が、項として妥当なトークンを指しているかを検査する。名詞句（NP）主要部、代名詞、述語、UD で項ラベルを持つ語のほか、斜格（obl/obl:<lemma>）における副詞、verb+pronoun 融合語の自己参照、助動詞や等位主要部経由で解決できる語、および接続詞以外で述語の mark 位置に置かれた代名詞・形容詞・副詞を認める。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### 規則 `V3`: 同一述語における同一トークンの二重ロール禁止ゲート (`single_role_per_argument_gate`)

- **種別**: `dual_role` | **コーパス実発火数**: **32,959 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `|roles(pred, arg)| <= 1 unless licensed by V4 multi-slot fused clitic`
- **仕様解説**: V4 によって複数代名詞の融合語として明示的に認可される場合を除き、1つの項トークン座標が同一の述語に対して2つ以上の異なる役割（subj と obj の兼任など）を同時に担う自己矛盾を禁止する。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *地獄篇 (Inferno)* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — 正規出力タプル: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### 規則 `V4`: 複数代名詞融合トークン（二重接語）の複数ロール認可 (`multi_slot_fused_clitic_license`)

- **種別**: `dual_role` | **コーパス実発火数**: **3 件** | **無効化による違反数の変化**: 3 件
- **形式条件**: `multiple pronoun components + compatible role pair and slot evidence when available`
- **仕様解説**: 1つのトークン内に2つ以上の代名詞が融合している語形——たとえば porsila（porre+si+la、与格＋対格 → 同一座標 111.1 で iobj と obj）や fermalvi（fermare+lo+vi、対格＋処格 → 同一座標 41.2 で obj と obl）——に対する V3 の例外認可規則。品詞に代名詞成分が2つ以上含まれることを要求し、格情報がある場合は別々の格スロットがそれぞれの役割を裏付けていることを確認する（格情報がない場合は obj と iobj または obl:a のペアのみ許容）。
- **記録された用例**
  - *地獄篇 (Inferno)* 16:111 `porsila a lui aggroppata e ravvolta.`  
  Token `111.1` **`porsila`** (lemma=`porre+si+la`, pos=`verb+pronoun+pronoun`, deprel=`root`, case=`dative+accusative`) — 正規出力タプル: `111.1 porsila(subj=∅, obj=[+la] (111.1), obj=aggroppata (111.4), iobj=[+si] (111.1), obl:a=[lui] (111.3))`
  - *天国篇 (Paradiso)* 5:41 `e fermalvi entro; ché non fa scïenza,`  
  Token `41.2` **`fermalvi`** (lemma=`fermare+lo+vi`, pos=`verb+pronoun+pronoun`, deprel=`conj`, case=`accusative+locative`) — 正規出力タプル: `41.2 fermalvi(subj=∅, obj=[+lo] (41.2), obl=[+vi] (41.2))`

#### 規則 `V5`: 再帰接語の主語化禁止ゲート (`reflexive_clitic_subject_gate`)

- **種別**: `membership` | **コーパス実発火数**: **11,766 件** | **無効化による違反数の変化**: 0 件
- **形式条件**: `overt subject + expl prefix + (missing case table or reflexive prefix) -> violation`
- **仕様解説**: UD で expl・expl:pass・expl:impers として付着し、かつ格スロットが再帰（reflexive）で始まる接語トークン（mi, ti や受動・非人称の si など）を明示的な主語（subj）として参照することを禁止する（格テーブル自体が与えられていない場合は expl 系トークンの主語参照をすべて退ける）。
- **記録された用例**
  - *地獄篇 (Inferno)* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — 正規出力タプル: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *地獄篇 (Inferno)* 1:5 `esta selva selvaggia e aspra e forte`  
  Token `5.2` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`nsubj`) — 正規出力タプル: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

---

## 総合規則索引 (Master Rule Index)

| ID | 規則名 | コード名 | 種別 | 節 | 実発火数 | 違反数の変化 | 代表発火箇所 | 概要 |
| :--- | :--- | :--- | :--- | :---: | ---: | ---: | :--- | :--- |
| `D1` | 節主要部の述語認定 | `clause_head_predicate` | `derivation` | 1.1 | 14,500 | 2,283 | `inferno 1:2.2` | UD で節の主要部を表す依存関係（文の根 root、節補部 ccomp/xcomp、節主語 csubj/csubj:pass、副詞節 advcl、連体・関係節 acl/acl:relcl、並置節 parataxis）を持つトークンについて、D5 と D4 の除外条件を通過したものを述語として採用する。ただし非動詞の主要部に D3 で昇格した繋辞動詞がある場合は、非動詞ではなくその繋辞動詞を述語とする。 |
| `D2` | 項を支配する非助動詞の述語昇格 | `verb_with_argument_predicate` | `derivation` | 1.1 | 12 | 12 | `inferno 5:137.8` | 1回目の等位昇格（D6）の後、まだ述語に入っていない本動詞（助動詞 aux/aux:pass と繋辞 cop を除く）が自身の項（主語・目的語・補部・斜格）を子に持っていれば、その動詞自身の依存ラベルが conj や省略節の orphan 等であっても述語に加える。 |
| `D3` | 繋辞動詞の正規述語昇格（コピュラ構文統一） | `copular_verb_promotion` | `derivation` | 1.1 | 1,473 | 3,485 | `inferno 1:4.6` | UD では『è cosa dura（つらいことだ）』のようなコピュラ文で名詞・形容詞（cosa）を親とし、動詞 essere（è）をその下に cop としてぶら下げる。D3 はこれを骨格用に反転させ、非動詞の親に付く各繋辞動詞を述語へ昇格させて元の親を attr 項とし、外から節へ向かう参照と共有の子を語順で最後の繋辞に引き継がせる（繋辞自身が主語を持つ場合は親の主語より優先する）。 |
| `D4` | 二次述語形容詞・名詞（裸の xcomp）の重複述語抑止 | `secondary_xcomp_filter` | `derivation` | 1.1 | 509 | 511 | `inferno 1:51.7` | UD は主語が外から制御される不定詞補部（fé ... viver）だけでなく、裸の二次述語形容詞・名詞（viver grame「惨めに暮らす」の grame）にも xcomp を使う。xcomp トークンが非動詞（または品詞未付与）で、かつ自身の項も助動詞・繋辞も子に持たない場合、D4 は別述語への昇格を抑止し、D7 で親述語の単なる attr（属性補語）として扱わせる。 |
| `D5` | 無項接続詞・空所化残余主要部の述語除外 | `connective_and_orphan_filter` | `derivation` | 1.1 | 11 | 1 | `inferno 19:114.4` | UD の木で節主要部のラベルを持ちながら実際には述語ではない2つのケースを除外する。(1) 項の子を持たない純粋な接続詞、(2) 動詞省略節（gapping）で空の動詞ノードを作らない UD の規約により節の代表位置へ繰り上げられ、orphan（残余要素）を子に従えている非動詞トークン（地獄篇 19:114 の elli など。残余要素は後で D15 が本動詞へ割り当てる）。 |
| `D6` | 等位接続された述語の昇格 | `coordinate_predicate_promotion` | `derivation` | 1.1 | 2,995 | 415 | `inferno 1:9.1` | UD では並列された節（guardai ... e vidi「見上げて、そして見た」）の2番目以降の述語が先頭述語の下に conj として結ばれる。D6 は conj の連鎖をたどって既存の述語・繋辞主要部・節主要部に到達する等位要素を述語に昇格させる（接続詞、orphan を持つ動詞省略節、項や助動詞を持たない裸の非動詞は除外し、D2 後の2回目の走査では人称素性を持つ定形動詞のみを対象とする）。 |
| `D7` | 中核項および節補部のロール導出 | `core_and_clausal_arguments` | `derivation` | 1.2 | 19,797 | 11,804 | `inferno 1:3.4` | UD の中核項・節補部を骨格のロールに写像する。能動・受動の名詞主語および節主語（nsubj, nsubj:pass, csubj, csubj:pass）はすべて subj に統合し、obj と iobj（D12 の格補正対象）および旧形式の attr は維持する。節補部は D3 による繋辞への参照振り替えを行った後、参照先が文内の述語集合に含まれれば xcomp・ccomp を維持し、述語集合の外なら xcomp を attr に、ccomp を obj に降格する。 |
| `D8` | 前置詞斜格のレンマ修飾と裸斜格の導出 | `prepositional_oblique_qualification` | `derivation` | 1.2 | 9,226 | 9,227 | `inferno 1:1.2` | UD の斜格従属語（obl および受動動作主 obl:agent）から前置詞付きの斜格ロールを作る。対象トークンに付く最初の前置詞の子（deprel=case）を見つけ、'+' より前の基本見出し語を取り出して N4 で正規化し（例: 冠詞融合形 Nel = in+il → obl:in）、前置詞の子が付いていなければ裸の obl とする。 |
| `D9` | 助動詞・繋辞側に付着した項の回収 | `auxiliary_stranded_arguments` | `derivation` | 1.2 | 2 | 2 | `inferno 16:105.4` | D3 の繋辞昇格以外の述語において、詩的語順などの影響で本動詞ではなく助動詞・繋辞の子（aux, aux:pass, cop）の側にぶら下がってしまった主語以外の項を（本動詞直下に同じ依存関係がまだない限り）本動詞の項として回収する。また依存方向が逆向きに付いた非動詞の cop 子があれば attr とする。 |
| `D10` | 動詞接合代名詞（エンクリティック）項の導出 | `fused_enclitic_arguments` | `derivation` | 1.2 | 402 | 403 | `inferno 1:59.2` | 動詞の語末に直接融合した接語代名詞（Rispuosemi = rispondere+mi、venendomi = venire+mi）や、述語を支える助動詞に融合した接語（averlo visto 等、ただし D3 で別述語に昇格した繋辞は除く）から項を抽出する。動詞と代名詞が1つのトークン座標を共有するため、代名詞の格スロット（対格 → obj、与格 → iobj、奪格・処格 → obl）を読み取ってその融合トークン自身を参照先とする。 |
| `D11` | 分離接語（expl）における独立参与者の抽出と再帰接語の統一除外 | `expletive_clitic_participants` | `derivation` | 1.2 | 46 | 46 | `inferno 3:118.2` | UD では本質的再帰接語（mi ritrovai の mi）、受動・非人称の si、および sen（si+ne）のような複合接語が expl・expl:pass・expl:impers にまとめられる。D11 はその代名詞格スロットを調べ、再帰格と呼格は項から除外する一方、独立した参与者を表す非再帰スロット（sen vanno に含まれる奪格 +ne「そこから」→ obl など）を項として追加する。 |
| `D12` | 代名詞格アネックスによる直接・間接目的語ロールの確定 | `case_corroborated_clitic_role` | `derivation` | 1.2 | 0 | 0 | `-` | 単一代名詞の目的語接語に対する整合性補正規則。格スロットが1つだけのトークンで依存ラベルと格が食い違う場合、与格（dative）の obj を iobj に、対格（accusative）の iobj を obj に補正する（複数代名詞の融合語は対象外。現在の採用済みコーパスでは該当箇所 0 件）。 |
| `D13` | 等位動詞間の主語継承と境界遮断 | `coordinate_subject_inheritance` | `derivation` | 1.3 | 1,110 | 0 | `inferno 1:24.8` | 並列された動詞連鎖（si volge ... e guata「振り返り、そして見つめる」など）では、UD の主語は先行する動詞にだけ付き、後続の動詞は conj で繋がれる。自身の主語を持たず、従属標識（mark）も非人称標識も伴わない等位動詞について、D13 は先行する兄弟 conj を近い順に、次いで等位構造の先頭述語を探索して明示的主語を継承する（途中に mark を持つ節や、接続詞 cc なしの非動詞述語があれば探索を打ち切る）。 |
| `D14` | 定形述語におけるゼロ主語（Pro-Drop ∅）の付与 | `finite_pro_drop_subject` | `derivation` | 1.3 | 4,104 | 92 | `inferno 1:2.2` | イタリア語は動詞の屈折で人称・数がわかるため主語代名詞を頻繁に省略する（mi ritrovai「［私は］自分を見いだした」などの pro-drop）。明示的な主語も D13 による継承主語も見つからない場合、述語自身または述語（もしくは繋辞の元主要部）に付く助動詞・繋辞に人称素性があれば、D14 が座標 (0, 0) のゼロ主語（タプル表記 subj=∅）を付与する。 |
| `D15` | 動詞省略（Gapping）等位節の残余項スロット割り当て | `gapped_conjunct_remnants` | `derivation` | 1.3 | 25 | 34 | `inferno 11:36.1` | 反復する動詞を省略した等位節（UD で orphan の子を持つ conj 残余構造）から参与者を復元し、完全な述語の項スロットへ2組目の項として割り当てる。前置詞付き斜格の一致を最優先し、ゼロ主語 ∅ のスロットは明示的スロットの後ろに回す。前半の節で動詞が省略される後方空所化（地獄篇 25:91 Elli 'l serpente e quei lui riguardava）では直近の完全な conj 動詞のみを使い、対応する項に直接 conj で付く省略節はその項のロールを引き継いで残りの orphan を主語以外に割り当てる（対応スロットのない前置詞句は独立斜格、冠詞なし動詞は同じ法の節スロットのみに一致、副詞はスロット非割り当て）。 |
| `D16` | 格アネックスによる省略節残余項のスロット優先確定 | `gapped_remnant_case_claim` | `derivation` | 1.3 | 8 | 4 | `inferno 19:114.4` | D15 が語順だけで動詞省略節の残余要素を割り当てる前に、単一スロットの代名詞格情報を使って役割を確定させる。前置詞を持たない奪格・処格代名詞（teco「汝とともに」など）は裸の obl とし、主格・対格・与格の残余要素は適合する中核スロット（subj, obj, iobj）の空きがちょうど1つだけ残っている場合にそのスロットを優先取得する。 |
| `S1` | ゼロ主語（∅）の文内具体主語への解決認可 | `pro_drop_referent_resolution` | `subject_authority` | 2.1 | 358 | 716 | `inferno 1:121.8` | 機械的導出（D14）が定形動詞にゼロ主語 subj=(0, 0) を与えた箇所について、採用済み注釈ではゼロ主語（または省略）のままにすることも、同一解析単位内の具体的な名詞・代名詞トークンを主語として指定することも許容する。ただし機能語（mark, det, advmod 等）は不可とし、動詞との人称・数の一致に明確な矛盾がないことを条件とする。 |
| `S2` | 非定形述語のコントロール・繰り上げ主語解決 | `non_finite_control_resolution` | `subject_authority` | 2.1 | 580 | 1,557 | `inferno 1:23.1` | 非定形述語（xcomp・advcl・ccomp の不定詞・ジェルンディオ・分詞構文など）は通常、自身の主語子を持たず D14 のゼロ主語も付かない。S2 は依存木を親述語へとたどって制御元（コントローラ）となりうる主節の項（subj, obj, iobj, obl および融合代名詞を含む親動詞）を収集し、到達可能な制御元（N1・N2 による等価座標を含む）またはゼロ座標と一致する主語指定を認可する（親の制御元自体が未解決のゼロ主語であれば候補を限定しない）。 |
| `S3` | 連体分詞・縮約関係節の被修飾名詞主語解決 | `adnominal_participle_subject` | `subject_authority` | 2.1 | 151 | 208 | `inferno 1:17.1` | 名詞を修飾する連体分詞や関係節（acl または acl:relcl。D3 で昇格した繋辞の場合は元の非動詞主要部からたどる）に明示的な主語がない場合、S3 は被修飾名詞そのもの（地獄篇 1:16–17 le sue spalle vestite... における spalle など）または同じ先行詞を受ける関係代名詞を主語として指定することを認可する。 |
| `S4` | 人称・数不一致による等位継承主語の棄却と再解決 | `coordinate_agreement_override` | `subject_authority` | 2.1 | 234 | 398 | `inferno 2:56.2` | ダンテの等位節では、主語代名詞を補わないまま文の途中で人称や数が切り替わることが少なくない（地獄篇 2:56–64 の3人称単数 cominciommi から1人称単数 temo への転換など）。D13 が機械的に引き継いだ主語が対象動詞と人称・数で矛盾するか、供給元の動詞と対象動詞の間で人称・数が食い違う場合、S4 は継承主語を取り消してゼロ主語（または主語記載なし）を認める（供給元だけが不一致で対象動詞とは一致する場合には継承参照の維持も認める）。 |
| `N1` | 等位項・同格・複合固有名詞の主要部正規化 | `coordination_head_collapse` | `normalization` | 2.2 | 503 | 7 | `inferno 1:68.6` | 採用済み注釈と機械的導出の項を比較する際、名詞領域内の等位接続（conj）、同格（appos：同一対象の言い換え）、複数語固有名詞（flat：Vanni Fucci など）、複合語（compound）の連鎖を先頭の主要部トークンまでたどって正規化する（ただし名詞項から節の動詞連鎖へは踏み込まない）。これにより並列メンバーや同格語の参照と先頭主要部の参照が等価として照合される。 |
| `N2` | 名詞句主要部と依存付着点の等価正規化 | `np_head_equivalence` | `normalization` | 2.2 | 3 | 3 | `purgatorio 30:25.5` | 数量表現を含む名詞句などでは、UD の依存木で親に結ばれるトークンと名詞句（np）レイヤーが記録する句主要部が同一詩行内でずれることがある。N2 は、同じ役割を担う異なる2つのトークン座標が同一行の1つの名詞句スパン内に収まり、かつ少なくとも一方がそのスパンの主要部（NPSpan.head）である場合に限り両者を等価とみなす。 |
| `N3` | 前置詞標識に付く fixed の計測 | `multiword_preposition_stack` | `normalization` | 2.2 | 158 | 0 | `inferno 4:7.4` | 『in su』『'n su』（地獄篇 4:7）のような複合前置詞を計測・正規化する。UD では1語目が名詞に case として付き、2語目が1語目に固定表現 fixed として付く。N3 は導出時に先頭 case 標識が fixed の子を持つ事象を記録し（無効化しても D8 は先頭標識の見出し語を使用）、比較時には複合前置詞トークン上に置かれた参照を名詞主要部へと正規化する。 |
| `N4` | 冠詞融合・古語前置詞レンマの標準形正規化 | `preposition_lemma_canonicalization` | `normalization` | 2.2 | 1,409 | 0 | `inferno 1:1.1` | obl:<見出し語> ロールを生成する際、前置詞と冠詞の融合形（nel = in+il → in、pel → per など）およびダンテ特有の古語・詩語異形（sanza → senza、fra → tra、inver' → verso など）を標準イタリア語の前置詞見出し語へ正規化し、複合見出し語や表記変換が生じた回数を記録する（'+' 先頭成分の切り出し自体は D8 が独立して行う）。 |
| `V1` | トークン座標・語形一致・節補部参照先のハード整合性検証 | `token_and_clausal_integrity` | `integrity` | 3.1 | 17,628 | 0 | `inferno 1:2.2` | 採用済みの全骨格行に対する基本構造ゲート。述語なしの番兵行（token=0）と通常述語行の同一行混在禁止、述語座標の範囲と原文語形の一致、重複行の禁止、自己参照の禁止（verb+pronoun 融合語のみ例外）、ゼロ座標 (0, 0) の subj または空ロール以外での使用禁止、全非ゼロ項の同一解析単位内存在、および xcomp・ccomp の参照先が同一単位内の述語であること（ロール語彙チェックは別途実施）を検証する。 |
| `V2` | 項スロットの名詞句・代名詞・述語・副詞的斜格認容性ゲート | `nominal_and_adverbial_admissibility` | `membership` | 3.1 | 28,206 | 0 | `inferno 1:1.2` | ゼロ座標以外のすべての主語・目的語・斜格項（attr・xcomp・ccomp は対象外）が、項として妥当なトークンを指しているかを検査する。名詞句（NP）主要部、代名詞、述語、UD で項ラベルを持つ語のほか、斜格（obl/obl:<lemma>）における副詞、verb+pronoun 融合語の自己参照、助動詞や等位主要部経由で解決できる語、および接続詞以外で述語の mark 位置に置かれた代名詞・形容詞・副詞を認める。 |
| `V3` | 同一述語における同一トークンの二重ロール禁止ゲート | `single_role_per_argument_gate` | `dual_role` | 3.1 | 32,959 | 0 | `inferno 1:1.2` | V4 によって複数代名詞の融合語として明示的に認可される場合を除き、1つの項トークン座標が同一の述語に対して2つ以上の異なる役割（subj と obj の兼任など）を同時に担う自己矛盾を禁止する。 |
| `V4` | 複数代名詞融合トークン（二重接語）の複数ロール認可 | `multi_slot_fused_clitic_license` | `dual_role` | 3.1 | 3 | 3 | `inferno 16:111.1` | 1つのトークン内に2つ以上の代名詞が融合している語形——たとえば porsila（porre+si+la、与格＋対格 → 同一座標 111.1 で iobj と obj）や fermalvi（fermare+lo+vi、対格＋処格 → 同一座標 41.2 で obj と obl）——に対する V3 の例外認可規則。品詞に代名詞成分が2つ以上含まれることを要求し、格情報がある場合は別々の格スロットがそれぞれの役割を裏付けていることを確認する（格情報がない場合は obj と iobj または obl:a のペアのみ許容）。 |
| `V5` | 再帰接語の主語化禁止ゲート | `reflexive_clitic_subject_gate` | `membership` | 3.1 | 11,766 | 0 | `inferno 1:3.4` | UD で expl・expl:pass・expl:impers として付着し、かつ格スロットが再帰（reflexive）で始まる接語トークン（mi, ti や受動・非人称の si など）を明示的な主語（subj）として参照することを禁止する（格テーブル自体が与えられていない場合は expl 系トークンの主語参照をすべて退ける）。 |

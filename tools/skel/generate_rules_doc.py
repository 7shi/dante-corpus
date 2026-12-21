#!/usr/bin/env python3
"""Generate docs/rules/RULES.md and docs/rules/RULES-ja.md from live corpus rule census.

The introductions are maintained in predicate_spec.md and predicate_spec-ja.md.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

_SKEL_DIR = Path(__file__).resolve().parents[2] / "docs/rules"

if __package__:
    from .census_rules import CachedCorpus, Census, run_census
else:
    from census_rules import CachedCorpus, Census, run_census
from dante_corpus import api, skel  # noqa: E402

CANTICLE_TITLE_EN = {
    "inferno": "Inferno",
    "purgatorio": "Purgatorio",
    "paradiso": "Paradiso",
}
CANTICLE_TITLE_JA = {
    "inferno": "地獄篇 (Inferno)",
    "purgatorio": "煉獄篇 (Purgatorio)",
    "paradiso": "天国篇 (Paradiso)",
}

TAXONOMY = [
    {
        "part_id": "1",
        "title_en": "Part 1: Canonical Skeleton Schema & Derivation",
        "title_ja": "第1部：正規スケルトンスキーマと骨格導出規則",
        "desc_en": (
            "Mechanically derive a baseline set of predicates and their arguments from the UD dependency tree, "
            "morphological tags, and pronoun case slots within one parse unit — without guessing discourse context."
        ),
        "desc_ja": (
            "1つの解析単位（文）内の UD 依存木・形態素タグ・代名詞の格スロットのみから、文脈推測を交えずに"
            "基準となる述語と項の組み合わせを機械的に導出する。"
        ),
        "subbranches": [
            {
                "sub_id": "1.1",
                "title_en": "Predicate Identification & Copular Unification",
                "title_ja": "述語同定とコピュラ（繋辞）構文の統一",
                "desc_en": (
                    "Decide which tokens in the sentence act as predicates. Because UD places predicate nouns and "
                    "adjectives above copula verbs (`cop`), labels bare secondary-predicate adjectives `xcomp`, "
                    "promotes verbless gapped remnants (`orphan` heads) to clause positions, and chains coordinated "
                    "clauses under the first verb (`conj`), D3, D5, and D4 reshape UD clause heads before D1 admits "
                    "them, and D6 runs on both sides of D2 to promote coordinated and argument-bearing verbs."
                ),
                "desc_ja": (
                    "文中のどのトークンを述語とするかを決める。UD では繋辞動詞（`cop`）の上に名詞・形容詞が置かれ、"
                    "裸の二次述語形容詞にも `xcomp` が付き、動詞省略節の残余要素（`orphan` の親）が節位置に立ち、"
                    "並列された節が先頭動詞の下に `conj` で繋がれる。そこで節主要部（D1）の確定前に D3・D5・D4 を適用し、"
                    "D2 の前後で D6 を実行して等位述語と項を持つ動詞を漏れなく拾い上げる。"
                ),
                "rules": ["D1", "D2", "D3", "D4", "D5", "D6"],
            },
            {
                "sub_id": "1.2",
                "title_en": "Core, Oblique & Clitic Argument Derivation",
                "title_ja": "中核項・前置詞斜格・接語代名詞項の導出",
                "desc_en": (
                    "Once the unit's predicate set is complete, collect each predicate's participants from three "
                    "sources: direct and auxiliary-stranded dependency children (D7–D9, redirecting clausal targets "
                    "to promoted copulas first), unstressed pronouns fused onto a verb or its auxiliary (D10), and "
                    "standalone `expl` clitics whose pronoun case slot denotes a non-reflexive participant (D11–D12)."
                ),
                "desc_ja": (
                    "文内の述語集合が確定した後、3つの経路から各述語の項を集める。(1) 直属の子および助動詞側に付着した"
                    "依存関係上の項（D7–D9。節補部の参照先は先に昇格済み繋辞へ振り替える）、(2) 動詞や助動詞の語末に"
                    "融合した接語代名詞（D10）、(3) UD で `expl` とラベル付けされた独立接語のうち再帰以外の参与者を"
                    "表す格スロット（D11–D12）。"
                ),
                "rules": ["D7", "D8", "D9", "D10", "D11", "D12"],
            },
            {
                "sub_id": "1.3",
                "title_en": "Coordinate Subject Inheritance, Pro-Drop & Gapping",
                "title_ja": "等位主語継承・ゼロ主語（Pro-Drop）・動詞省略（Gapping）",
                "desc_en": (
                    "Supply missing subjects and elided verbal frames. Coordinated verbs look back to inherit an "
                    "earlier conjunct's overt subject before falling back to an implicit pro-drop subject `subj=∅` at "
                    "`(0, 0)` (D13–D14). Finally, verbless coordinated clauses represented in UD by `orphan` remnants "
                    "reuse the matrix predicate's argument slots, guided by prepositions and pronoun case (D15–D16)."
                ),
                "desc_ja": (
                    "省略された主語と動詞省略節の項構造を補う。主語を持たない並列動詞は、ゼロ主語 `subj=∅` `(0, 0)` を"
                    "置く前に先行する等位動詞の明示的主語を探索して継承する（D13–D14）。最後に、動詞が省略されて UD で "
                    "`orphan`（残余要素）として表された並列節を、前置詞と代名詞格を手がかりに主節述語の項スロットへ対応付ける（D15–D16）。"
                ),
                "rules": ["D13", "D14", "D15", "D16"],
            },
        ],
    },
    {
        "part_id": "2",
        "title_en": "Part 2: Subject Resolution & Cross-Layer Normalization",
        "title_ja": "第2部：主語解決とレイヤー間正規化規則",
        "desc_en": (
            "Bridge purely mechanical derivation and curated human reading: license valid concrete subject "
            "resolutions where syntax alone leaves an implicit or controlled slot, and normalize equivalent "
            "nominal coordinates and Italian preposition variants."
        ),
        "desc_ja": (
            "機械的導出と校訂済みの読解を橋渡しする。統語構造だけではゼロ主語や制御主語にとどまる箇所に対して"
            "文法的に妥当な具体主語の解決を認可し、等価な名詞句座標やイタリア語の前置詞異形を正規化する。"
        ),
        "subbranches": [
            {
                "sub_id": "2.1",
                "title_en": "Pro-Drop, Control & Participial Subject Resolution",
                "title_ja": "ゼロ主語・コントロール・分詞主語の解決と一致検証",
                "desc_en": (
                    "Curated annotations often name the concrete in-unit subject of a finite pro-drop verb (S1), "
                    "a controlled non-finite complement or adverbial clause (S2), or an adnominal participle/relative "
                    "clause (S3), and drop mechanically inherited coordinate subjects when person/number morphology "
                    "shows a subject shift (S4)."
                ),
                "desc_ja": (
                    "採用済み注釈では、定形動詞のゼロ主語（S1）、主節から意味上の主語を受け継ぐ非定形補部・副詞節（S2）、"
                    "名詞を修飾する分詞・関係節（S3）に対して文内の具体的な主語トークンを指定でき、また等位動詞間で"
                    "人称・数が不一致を起こして主語が切り替わる場合には機械的な主語継承を棄却する（S4）。"
                ),
                "rules": ["S1", "S2", "S3", "S4"],
            },
            {
                "sub_id": "2.2",
                "title_en": "Cross-Layer Span & Preposition Normalization",
                "title_ja": "名詞句スパン・等位構造・複合前置詞の正規化",
                "desc_en": (
                    "Two valid analyses may cite different tokens inside the same coordinated/appositive phrase (N1) "
                    "or inside a noun phrase whose NP-layer head differs from its UD attachment point (N2). N3 tracks "
                    "and normalizes stacked multi-word prepositions (`in su`), while N4 maps articulated and archaic "
                    "Dantean prepositions (`nel`, `pel`, `sanza`, `inver'`) onto canonical lemmas."
                ),
                "desc_ja": (
                    "等位構造・同格・複数語固有名詞（N1）や、名詞句層の主要部と UD 依存木の付着点が異なる名詞句（N2）では、"
                    "同じ項を指す2通りの妥当な座標参照を等価として扱う。また N3 は複合前置詞（`in su` など）の `fixed` 構造を"
                    "記録・正規化し、N4 は冠詞融合形やダンテ特有の古語前置詞（`nel`, `pel`, `sanza`, `inver'` など）を標準見出し語へ統一する。"
                ),
                "rules": ["N1", "N2", "N3", "N4"],
            },
        ],
    },
    {
        "part_id": "3",
        "title_en": "Part 3: Structural Integrity & Admissibility Gates",
        "title_ja": "第3部：構造整合性・スロット認容性ゲート",
        "desc_en": (
            "Enforce hard and structural invariants on every accepted skeleton row within its parse unit before "
            "evaluating any difference against mechanical derivation."
        ),
        "desc_ja": (
            "機械的導出との差異を比較する前に、採用済みのすべての骨格行が同一解析単位内で満たすべき構造上の不変条件を検証する。"
        ),
        "subbranches": [
            {
                "sub_id": "3.1",
                "title_en": "Coordinate, Slot & Dual-Role Invariants",
                "title_ja": "座標整合性・項スロット認容性・二重ロール検証",
                "desc_en": (
                    "Verify token coordinates, word forms, and predicate-only clausal targets (V1); check that core "
                    "and oblique arguments cite valid nominal heads, pronouns, predicates, or supported adverbs (V2); "
                    "forbid one argument token from filling two roles of the same predicate (V3) unless it is a "
                    "multi-pronoun fusion like `porsila` (V4); and forbid reflexive voice clitics as subjects (V5)."
                ),
                "desc_ja": (
                    "トークン座標・語形一致・節補部の述語参照制約（V1）、主語・目的語・斜格に指定できる品詞・主要部の認容性（V2）、"
                    "同一述語に対する同一トークンの二重ロール禁止（V3）と二重接語融合形（`porsila` 等）の例外認可（V4）、"
                    "および再帰標識接語の主語化禁止（V5）を検査する。"
                ),
                "rules": ["V1", "V2", "V3", "V4", "V5"],
            },
        ],
    },
]


class CantoLookupCache:
    """Lazy cache of Canto objects and layer indices for formatting authentic examples."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, int], dict[str, object]] = {}

    def get(self, canticle: str, number: int) -> dict[str, object]:
        key = (canticle, number)
        if key not in self._cache:
            c = api.canto(canticle, number)
            m = c.morph()
            d = c.dep()
            ca = c.case()
            s = c.skel()
            np_idx = skel.np_head_spans(c.np())
            self._cache[key] = {
                "canto": c,
                "morph": {(lno, i + 1): r for lno, rows in m.items() for i, r in enumerate(rows)},
                "dep": {(r.line, r.token): r for rows in d.values() for r in rows},
                "case": {(r.line, r.token): r.case for rows in ca.values() for r in rows},
                "skel_by_pred": {(t.line, t.token): t for t in s},
                "skel_by_arg": self._index_by_arg(s),
                "np_idx": np_idx,
            }
        return self._cache[key]

    @staticmethod
    def _index_by_arg(tuples: tuple[skel.SkelTuple, ...]) -> dict[tuple[int, int], skel.SkelTuple]:
        out: dict[tuple[int, int], skel.SkelTuple] = {}
        for t in tuples:
            for a in t.args:
                if (a.line, a.token) not in out:
                    out[(a.line, a.token)] = t
        return out

    def format_sample(self, sample: tuple[str, int, int, int], lang: str) -> str:
        canticle, cno, lno, tok = sample
        info = self.get(canticle, cno)
        c: api.Canto = info["canto"]  # type: ignore[assignment]
        line_text = c.line(lno).text
        mr = info["morph"].get((lno, tok))  # type: ignore[union-attr]
        dr = info["dep"].get((lno, tok))  # type: ignore[union-attr]
        cv = info["case"].get((lno, tok))  # type: ignore[union-attr]
        np_idx = info["np_idx"]  # type: ignore[assignment]

        title = CANTICLE_TITLE_EN[canticle] if lang == "en" else CANTICLE_TITLE_JA[canticle]
        word = mr.word if mr else c.line(lno).tokens[tok - 1]
        meta_parts = []
        if mr:
            meta_parts.append(f"lemma=`{mr.lemma}`")
            meta_parts.append(f"pos=`{mr.pos}`")
        if dr:
            meta_parts.append(f"deprel=`{dr.deprel}`")
        if cv:
            meta_parts.append(f"case=`{cv}`")
        meta = ", ".join(meta_parts)

        tup: skel.SkelTuple | None = (
            info["skel_by_pred"].get((lno, tok))  # type: ignore[union-attr]
            or info["skel_by_arg"].get((lno, tok))  # type: ignore[union-attr]
        )
        tuple_str = ""
        if tup is not None:
            formatted_args = []
            for a in tup.args:
                if (a.line, a.token) == (0, 0):
                    arg_disp = "∅"
                else:
                    span = skel.arg_np(a, np_idx, info["morph"], info["case"])  # type: ignore[arg-type]
                    if span is not None:
                        arg_disp = f"[{span.text}] ({a.line}.{a.token})"
                    else:
                        am = info["morph"].get((a.line, a.token))  # type: ignore[union-attr]
                        aw = am.word if am else f"{a.line}.{a.token}"
                        arg_disp = f"{aw} ({a.line}.{a.token})"
                formatted_args.append(f"{a.role}={arg_disp}")
            args_joined = ", ".join(formatted_args) if formatted_args else "∅"
            arrow = "Served tuple" if lang == "en" else "正規出力タプル"
            tuple_str = f" — {arrow}: `{tup.line}.{tup.token} {tup.word}({args_joined})`"

        return (
            f"*{title}* {cno}:{lno} `{line_text}`  \n"
            f"  Token `{lno}.{tok}` **`{word}`** ({meta}){tuple_str}"
        )


def render_doc(census: Census, cache: CantoLookupCache, lang: str) -> str:
    en = lang == "en"
    lines: list[str] = []
    results_by_id = {str(r["id"]): r for r in census.results}
    catalog = [rid for part in TAXONOMY for sub in part["subbranches"] for rid in sub["rules"]]
    if (len(set(catalog)) != len(catalog) or set(catalog) != set(results_by_id)
            or len(results_by_id) != len(census.results)):
        raise ValueError("Each registered rule must appear exactly once in the document taxonomy")

    if en:
        lines.append("# Predicate and argument rules for the Divine Comedy\n")
    else:
        lines.append("# 『神曲』の述語と項の規則\n")
    lines.append(f"> {census.summary(lang)}\n")
    lines.append("---\n")
    guide = "predicate_spec.md" if en else "predicate_spec-ja.md"
    lines.append((_SKEL_DIR / guide).read_text(encoding="utf-8"))
    lines.append("---\n")

    # Mermaid Architecture Diagram
    lines.append("## Architecture & Rule Hierarchy\n" if en else "## アーキテクチャと規則階層ツリー\n")
    lines.append("```mermaid")
    lines.append("flowchart TD")
    if en:
        lines.append('    ROOT["Predicate and Argument Rules"]')
        lines.append('    ROOT --> P1["Part 1: Canonical Derivation (D1-D16)"]')
        lines.append('    ROOT --> P2["Part 2: Subject Resolution & Normalization (S1-S4, N1-N4)"]')
        lines.append('    ROOT --> P3["Part 3: Structural Integrity Gates (V1-V5)"]')
        lines.append('    P1 --> B11["1.1 Predicate & Copula Unification: D1, D2, D3, D4, D5, D6"]')
        lines.append('    P1 --> B12["1.2 Core, Oblique & Clitic Arguments: D7, D8, D9, D10, D11, D12"]')
        lines.append('    P1 --> B13["1.3 Subject Inheritance, Pro-Drop & Gapping: D13, D14, D15, D16"]')
        lines.append('    P2 --> B21["2.1 Subject Authority & Control: S1, S2, S3, S4"]')
        lines.append('    P2 --> B22["2.2 Span & Preposition Normalization: N1, N2, N3, N4"]')
        lines.append('    P3 --> B31["3.1 Coordinate, Admissibility & Dual-Role Gates: V1, V2, V3, V4, V5"]')
    else:
        lines.append('    ROOT["述語と項の規則"]')
        lines.append('    ROOT --> P1["第1部：正規骨格導出規則 (D1-D16)"]')
        lines.append('    ROOT --> P2["第2部：主語解決・レイヤー間正規化 (S1-S4, N1-N4)"]')
        lines.append('    ROOT --> P3["第3部：構造整合性・認容性ゲート (V1-V5)"]')
        lines.append('    P1 --> B11["1.1 述語同定とコピュラ統一: D1, D2, D3, D4, D5, D6"]')
        lines.append('    P1 --> B12["1.2 中核項・斜格・接語代名詞項: D7, D8, D9, D10, D11, D12"]')
        lines.append('    P1 --> B13["1.3 等位主語継承・ゼロ主語・省略節: D13, D14, D15, D16"]')
        lines.append('    P2 --> B21["2.1 ゼロ主語・コントロール・分詞主語解決: S1, S2, S3, S4"]')
        lines.append('    P2 --> B22["2.2 名詞句・等位構造・複合前置詞正規化: N1, N2, N3, N4"]')
        lines.append('    P3 --> B31["3.1 座標・認容性・二重ロール検証: V1, V2, V3, V4, V5"]')
    lines.append("```\n")
    lines.append("---\n")

    # Detailed Rule Specifications
    for part in TAXONOMY:
        lines.append(f"## {part['title_en'] if en else part['title_ja']}\n")
        lines.append(f"{part['desc_en'] if en else part['desc_ja']}\n")

        for sub in part["subbranches"]:
            s_id = sub["sub_id"]
            s_title = sub["title_en"] if en else sub["title_ja"]
            s_desc = sub["desc_en"] if en else sub["desc_ja"]
            lines.append(f"### {s_id} {s_title}\n")
            lines.append(f"{s_desc}\n")

            for rid in sub["rules"]:
                r = results_by_id[rid]
                rname = r["name"]
                ja_name = r["ja_name"]
                rkind = r["kind"]
                rhits = r["hits"]
                rrem = r["removal_delta"]
                ud_form = r["ud_formulation"]
                samples: list[tuple[str, int, int, int]] = r["samples"]  # type: ignore[assignment]

                if en:
                    lines.append(f"#### Rule `{rid}`: `{rname}`\n")
                    lines.append(
                        f"- **Category**: `{rkind}` | **Corpus Firing Count**: **{rhits:,}** occurrences | **Change in Violations When Disabled**: {rrem:,} violations"
                    )
                    lines.append(f"- **Formal Condition**: `{ud_form}`")
                    lines.append(f"- **Specification**: {r['description']}")
                    lines.append("- **Recorded examples**:" if samples else "- No example recorded in this census.")
                else:
                    lines.append(f"#### 規則 `{rid}`: {ja_name} (`{rname}`)\n")
                    lines.append(
                        f"- **種別**: `{rkind}` | **コーパス実発火数**: **{rhits:,} 件** | **無効化による違反数の変化**: {rrem:,} 件"
                    )
                    lines.append(f"- **形式条件**: `{ud_form}`")
                    lines.append(f"- **仕様解説**: {r['ja_description']}")
                    lines.append("- **記録された用例**" if samples else "- 今回の集計では用例なし。")

                for sample in samples[:2]:
                    formatted = cache.format_sample(sample, lang)
                    lines.append(f"  - {formatted}")
                lines.append("")

        lines.append("---\n")

    # Master Rule Index
    if en:
        lines.append("## Master Rule Index\n")
        lines.append("| ID | Name | Category | Section | Firing Count | Change in Violations When Disabled | Verified Sample | Summary |")
        lines.append("| :--- | :--- | :--- | :---: | ---: | ---: | :--- | :--- |")
    else:
        lines.append("## 総合規則索引 (Master Rule Index)\n")
        lines.append("| ID | 規則名 | コード名 | 種別 | 節 | 実発火数 | 違反数の変化 | 代表発火箇所 | 概要 |")
        lines.append("| :--- | :--- | :--- | :--- | :---: | ---: | ---: | :--- | :--- |")

    for part in TAXONOMY:
        for sub in part["subbranches"]:
            for rid in sub["rules"]:
                r = results_by_id[rid]
                samples = r["samples"]  # type: ignore[assignment]
                s0 = f"{samples[0][0]} {samples[0][1]}:{samples[0][2]}.{samples[0][3]}" if samples else "-"
                if en:
                    lines.append(
                        f"| `{rid}` | `{r['name']}` | `{r['kind']}` | {sub['sub_id']} | "
                        f"{int(r['hits']):,} | {int(r['removal_delta']):,} | `{s0}` | {r['description']} |"  # type: ignore[arg-type]
                    )
                else:
                    lines.append(
                        f"| `{rid}` | {r['ja_name']} | `{r['name']}` | `{r['kind']}` | {sub['sub_id']} | "
                        f"{int(r['hits']):,} | {int(r['removal_delta']):,} | `{s0}` | {r['ja_description']} |"  # type: ignore[arg-type]
                    )

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--english-only", action="store_true", help="Leave the Japanese snapshot unchanged")
    parser.add_argument("--check", action="store_true", help="Compare with the published files without writing")
    args = parser.parse_args()
    t0 = time.perf_counter()
    print("Loading 100-canto corpus for live census...", file=sys.stderr)
    corpus = CachedCorpus()
    corpus.load()
    print(f"Loaded {len(corpus.units)} parse units in {time.perf_counter() - t0:.2f}s.", file=sys.stderr)

    t1 = time.perf_counter()
    print("Running live rule census & sample extraction...", file=sys.stderr)
    census = run_census(corpus)
    print(f"Census completed in {time.perf_counter() - t1:.2f}s.", file=sys.stderr)

    cache = CantoLookupCache()
    stale = []
    for lang in (("en",) if args.english_only else ("en", "ja")):
        path = _SKEL_DIR / ("RULES.md" if lang == "en" else "RULES-ja.md")
        content = render_doc(census, cache, lang)
        if args.check:
            if not path.is_file() or path.read_bytes() != content.encode("utf-8"):
                stale.append(path.name)
            continue
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path} ({len(content.splitlines())} lines).", file=sys.stderr)

    if args.check:
        print(census.summary())
        if stale:
            raise SystemExit("Missing or stale specifications: " + ", ".join(stale))
        if census.violations:
            raise SystemExit("Skeleton validation failed")


if __name__ == "__main__":
    main()

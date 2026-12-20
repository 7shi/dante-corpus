#!/usr/bin/env python3
"""Generate docs/rules/RULES.md and docs/rules/RULES-ja.md from live corpus rule census.

The English introduction is maintained in predicate_spec.md.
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
        "desc_en": "Compute predicates and arguments from the dependency tree, morphology and pronoun slots.",
        "desc_ja": "依存木、形態情報、代名詞の格スロットから述語と項を導出する。",
        "subbranches": [
            {
                "sub_id": "1.1",
                "title_en": "Predicate Identification & Copular Unification",
                "title_ja": "述語同定とコピュラ（繋辞）構文の統一",
                "desc_en": "Apply D3, D5 and D4 before committing to a clause head. D6 runs on both sides of D2.",
                "desc_ja": "節主要部の確定前に D3・D5・D4 を適用し、D2 の前後で D6 を実行する。",
                "rules": ["D1", "D2", "D3", "D4", "D5", "D6"],
            },
            {
                "sub_id": "1.2",
                "title_en": "Core, Oblique & Clitic Argument Derivation",
                "title_ja": "中核項・前置詞斜格・接語代名詞項の導出",
                "desc_en": "Resolve the target coordinate before assigning a role. Check both free and fused clitics.",
                "desc_ja": "参照先を決めてから役割を割り当てる。独立した接語と融合した接語の両方を調べる。",
                "rules": ["D7", "D8", "D9", "D10", "D11", "D12"],
            },
            {
                "sub_id": "1.3",
                "title_en": "Coordinate Subject Inheritance, Pro-Drop & Gapping",
                "title_ja": "等位主語継承・ゼロ主語（Pro-Drop）・動詞省略（Gapping）",
                "desc_en": "Look for a shared subject before inserting a null one. Pair gapped remnants after constructing the matrix slots.",
                "desc_ja": "ゼロ主語を置く前に共有主語を探す。主節の項を組み立てた後で省略節の残余要素を対応させる。",
                "rules": ["D13", "D14", "D15", "D16"],
            },
        ],
    },
    {
        "part_id": "2",
        "title_en": "Part 2: Subject Resolution & Cross-Layer Normalization",
        "title_ja": "第2部：主語解決とレイヤー間正規化規則",
        "desc_en": "These rules cover alternatives accepted during comparison and preposition handling during derivation.",
        "desc_ja": "比較時に許容する別の読みと、導出時の前置詞の扱いを定める。",
        "subbranches": [
            {
                "sub_id": "2.1",
                "title_en": "Pro-Drop, Control & Participial Subject Resolution",
                "title_ja": "ゼロ主語・コントロール・分詞主語の解決と一致検証",
                "desc_en": "Check the derived subject first. A null coordinate, a missing role and an inherited citation trigger different checks.",
                "desc_ja": "まず導出された主語を調べる。ゼロ座標、主語の記載なし、継承した参照先では検査が異なる。",
                "rules": ["S1", "S2", "S3", "S4"],
            },
            {
                "sub_id": "2.2",
                "title_en": "Cross-Layer Span & Preposition Normalization",
                "title_ja": "名詞句スパン・等位構造・複合前置詞の正規化",
                "desc_en": "N1 and N2 compare citations. N3 counts fixed dependents and N4 normalizes lemma forms.",
                "desc_ja": "N1・N2 は参照先を比較し、N3 は fixed の子を計測し、N4 は見出し語を正規化する。",
                "rules": ["N1", "N2", "N3", "N4"],
            },
        ],
    },
    {
        "part_id": "3",
        "title_en": "Part 3: Structural Integrity & Admissibility Gates",
        "title_ja": "第3部：構造整合性・スロット認容性ゲート",
        "desc_en": "Validate accepted rows and their references within the same parse unit.",
        "desc_ja": "採用済みの行とその参照先を同一解析単位内で検査する。",
        "subbranches": [
            {
                "sub_id": "3.1",
                "title_en": "Coordinate, Slot & Dual-Role Invariants",
                "title_ja": "座標整合性・項スロット認容性・二重ロール検証",
                "desc_en": "Check structural integrity before interpreting a difference from the derived rows.",
                "desc_ja": "導出結果との差を解釈する前に構造上の整合性を検査する。",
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

#!/usr/bin/env python3
"""Census all canonical Layer-5 skeleton derivation, normalization, and integrity rules.

Measures across all 100 cantos (3,477 parse units):
1. Firing Count (exact firing occurrences during 0-violation corpus validation).
2. Removal Impact (violations raised when the rule is disabled, for divergence/derivation gates).
3. Authentic corpus sample coordinates collected live at firing time.
"""

from __future__ import annotations

import argparse
import sys
import time

from dante_corpus import api, case, dep, morph, np, skel
from dante_corpus.skel import RULES

CANTICHE = ("inferno", "purgatorio", "paradiso")


class CachedCorpus:
    """Pre-loaded corpus tables for fast in-memory rule census."""

    def __init__(self) -> None:
        self.units: list[
            tuple[
                str,
                int,
                list[int],
                list[str],
                dict[int, list],
                dict[int, list],
                dict[int, list],
                dict[int, list],
                dict[int, list],
            ]
        ] = []

    def load(self) -> None:
        for canticle in CANTICHE:
            for number in api.cantos(canticle):
                if not skel.has_skel(canticle, number):
                    continue
                data = skel.load_skel(canticle, number)
                morph_rows = (
                    {no: list(rows) for no, rows in morph.load_morph(canticle, number).items()}
                    if morph.has_morph(canticle, number)
                    else {}
                )
                np_rows = (
                    {no: list(rows) for no, rows in np.load_np(canticle, number).items()}
                    if np.has_np(canticle, number)
                    else {}
                )
                dep_rows = (
                    {no: list(rows) for no, rows in dep.load_dep(canticle, number).items()}
                    if dep.has_dep(canticle, number)
                    else {}
                )
                case_rows = (
                    {no: list(rows) for no, rows in case.load_case(canticle, number).items()}
                    if case.has_case(canticle, number)
                    else {}
                )

                lines = api.canto(canticle, number).lines()
                text_by_no = {line.no: line.text for line in lines}
                nos_all = [line.no for line in lines]
                texts_all = [line.text for line in lines]

                for unit in dep.sentence_groups(nos_all, texts_all, dep.MAX_UNIT_LINES):
                    unit_texts = [text_by_no[no] for no in unit]
                    rows_by_line = {no: list(data.get(no, [])) for no in unit}
                    u_morph = {no: morph_rows[no] for no in unit if no in morph_rows}
                    u_np = {no: np_rows[no] for no in unit if no in np_rows}
                    u_dep = {no: dep_rows[no] for no in unit if no in dep_rows}
                    u_case = {no: case_rows[no] for no in unit if no in case_rows}
                    self.units.append(
                        (
                            canticle,
                            number,
                            unit,
                            unit_texts,
                            rows_by_line,
                            u_morph,
                            u_np,
                            u_dep,
                            u_case,
                        )
                    )


def run_census(corpus: CachedCorpus) -> list[dict[str, object]]:
    RULES.reset_disabled()
    RULES.reset_hits()

    baseline_violations = 0
    for canticle, number, unit, unit_texts, rows_by_line, morph_rows, np_rows, dep_rows, case_rows in corpus.units:
        RULES.set_context(canticle, number)
        v = skel.validate_unit(
            unit,
            unit_texts,
            rows_by_line,
            morph_rows=morph_rows,
            np_rows=np_rows,
            dep_rows=dep_rows,
            case_rows=case_rows,
        )
        baseline_violations += len(v)
    RULES.clear_context()

    if baseline_violations != 0:
        print(
            f"WARNING: Baseline corpus has {baseline_violations} violations! Expected 0.",
            file=sys.stderr,
        )

    all_rules = RULES.all_rules()
    firing_counts = {r.id: RULES.hit_count(r.id) for r in all_rules}
    rule_samples = {r.id: RULES.samples(r.id) for r in all_rules}

    results: list[dict[str, object]] = []
    for rule in all_rules:
        RULES.reset_disabled()
        RULES.disable(rule.id)

        violations_on_removal = 0
        for _, _, unit, unit_texts, rows_by_line, morph_rows, np_rows, dep_rows, case_rows in corpus.units:
            v = skel.validate_unit(
                unit,
                unit_texts,
                rows_by_line,
                morph_rows=morph_rows,
                np_rows=np_rows,
                dep_rows=dep_rows,
                case_rows=case_rows,
            )
            violations_on_removal += len(v)

        hits = firing_counts.get(rule.id, 0)
        role_type = (
            "integrity_gate"
            if rule.kind in ("integrity", "membership", "dual_role") and violations_on_removal == 0
            else ("active" if hits > 0 else "dormant")
        )
        results.append(
            {
                "id": rule.id,
                "name": rule.name,
                "ja_name": rule.ja_name,
                "kind": rule.kind,
                "branch": rule.branch,
                "ud_formulation": rule.ud_formulation,
                "hits": hits,
                "removal_violations": violations_on_removal,
                "status": role_type,
                "description": rule.description,
                "ja_description": rule.ja_description,
                "samples": rule_samples.get(rule.id, []),
            }
        )

    RULES.reset_disabled()
    RULES.reset_hits()
    return results


def print_markdown_table(results: list[dict[str, object]]) -> None:
    print("\n# Layer 5 Canonical Rule Census Report\n")
    print(f"Total Registered Rules: {len(results)}\n")
    print("| Rule ID | Name | Kind | Branch | Firing Count | Removal Violations | Sample | Description |")
    print("| :--- | :--- | :--- | :--- | ---: | ---: | :--- | :--- |")
    for r in results:
        samples = r["samples"]
        sample_str = f"{samples[0][0]} {samples[0][1]}:{samples[0][2]}.{samples[0][3]}" if samples else "-"
        print(
            f"| `{r['id']}` | `{r['name']}` | `{r['kind']}` | {r['branch']} | {r['hits']} | {r['removal_violations']} | `{sample_str}` | {r['description']} |"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Layer 5 Canonical Rule Census Tool")
    parser.add_argument("--markdown", action="store_true", help="Print output as Markdown table")
    parser.parse_args()

    t0 = time.perf_counter()
    print("Caching all 100 cantos into memory...", file=sys.stderr)
    corpus = CachedCorpus()
    corpus.load()
    print(f"Loaded {len(corpus.units)} parse units in {time.perf_counter() - t0:.2f}s.", file=sys.stderr)

    t1 = time.perf_counter()
    print("Executing rule census...", file=sys.stderr)
    results = run_census(corpus)
    print(f"Census completed in {time.perf_counter() - t1:.2f}s.", file=sys.stderr)

    print_markdown_table(results)


if __name__ == "__main__":
    main()

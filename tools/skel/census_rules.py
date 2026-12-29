#!/usr/bin/env python3
"""Measure skeleton rule events and validation results on accepted annotations."""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from dataclasses import dataclass

from dante_corpus import api, dep, skel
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
                dict[tuple[int, int], tuple[str, ...]],
            ]
        ] = []

    def load(self) -> None:
        for canticle in CANTICHE:
            for number in api.cantos(canticle):
                canto = api.canto(canticle, number)
                data = canto.skel_rows()
                morph_rows, np_rows = canto.morph(), canto.np_rows()
                dep_rows, case_rows = canto.dep(), canto.case()
                subjects = skel.coref_subjects(canto.coref())
                lines = canto.lines()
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
                            subjects,
                        )
                    )


@dataclass
class Census:
    cantos: int
    units: int
    violations: Counter[str]
    results: list[dict[str, object]]

    def summary(self, lang: str = "en") -> str:
        enabled = sum(bool(r["enabled"]) for r in self.results)
        observed = sum(bool(r["hits"]) for r in self.results)
        kinds = ", ".join(f"{k}={n}" for k, n in sorted(self.violations.items()))
        detail = f" ({kinds})" if kinds else ""
        if lang == "ja":
            return (
                f"{self.cantos}歌、{self.units:,}解析単位、検証違反{self.violations.total()}件{detail}。"
                f"登録{len(self.results)}規則、有効{enabled}規則、発火を記録した規則は{observed}件、"
                f"有効で発火の記録がない規則は{enabled - observed}件。"
            )
        return (
            f"{self.cantos} cantos, {self.units} units, validation violations={self.violations.total()}{detail}. "
            f"{len(self.results)} registered, {enabled} enabled, {observed} observed, "
            f"{enabled - observed} enabled without recorded hits."
        )


def run_census(corpus: CachedCorpus) -> Census:
    """Measure the full registry, isolating each removal from the baseline."""
    disabled = [r.id for r in RULES.all_rules() if not RULES.is_enabled(r.id)]
    RULES.reset_disabled()
    RULES.reset_hits()
    try:
        return _measure(corpus)
    finally:
        RULES.clear_context()
        RULES.reset_disabled()
        RULES.reset_hits()
        for rid in disabled:
            RULES.disable(rid)


def _measure(corpus: CachedCorpus) -> Census:
    baseline: Counter[str] = Counter()
    for canticle, number, unit, unit_texts, rows_by_line, morph_rows, np_rows, dep_rows, case_rows, subjects in corpus.units:
        RULES.set_context(canticle, number)
        v = skel.validate_unit(
            unit,
            unit_texts,
            rows_by_line,
            morph_rows=morph_rows,
            np_rows=np_rows,
            dep_rows=dep_rows,
            case_rows=case_rows,
            coref_subjects=subjects,
        )
        baseline.update(issue.kind for issue in v)
    RULES.clear_context()

    all_rules = RULES.all_rules()
    enabled = {r.id: RULES.is_enabled(r.id) for r in all_rules}
    firing_counts = {r.id: RULES.hit_count(r.id) for r in all_rules}
    rule_samples = {r.id: RULES.samples(r.id) for r in all_rules}

    results: list[dict[str, object]] = []
    for rule in all_rules:
        RULES.reset_disabled()
        RULES.disable(rule.id)

        violations_on_removal = 0
        for _, _, unit, unit_texts, rows_by_line, morph_rows, np_rows, dep_rows, case_rows, subjects in corpus.units:
            v = skel.validate_unit(
                unit,
                unit_texts,
                rows_by_line,
                morph_rows=morph_rows,
                np_rows=np_rows,
                dep_rows=dep_rows,
                case_rows=case_rows,
                coref_subjects=subjects,
            )
            violations_on_removal += len(v)

        hits = firing_counts.get(rule.id, 0)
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
                "enabled": enabled[rule.id],
                "removal_delta": violations_on_removal - baseline.total(),
                "description": rule.description,
                "ja_description": rule.ja_description,
                "samples": rule_samples.get(rule.id, []),
            }
        )

    return Census(len({(u[0], u[1]) for u in corpus.units}), len(corpus.units), baseline, results)


def print_markdown_table(results: list[dict[str, object]]) -> None:
    print("\n# Predicate Rule Census Report\n")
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
    parser = argparse.ArgumentParser(description="Predicate Rule Census Tool")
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

    print(results.summary())
    print_markdown_table(results.results)


if __name__ == "__main__":
    main()

# Verifying the annotation guides

Run these offline checks from the repository root before moving the
guides or after changing the accepted readings.

```sh
uv run dante-corpus check
uv run tools/skel/generate_rules_doc.py --check
uv run pytest -q
```

The first command checks the integrated annotations in all 100 cantos.
The second validates the skeleton and measures each rule with a separate
removal pass. It renders both specifications in memory and compares the
UTF-8 bytes with the published files. It fails on validation violations
and on missing or stale output. It leaves both files untouched.
The third command includes the regression checks below.

| Evidence | What the test checks |
| --- | --- |
| [Local links](../tests/test_docs_links.py) | Relative paths across the repository and plain heading anchors in the knowledge guides |
| [Inventory](../tests/test_knowledge_inventory.py) | Coverage of six histories, related tests, registry IDs, entity review totals and the audit table against the English catalog |
| [Annotation guide](../tests/test_annotation_guide.py) | Vocabularies, worked tokens, nested spans, arguments and mention boundaries |
| [Pitfalls](../tests/test_pitfalls.py) | One case per inventory passage, stable identifiers, scope, history links, exact verse, token addresses, focal lemmas, dependency edges, case slots and selected argument and entity decisions |
| [Bilingual specifications](../tests/test_skel_census.py) | Both introductions, conditions, descriptions, counts, examples, synthetic D12 behavior and detection of stale output |
| [Canonical skeleton](../tests/test_skel_canonical.py) | Source quotations, rule references and corpus-wide validation |

For a focused documentation pass run the following command.

```sh
uv run pytest -q tests/test_docs_links.py tests/test_knowledge_inventory.py \
    tests/test_annotation_guide.py tests/test_pitfalls.py \
    tests/test_skel_census.py tests/test_skel_canonical.py
```

## Investigating a failure

1. Check the cited verse in the source and read its complete dependency
   unit. Compare the accepted token record with the proposed interpretation.
   The [case index](pitfalls/README.md) distinguishes local judgments
   from more general conventions.
2. For a changed reading, review the related spans, arguments and entity
   references before revising the example and its expected values. Keep
   the original case ID and correction history. A passing check establishes
   consistency with the stored analysis, not philological certainty.
3. For catalog drift, review changes to the registry, introductions,
   generator and census. Run `uv run tools/skel/generate_rules_doc.py` to update
   both files once the cause is understood. Inspect the diff and reconcile
   any affected [audit figures](SKELETON_AUDIT.md).
4. Repeat the checks. Keep external URL availability, historical claims
   and judgments about translation quality separate from offline validation.

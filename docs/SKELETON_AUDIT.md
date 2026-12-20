# Stage 8.2 — Skeleton rule audit

The [English catalog](rules/RULES.md) reports the measured baseline for
100 cantos and 3,477 parse units. All 29 registered IDs were enabled.
28 recorded at least one event. Validation returned no violations.

Run `uv run tools/skel/census_rules.py --markdown` from the repository root to
repeat the baseline and one additional pass per rule. The census validates
accepted skeleton rows against the current annotation views. It counts
violations by kind because the validator returns no severity field.
The CLI reports absolute totals with each rule disabled. The catalog
reports those totals minus the baseline, which can be negative when
disabling a check hides an existing error.

## Coverage

| IDs | Implementation | Registered | Observed |
| --- | --- | ---: | ---: |
| D1–D16 | [Predicate and argument derivation](../dante_corpus/skel/derive.py) | 16 | 15 |
| S1–S4 | [Subject decisions](../dante_corpus/skel/rules.py) and control matching in derive.py | 4 | 4 |
| N1–N4 | Span matching and preposition handling in derive.py | 4 | 4 |
| V1–V5 | [Validation](../dante_corpus/skel/validate.py) and the V4 exception in rules.py | 5 | 5 |

The [registry](../dante_corpus/skel/registry.py) defines the IDs. The
[generator](../tools/skel/generate_rules_doc.py) checks that its section lists
cover the census exactly once. A hit counts a recorded event during
validation. One position can contribute multiple events. A zero change
in violations does not establish that two derived outputs are identical.

## Findings

- D12 received no hits. It can switch an object between direct and
  indirect when a single case slot contradicts the dependency label.
  Keep this branch under [synthetic regression coverage](../tests/test_skel_census.py).
- D13 (1,109 hits) and N4 (1,410) produced zero additional violations
  when disabled. The measurement concerns acceptance by the validator.
- N3 (158 hits) records a fixed child of a case marker. The caller ignores
  the return value of `rule_active`. Disabling N3 suppresses the event
  while the ordinary preposition path continues to select the head lemma.
  Describe this as instrumentation in the next specification.
- V1, V2, V3 and V5 check accepted rows. Disabling each yielded zero
  violations. V4 licenses a dual role and disabling it yielded three.
- D4 and D7 need a joint explanation in stage 8.3. D7 maps a target
  outside the predicate set from `xcomp` to `attr` or from `ccomp` to
  `obj`. See the [inventory](INVENTORY.md) for contrasting examples.

Stage 8.3 synchronized the [English](rules/RULES.md) and
[Japanese](rules/RULES-ja.md) specifications. Run
`uv run tools/skel/generate_rules_doc.py` to generate both from a single census.

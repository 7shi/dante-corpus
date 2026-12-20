#!/usr/bin/env python3
"""Census of phrase-bracket anomalies over all 100 cantos (ARCHITECTURE.md, Phrase bracketing).

Phrase bracketing (`dante_corpus/phrase.py`) uses the accepted dependencies, so where the brackets split or
cross for no reason the word order explains, the dependency tree is the suspect. This census
counts the splits and sorts out the classes that point at annotation errors from those that are
the poem's own word order. It is a report, not a gate: reviewed changes belong in the canto snapshot. Historical patterns
15–21 in `docs/history/dep/CORRECTIONS.md` trace the corresponding checks in `dep.py`.

Classes:

- `cut-cc`, `cut-case`: a coordinator or preposition separated from its head by material outside
  the head's subtree (a leaf `advmod` between them is tolerated). The UD shape keeps them next to
  their own conjunct or nominal, so a cut usually means the head is wrong.
- `quote-cross`: a split constituent whose pieces lie in different quote contexts (two sibling
  quotes around an inquit count as one context). Mostly a quoted speech governed by a verb of
  saying outside it.
- `overlapping-gaps`: lines where two distinct gaps are open at once. A gap that only passes an
  outer constituent's displacement down to a constituent inside it is not a second gap: when Q
  lies inside P and Q's gap is P's gap plus material of P itself (*di quest' anime stanche* fronted
  out of *farne posare una*), Q's gap is dropped. Mostly hyperbaton.

Usage: uv run tools/dep/bracket_census.py [--examples N]
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict

from dante_corpus import canticles, canto, cantos, has_alpha, tokenize


def _quote_paths(c) -> dict[tuple[int, int], tuple[str, ...]]:
    """(line, token) -> the ids of the quotes containing it, outermost first."""
    spans = []

    def walk(qs, depth):
        for q in qs:
            spans.append((depth, q))
            walk(q.children, depth + 1)

    walk(c.quotes(), 0)
    out = {}
    for line in c.lines():
        off = ti = 0
        for tok in tokenize(line.text):
            if has_alpha(tok):
                ti += 1
                hits = sorted((d, q.quote_id) for d, q in spans
                              if (q.start_line, q.start_col) <= (line.no, off) <= (q.end_line, q.end_col))
                out[(line.no, ti)] = tuple(i for _, i in hits)
            off += len(tok)
    return out


def census(examples: int) -> None:
    tot: Counter[str] = Counter()
    by_kind: Counter[str] = Counter()
    ex: dict[str, list[str]] = defaultdict(list)
    for cn in canticles():
        for n in cantos(cn):
            c = canto(cn, n)
            rows = {(r.line, r.token): r for rs in c.dep().values() for r in rs}
            kids = defaultdict(list)
            for p, r in rows.items():
                if r.head_line:
                    kids[(r.head_line, r.head_token)].append(p)
            seq = sorted(rows)
            order = {p: i for i, p in enumerate(seq)}
            quotes = _quote_paths(c)
            ref = f"{cn} {n}"

            def subtree(h):
                out, stack = set(), [h]
                while stack:
                    x = stack.pop()
                    out.add(x)
                    stack.extend(kids.get(x, ()))
                return out

            gaps: dict[tuple[int, int], set[int]] = {}
            for ph in c.phrases():
                tot["constituents"] += 1
                if not ph.discontinuous:
                    continue
                tot["discontinuous"] += 1
                by_kind[f"{ph.kind}:{ph.deprel}"] += 1
                toks = {order[t] for t in ph.tokens}
                for (_, b1), (a2, _) in zip(ph.pieces, ph.pieces[1:]):
                    gaps.setdefault((order[b1], order[a2]), toks)
                for (_, b1), (a2, _) in zip(ph.pieces, ph.pieces[1:]):
                    qa, qb = quotes.get(b1, ()), quotes.get(a2, ())
                    if not (len(qa) == len(qb) and qa[:-1] == qb[:-1]):
                        tot["quote-cross"] += 1
                        words = " ".join(rows[t].word for t in ph.tokens)
                        ex["quote-cross"].append(f"{ref}:{ph.head[0]} {ph.deprel}: {words}")
                        break

            def inside(g):
                return set(range(g[0] + 1, g[1]))

            own = [g for g, qt in gaps.items()
                   if not any(qt < pt and inside(h) <= inside(g) and inside(g) - inside(h) <= pt
                              for h, pt in gaps.items() if h != g)]
            depth: Counter[int] = Counter()
            for a, b in own:
                for i in range(a, b):
                    depth[i] += 1
            deep_lines = sorted({seq[i][0] for i, d in depth.items() if d >= 2})
            tot["overlapping-gaps"] += len(deep_lines)
            ex["overlapping-gaps"].extend(f"{ref}:{no}" for no in deep_lines)

            for p, r in rows.items():
                if r.deprel not in ("cc", "case") or not r.head_line:
                    continue
                h = (r.head_line, r.head_token)
                a, b = sorted((order[p], order[h]))
                sub = subtree(h)
                out = [seq[i] for i in range(a + 1, b) if seq[i] not in sub
                       and not (rows[seq[i]].deprel == "advmod" and not kids.get(seq[i]))]
                if out:
                    k = f"cut-{r.deprel}"
                    tot[k] += 1
                    ex[k].append(f"{ref}:{p[0]} {r.word} -> {rows[h].word} over "
                                 f"[{' '.join(rows[x].word for x in out)}]")

    print("| Class | Count |\n| :--- | ---: |")
    for k in ("constituents", "discontinuous", "cut-cc", "cut-case", "quote-cross",
              "overlapping-gaps"):
        print(f"| {k} | {tot[k]} |")
    print("\nDiscontinuous constituents by kind (top 10):")
    for k, v in by_kind.most_common(10):
        print(f"  {v:5} {k}")
    for k in ("cut-cc", "cut-case", "quote-cross", "overlapping-gaps"):
        if examples and ex[k]:
            print(f"\n{k}:")
            for e in ex[k][:examples]:
                print(f"  {e}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--examples", type=int, default=10, help="examples per class (0: none)")
    census(parser.parse_args().examples)


if __name__ == "__main__":
    main()

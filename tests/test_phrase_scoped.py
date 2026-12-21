"""Parse-unit ranges and unit-scoped phrase bracketing."""

import pytest

from dante_corpus import canto, cantos

CANTICLES = ["inferno", "purgatorio", "paradiso"]


@pytest.mark.parametrize("canticle", CANTICLES)
def test_units_partition_every_canto_and_scoping_changes_nothing_inside(canticle):
    for number in cantos(canticle):
        c = canto(canticle, number)
        ranges = c.unit_ranges()
        assert [n for a, b in ranges for n in range(a, b + 1)] == [ln.no for ln in c.lines()]
        full = c.bracketed()
        joined = []
        for a, b in ranges:
            text = c.bracketed(a, b)
            assert text == {n: full[n] for n in range(a, b + 1)}, (canticle, number, a)
            whole = "".join(text.values())
            assert whole.count("(") == whole.count(")")
            # The first label opened in a unit is always {0}.
            assert "{" not in whole or whole[whole.index("{"):].startswith("{0}")
            joined.extend(c.phrases(a, b))
        assert tuple(joined) == c.phrases()


def test_enclosing_unit_range_widens_to_whole_units():
    c = canto("inferno", 1)
    first, second = c.unit_ranges()[:2]
    assert c.enclosing_unit_range(first[1], first[1]) == first
    assert c.enclosing_unit_range(first[1], second[0]) == (first[0], second[1])
    assert c.enclosing_unit_range(1, len(c.lines())) == (1, len(c.lines()))


def test_a_range_inside_a_unit_returns_the_whole_unit():
    c = canto("inferno", 1)
    # Verse 20 alone would start with the pending label {1} of verse 19.
    assert c.bracketed()[20].startswith("({1} ")
    first, last = c.enclosing_unit_range(20, 20)
    assert first < 20
    text = c.bracketed(20, 20)
    assert list(text) == list(range(first, last + 1))
    assert all(first <= p[0] <= last for ph in c.phrases(20, 20) for p in ph.tokens)


@pytest.mark.parametrize("bounds", [(0, 3), (5, 4), (1, 999)])
def test_invalid_ranges_are_rejected(bounds):
    c = canto("inferno", 1)
    for call in (c.enclosing_unit_range, c.phrases, c.bracketed):
        with pytest.raises(ValueError, match="invalid line range"):
            call(*bounds)

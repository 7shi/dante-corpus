"""Serve-time phrase bracketing (`dante_corpus/phrase.py`)."""

import re

import pytest

from dante_corpus import canticles, canto, cantos
from dante_corpus.cli import main


def test_inferno_1_opening():
    text = canto("inferno", 1).bracketed()
    assert text[1] == "(Nel mezzo (del cammin (di nostra vita)))"
    assert text[2] == "(mi) (ritrovai) (per una selva oscura),"
    assert text[3] == "(ché (la diritta via) (era smarrita))."


def test_discontinuous_local_labels():
    text = canto("inferno", 1).bracketed()
    # fui … giunto: one verbal constituent split by the obl.
    assert text[13] == "Ma (poi) (ch'(i') (fui {0}) (al piè (d'un colle)) ({0} giunto),"
    # Overlapping gaps take the next free label; it falls back to 0 afterwards.
    assert text[19] == "(Allor) (fu {0}) (la paura {1}) (un poco) ({0} queta),"
    assert text[20].startswith("({1} ((che) ")


def test_phrase_pieces_cover_tokens():
    for ph in canto("inferno", 1).phrases():
        covered = [p for p in ph.tokens if any(a <= p <= b for a, b in ph.pieces)]
        assert covered == list(ph.tokens)
        assert ph.discontinuous == (len(ph.pieces) > 1)


_LABEL_CLOSE = re.compile(r" \{(\d+)\}\)")
_LABEL_OPEN = re.compile(r"\(\{(\d+)\} ")


def _check_canto(canticle: str, number: int) -> None:
    c = canto(canticle, number)
    text = c.bracketed()
    depth = 0
    held: set[int] = set()
    for line in c.lines():
        s = text[line.no]
        # Removing brackets and labels restores the line.
        plain = _LABEL_OPEN.sub("(", _LABEL_CLOSE.sub(")", s)).replace("(", "").replace(")", "")
        assert plain == line.text.translate(str.maketrans("()", "[]")), (
            canticle, number, line.no)
        for m in re.finditer(r"\(\{(\d+)\} | \{(\d+)\}\)|\(|\)", s):
            if m.group(1) is not None:
                n = int(m.group(1))
                assert n in held, (canticle, number, line.no, s)
                held.discard(n)
                depth += 1
            elif m.group(2) is not None:
                n = int(m.group(2))
                assert n not in held and all(k in held for k in range(n)), (
                    canticle, number, line.no, s)
                held.add(n)
                depth -= 1
            else:
                depth += 1 if m.group(0) == "(" else -1
            assert depth >= 0, (canticle, number, line.no, s)
    assert depth == 0 and not held, (canticle, number)


@pytest.mark.parametrize("canticle", ["inferno", "purgatorio", "paradiso"])
def test_corpus_brackets_balance(canticle):
    assert canticle in canticles()
    for number in cantos(canticle):
        _check_canto(canticle, number)


def test_source_parentheses_shown_as_square_brackets():
    assert canto("purgatorio", 14).bracketed()[108].startswith("[")


def test_cli_text_phrase(capsys, monkeypatch):
    monkeypatch.setattr("sys.argv", ["dante-corpus", "text", "phrase", "inferno", "1:1-3"])
    assert main() == 0
    out = capsys.readouterr().out
    assert out.splitlines()[0] == "1: (Nel mezzo (del cammin (di nostra vita)))"

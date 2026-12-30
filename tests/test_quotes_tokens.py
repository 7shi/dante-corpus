"""Token offsets, quote geometry in token coordinates and syntactic quote frames."""

import pytest

from dante_corpus import api, canto, cantos, entity, np, walk_quotes
from dante_corpus.quotes import EllipticalSpeaker, VerbalInquit

CANTICLES = ["inferno", "purgatorio", "paradiso"]


def frames(canticle, number):
    c = canto(canticle, number)
    return {q.quote_id: c.quote_frame(q) for q, _ in walk_quotes(c.quotes())}


def test_token_spans_are_the_columns_of_the_tokens():
    line = canto("inferno", 1).line(65)
    assert line.token_spans[0] == ("Miserere", 1, 9)
    assert tuple(t for t, _, _ in line.token_spans) == line.tokens


@pytest.mark.parametrize("canticle", CANTICLES)
def test_geometry_over_the_corpus(canticle):
    for number in cantos(canticle):
        c = canto(canticle, number)
        for line in c.lines():
            assert all(line.text[a:b] == t for t, a, b in line.token_spans)
            assert list(line.token_spans) == np.token_spans(line.text)
            assert list(line.token_spans) == entity.alpha_token_offsets(line.text)
        innermost = {}
        for q, depth in walk_quotes(c.quotes()):
            tokens = c.quote_tokens(q)
            assert tokens and tokens == tuple(sorted(tokens))
            assert {p[0] for p in tokens} <= set(range(q.start_line, q.end_line + 1))
            own = set(c.quote_tokens(q, own=True))
            nested = [set(c.quote_tokens(child)) for child in q.children]
            assert all(n < set(tokens) for n in nested)
            assert own.isdisjoint(set().union(*nested)) and own.union(*nested) == set(tokens)
            innermost.update(dict.fromkeys(tokens, q))  # parents precede children
        for line in c.lines():
            for i in range(1, len(line.tokens) + 1):
                assert c.enclosing_quote((line.no, i)) is innermost.get((line.no, i))


@pytest.mark.parametrize("canticle", CANTICLES)
def test_frames_over_the_corpus(canticle):
    for number in cantos(canticle):
        c = canto(canticle, number)
        length = {ln.no: len(ln.tokens) for ln in c.lines()}
        spans = [q for q, _ in walk_quotes(c.quotes())]
        parents = {id(child): q for q in spans for child in q.children}
        for q in spans:
            f = c.quote_frame(q)
            inside, own = set(c.quote_tokens(q)), set(c.quote_tokens(q, own=True))
            assert {*f.vocatives, *f.first_person, *f.second_person} <= own
            speakers = [s.speaker for s in f.elliptical_speakers]
            heads = [v.predicate for v in f.verbal_inquits] + speakers
            assert len(heads) == len(set(heads))
            for pos in heads:
                assert pos not in inside
                assert c.enclosing_quote(pos) == parents.get(id(q)), (canticle, q.quote_id, pos)
            for x in (*f.verbal_inquits, *f.elliptical_speakers):
                for line, token in (*x.addressees, *getattr(x, "subjects", ())):
                    assert (line, token) == (0, 0) or 1 <= token <= length[line]


def test_single_line_speech_separates_the_reporting_clause():
    c = canto("inferno", 1)
    quote = c.enclosing_quote((65, 1))
    assert quote.quote_id == "1:65"
    assert c.quote_tokens(quote) == ((65, 1), (65, 2), (65, 3))
    assert c.enclosing_quote((65, 4)) is None
    with pytest.raises(ValueError):
        c.enclosing_quote((65, 99))


def test_nested_quotes():
    c = canto("inferno", 2)
    depth = {q.quote_id: d for q, d in walk_quotes(c.quotes())}
    outer = next(q for q in c.quotes() if any(ch.quote_id == "2:58" for ch in q.children))
    assert (depth[outer.quote_id], depth["2:58"]) == (0, 1)
    assert c.enclosing_quote((58, 1)).quote_id == "2:58"
    assert (58, 1) in c.quote_tokens(outer)
    assert (58, 1) not in c.quote_tokens(outer, own=True)
    # Beatrice reports Mary and Lucia between dashes, which are parentheses elsewhere.
    assert depth["2:98"] == depth["2:103"] == depth["2:87"] + 1
    assert c.enclosing_quote((99, 8)).quote_id == "2:98" and c.enclosing_quote((108, 9)).quote_id == "2:103"
    assert {q.marker for q, _ in walk_quotes(canto("inferno", 21).quotes())} <= {"«»", "‘’", "“”"}


def test_verbal_inquits():
    f = frames("inferno", 1)
    lui = (65, 6)
    assert f["1:65"].verbal_inquits == (VerbalInquit((65, 4), ((0, 0),), (lui,)),)
    # A clitic addressee is cited at the verb it is fused into.
    assert f["1:67"].verbal_inquits == (VerbalInquit((67, 1), ((0, 0),), ((67, 1),)),)
    # The resumed half of an interrupted speech attaches to the first half.
    assert [v.predicate for v in f["1:91"].verbal_inquits] == [(92, 1)]
    assert f["1:93"].verbal_inquits == () == f["1:93"].elliptical_speakers


@pytest.mark.parametrize("canticle, number, quote, speaker, addressees", [
    ("inferno", 1, "1:130", (130, 2), ((130, 4),)),
    ("inferno", 3, "3:34", (34, 2), ((34, 4),)),
    ("inferno", 3, "3:94", (94, 3), ((94, 4),)),      # E 'l duca lui:
    ("inferno", 33, "33:106", (106, 2), ((106, 4),)),  # speaker hangs on the quoted verb
    ("purgatorio", 23, "23:14", (14, 4), ()),
    ("paradiso", 24, "24:91", (91, 5), ()),            # not the earlier verb `uscì`
])
def test_elliptical_speakers(canticle, number, quote, speaker, addressees):
    f = frames(canticle, number)[quote]
    assert f.elliptical_speakers == (EllipticalSpeaker(speaker, addressees),)
    assert f.verbal_inquits == ()


def test_vocatives_and_persons():
    f = frames("inferno", 1)["1:130"]
    c = canto("inferno", 1)
    word = {p: c.line(p[0]).tokens[p[1] - 1] for p in (*f.vocatives, *f.first_person, *f.second_person)}
    assert [word[p] for p in f.vocatives] == ["Poeta"]
    assert (130, 7) in f.second_person and (130, 6) in f.first_person
    # `Rispuosemi` is a third-person verb outside the speech it introduces.
    assert (67, 1) not in frames("inferno", 1)["1:67"].first_person


def test_a_frame_serializes():
    data = frames("inferno", 1)["1:65"].to_dict()
    assert data["verbal_inquits"] == [
        {"predicate": [65, 4], "subjects": [[0, 0]], "addressees": [[65, 6]]}]


def test_quote_span_stays_importable_from_api():
    from dante_corpus import QuoteSpan, quotes
    assert api.QuoteSpan is QuoteSpan is quotes.QuoteSpan

"""A subject given by the coreference where the tree would pass on that of the verb before."""
from __future__ import annotations

from dataclasses import replace

import dante_corpus as dc
from dante_corpus.editing import EditSession


def leave_out(model, line, token, target):
    for x in model.unit(line).lines:
        if x.source.no == line:
            x.predicates[:] = [replace(r, arg_line=0, arg_token=0) if r.token == token and r.role == "subj" else r
                               for r in x.predicates]
    model.set_coref(f"{line}.{token}:subj", target)


def subject(canto, line, token):
    predicate = next(t for t in canto.skel() if (t.line, t.token) == (line, token))
    return str(next(who for arg, who in canto.arguments(predicate) if arg.role == "subj"))


def test_the_coreference_replaces_an_inherited_subject():
    canto = dc.canto("purgatorio", 25)                  # l'uno e l'altro s'accoglie ... e poi avviva
    assert subject(canto, 46, 3) == "«Sangue perfetto» (37) + «altrui sangue» (45)"
    assert subject(canto, 49, 4) == subject(canto, 50, 5) == "«Sangue perfetto» (37)"
    assert subject(dc.canto("paradiso", 24), 75, 5) == "«sola credenza» (73)"


def test_the_inherited_subject_itself_stays_in_the_skeleton():
    session = EditSession("purgatorio", 25)
    leave_out(session.model, 50, 5, "46.5")             # the subject of the verb before
    assert any("missing_arg: 50.5 subj" in v for v in session.preview().violations)


def test_one_of_the_travellers():
    canto = dc.canto("purgatorio", 26)                  # uno innanzi altro
    one, other = canto.referent("1.7"), canto.referent("1.9")
    assert str(one) == str(other) == "one of Dante and his company"
    assert one.figures != other.figures

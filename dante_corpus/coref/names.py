"""Comparing the names that answers give with each other and with those of the corpus."""
from __future__ import annotations

import re
import unicodedata
from typing import Iterable

_APOSTROPHES = re.compile("[’‘ʼ´`]")
_ARTICLE_KEY = re.compile(r"^(?:il|lo|la|i|gli|le|un|una)\s+")
ARTICLE = re.compile(r"^(?:(?:il|lo|la|i|gli|le)\s+|l['’]\s*)", re.I)


def fold_key(name: str) -> str:
    """A key for comparison only: no case, no leading article, no diaeresis (*Taïde*), *san* for
    *santo*, one kind of apostrophe and space."""
    text = unicodedata.normalize("NFD", name).replace("\u0308", "")
    text = _APOSTROPHES.sub("'", unicodedata.normalize("NFC", text))
    text = re.sub(r"\s+", " ", text).strip().casefold()
    text = re.sub(r"^(?:l'|'l)\s*", "", text)
    return re.sub(r"^santo\s+", "san ", _ARTICLE_KEY.sub("", text).strip())


def name_parts(name: str) -> list[str]:
    return [p for p in re.split(r"\s*,\s*|\s+ed?\s+", name.strip()) if p]


def _same_part(a: str, b: str) -> bool:
    """`Paolo` and `Paolo Malatesta`; a description must be the same word for word."""
    if fold_key(a) == fold_key(b):
        return True
    x, y = sorted((a.split(), b.split()), key=len)
    return x[0][:1].isupper() and [fold_key(w) for w in x] == [fold_key(w) for w in y[:len(x)]]


def same_name(name: str, known: Iterable[str], persons: Iterable[str] = ()) -> str:
    """The known name that `name` is another form of, else `name`.

    Two or more people may come in another order or with shorter names. A single name may be
    shorter or longer only for one of `persons`. If two known names fit, neither is taken."""
    known, persons = list(dict.fromkeys(known)), set(persons)
    if same := next((k for k in known if fold_key(k) == fold_key(name)), None):
        return same
    parts, fits = name_parts(name), []
    for k in known:
        others = name_parts(k)
        if len(parts) != len(others) or len(parts) == 1 and k not in persons:
            continue
        for p in parts:
            found = [o for o in others if _same_part(p, o)]
            if len(found) != 1:
                break
            others.remove(found[0])
        else:
            fits.append(k)
    return fits[0] if len(fits) == 1 else name

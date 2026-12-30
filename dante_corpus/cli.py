import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from . import conjugation, declension, api
from ._transaction import Conflict
from . import case as _case
from . import dep as _dep
from . import glossary as _glossary
from . import quotes as _quotes
from . import skel as _skel
from .entity import ENTITY_CATEGORIES
from .lookup import Glossary


def _line_rows(lines: tuple[api.Line, ...]) -> str:
    return "\n".join(f"{line.no}: {line.text}" for line in lines)


def _token_rows(lines: tuple[api.Line, ...]) -> str:
    return "\n".join(f"{line.no}: {' | '.join(line.tokens)}" for line in lines)


def _morph_rows(
    selected: list[tuple[api.Line, tuple[api.MorphRow, ...]]],
    glosses: dict[tuple[int, int], api.Token] | None = None,
) -> str:
    out: list[str] = []
    for line, rows in selected:
        out.append(f"{line.no}: {line.text}")
        for i, row in enumerate(rows, 1):
            feats = " ".join(f for f in (row.gender, row.number, row.person, row.tense, row.mood) if f)
            cells = [row.word, row.lemma, row.pos, feats, row.note]
            out.append("    " + "  ".join(cell for cell in cells if cell))
            if glosses is not None:
                out.extend(f"        {text}" for text in _token_gloss_texts(glosses[line.no, i]))
    return "\n".join(out)


def _case_rows(selected: list[tuple[api.Line, tuple[api.CaseRow, ...]]]) -> str:
    out: list[str] = []
    for line, rows in selected:
        out.append(f"{line.no}: {line.text}")
        for row in rows:
            out.append(f"    {row.token}  {row.word}  {row.case}")
    return "\n".join(out)


def _np_rows(
    lines: tuple[api.Line, ...],
    spans: tuple[api.NPSpan, ...],
    dep_idx: dict[tuple[int, int], api.DepRow] | None = None,
) -> str:
    by_line: dict[int, list[api.NPSpan]] = {}
    for span in spans:
        by_line.setdefault(span.line, []).append(span)

    out: list[str] = []
    for line in lines:
        out.append(f"{line.no}: {line.text}")
        for span in by_line.get(line.no, []):
            _append_np(out, line, span, depth=1, dep_idx=dep_idx)
    return "\n".join(out)


def _append_np(
    out: list[str],
    line: api.Line,
    span: api.NPSpan,
    depth: int,
    dep_idx: dict[tuple[int, int], api.DepRow] | None = None,
) -> None:
    head_word = line.tokens[span.head - 1] if 1 <= span.head <= len(line.tokens) else ""
    role = _dep.np_role(span, dep_idx) if dep_idx is not None else ""
    role_suffix = f" role={role}" if role else ""
    out.append(f"{'    ' * depth}[{span.text}]  ({span.np_id}) head={head_word}{role_suffix}")
    for child in span.children:
        _append_np(out, line, child, depth + 1, dep_idx=dep_idx)


def _np_to_dict(
    span: api.NPSpan, dep_idx: dict[tuple[int, int], api.DepRow] | None
) -> dict[str, object]:
    data = span.to_dict()
    if dep_idx is not None:
        role = _dep.np_role(span, dep_idx)
        if role:
            data["role"] = role
    if span.children:
        data["children"] = [_np_to_dict(child, dep_idx) for child in span.children]
    return data


def _dep_rows(
    canto: api.Canto, lines: tuple[api.Line, ...], data: dict[int, tuple[api.DepRow, ...]]
) -> str:
    out: list[str] = []
    for line in lines:
        out.append(f"{line.no}: {line.text}")
        for row in data.get(line.no, ()):
            if row.deprel == "root":
                out.append(f"    {row.word:<10} {row.deprel}")
                continue
            head_word = _head_word(canto, row.head_line, row.head_token)
            out.append(
                f"    {row.word:<10} {row.deprel:<10} -> {head_word} "
                f"({row.head_line}.{row.head_token})"
            )
    return "\n".join(out)


def _head_word(canto: api.Canto, head_line: int, head_token: int) -> str:
    if not head_line or not head_token:
        return ""
    tokens = canto.line(head_line).tokens
    return tokens[head_token - 1] if 1 <= head_token <= len(tokens) else ""


def _dep_row_dict(canto: api.Canto, row: api.DepRow) -> dict[str, object]:
    data = row.to_dict()
    head_word = _head_word(canto, row.head_line, row.head_token)
    if head_word:
        data["head_word"] = head_word
    return data


def _entity_suffix(
    pos: tuple[int, int],
    entity_idx: dict[tuple[int, int], api.EntityMention] | None,
) -> str:
    mention = entity_idx.get(pos) if entity_idx is not None else None
    return f" -> {mention.canonical}" if mention is not None else ""


def _widest_np(
    pos: tuple[int, int],
    np_idx: dict[tuple[int, int], api.NPSpan] | dict[tuple[int, int], tuple[api.NPSpan, ...]] | None,
) -> api.NPSpan | None:
    if np_idx is None:
        return None
    entry = np_idx.get(pos)
    if entry is None or isinstance(entry, api.NPSpan):
        return entry
    return max(entry, key=lambda s: s.end - s.start) if entry else None


def _arg_repr(
    arg: api.SkelArg,
    np_idx: dict[tuple[int, int], api.NPSpan] | dict[tuple[int, int], tuple[api.NPSpan, ...]] | None,
    entity_idx: dict[tuple[int, int], api.EntityMention] | None = None,
    morph_idx: dict[tuple[int, int], api.MorphRow] | None = None,
    case_idx: dict[tuple[int, int], str] | None = None,
) -> str:
    if arg.line == 0 and arg.token == 0:
        return "∅"
    span = _skel.arg_np(arg, np_idx, morph_idx, case_idx) if np_idx is not None else None
    shown = f"[{span.text}] ({span.np_id})" if span is not None else f"{arg.line}.{arg.token}"
    return shown + _entity_suffix((arg.line, arg.token), entity_idx)


class _PropsView:
    """Serve-time propositional attributes of a canto's predicates (`skel.proposition`)."""

    def __init__(
        self,
        canto: api.Canto,
        dep_idx,
        children_idx,
        morph_idx,
        case_idx: dict[tuple[int, int], str] | None = None,
    ) -> None:
        self.dep_idx, self.children_idx, self.morph_idx = dep_idx, children_idx, morph_idx
        self.case_idx = case_idx if case_idx is not None else _case.case_index(canto.case())
        self.ids = {(t.line, t.token): t for t in canto.skel()}

    def of(self, t: api.SkelTuple):
        return _skel.proposition(t, self.dep_idx, self.children_idx, self.morph_idx, self.case_idx)

    def governor(self, gov: tuple[int, int]) -> api.SkelTuple | None:
        """The predicate citing `gov`: itself, or the copula a nominal head serves (`D3`)."""
        if gov in self.ids:
            return self.ids[gov]
        for k in self.children_idx.get(gov, ()):
            if k.deprel == "cop" and (k.line, k.token) in self.ids:
                return self.ids[(k.line, k.token)]
        return None

    def link_text(self, p) -> str:
        if not p.relation or p.governor is None:
            return ""
        g = self.governor(p.governor)
        if g is not None:
            shown = f"({g.skel_id}) {g.word}"
        else:
            row = self.dep_idx.get(p.governor)
            shown = f"{p.governor[0]}.{p.governor[1]}" + (f" {row.word}" if row is not None else "")
        marks = " ".join(m.word for m in p.markers)
        return f"{p.relation} -> {shown}" + (f" [{marks}]" if marks else "")


def _skel_rows(
    lines: tuple[api.Line, ...],
    tuples: tuple[api.SkelTuple, ...],
    np_idx: dict[tuple[int, int], api.NPSpan] | dict[tuple[int, int], tuple[api.NPSpan, ...]] | None,
    dep_idx: dict[tuple[int, int], api.DepRow] | None,
    morph_idx: dict[tuple[int, int], api.MorphRow] | None,
    children_idx: dict[tuple[int, int], list] | None,
    entity_idx: dict[tuple[int, int], api.EntityMention] | None = None,
    props: "_PropsView | None" = None,
    case_idx: dict[tuple[int, int], str] | None = None,
    figures: bool = False,
    canto: api.Canto | None = None,
) -> str:
    resolved_case_idx = case_idx if case_idx is not None else (props.case_idx if props is not None else None)
    by_line: dict[int, list[api.SkelTuple]] = {}
    for t in tuples:
        by_line.setdefault(t.line, []).append(t)

    out: list[str] = []
    for line in lines:
        out.append(f"{line.no}: {line.text}")
        for t in sorted(by_line.get(line.no, ()), key=lambda t: t.token):
            suffix = ""
            if dep_idx is not None:
                ante = _skel.antecedent(t, dep_idx)
                if ante is not None:
                    ante_span = _widest_np(ante, np_idx)
                    shown = f"[{ante_span.text}] ({ante_span.np_id})" if ante_span else f"{ante[0]}.{ante[1]}"
                    suffix = f" (antecedent {shown}{_entity_suffix(ante, entity_idx)})"
            out.append(f"    ({t.skel_id}) {t.word}{suffix}")
            if props is not None:
                p = props.of(t)
                if p.summary():
                    out.append(f"        {'props':<8} {p.summary()}")
                link = props.link_text(p)
                if link:
                    out.append(f"        {'link':<8} {link}")
            meant = canto.arguments(t) if figures else [(arg, None) for arg in t.args]
            for arg, referent in meant:
                shown = _arg_repr(arg, np_idx, entity_idx, morph_idx, resolved_case_idx)
                if children_idx is not None:
                    for c in _skel.arg_conjuncts(arg, children_idx, morph_idx, (t.line, t.token)):
                        shown += " + " + _arg_repr(
                            api.SkelArg(arg.role, *c), np_idx, entity_idx, morph_idx, resolved_case_idx
                        )
                if (arg.line, arg.token) == (0, 0) and morph_idx is not None and children_idx is not None:
                    feats = _skel.pro_drop_features(t, morph_idx, children_idx)
                    if feats:
                        shown = f"∅ ({feats})"
                out.append(f"        {arg.role:<8} {shown}" + (f" = {referent}" if referent else ""))
    return "\n".join(out)


def _conjunct_dict(
    pos: tuple[int, int],
    role: str,
    np_idx: dict[tuple[int, int], api.NPSpan] | dict[tuple[int, int], tuple[api.NPSpan, ...]] | None,
    entity_idx: dict[tuple[int, int], api.EntityMention] | None,
    morph_idx: dict[tuple[int, int], api.MorphRow] | None = None,
    case_idx: dict[tuple[int, int], str] | None = None,
) -> dict[str, object]:
    out: dict[str, object] = {"line": pos[0], "token": pos[1]}
    span = _skel.arg_np(api.SkelArg(role, *pos), np_idx, morph_idx, case_idx) if np_idx is not None else None
    if span is not None:
        out["np_id"] = span.np_id
    mention = entity_idx.get(pos) if entity_idx is not None else None
    if mention is not None:
        out["entity_id"] = mention.entity_id
        out["canonical"] = mention.canonical
    return out


def _skel_tuple_to_dict(
    t: api.SkelTuple,
    np_idx: dict[tuple[int, int], api.NPSpan] | dict[tuple[int, int], tuple[api.NPSpan, ...]] | None,
    dep_idx: dict[tuple[int, int], api.DepRow] | None,
    morph_idx: dict[tuple[int, int], api.MorphRow] | None,
    children_idx: dict[tuple[int, int], list] | None,
    entity_idx: dict[tuple[int, int], api.EntityMention] | None = None,
    props: "_PropsView | None" = None,
    case_idx: dict[tuple[int, int], str] | None = None,
) -> dict[str, object]:
    resolved_case_idx = case_idx if case_idx is not None else (props.case_idx if props is not None else None)
    data = t.to_dict()
    if props is not None:
        p = props.of(t)
        data["props"] = p.to_dict()
        if p.governor is not None:
            g = props.governor(p.governor)
            if g is not None:
                data["props"]["governor"]["id"] = g.skel_id
    if dep_idx is not None:
        ante = _skel.antecedent(t, dep_idx)
        if ante is not None:
            data["antecedent"] = {"line": ante[0], "token": ante[1]}
            mention = entity_idx.get(ante) if entity_idx is not None else None
            if mention is not None:
                data["antecedent"].update(entity_id=mention.entity_id, canonical=mention.canonical)
    for arg_data, arg in zip(data["args"], t.args):
        if children_idx is not None:
            conjuncts = _skel.arg_conjuncts(arg, children_idx, morph_idx, (t.line, t.token))
            if conjuncts:
                arg_data["conjuncts"] = [
                    _conjunct_dict(c, arg.role, np_idx, entity_idx, morph_idx, resolved_case_idx)
                    for c in conjuncts
                ]
        if np_idx is not None:
            span = _skel.arg_np(arg, np_idx, morph_idx, resolved_case_idx)
            if span is not None:
                arg_data["np_id"] = span.np_id
        if entity_idx is not None:
            mention = _skel.arg_entity(arg, entity_idx)
            if mention is not None:
                arg_data["entity_id"] = mention.entity_id
                arg_data["canonical"] = mention.canonical
        if (arg.line, arg.token) == (0, 0) and morph_idx is not None and children_idx is not None:
            feats = _skel.pro_drop_features(t, morph_idx, children_idx)
            if feats:
                arg_data["features"] = feats
    return data


def _entity_coord_str(m: api.EntityMention) -> str:
    if m.start_line == m.end_line:
        if m.start_token == m.end_token:
            return f"{m.start_line}.{m.start_token}"
        return f"{m.start_line}.{m.start_token}-{m.end_token}"
    return f"{m.start_line}.{m.start_token}-{m.end_line}.{m.end_token}"


def _entity_rows(
    lines: tuple[api.Line, ...],
    mentions: tuple[api.EntityMention, ...],
) -> str:
    by_start: dict[int, list[api.EntityMention]] = {}
    for m in mentions:
        by_start.setdefault(m.start_line, []).append(m)

    shown_ids: set[str] = set()
    out: list[str] = []
    line_nos = {line.no for line in lines}
    # Include multi-line mentions that started before `lines[0]` but end inside `line_nos`
    leading = [m for m in mentions if m.start_line not in line_nos and m.end_line in line_nos]
    for line in lines:
        out.append(f"{line.no}: {line.text}")
        if line == lines[0]:
            for m in leading:
                shown_ids.add(m.entity_id)
                out.append(
                    f"    [{m.text}] ({m.entity_id}) {_entity_coord_str(m)} "
                    f"{m.mention_type} {m.category} -> {m.canonical}"
                )
        for m in by_start.get(line.no, ()):
            if m.entity_id in shown_ids:
                continue
            shown_ids.add(m.entity_id)
            out.append(
                f"    [{m.text}] ({m.entity_id}) {_entity_coord_str(m)} "
                f"{m.mention_type} {m.category} -> {m.canonical}"
            )
    return "\n".join(out)


def _entity_gloss_text(g: api.EntityGloss) -> str:
    return f"[{g.canonical}] {g.category}  {g.en}: {g.gloss}"


def _foreign_gloss_text(g: api.ForeignGloss) -> str:
    return f"<{g.text}> {g.lang}, {g.use}  {g.gloss_en}"


def _numbered_senses(senses: tuple[api.LemmaSense, ...]) -> str:
    return "; ".join(
        f"{s.sense_id}. {s.gloss_en}" + (f" {{{', '.join(s.flags)}}}" if s.flags else "")
        for s in senses
    )


def _senses_text(senses: tuple[api.LemmaSense, ...]) -> str:
    return f"{senses[0].lemma} ({senses[0].pos})  {_numbered_senses(senses)}"


def _token_gloss_texts(token: api.Token) -> list[str]:
    """What the glossary says of one token. A fused form names the component each gloss is for."""
    show = _senses_text if "+" in token.morph.pos else _numbered_senses
    by_component: dict[tuple[str, str], list[api.LemmaSense]] = {}
    for sense in token.senses:
        by_component.setdefault(sense.key, []).append(sense)
    return [
        *(show(tuple(senses)) for senses in by_component.values()),
        *map(_entity_gloss_text, token.names),
        *map(_foreign_gloss_text, token.foreign),
    ]


def _glossary_rows(lines: tuple[api.Line, ...], glossary: api.CantoGlossary) -> str:
    """Each verse with the entries that first occur there within the selected range."""
    seen: set[object] = set()
    out: list[str] = []

    def add(key: object, text: str) -> None:
        if key not in seen:
            seen.add(key)
            out.append(f"    {text}")

    for line in lines:
        out.append(f"{line.no}: {line.text}")
        for g in glossary.entities(line.no, line.no):
            add(g, _entity_gloss_text(g))
        for g in glossary.foreign(line.no, line.no):
            add(g, _foreign_gloss_text(g))
        for key, senses in glossary.lexicon(line.no, line.no).items():
            add(key, _senses_text(senses))
    return "\n".join(out)


def _flagged_rows(lines: tuple[api.Line, ...], glossary: api.CantoGlossary, flag: str) -> str:
    """The verses where a sense with the flag first occurs within the selected range."""
    seen: set[api.LemmaSense] = set()
    out: list[str] = []
    for line in lines:
        new = [s for s in glossary.flagged(flag, line.no, line.no) if s not in seen]
        seen.update(new)
        if new:
            out.append(f"{line.no}: {line.text}")
            out.extend(f"    {_senses_text((s,))}" for s in new)
    return "\n".join(out)


def _dump_json(data: object) -> None:
    json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def _add_format_argument(parser: argparse.ArgumentParser, *choices: str, default: str) -> None:
    parser.add_argument("--format", choices=choices, default=default)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dante-corpus")
    parser.add_argument("--annotation-root", type=Path, help="Read annotations from a token JSONL tree")
    parser.add_argument("--glossary-root", type=Path,
                        help="Read glossary tables from a staged directory; check then accepts gaps")
    roots = parser.add_subparsers(dest="root", required=True)

    check = roots.add_parser("check", help="Validate every view of the JSONL, the glossary and the exceptions of the scenes")
    check.add_argument("canticle", nargs="?", choices=api.VALID_CANTICLES)
    check.add_argument("-c", "--cantos")

    list_parser = roots.add_parser("list")
    list_sub = list_parser.add_subparsers(dest="action", required=True)
    list_sub.add_parser("canticles")
    list_cantos = list_sub.add_parser("cantos")
    list_cantos.add_argument("canticle")

    text_parser = roots.add_parser("text")
    text_sub = text_parser.add_subparsers(dest="action", required=True)
    text_lines = text_sub.add_parser("lines")
    text_lines.add_argument("canticle")
    text_lines.add_argument("reference", help="canto or canto:start-end")
    _add_format_argument(text_lines, "text", "json", default="text")
    text_tokens = text_sub.add_parser("tokens")
    text_tokens.add_argument("canticle")
    text_tokens.add_argument("reference", help="canto or canto:start-end")
    _add_format_argument(text_tokens, "text", "json", default="text")
    text_morph = text_sub.add_parser("morph")
    text_morph.add_argument("canticle")
    text_morph.add_argument("reference", help="canto or canto:start-end")
    text_morph.add_argument("--gloss", action="store_true", help="add the meaning of each word and name")
    _add_format_argument(text_morph, "text", "json", default="text")
    text_case = text_sub.add_parser("case")
    text_case.add_argument("canticle")
    text_case.add_argument("reference", help="canto or canto:start-end")
    _add_format_argument(text_case, "text", "json", default="text")
    text_np = text_sub.add_parser("np")
    text_np.add_argument("canticle")
    text_np.add_argument("reference", help="canto or canto:start-end")
    _add_format_argument(text_np, "text", "json", default="text")
    text_dep = text_sub.add_parser("dep")
    text_dep.add_argument("canticle")
    text_dep.add_argument("reference", help="canto or canto:start-end")
    _add_format_argument(text_dep, "text", "json", default="text")
    text_skel = text_sub.add_parser("skel")
    text_skel.add_argument("canticle")
    text_skel.add_argument("reference", help="canto or canto:start-end")
    text_skel.add_argument("--figures", action="store_true", help="add who is meant by each argument")
    _add_format_argument(text_skel, "text", "json", default="text")
    text_phrase = text_sub.add_parser("phrase")
    text_phrase.add_argument("canticle")
    text_phrase.add_argument("reference", help="canto or canto:start-end")
    _add_format_argument(text_phrase, "text", "json", default="text")
    text_links = text_sub.add_parser("links", help="Show positions that syntax makes co-refer")
    text_links.add_argument("canticle")
    text_links.add_argument("reference", help="canto or canto:start-end")
    text_candidates = text_sub.add_parser(
        "candidates", help="Show the phrases each pronoun or unexpressed subject could refer to")
    text_candidates.add_argument("canticle")
    text_candidates.add_argument("reference", help="canto or canto:start-end")
    for sub in (text_links, text_candidates):
        _add_format_argument(sub, "text", "json", default="text")
    text_coref = text_sub.add_parser(
        "coref", help="Show who each pronoun, unexpressed subject, adverb of place and party of a quote is")
    text_figures = text_sub.add_parser("figures", help="List who and what is meant, with every mention")
    text_figures.add_argument("--name", help="only this figure, by its name or id, such as Virgilio or narrator")
    text_speech = text_sub.add_parser("speech", help="Show who speaks each quote, and to whom")
    for sub in (text_coref, text_figures, text_speech):
        sub.add_argument("canticle")
        sub.add_argument("reference", help="canto or canto:start-end")
        _add_format_argument(sub, "text", "json", default="text")
    text_events = text_sub.add_parser("events", help="Show who does what to whom, in which contexts, and on whose word")
    text_graph = text_sub.add_parser("graph", help="Show who does something that concerns whom")
    text_presence = text_sub.add_parser("presence", help="Show who is on stage and who is only spoken of, by verse")
    for sub in (text_events, text_graph, text_presence):
        sub.add_argument("canticle")
        sub.add_argument("reference", help="canto or canto:start-end")
        sub.add_argument("--figure", help="only what has a figure whose name holds this")
        _add_format_argument(sub, "text", "json", default="text")
    text_graph.add_argument("--things", action="store_true", help="also places and things")
    text_journey = text_sub.add_parser("journey", help="Show where the travellers are in a canto, who comes and goes, and the scenes cut by it")
    text_journey.add_argument("canticle")
    text_journey.add_argument("reference", help="canto")
    text_journey.add_argument("--raw", action="store_true", help="what the rules give, without exceptions for this canto")
    text_scenes = text_sub.add_parser("scenes", help="Show the scenes that hold these verses: place, figures, and what happens")
    text_scenes.add_argument("canticle")
    text_scenes.add_argument("reference", help="canto or canto:start-end")
    text_scenes.add_argument("--all", action="store_true", help="also events without a figure, such as the scenery")
    for sub in (text_journey, text_scenes):
        _add_format_argument(sub, "text", "json", default="text")
    text_entity = text_sub.add_parser("entity")
    text_entity.add_argument("canticle")
    text_entity.add_argument("reference", help="canto or canto:start-end")
    _add_format_argument(text_entity, "text", "json", default="text")
    names = text_sub.add_parser("proper-noun", help="Show proper names and demonyms")
    names.add_argument("canticle")
    names.add_argument("reference", help="canto or canto:start-end")
    _add_format_argument(names, "text", "json", "tsv", default="text")

    glossary = text_sub.add_parser("glossary", help="Show entity, lemma and foreign-span glosses")
    glossary.add_argument("canticle")
    glossary.add_argument("reference", help="canto or canto:start-end")
    glossary.add_argument("--flag", help="only senses with this flag, such as false_friend or verb:speech")
    _add_format_argument(glossary, "text", "json", default="text")

    graph = roots.add_parser("graph", help="Show who does something that concerns whom in the whole poem")
    graph.add_argument("--figure", help="only edges of a figure whose name holds this")
    graph.add_argument("--things", action="store_true", help="also places and things")
    _add_format_argument(graph, "text", "json", default="text")

    gloss = roots.add_parser("glossary", help="Look up words and names, or search their glosses")
    gloss_sub = gloss.add_subparsers(dest="action", required=True)
    gloss_lookup = gloss_sub.add_parser(
        "lookup", help="Explain a lemma, a form in the poem, a name or foreign words")
    gloss_lookup.add_argument("queries", nargs="+", metavar="word",
                              help="case is ignored, and accents too unless the word has one")
    gloss_search = gloss_sub.add_parser("search", help="Find entries by their English or by a filter")
    gloss_search.add_argument("query", nargs="?", metavar="text", help="whole words of the English")
    gloss_search.add_argument("--pos", choices=_glossary.CONTENT_POS)
    gloss_search.add_argument("--flag", help="archaic, false_friend, verb:speech, ...")
    gloss_search.add_argument("--category", choices=sorted(ENTITY_CATEGORIES))
    gloss_search.add_argument("--lang", help="language of a foreign passage, such as la")
    for sub in (gloss_lookup, gloss_search):
        sub.add_argument("--places", action="store_true", help="list where each entry occurs")
        _add_format_argument(sub, "text", "json", default="text")

    nominal = roots.add_parser("nominal", help="Inflect a noun, adjective, pronoun..., or analyze a form")
    nominal_sub = nominal.add_subparsers(dest="command", required=True)
    nominal_forms = nominal_sub.add_parser("forms", help="Generate forms from a lemma and features")
    nominal_forms.add_argument("lemma")
    nominal_forms.add_argument("--pos", choices=("noun", "adjective", "pronoun", "article", "numeral"),
                               help="word class (default: every class the lemma has in the corpus)")
    nominal_forms.add_argument("--gender", choices=("m", "f"))
    nominal_forms.add_argument("--number", choices=("sg", "pl"))
    nominal_forms.add_argument("--person", choices=("1", "2", "3"))
    nominal_forms.add_argument("--degree", choices=("comparative", "superlative"))
    nominal_forms.add_argument("--all", action="store_true", help="include old and shortened forms")
    _add_format_argument(nominal_forms, "text", "json", default="text")
    nominal_analyze = nominal_sub.add_parser("analyze", help="List the possible readings of forms")
    nominal_analyze.add_argument("words", nargs="+", metavar="word")
    _add_format_argument(nominal_analyze, "text", "json", default="text")

    verb = roots.add_parser("verb", help="Inflect a verb, or analyze a verb form")
    verb_sub = verb.add_subparsers(dest="command", required=True)
    verb_forms = verb_sub.add_parser("forms", help="Generate forms from an infinitive and features")
    verb_forms.add_argument("infinitive")
    verb_forms.add_argument("--mood", choices=tuple(conjugation.MOODS.values()))
    verb_forms.add_argument("--tense", choices=tuple(filter(None, conjugation.TENSES.values())))
    verb_forms.add_argument("--person", choices=("1", "2", "3"))
    verb_forms.add_argument("--number", choices=("sg", "pl"))
    verb_forms.add_argument("--gender", choices=("m", "f"))
    verb_forms.add_argument("--all", action="store_true", help="include old and shortened forms")
    _add_format_argument(verb_forms, "text", "json", default="text")
    verb_analyze = verb_sub.add_parser("analyze", help="List the possible readings of verb forms")
    verb_analyze.add_argument("words", nargs="+", metavar="word")
    scope = verb_analyze.add_mutually_exclusive_group()
    scope.add_argument("--infinitive", action="append", help="consider only this verb (repeatable)")
    scope.add_argument("--any", action="store_true", help="accept verbs the corpus does not contain")
    _add_format_argument(verb_analyze, "text", "json", default="text")

    hash_parser = roots.add_parser("hash")
    hash_parser.add_argument("canticle")
    hash_parser.add_argument("canto", type=int)
    _add_format_argument(hash_parser, "text", "json", default="text")

    quote_parser = roots.add_parser("quote")
    quote_sub = quote_parser.add_subparsers(dest="action", required=True)
    quote_show = quote_sub.add_parser("show")
    quote_show.add_argument("canticle")
    quote_show.add_argument("canto", type=int)
    _add_format_argument(quote_show, "xml", "json", default="xml")

    canto_parser = roots.add_parser("canto")
    canto_sub = canto_parser.add_subparsers(dest="action", required=True)
    canto_show = canto_sub.add_parser("show")
    canto_show.add_argument("canticle")
    canto_show.add_argument("canto", type=int)
    _add_format_argument(canto_show, "text", "json", default="json")

    return parser


def _handle_list(args: argparse.Namespace) -> int:
    if args.action == "canticles":
        for canticle in api.canticles():
            print(canticle)
        return 0

    if args.action == "cantos":
        for canto_no in api.cantos(args.canticle):
            print(canto_no)
        return 0

    raise ValueError(f"unknown list action: {args.action}")


def _handle_text(args: argparse.Namespace) -> int:
    lines = api.ref(f"{args.canticle} {args.reference}")
    if args.action == "lines":
        if args.format == "json":
            _dump_json([line.to_dict() for line in lines])
        else:
            print(_line_rows(lines))
        return 0

    if args.action == "tokens":
        if args.format == "json":
            _dump_json([line.to_dict() for line in lines])
        else:
            print(_token_rows(lines))
        return 0

    canto_no = int(str(args.reference).split(":")[0])
    canto = api.canto(args.canticle, canto_no, annotation_root=args.annotation_root,
                      glossary_root=args.glossary_root)
    if args.action == "glossary":
        glossary = canto.glossary()
        lo, hi = lines[0].no, lines[-1].no
        if args.flag:
            _glossary.check_flag_name(args.flag)
            senses = glossary.flagged(args.flag, lo, hi)
            if args.format == "json":
                _dump_json({"entities": [], "lexicon": [s.to_dict() for s in senses], "foreign": []})
            elif senses:
                print(_flagged_rows(lines, glossary, args.flag))
            return 0
        if args.format == "json":
            _dump_json(glossary.to_dict(lo, hi))
        else:
            print(_glossary_rows(lines, glossary))
        return 0

    if args.action == "morph":
        data = canto.morph()
        glosses = None
        if args.gloss:
            glosses = {(t.line, t.token): t for t in canto.tokens(lines[0].no, lines[-1].no)}
        selected = [(line, data.get(line.no, ())) for line in lines]
        if args.format == "json":
            def record(row: api.MorphRow, position: tuple[int, int]) -> dict[str, object]:
                if glosses is None:
                    return row.to_dict()
                return {k: v for k, v in glosses[position].to_dict().items() if k not in ("line", "token")}

            _dump_json(
                [{"no": line.no, "rows": [record(row, (line.no, i))
                                          for i, row in enumerate(rows, 1)]}
                 for line, rows in selected]
            )
        else:
            print(_morph_rows(selected, glosses))
        return 0

    if args.action == "case":
        data = canto.case()
        selected = [(line, data.get(line.no, ())) for line in lines]
        if args.format == "json":
            _dump_json(
                [{"no": line.no, "rows": [row.to_dict() for row in rows]}
                 for line, rows in selected]
            )
        else:
            print(_case_rows(selected))
        return 0

    if args.action == "np":
        nos = {line.no for line in lines}
        spans = tuple(s for s in canto.np() if s.line in nos)
        dep_idx = _dep.index(canto.dep())
        if args.format == "json":
            _dump_json([_np_to_dict(span, dep_idx) for span in spans])
        else:
            print(_np_rows(lines, spans, dep_idx=dep_idx))
        return 0

    if args.action == "dep":
        data = canto.dep()
        nos = {line.no for line in lines}
        selected = {no: rows for no, rows in data.items() if no in nos}
        if args.format == "json":
            _dump_json([
                {"no": no, "rows": [_dep_row_dict(canto, row) for row in rows]}
                for no, rows in sorted(selected.items())
            ])
        else:
            print(_dep_rows(canto, lines, selected))
        return 0

    if args.action == "phrase":
        text = canto.bracketed()
        nos = {line.no for line in lines}
        if args.format == "json":
            _dump_json({
                "lines": [{"no": line.no, "bracketed": text[line.no]} for line in lines],
                "phrases": [
                    ph.to_dict() for ph in canto.phrases()
                    if any(p[0] in nos for p in ph.tokens)
                ],
            })
        else:
            print("\n".join(f"{line.no}: {text[line.no]}" for line in lines))
        return 0

    if args.action == "skel":
        nos = {line.no for line in lines}
        tuples = tuple(t for t in canto.skel() if t.line in nos)
        edges = canto.dep()
        np_idx = _skel.np_head_spans(canto.np())
        dep_idx = _dep.index(edges)
        morph_idx = _skel.morph_index(canto.morph())
        case_idx = _case.case_index(canto.case())
        children_idx = _skel.children_index(edges)
        entity_idx = _skel.entity_head_index(canto.entities(), edges)
        props = _PropsView(canto, dep_idx, children_idx, morph_idx, case_idx)
        if args.format == "json":
            data = [
                _skel_tuple_to_dict(
                    t, np_idx, dep_idx, morph_idx, children_idx, entity_idx, props, case_idx
                )
                for t in tuples
            ]
            for t, record in zip(tuples, data if args.figures else ()):
                for (_, referent), arg_record in zip(canto.arguments(t), record["args"]):
                    if referent:
                        arg_record["referent"] = referent.to_dict()
            _dump_json(data)
        else:
            print(_skel_rows(
                lines, tuples, np_idx, dep_idx, morph_idx, children_idx, entity_idx, props, case_idx,
                figures=args.figures, canto=canto,
            ))
        return 0

    if args.action in ("coref", "figures", "speech"):
        return _handle_reference(args, canto, lines)

    if args.action in ("events", "graph", "presence"):
        return _handle_events(args, canto, lines)

    if args.action == "journey":
        if len(lines) != len(canto.lines()):
            raise ValueError("journey takes a whole canto, without verses")
        journey = canto.journey(raw=args.raw)
        if args.format == "json":
            _dump_json(journey.to_dict())
        else:
            print(journey)
        return 0

    if args.action == "scenes":
        found = [s for s in canto.scenes(everything=args.all) if s.first <= lines[-1].no and lines[0].no <= s.last]
        if args.format == "json":
            _dump_json([s.to_dict() for s in found])
        else:
            print("\n\n".join(map(str, found)))
        return 0

    if args.action in ("links", "candidates"):
        words = {(line.no, i): w for line in canto.lines() for i, w in enumerate(line.tokens, 1)}

        def shown(m: api.Mention) -> str:
            return f"{m} " + (f"∅ {words[m.pos]}" if m.part == "subj" else words[m.pos])

        if args.action == "links":
            nos = {line.no for line in lines}
            links = [x for x in canto.links() if x.source.line in nos]
            if args.format == "json":
                _dump_json([x.to_dict() for x in links])
            else:
                for x in links:
                    print(f"{shown(x.source)} -> {shown(x.target)}  [{x.rule}, {x.status}]")
            return 0
        found = [(m, canto.candidates(m)) for m in canto.open_mentions(lines[0].no, lines[-1].no)]
        if args.format == "json":
            _dump_json([{"mention": str(m), "candidates": [c.to_dict() for c in options]}
                        for m, options in found])
        else:
            for m, options in found:
                print(shown(m))
                for c in options:
                    roles = ", ".join(f"{role} of {words[p]}" for role, p in c.roles)
                    clash = [k for k, v in c.agreement.items() if v is False]
                    print(f"    {str(c.mention):<9} {c.text}  [{c.kind}, {c.distance} back"
                          + (f"; {roles}" if roles else "")
                          + (f"; other {', '.join(clash)}" if clash else "") + "]")
        return 0

    if args.action in ("entity", "proper-noun"):
        source = canto.proper_nouns() if args.action == "proper-noun" else canto.entities()
        if args.format == "tsv":
            by_line = {line.no: [] for line in lines}
            for mention in source:
                if mention.start_line in by_line:
                    by_line[mention.start_line].append(mention.text)
            for number, names in by_line.items():
                print(number, *names, sep="\t")
            return 0
        lo, hi = lines[0].no, lines[-1].no
        mentions = tuple(
            m for m in source
            if m.start_line <= hi and m.end_line >= lo
        )
        if args.format == "json":
            _dump_json([m.to_dict() for m in mentions])
        else:
            print(_entity_rows(lines, mentions))
        return 0

    raise ValueError(f"unknown text action: {args.action}")


def _handle_reference(args: argparse.Namespace, canto: api.Canto, lines: tuple[api.Line, ...]) -> int:
    lo, hi = lines[0].no, lines[-1].no
    spans = {span.quote_id: span for span, _ in _quotes.walk_quotes(canto.quotes())}
    starts = {quote_id: canto.quote_tokens(span)[0][0] for quote_id, span in spans.items()}

    if args.action == "coref":
        by_line: dict[int, list] = {line.no: [] for line in lines}
        for row in canto.coref():
            role, _, rest = row.coord.partition(":")
            no = starts[rest] if role in ("speaker", "addressee") else int(row.coord.partition(".")[0])
            if no in by_line:
                by_line[no].append((row, canto.referent(row.coord)))
        if args.format == "json":
            _dump_json([{"no": no, "rows": [
                {"coord": r.coord, "word": r.word, "target": list(r.targets), "name": list(r.names),
                 "referent": who.to_dict()} for r, who in rows]} for no, rows in by_line.items()])
        else:
            for line in lines:
                print(f"{line.no}: {line.text}")
                for r, who in by_line[line.no]:
                    print(f"    {r.coord:<16} {r.word:<14} {who}")
        return 0

    if args.action == "speech":
        found = [(span, canto.parties(span)) for span in spans.values() if span.start_line <= hi and span.end_line >= lo]
        if args.format == "json":
            _dump_json([{"id": s.quote_id, "start_line": s.start_line, "end_line": s.end_line,
                         "speaker": p.speaker.to_dict(), "addressee": p.addressee.to_dict()} for s, p in found])
        else:
            for s, p in found:
                print(f"{s.quote_id}  {s.start_line}-{s.end_line}  {p.speaker} -> {p.addressee}")
        return 0

    chosen = canto.figures()
    if args.name:
        try:
            chosen = (canto.figure(args.name),)
        except KeyError:
            print(f"no such figure in {canto.canticle} {canto.number}: {args.name}", file=sys.stderr)
            return 1
    shown = []
    for figure in chosen:
        within = lambda quotes: tuple(q for q in quotes if spans[q].start_line <= hi and spans[q].end_line >= lo)
        part = replace(figure, mentions=tuple(m for m in figure.mentions if lo <= m.line <= hi),
                       speaks=within(figure.speaks), addressed=within(figure.addressed))
        if part.mentions or part.speaks or part.addressed:
            shown.append(part)
    if args.format == "json":
        _dump_json([figure.to_dict() for figure in shown])
    else:
        for figure in shown:
            print(figure.label)
            for title, items in (("mentions", figure.mentions), ("speaks", figure.speaks), ("spoken to", figure.addressed)):
                if items:
                    print(f"    {title:<10} {' '.join(map(str, items))}")
    return 0


def _handle_events(args: argparse.Namespace, canto: api.Canto, lines: tuple[api.Line, ...]) -> int:
    lo, hi = lines[0].no, lines[-1].no
    if args.action == "events":
        found = [e for e in canto.events().in_order() if lo <= e.at[0] <= hi
                 and (not args.figure or any(args.figure in f.label for f in e.figures))]
        if args.format == "json":
            _dump_json([e.to_dict() for e in found])
            return 0
        for line in lines:
            here = [e for e in found if e.at[0] == line.no]
            if here or not args.figure:
                print(f"{line.no}: {line.text}")
            for e in here:
                print(f"    {e}")
        return 0

    if args.action == "graph":
        return _show_graph(args, [e for e in canto.graph(things=args.things) if lo <= e.at[0] <= hi])

    found = []
    for p in canto.presence():
        part = replace(p, shown=tuple(n for n in p.shown if lo <= n <= hi), mentioned=tuple(n for n in p.mentioned if lo <= n <= hi))
        if (part.shown or part.mentioned) and (not args.figure or args.figure in p.figure.label):
            found.append(part)
    if args.format == "json":
        _dump_json([p.to_dict() for p in found])
    else:
        for p in found:
            print(p)
    return 0


def _show_graph(args: argparse.Namespace, edges: list) -> int:
    """The edges of a canto, or with `args.root == "graph"` of the poem, where each line names its canto."""
    from .events.graph import grouped

    edges = [e for e in edges if not args.figure or e.has(args.figure)]
    if args.format == "json":
        _dump_json([e.to_dict() for e in edges])
    else:
        for e, text in grouped(edges):
            print(f"{e.canticle} {e.canto}:{text}" if args.root == "graph" else text)
    return 0


def _handle_graph(args: argparse.Namespace) -> int:
    from .events import poem_graph

    return _show_graph(args, poem_graph(args.things, annotation_root=args.annotation_root))


def _handle_glossary(args: argparse.Namespace) -> int:
    table = Glossary(root=args.glossary_root, annotation_root=args.annotation_root)

    def show(text: str, entry) -> None:
        places = table.places(entry)
        print(text if isinstance(entry, api.ForeignGloss) else f"{text}  x{len(places)}")
        if args.places or isinstance(entry, api.ForeignGloss):
            print("    " + ", ".join(dict.fromkeys(map(str, places))))

    def record(entry, data: dict[str, object]) -> dict[str, object]:
        if isinstance(entry, api.ForeignGloss):   # its columns are its place
            return data
        places = table.places(entry)
        data["count"] = len(places)
        if args.places:
            data["places"] = [p._asdict() for p in places]
        return data

    if args.action == "lookup":
        results = [(q, table.words(q), table.names(q), table.passages(q)) for q in args.queries]
        missing = [q for q, *found in results if not any(found)]
        if args.format == "json":
            _dump_json([{
                "query": q,
                "words": [record(senses[0], {"lemma": lemma, "pos": pos,
                                             "senses": [s.to_dict() for s in senses]})
                          for (lemma, pos), senses in words.items()],
                "names": [record(g, g.to_dict()) for g in names],
                "foreign": [g.to_dict() for g in passages],
            } for q, words, names, passages in results])
        else:
            for _, words, names, passages in results:
                for senses in words.values():
                    show(_senses_text(senses), senses[0])
                for g in names:
                    show(_entity_gloss_text(g), g)
                for g in passages:
                    show(_foreign_gloss_text(g), g)
        for q in missing:
            print(f"no entry: {q}", file=sys.stderr)
        return int(len(missing) == len(results))

    found = table.search(args.query, pos=args.pos, flag=args.flag, category=args.category, lang=args.lang)
    groups = {
        "entities": [g for g in found if isinstance(g, api.EntityGloss)],
        "lexicon": [s for s in found if isinstance(s, api.LemmaSense)],
        "foreign": [g for g in found if isinstance(g, api.ForeignGloss)],
    }
    if args.format == "json":
        _dump_json({name: [record(e, e.to_dict()) for e in rows] for name, rows in groups.items()})
    else:
        for s in groups["lexicon"]:
            show(_senses_text((s,)), s)
        for g in groups["entities"]:
            show(_entity_gloss_text(g), g)
        for g in groups["foreign"]:
            show(_foreign_gloss_text(g), g)
        if not found:
            print("no entry", file=sys.stderr)
    return int(not found)


def _handle_hash(args: argparse.Namespace) -> int:
    data = api.canto(args.canticle, args.canto, annotation_root=args.annotation_root,
                     glossary_root=args.glossary_root).hashes()
    if args.format == "json":
        _dump_json(data)
    else:
        for layer, digest in data.items():
            print(f"{layer}\t{digest}")
    return 0


def _handle_quote(args: argparse.Namespace) -> int:
    if args.action == "show":
        if args.format == "json":
            _dump_json([quote.to_dict() for quote in api.source_canto(args.canticle, args.canto).quotes()])
        else:
            print(api.quote_xml(args.canticle, args.canto))
        return 0
    raise ValueError(f"unknown quote action: {args.action}")


def _handle_canto(args: argparse.Namespace) -> int:
    selected = api.source_canto(args.canticle, args.canto)
    if args.action == "show":
        if args.format == "json":
            _dump_json(selected.to_dict())
        else:
            print(f"{selected.canticle.capitalize()} {selected.number:02d}")
            print()
            print(_line_rows(selected.lines()))
        return 0
    raise ValueError(f"unknown canto action: {args.action}")


def _check_glossary(attested: _glossary.Attested, root: Path | None, complete: bool) -> bool:
    """Report on the glossary tables. A staged root may be incomplete, the installed one may not."""
    staged = root is not None
    if not _glossary.available(root):
        if staged:
            raise FileNotFoundError(f"no glossary tables under {root}")
        print("Glossary: no tables yet, not checked")
        return True
    issues = _glossary.check_tables(attested, root=root, complete=complete)
    pending = [i for i in issues if i.pending and staged]
    errors = [i for i in issues if not (i.pending and staged)]
    for label, group in (("pending", pending), ("glossary", errors)):
        for issue in group[:20]:
            print(f"{label}: {issue}", file=sys.stderr)
        if len(group) > 20:
            print(f"{label}: {len(group) - 20} more", file=sys.stderr)
    summary = f"Glossary: {len(errors)} errors"
    print(f"{summary}, {len(pending)} pending" if staged else summary)
    return not errors


_CHECK_PROCESSES = 6


def _check_canto(root: Path | None, name: str, number: int) -> tuple[tuple[str, ...], _glossary.Attested, bool]:
    """The problems of one canto, what the glossary owes it, and whether it has coreference."""
    from .annotations import AnnotationStore
    from .coref.layer import lacks_clause_subjects
    from .editing import validate

    attested = _glossary.Attested()
    try:
        model = AnnotationStore(root).read(name, number).model
        problems = validate(model)
        canto = api.Canto(name, number, model.source.lines(), model)
        attested.add(canto)
    except (OSError, ValueError, Conflict) as exc:
        return (str(exc),), attested, True
    if not model.has_coref and root is None:
        problems += ("coref: no rows",)
    elif root is None and not problems and lacks_clause_subjects(canto):
        problems += ("coref: no subjects of infinitives and gerunds",)
    if root is None:
        from .scenes.tables import stale
        problems += stale(canto)
    return problems, attested, model.has_coref


def _handle_check(args: argparse.Namespace) -> int:
    if args.cantos and not args.canticle:
        raise ValueError("-c requires a canticle")
    targets = []
    attested = _glossary.Attested()
    for name in (args.canticle,) if args.canticle else api.VALID_CANTICLES:
        numbers = api.select_cantos(name, args.cantos)
        count = api.CANTO_COUNTS[name]
        if args.cantos is None and numbers != tuple(range(1, count + 1)):
            raise ValueError(f"Incomplete {name} source tree. Expected cantos 1-{count}. Run make.")
        targets += [(args.annotation_root, name, number) for number in numbers]
    processes = min(_CHECK_PROCESSES, os.cpu_count() or 1, len(targets))
    if processes > 1:
        with ProcessPoolExecutor(processes) as pool:
            results = list(pool.map(_check_canto, *zip(*targets)))
    else:
        results = [_check_canto(*target) for target in targets]
    failed = without = 0
    for (_, name, number), (problems, found, has_coref) in zip(targets, results):
        attested.merge(found)
        failed += bool(problems)
        without += not has_coref
        for problem in problems:
            print(f"{name} {number}: {problem}", file=sys.stderr)
    print(f"Checked {len(targets)} cantos, {failed} failed")
    if without and args.annotation_root is not None:
        print(f"Coreference: not yet in {without} cantos")
    # A row matching nothing is an error only once every canto has been read.
    complete = len(attested.texts) == sum(api.CANTO_COUNTS.values())
    glossary_ok = _check_glossary(attested, args.glossary_root, complete)
    return int(bool(failed) or not glossary_ok)


def _verb_record(reading, **extra) -> dict:
    return {**extra, "lemma": "+".join((reading.lemma, *reading.clitics)),
            **{name: getattr(reading, name) for name in ("mood", "tense", "person", "number", "gender")
               if getattr(reading, name)},
            "marks": sorted(reading.marks)}


def _handle_nominal(args) -> int:
    names = ("gender", "number", "person", "degree")
    if args.command == "forms":
        dot = lambda value: value and value + "."
        classes = [args.pos] if args.pos else sorted(
            pos for lemma, pos in declension.attested_lemmas() if lemma == args.lemma)
        found = [(form, r) for pos in classes for r, form in declension.select(
            args.lemma, pos, gender=dot(args.gender), number=dot(args.number), person=args.person,
            degree=args.degree) if args.all or not r.marks]
    else:
        found = [(word, r) for word in args.words for r in declension.analyze(word)]
    records = [{"form": form, "lemma": r.lemma, "pos": r.pos,
                **{name: getattr(r, name) for name in names if getattr(r, name)}, "marks": sorted(r.marks)}
               for form, r in found]
    if args.format == "json":
        _dump_json(records)
    else:
        for x in records:
            print(x["form"], x["lemma"], x["pos"], " ".join(x[k] for k in names if k in x),
                  ", ".join(x["marks"]), sep="\t")
    return int(not records)


def _handle_verb(args) -> int:
    if args.command == "forms":
        dot = lambda value: value and value + "."
        found = conjugation.select(args.infinitive, mood=args.mood, tense=args.tense, person=args.person,
                                   number=dot(args.number), gender=dot(args.gender))
        records = [_verb_record(r, form=form) for r, form in found if args.all or not r.marks]
    else:
        if args.any:
            allowed = None
        elif args.infinitive:
            allowed = args.infinitive
            for name in allowed:
                conjugation.paradigm(name)        # refuse a word that is no infinitive
        else:
            allowed = conjugation.attested_infinitives()
        records = [_verb_record(r, form=word) for word in args.words
                   for r in conjugation.analyze(word, allowed)]
    if args.format == "json":
        _dump_json(records)
    else:
        for x in records:
            features = " ".join(x[k] for k in ("mood", "tense", "person", "number", "gender") if k in x)
            print(x["form"], x["lemma"], features, ", ".join(x["marks"]), sep="\t")
    return int(not records)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.root == "check":
            return _handle_check(args)
        if args.root == "list":
            return _handle_list(args)
        if args.root == "text":
            return _handle_text(args)
        if args.root == "graph":
            return _handle_graph(args)
        if args.root == "nominal":
            return _handle_nominal(args)
        if args.root == "verb":
            return _handle_verb(args)
        if args.root == "glossary":
            return _handle_glossary(args)
        if args.root == "hash":
            return _handle_hash(args)
        if args.root == "quote":
            return _handle_quote(args)
        if args.root == "canto":
            return _handle_canto(args)
    except (FileNotFoundError, ValueError, Conflict) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.error(f"unknown command group: {args.root}")
    return 2

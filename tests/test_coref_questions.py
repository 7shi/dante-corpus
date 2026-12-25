"""The frame, the questions and their scoring, with scripted answers and no model."""
from __future__ import annotations

import argparse
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import dante_corpus as dc
from coref import ask as ask_module
from coref.ask import QuestionAdapter, log_paths
from dante_corpus.harness import CorpusRunner, RunConfig, StubGenerate, load_prompts

from dante_corpus.coref.answer_key import AnswerKey
from dante_corpus.coref.frame import NARRATOR, Frame, parse_mention
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.layer import draft
from dante_corpus.coref.names import same_name
from dante_corpus.coref.questions import (
    NONE, PROMPTS, PROMPTS_PATH, Questions, Reply, answers_path, letter, load_answers, parse_reply,
)
from dante_corpus.coref.scoring import Scorer, key_reply, score


def adapter(number: int) -> CantoIndex:
    return CantoIndex("inferno", number)


class WhoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.questions = Questions(adapter(10))

    def test_a_party_or_people_is_not_one_figure(self) -> None:
        for name in ("i Guelfi", "Ghibellini", "i Fiorentini", "il padre di Guido Cavalcanti"):
            self.assertFalse(self.questions.is_proper(name), name)
        self.assertTrue(self.questions.is_proper("Cavalcante Cavalcanti"))

    def test_an_article_within_a_preposition_makes_a_person_definite(self) -> None:
        self.assertTrue(self.questions._is_someone(dc.Mention(37, 6)))          # del duca

    def questions_of(self, canticle: str, number: int, answers: dict[str, str]) -> tuple[Questions, dict]:
        live, asked = Questions(CantoIndex(canticle, number)), {}
        for q in live.ask():
            asked[q.id] = q
            if q.id in answers:
                live.answer(q, Reply(answers[q.id], q.at[0]))
        return live, asked

    def test_a_part_of_a_name_is_nobody_else(self) -> None:
        self.assertFalse(Questions(CantoIndex("purgatorio", 14))._is_someone(parse_mention("81.8")))    # Guido del Duca
        self.assertTrue(Questions(CantoIndex("paradiso", 32))._is_someone(parse_mention("11.5")))       # of David

    def test_someone_who_says_their_name_is_not_asked_for(self) -> None:
        for canticle, number, name in (("purgatorio", 14, "81.4"), ("inferno", 28, "134.3"), ("paradiso", 3, "49.4")):
            frame = Frame(CantoIndex(canticle, number))
            self.assertIn(frame.root(parse_mention(name)), frame.names, (canticle, number))

    def test_a_call_need_not_be_to_the_one_spoken_to(self) -> None:
        frame = Frame(CantoIndex("purgatorio", 14))
        self.assertEqual({"86.5:subj": "86.2", "112.5:subj": "112.2", "124.2:subj": "124.4"},
                         {str(m): str(c) for m, c in frame.calls.items()})
        live, asked = self.questions_of("purgatorio", 14, {
            "addressee:14:77": NARRATOR, "ref:112.5:subj": "112.2"})
        self.assertIn("ref:86.5:subj", asked)
        self.assertEqual(live.frame.root(parse_mention("112.2")), live.frame.root(parse_mention("112.5:subj")))
        self.assertFalse(Frame(CantoIndex("inferno", 4)).calls)     # Dimmi, maestro mio

    def test_a_name_that_cannot_be_right_is_sent_back(self) -> None:
        _, asked = self.questions_of("purgatorio", 14, {
            "ref:7.5": "one:7.3", "ref:61.1:subj": "58.4"})
        one = next(q for q in asked.values() if q.values.get("single"))
        self.assertIn("one person", parse_reply("Answer: Guido del Duca e Rinieri da Calboli\nLine: 81", one)[1])
        self.assertEqual("Guido del Duca", parse_reply("Answer: Guido del Duca\nLine: 81", one)[0].choice)
        self.assertIn("a place", parse_reply("Answer: Arno\nLine: 24", asked["who:58.4"])[1])
        self.assertTrue(parse_reply("Answer: Fulcieri da Calboli\nLine: 58", asked["who:58.4"])[0])

    def test_a_speaker_may_go_on_from_the_canto_before(self) -> None:
        _, asked = self.questions_of("paradiso", 11, {"speaker:11:19": "16.7"})
        self.assertIn("Tommaso d'Aquino", asked["who:16.7"].prompt())
        self.assertNotIn("The canto before", asked["who:102.5"].prompt())

    def test_who_is_asked_in_verse_order(self) -> None:
        lines = [q.at[0] for q in Questions(adapter(10)).ask() if q.kind == "Identity"]
        self.assertEqual(sorted(lines), lines)


class PlaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.adapter = adapter(10)

    def test_which_adverbs_stand_for_a_place(self) -> None:
        self.assertEqual({(14, 1), (60, 3), (111, 1), (114, 4), (124, 5), (127, 6), (128, 1), (129, 5), (133, 5)},
                         set(adapter(1).place_adverbs))
        self.assertEqual([(91, 5)], [p for p, opens in self.adapter.place_adverbs.items() if opens])  # là dove

    def replies(self, answers: dict[str, str]) -> tuple[Questions, dict]:
        questions, asked = Questions(self.adapter), {}
        for q in questions.ask():
            if q.kind == "Place":
                asked[str(q.node)] = q
                questions.answer(q, Reply(answers.get(str(q.node), NONE), q.at[0]))
        return questions, asked

    def test_questions_and_rows(self) -> None:
        questions, asked = self.replies({"12.4": "il mondo dei vivi", "32.2": "(self)", "80.7": "l'inferno",
                                         "96.2": "(clause)", "118.2": "(self)", "119.1": "118.2", "129.4": "(anywhere)"})
        self.assertNotIn("91.5", asked)                                         # says itself which place
        offered = {o.node for o in asked["12.4"].options}
        self.assertIn("7.6", offered)                                           # li sepolcri
        self.assertFalse({"3.3", "4.2", "narrator"} & offered)                  # persons
        self.assertIn("118.2", {o.node for o in asked["119.1"].options})        # an earlier adverb
        at = {r.coord: (r.target, r.name) for r in draft(questions)}
        self.assertEqual(("(self)", "mondo dei vivi"), at["12.4"])
        self.assertEqual(("(self)", "Inferno"), at["80.7"])
        self.assertEqual("(self)", at["32.2"][0])
        self.assertEqual("(self)", at["91.5"][0])
        self.assertEqual("(clause)", at["96.2"][0])
        self.assertEqual("118.2", at["119.1"][0])
        self.assertEqual("(anywhere)", at["129.4"][0])
        self.assertEqual("(unknown)", at["136.3"][0])

    def test_here_and_there_is_not_asked_about(self) -> None:
        live = Questions(adapter(5))
        self.assertNotIn("place:43.2", [q.id for q in live.ask()])
        self.assertEqual({(43, 2), (43, 4)}, {m.pos for m in live.anywhere})

    def test_a_letter_or_a_name(self) -> None:
        question = self.replies({})[1]["12.4"]
        for text, choice in (("A", question.options[0].node), ("B. «li sepolcri»", question.options[1].node),
                             ("Il mondo dei vivi", "Il mondo dei vivi"), ("Inferno", "Inferno"),
                             ("L'Empireo", "L'Empireo")):
            self.assertEqual(choice, parse_reply(f"Answer: {text}\nLine: 12", question)[0].choice)
        self.assertIsNone(parse_reply("Answer: ZZ\nLine: 12", question)[0])
        self.assertTrue(question.allows("mondo dei vivi"))
        self.assertFalse(question.allows("99.1"))


class FrameTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.frames = {n: Frame(adapter(n)) for n in (1, 5)}

    def same(self, canto: int, a, b) -> bool:
        frame = self.frames[canto]
        return frame.root(a) == frame.root(b)

    def test_syntax_joins_mentions(self) -> None:
        M = dc.Mention
        self.assertTrue(self.same(1, M(10, 1), NARRATOR))                       # Io, narration
        self.assertTrue(self.same(1, "speaker:1:65", NARRATOR))                 # gridai a lui
        self.assertTrue(self.same(1, "speaker:1:93", "speaker:1:91"))           # resumed quote
        self.assertTrue(self.same(5, "speaker:5:52", "speaker:5:54"))           # inquit on the second part
        self.assertTrue(self.same(5, M(80, 5), "addressee:5:80"))               # O anime affannate
        self.assertTrue(self.same(1, "speaker:1:67", M(73, 2, "subj")))         # Poeta fui
        self.assertEqual([], [c for f in self.frames.values() for c in f.conflicts])

    def test_what_settles_a_group(self) -> None:
        M = dc.Mention
        one, five = self.frames[1], self.frames[5]
        self.assertFalse(one.is_settled("speaker:1:91"))      # tua guida describes the speaker only
        self.assertTrue(one.is_settled(M(118, 3)))            # color che son contenti
        self.assertFalse(five.is_settled("speaker:5:88"))     # no inquit
        self.assertFalse(five.is_settled("addressee:5:112"))  # O lasso calls upon nobody
        self.assertIn(M(48, 3, "subj"), one.slots)

    def test_one_of_a_people_is_not_named_after_it(self) -> None:
        M = dc.Mention
        frame = Frame(adapter(10))
        self.assertNotIn(frame.root(M(22, 2)), frame.names)                     # O Tosco
        self.assertEqual("Fiorentini", CantoIndex("inferno", 15).entity_head_ref[61, 4].canonical)

    def test_the_subject_of_a_passive_is_not_carried_on(self) -> None:
        M = dc.Mention                      # Tutti saran serrati quando ... torneranno
        frame = Frame(adapter(10))
        self.assertNotEqual(frame.root(M(10, 5)), frame.root(M(11, 5, "subj")))
        self.assertEqual(frame.root(M(42, 2, "subj")), frame.root(M(41, 1, "subj")))

    def test_names_keep_groups_apart(self) -> None:
        frame = Frame(self.frames[1].adapter)
        self.assertFalse(frame.join(dc.Mention(79, 5), dc.Mention(74, 1), "test"))  # Virgilio, Enea
        self.assertEqual({"Virgilio", "Enea"}, {frame.conflicts[0].a, frame.conflicts[0].b})
        self.assertTrue(frame.name(dc.Mention(73, 1), "Virgilio"))
        self.assertEqual(frame.root(dc.Mention(73, 1)), frame.root(dc.Mention(79, 5)))


class QuestionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scorers = {n: Scorer(AnswerKey("inferno", n)) for n in (1, 5)}

    def run_with_key(self, number: int, lines=None):
        questions, asked = Questions(adapter(number), lines=lines), {}
        for q in questions.ask():
            asked[q.id] = q
            questions.answer(q, key_reply(q, self.scorers[number]))
        return questions, asked

    def test_key_answers_settle_every_position(self) -> None:
        for number, limit in ((1, 65), (5, 105)):
            questions, asked = self.run_with_key(number)
            self.assertLess(len(asked), limit)
            scorer = self.scorers[number]
            for m in questions.frame.slots:
                row = scorer.key.mentions[str(m)]
                state = scorer.figure(questions.frame, m, row, questions.clauses, questions.anyone)
                self.assertIn(state, ("right", "open"), (number, str(m)))
            self.assertEqual([], questions.frame.conflicts)

    def test_questions_never_ask_what_is_settled(self) -> None:
        questions, asked = self.run_with_key(1)
        frame = questions.frame
        for m, item in frame.slots.items():
            if item.quote_party or item.pre_ref:
                self.assertNotIn(f"ref:{m}", asked)

    def test_options(self) -> None:
        _, asked = self.run_with_key(5, (76, 95))
        speaker = asked["speaker:5:88"]
        self.assertIn("one of «cotali» (85)", [o.text for o in speaker.options])
        we = asked["ref:77.4"]
        self.assertEqual("both:5:76", we.options[0].node)
        self.assertEqual(NONE, we.options[-1].node)
        for q in asked.values():
            self.assertEqual(len(q.options), len({o.node for o in q.options}), q.id)

    def test_speaker_is_one_and_the_group_is_offered(self) -> None:
        """Francesca says *io*, so one of the pair speaks; *noi* is the pair, ten lines back."""
        questions = Questions(adapter(5), lines=(88, 104))
        for q in questions.ask():
            texts = {o.node: o.text for o in q.options}
            if q.id == "speaker:5:88":
                self.assertNotIn("80.5", texts)
                questions.answer(q, Reply("one:80.5", 108))
            elif q.id == "ref:90.1":
                self.assertEqual("«anime affannate» (80), of whom the speaker is one", texts["80.5"])
                self.assertIn("the quote of lines 88–107 is spoken by one of «anime affannate» (80)", q.prompt())
                questions.answer(q, Reply("80.5", 90))
            elif q.id == "ref:101.2":
                self.assertIn("the speaker of lines 88–107, one of «anime affannate» (80) [differs in person]",
                              texts.values())
                break

    def test_answer_not_in_the_list_is_put_off(self) -> None:
        """Later questions may point to the open figure, and it is asked about again after them."""
        questions, order = Questions(adapter(5), lines=(97, 107)), []
        for q in questions.ask():
            order.append(q.id)
            if q.kind == "Identity":
                break
            if q.id == "ref:101.2":
                self.assertEqual("the answer is not in this list", q.options[-1].text)
            offered = {o.node for o in q.options}
            questions.answer(q, Reply("101.2" if q.id == "ref:104.4" and "101.2" in offered else NONE, q.at[0]))
        self.assertLess(order.index("ref:104.4"), order.index("ref:101.2:wide"))
        self.assertNotIn("ref:104.4:wide", order)
        self.assertEqual(questions.frame.root(dc.Mention(101, 2)), questions.frame.root(dc.Mention(104, 4)))

    def test_refused_options_come_back_with_new_ones(self) -> None:
        """5:106 *noi*: the pair was refused at first, and is offered again."""
        questions, asked = Questions(adapter(5), lines=(88, 114)), {}
        for q in questions.ask():
            asked[q.id] = q
            reply = Reply(NONE, q.at[0]) if q.id == "ref:106.3" else key_reply(q, self.scorers[5])
            questions.answer(q, reply)
        nodes = [o.node for o in asked["ref:106.3:wide"].options]
        self.assertIn("80.5", nodes)
        self.assertIn("both:5:88", nodes)
        self.assertGreater(len(nodes), len(asked["ref:106.3"].options))
        self.assertEqual(questions.frame.root(dc.Mention(80, 5)), questions.frame.root(dc.Mention(106, 3)))

    def test_one_pair_has_one_name(self) -> None:
        known = ["Paolo e Francesca", "Francesca da Rimini", "Guido", "anime"]
        for name in ("Francesca e Paolo", "Francesca da Rimini e Paolo Malatesta", "Paolo e Francesca"):
            self.assertEqual("Paolo e Francesca", same_name(name, known))
        self.assertEqual("Francesca", same_name("Francesca", known))
        self.assertEqual("Francesca da Rimini", same_name("Francesca", known, ["Francesca da Rimini"]))
        for name in ("Paolo", "Paolo e Virgilio", "Paolo, Francesca e Dido", "Guido da Montefeltro",
                     "anime dei lussuriosi"):
            self.assertEqual(name, same_name(name, known, ["Francesca da Rimini"]))
        two = ["Guido Cavalcanti", "Guido Guinizzelli"]
        self.assertEqual("Guido", same_name("Guido", two, two))
        self.assertEqual("Taide", same_name("Taïde", ["Taide"]))
        self.assertEqual("San Domenico", same_name("Santo Domenico", ["San Domenico"]))

    def test_a_description_does_not_join_groups(self) -> None:
        questions = Questions(adapter(1), lines=(121, 135))
        for q in questions.ask():
            reply = Reply("i beati", 129) if q.id == "who:129.3" else key_reply(q, self.scorers[1])
            questions.answer(q, reply)
        frame, M = questions.frame, dc.Mention
        self.assertEqual("i beati", frame.names[frame.root(M(129, 3))])
        self.assertNotEqual(frame.root(M(120, 7)), frame.root(M(129, 3)))       # le beate genti
        for name in ("Virgilio", "la lupa", "Francesca da Rimini e Paolo Malatesta"):
            self.assertTrue(questions.is_proper(name), name)
        for name in ("i beati", "Beati", "I peccatori carnali", "l'eletto", "Virgilio e le anime"):
            self.assertFalse(questions.is_proper(name), name)

    def test_a_simile_is_not_named(self) -> None:
        for number, found in ((1, {"22.3", "55.4"}), (5, {"126.3"})):
            questions, asked = self.run_with_key(number)
            self.assertEqual(found, {str(m) for m in questions.frame.similes})
            self.assertFalse({f"who:{m}" for m in found} & set(asked))

    def test_an_indirect_question_is_no_simile(self) -> None:
        paradiso = CantoIndex("paradiso", 11)
        self.assertNotIn(dc.Mention(118, 5), Frame(paradiso).similes)       # qual fu colui: Domenico

    def test_we_of_a_later_quote(self) -> None:
        """5:127: Francesca's name is not yet joined to the speaker of 88-107."""
        _, asked = self.run_with_key(5, (88, 138))
        self.assertIn("«anime affannate» (80), of whom the speaker of lines 88–107 is one",
                      [o.text for o in asked["ref:127.1"].options])
        self.assertNotIn("ref:127.1:wide", asked)

    def test_anyone(self) -> None:
        questions, asked = self.run_with_key(1, (93, 99))
        self.assertIn(dc.Mention(95, 3), questions.anyone)
        self.assertIn("95.3", {o.node for o in asked["ref:96.3"].options})
        self.assertFalse([i for i in asked if i.startswith("who:9") and i != "who:94.3"])

    def test_travellers_are_offered_inside_a_quote(self) -> None:
        """13:88 *dirne*: the guide says *we* to a spirit, and means Dante and himself."""
        questions, seen = Questions(adapter(13), lines=(82, 93)), {}
        for q in questions.ask():
            seen[q.id] = [o.node for o in q.options]
            questions.answer(q, Reply("unknown" if q.kind == "Identity" else NONE, q.at[0]))
        self.assertIn("travellers", seen["ref:88.2:0"])
        self.assertIn("travellers", seen["ref:93.5"])

    def test_one_of_two(self) -> None:
        """13:118 *Quel dinanzi* is one of the two; a second *one* of them would be the same figure."""
        questions = Questions(adapter(13), lines=(115, 118))
        q = next(q for q in questions.ask() if q.id == "ref:118.1")
        texts = {o.node: o.text for o in q.options}
        self.assertEqual("one of «due da la sinistra costa» (115)", texts["one:115.3"])
        self.assertNotIn("115.3", texts)
        questions.answer(q, Reply("one:115.3", 118))
        self.assertNotIn("one:115.3", {o.node for o in questions._singled(
            tuple(o for o in q.options if o.node != "one:115.3"))})

    def test_who_are_you(self) -> None:
        """13:137 *Chi fosti* and 13:139 *O anime che giunte* are the ones spoken to."""
        questions, M = Questions(adapter(13), lines=(130, 142)), dc.Mention
        for q in questions.ask():
            choice = {"addressee:13:137": "131.4", "ref:139.4": "travellers"}.get(q.id, NONE)
            questions.answer(q, Reply("unknown" if q.kind == "Identity" else choice, q.at[0]))
        frame = questions.frame
        self.assertEqual(frame.root(M(131, 4)), frame.root(M(137, 2)))
        self.assertEqual(frame.root("travellers"), frame.root(M(139, 6)))

    def test_persons_no_pronoun_takes_up_are_named(self) -> None:
        questions = Questions(adapter(13), lines=(73, 78))
        asked = []
        for q in questions.ask():
            asked.append(q.id)
            questions.answer(q, Reply("unknown" if q.kind == "Identity" else NONE, q.at[0]))
        self.assertIn("who:75.3", asked)                    # al mio segnor
        self.assertTrue(questions._is_someone(dc.Mention(127, 2)))      # quel che s'appiattò
        self.assertFalse(questions._is_someone(dc.Mention(45, 6)))      # come l'uom che teme

    def test_foreign_words(self) -> None:
        """Arnaut's own words are read (*Purg.* 26:140); the *me* of a psalm is nobody here."""
        purgatorio = lambda n: CantoIndex("purgatorio", n)
        questions = Questions(purgatorio(26), lines=(139, 148))
        frame = questions.frame
        self.assertEqual(frame.root("speaker:26:140"), frame.root(dc.Mention(142, 1)))       # Ieu
        q = next(q for q in questions.ask() if q.id == "addressee:26:140")
        self.assertIn('Line 142 is not in Italian: «Ieu sui Arnaut, que plor e vau cantan» means '
                      '"I am Arnaut, who weep and go singing".', q.prompt())
        self.assertFalse([m for m in Frame(purgatorio(33)).slots if m.line in (10, 11, 12)])  # Modicum

    def test_figure_needs_a_group_that_is_not_mixed(self) -> None:
        questions, scorer = Questions(adapter(5)), self.scorers[5]
        frame, M = questions.frame, dc.Mention
        state = lambda: scorer.figure(frame, M(80, 5), scorer.key.mentions["80.5"], set())
        self.assertEqual("right", state())
        frame.join(M(85, 5), M(80, 5), "test")
        self.assertEqual("wrong", state())

    def test_quote_is_shown_whole(self) -> None:
        _, asked = self.run_with_key(5, (88, 95))
        self.assertIn("97 ", asked["speaker:5:88"].passage)
        self.assertGreaterEqual(asked["speaker:5:88"].lines[1], 107)

    def test_answer_key_never_reaches_a_prompt(self) -> None:
        for module in ("frame", "questions"):
            text = (Path(__file__).parents[1] / "dante_corpus" / "coref" / f"{module}.py").read_text(encoding="utf-8")
            self.assertNotIn("answer_key", text)
            self.assertIsNone(re.search(r"import.*scoring", text))

    def test_prompts_are_read_as_the_harness_reads_them(self) -> None:
        prompts = load_prompts(PROMPTS_PATH)
        self.assertEqual({k: prompts[k] for k in PROMPTS}, PROMPTS)
        self.assertEqual(8, len(PROMPTS))

    def test_quote_ids_with_a_letter(self) -> None:
        """Two quotes may start in one line (`34:20A`)."""
        questions = Questions(adapter(34), lines=(20, 21))
        for q in questions.ask():
            self.assertEqual(len(q.options), len({o.node for o in q.options}))
            questions.answer(q, Reply("unknown" if q.kind == "Identity" else NONE, q.at[0]))
        self.assertIn("speaker:34:20A", questions._replies | {n: 0 for n in questions.frame._parent})

    def test_heading_shows_the_question_alone(self) -> None:
        for q in Questions(adapter(1), lines=(88, 90)).ask():
            self.assertNotIn("Nel mezzo", q.heading())
            self.assertLess(len(q.heading().splitlines()), 12)
            if q.kind == "Identity":
                self.assertIn("\n- «", q.heading())
            else:
                self.assertEqual(q.heading().count("\n"), 0)
                self.assertTrue(q.describe(q.options[0].node).startswith("A. "))

    def test_reply(self) -> None:
        _, asked = self.run_with_key(1, (88, 90))
        q = asked["ref:89.3"]
        right = letter([o.text for o in q.options].index("«la bestia» (88)"))
        for text in (f"Answer: {right}\nLine: 88", f"**Answer:** {right}.\n**Line:** 88",
                     f"Answer: {right}. «la bestia»\nLine: 88"):
            reply, error = parse_reply(text, q)
            self.assertEqual(("88.3", 88, ""), (reply.choice, reply.line, error))
        for text in ("la bestia", f"Answer: {right}", f"Answer: {right}\nLine: 3", "Answer: ZZ\nLine: 88",
                     "Answer: none\nLine: 88"):
            self.assertIsNone(parse_reply(text, q)[0], text)
        self.assertEqual(["A", "Z", "AA", "AZ", "BA"], [letter(i) for i in (0, 25, 26, 51, 52)])


class RunTest(unittest.TestCase):
    """Through `CorpusRunner`: storage, resuming, correction and score."""

    LINES = (82, 99)

    def scripted(self, root: Path, *, spoil: bool = False):
        scorer, state = Scorer(AnswerKey("inferno", 1)), {"spoil": spoil}
        live = Questions(adapter(1), lines=self.LINES)
        stream = live.ask()
        current = {"q": None}

        def reply(messages: list[dict]) -> str:
            if state["spoil"]:
                state["spoil"] = False
                return "I think it is Virgil."
            q = current["q"] = next(stream)
            r = key_reply(q, scorer)
            live.answer(q, r)
            letters = {o.node: letter(i) for i, o in enumerate(q.options)}
            return f"Answer: {letters.get(r.choice, r.choice)}\nLine: {r.line}"

        stub = StubGenerate(reply)
        with open("/dev/null", "w") as sink:
            report = CorpusRunner().run(
                [("inferno", 1)], adapter=QuestionAdapter(root, lines=self.LINES),
                config=RunConfig(), generate=stub, stream=sink)
        return stub, report

    def test_run_resume_and_score(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            stub, report = self.scripted(root, spoil=True)
            self.assertTrue(report.gate_passed)
            self.assertIn("could not be parsed", stub.calls[1][-1]["content"])
            path = answers_path(root, "inferno", 1)
            stored = load_answers(path)
            self.assertEqual(len(stored), len(stub.calls) - 1)
            self.assertTrue(all(len(c) == 2 for c in stub.calls))

            again, _ = self.scripted(root)
            self.assertEqual([], again.calls)

            found = score(path, "inferno", 1)
            self.assertEqual([], found.wrong)
            self.assertEqual(0, found.figures["wrong"])

            rows = path.read_text(encoding="utf-8").splitlines()     # an answer in the middle is lost
            path.write_text("\n".join(rows[:2] + rows[3:]) + "\n", encoding="utf-8")
            self.scripted_again(root, 1)
            self.assertEqual(set(stored), set(load_answers(path)))      # those after it are kept

            rows = path.read_text(encoding="utf-8").splitlines()     # drop the last answer
            path.write_text("\n".join(rows[:-1]) + "\n", encoding="utf-8")
            self.assertEqual(len(stored) - 1, len(load_answers(path)))
            changed = json.loads(rows[1])
            self.assertEqual({"id", "kind", "at", "options", "answer", "line", "digest"}, set(changed))

    def scripted_again(self, root: Path, calls: int) -> None:
        """Ask what is missing. The questions are found by their text, as only some come up."""
        scorer = Scorer(AnswerKey("inferno", 1))
        by_prompt, live = {}, Questions(adapter(1), lines=self.LINES)
        for q in live.ask():
            r = key_reply(q, scorer)
            letters = {o.node: letter(i) for i, o in enumerate(q.options)}
            by_prompt[q.prompt()] = f"Answer: {letters.get(r.choice, r.choice)}\nLine: {r.line}"
            live.answer(q, r)
        stub = StubGenerate(lambda messages: by_prompt[messages[-1]["content"]])
        with open("/dev/null", "w") as sink:
            CorpusRunner().run([("inferno", 1)], adapter=QuestionAdapter(root, lines=self.LINES),
                               config=RunConfig(), generate=stub, stream=sink)
        self.assertEqual(calls, len(stub.calls))

    def test_a_stored_answer_that_is_refused_now_is_asked_again(self) -> None:
        _, asked = WhoTest().questions_of("purgatorio", 14, {"ref:61.1:subj": "58.4"})
        q = asked["who:58.4"]
        self.assertFalse(ask_module.accepted(q, {"answer": "Arno", "line": 24}))
        self.assertTrue(ask_module.accepted(q, {"answer": "Fulcieri da Calboli", "line": 58}))

    def test_the_three_passes_over_a_canto(self) -> None:
        for step, kind, qid in ((1, "Reference", "ref:77.2"), (2, "Reference", "ref:77.2:wide"),
                                (3, "Identity", "who:9.3")):
            self.assertEqual((step, 3), ask_module.step_of(mock.Mock(kind=kind, id=qid)))

    def test_each_canto_has_its_own_logs(self) -> None:
        def reply(messages: list[dict]) -> str:
            text = messages[-1]["content"]
            line = re.search(r"^(\d+) ", text, re.M).group(1)      # the first verse of the passage
            return f"Answer: {'A' if 'one letter' in text else 'unknown'}\nLine: {line}"

        def generate(*, request_log, **_):
            request_log.write('{"record": "llm_request"}\n')
            return StubGenerate(reply)

        with tempfile.TemporaryDirectory() as folder, open("/dev/null", "w") as sink:
            args = argparse.Namespace(out=Path(folder), lines=(82, 90), model="stub", started_at=None, step=None)
            with mock.patch.object(ask_module, "llm7shi_generate", generate), \
                    mock.patch.object(ask_module, "HarnessStatusLine", None), \
                    mock.patch.object(ask_module.sys, "stderr", sink):
                self.assertTrue(ask_module.ask(args, [("inferno", 1), ("inferno", 5)]))
            for canto in (1, 5):
                run_log, request_log = log_paths(Path(folder), "inferno", canto)
                self.assertEqual(1, len(request_log.read_text(encoding="utf-8").splitlines()))
                rows = [json.loads(x) for x in run_log.read_text(encoding="utf-8").splitlines()]
                self.assertEqual({canto}, {r["canto"] for r in rows if "canto" in r})
                self.assertTrue(load_answers(answers_path(Path(folder), "inferno", canto)))


if __name__ == "__main__":
    unittest.main()

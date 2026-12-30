"""The last stage of a draft: who or what each word stands for.

The grammar and the entities of a canto must be there. The open questions are put to a model, one per call, and once
all are answered the rows go into the same file. `experiments/generate.py` runs this stage, and after it another for the
subjects of infinitives and gerunds (`subjects.py`), whose files are named `subjects`. On demand a last one asks whose
something is where the verse says *suo* or *loro* (`possessives.py`, files `possessives`).

`checkpoints/<canticle>/NN/coref.jsonl` holds the answers. It is written after each one, and the draft can be made from it
again without a model. `coref.run.jsonl` and `coref.requests.jsonl` are logs for debugging that nothing reads back.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator, TextIO

import dante_corpus as dc
from dante_corpus import editing
from dante_corpus.annotations import AnnotationStore, Conflict
from dante_corpus.coref.index import CantoIndex
from dante_corpus.harness import CantoContext, CorpusRunner, JsonlLog, RunConfig, UnitRunResult, UnitSpec, load_prompts
from dante_corpus.harness.llm import llm7shi_generate
from dante_corpus.harness.statusline import HarnessStatusLine

from .drafting import draft
from .possessives import Possessives, without_possessives
from .questions import PROMPTS_PATH, SCHEMA, Question, Questions, Reply, load_answers, parse_reply, persons, record
from .subjects import Subjects, without_subjects

PROMPTS = load_prompts(PROMPTS_PATH)
STEPS = 3


def step_of(question: Question) -> tuple[int, int]:
    """The questions go over a canto three times: in reading order, those asked again, and who the figures are."""
    if question.kind in ("Subject", "Possessor"):
        return 1, 1
    return 3 if question.kind == "Identity" else 2 if question.id.endswith(":wide") else 1, STEPS


def settled(question: Question, old: dict | None) -> Reply | None:
    """The stored answer, if it was given to this very question and no check made since then refuses it."""
    if old is None or old["digest"] != question.digest or not question.allows(old["answer"]):
        return None
    if question.kind == "Identity" and parse_reply(f"Answer: {old['answer']}\nLine: {old['line']}", question)[0] is None:
        return None
    return Reply(old["answer"], old["line"])


@dataclass
class Work:
    """One canto: its grammar, the answers so far, and the canto before."""

    canto: dc.Canto
    path: Path
    before: tuple[str, ...] | None = None       # persons of the canto before; None if it was not there
    lines: tuple[int, int] | None = None
    answers: dict[str, dict] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """What was known of the canto before when the first question was asked stays as it was."""
        self.answers = load_answers(self.path)
        if self.answers:
            header = json.loads(self.path.read_text(encoding="utf-8").split("\n", 1)[0])
            if (header["canticle"], header["canto"]) != (self.canto.canticle, self.canto.number):
                raise ValueError(f"{self.path} belongs to {header['canticle']} {header['canto']}")
            self.before = None if header["before"] is None else tuple(header["before"])

    def questions(self) -> Questions:
        return Questions(CantoIndex(self.canto.canticle, self.canto.number, self.canto),
                         lines=self.lines, before=self.before or ())

    def replay(self) -> tuple[Questions | Subjects, list[Question], int]:
        """The questions with the stored answers given, those left open, and how many came up."""
        questions, left, count = self.questions(), [], 0
        for q in questions.ask():
            count += 1
            if reply := settled(q, self.answers.get(q.id)):
                questions.answer(q, reply)
            else:
                left.append(q)
        return questions, left, count


class SubjectWork(Work):
    def questions(self) -> Subjects:
        return Subjects(self.canto)


class PossessiveWork(Work):
    def questions(self) -> Possessives:
        return Possessives(self.canto)


@dataclass
class _State:
    questions: Questions | Subjects
    records: list[dict] = field(default_factory=list)
    ahead: dict[str, dict] = field(default_factory=dict)    # stored answers whose questions have not come up yet


class QuestionAdapter:
    """`LayerAdapter` over a stream of questions that grows from the answers."""

    name = "questions"

    def __init__(self, work: Work, *, model: str = "", more: Callable[[], bool] = lambda: True,
                 screen: TextIO | None = None):
        self.work, self.model, self.more = work, model, more    # `more`: whether another question may be asked
        self.screen = screen            # where each question and its answer are announced

    def system_prompt(self) -> str:
        return PROMPTS["System"]

    def prompt_digest(self) -> str:
        return PROMPTS.digest()

    def load_canto(self, canticle: str, canto: int, *, force: bool = False) -> CantoContext:
        questions = self.work.questions()
        state = _State(questions, ahead={} if force else dict(self.work.answers))
        ctx = CantoContext(canticle, canto, list(range(questions.range[0], questions.range[1] + 1)), [], state=state)

        def units() -> Iterator[UnitSpec]:
            for q in questions.ask():
                unit = UnitSpec(canticle, canto, *q.at, payload=q, unit_id=f"{canticle}:{canto}:{q.id}",
                                step=step_of(q))
                old = state.ahead.pop(q.id, None)
                if reply := settled(q, old):
                    questions.answer(q, reply)
                    state.records.append(old)
                    ctx.settled_units.add(unit.unit_id)
                elif not self.more():
                    return
                else:
                    self._announce(f"\n=== {canticle} {canto}:{q.at[0]} [{q.kind}{', asked again' if q.id.endswith(':wide') else ''}] "
                                   f"{questions.canto.line(q.at[0]).text}\n{q.heading()}\n")
                yield unit

        ctx.units = units()  # type: ignore[assignment]  # a stream: the next depends on the last
        return ctx

    def _announce(self, text: str) -> None:
        if self.screen:
            print(text, file=self.screen, flush=True)

    def build_user_prompt(self, unit: UnitSpec, current: Any | None, feedback: str | None) -> str:
        text = unit.payload.prompt()
        return f"{text}\n\n{feedback}" if feedback else text

    def parse(self, text: str, unit: UnitSpec) -> tuple[Reply | None, str]:
        return parse_reply(text, unit.payload)

    def validate(self, value: Reply, unit: UnitSpec) -> tuple[list, list]:
        return [], []

    def summarize_value(self, value: Reply) -> str:
        return value.choice

    def save_unit(self, ctx: CantoContext, unit: UnitSpec, result: UnitRunResult) -> None:
        if result.value is None:
            return
        state: _State = ctx.state
        q: Question = unit.payload
        state.questions.answer(q, result.value)
        self._announce(f"=> {q.describe(result.value.choice)} (deciding line {result.value.line})")
        state.records.append({**record(q, result.value), "model": self.model})
        work = self.work
        rows = [{"schema": SCHEMA, "canticle": ctx.canticle, "canto": ctx.canto, "lines": list(state.questions.range),
                 "before": None if work.before is None else list(work.before)},
                *state.records, *state.ahead.values()]
        work.path.parent.mkdir(parents=True, exist_ok=True)
        temp = work.path.with_suffix(".tmp")
        temp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        temp.replace(work.path)


class _Counted:
    """A model that counts its calls. A question that was begun may still be asked again."""

    def __init__(self, generate, budget: int):
        self.generate, self.budget, self.calls = generate, budget, 0

    def __call__(self, messages: list[dict]) -> str:
        self.calls += 1
        return self.generate(messages)

    def reset(self) -> None:
        self.generate.reset()

    def more(self) -> bool:
        return self.calls < self.budget


def ask(work: Work, model: str, budget: int, attempts: int, *, generate=None, started_at: float | None = None,
        stream: TextIO | None = None) -> int:
    """Put the open questions to the model until none is left or the budget is spent. Returns the calls made."""
    status = HarnessStatusLine(run_started_at=started_at) if HarnessStatusLine and generate is None else None
    screen = stream or (status.stream if status else sys.stderr)
    work.path.parent.mkdir(parents=True, exist_ok=True)
    config = RunConfig(model=model, max_turns=attempts, log_path=work.path.with_suffix(".run.jsonl"),
                       prompt_digest=PROMPTS.digest())
    with JsonlLog(work.path.with_suffix(".requests.jsonl"), append=True) as requests:
        counted = _Counted(generate or llm7shi_generate(model=model, quiet=True, file=screen,
                                                        request_log=requests.stream), budget)
        CorpusRunner().run([(work.canto.canticle, work.canto.number)],
                           adapter=QuestionAdapter(work, model=model, more=counted.more, screen=screen),
                           config=config, generate=counted, status_line=status, stream=screen)
    work.answers = load_answers(work.path)
    return counted.calls


def _go_through(work: Work, action: str, model: str | None, attempts: int, budget: int, how: dict
                ) -> tuple[Questions | Subjects, dict, bool]:
    """Plan, ask or replay the questions of one stage. The last value says whether there is an answer to each."""
    calls = ask(work, model, budget, attempts, **how) if action == "run" and budget > 0 and work.replay()[1] else 0
    questions, left, count = work.replay()
    status = dict(questions=count, answered=count - len(left), calls=calls)
    if action == "plan":
        path = work.path.with_suffix(".prompts.txt")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"=== {q.id}\n{q.prompt()}\n\n" for q in left), encoding="utf-8")
        status["prompts"] = str(path)
    return questions, status, action != "plan" and not left


def execute_subjects(store: AnnotationStore, folder: Path, canticle: str, number: int, action: str,
                     model: str | None = None, attempts: int = 3, budget: int = 3, **how) -> dict:
    """The same for the subjects of infinitives and gerunds. The other rows must be there, and may have been corrected."""
    snapshot = store.read(canticle, number)
    draft = without_subjects(snapshot.model)
    if not draft.has_coref:
        raise ValueError(f"No coreference yet in {store.path(canticle, number)}")
    work = SubjectWork(dc.Canto(canticle, number, draft.source.lines(), draft), folder / "subjects.jsonl")
    questions, status, done = _go_through(work, action, model, attempts, budget, how)
    if not done:
        return status
    for coord, target in questions.rows():
        draft.set_coref(coord, target)
    if problems := editing.validate(draft):
        raise ValueError(str(problems[:12]))
    if snapshot.model.coref_rows() == without_subjects(snapshot.model).coref_rows():
        store.write(draft, expected=snapshot.data)
    elif draft.coref_rows() != snapshot.model.coref_rows():
        raise Conflict(f"{store.path(canticle, number)} has other subjects, which may hold corrections")
    return dict(status, rows=len(questions.rows()), draft=str(store.path(canticle, number)))


def execute_possessives(store: AnnotationStore, folder: Path, canticle: str, number: int, action: str,
                        model: str | None = None, attempts: int = 3, budget: int = 3, **how) -> dict:
    """The same for *suo* and *loro*. A row there is optional, so only those missing are put in; where an answer is not the
    same figure as a row that is there, the row stays and `differs` says so."""
    snapshot = store.read(canticle, number)
    if not snapshot.model.has_coref:
        raise ValueError(f"No coreference yet in {store.path(canticle, number)}")
    bare = without_possessives(snapshot.model)
    work = PossessiveWork(dc.Canto(canticle, number, bare.source.lines(), bare), folder / "possessives.jsonl")
    questions, status, done = _go_through(work, action, model, attempts, budget, how)
    if not done:
        return status
    draft = snapshot.model
    held = {row.coord: row.target for row in draft.coref_rows()}
    differs = {}
    for coord, target in questions.rows():
        if coord not in held:
            draft.set_coref(coord, target)
        elif not questions.same(target, held[coord]):
            differs[coord] = {"answer": target, "row": held[coord]}
    if problems := editing.validate(draft):
        raise ValueError(str(problems[:12]))
    if any(coord not in held for coord, _ in questions.rows()):
        store.write(draft, expected=snapshot.data)
    return dict(status, rows=len(questions.rows()), held=sum(c in held for c, _ in questions.rows()), differs=differs,
                draft=str(store.path(canticle, number)))


def execute(store: AnnotationStore, folder: Path, canticle: str, number: int, action: str, model: str | None = None,
            attempts: int = 3, budget: int = 3, **how) -> dict:
    """`plan` writes the questions that are open as things stand, `run` asks them, `replay` uses the answers there are.
    When none is open the rows are put into the draft."""
    snapshot = store.read(canticle, number)
    grammar = snapshot.model.without_coref()
    canto = dc.Canto(canticle, number, grammar.source.lines(), grammar)
    earlier = number > 1 and store.path(canticle, number - 1).exists()
    work = Work(canto, folder / "coref.jsonl", persons(dc.canto(
        canticle, number - 1, annotation_root=store.root)) if earlier else None)
    questions, status, done = _go_through(work, action, model, attempts, budget, how)
    status["canto_before"] = work.before is not None
    if not done:
        return status
    for row in draft(questions):
        grammar.set_coref(row.coord, row.target, row.name)
    if problems := editing.validate(grammar):
        raise ValueError(str(problems[:12]))
    if not snapshot.model.has_coref:
        store.write(grammar, expected=snapshot.data)
    elif grammar.coref_rows() != without_possessives(without_subjects(snapshot.model)).coref_rows():
        raise Conflict(f"{store.path(canticle, number)} has other coreference, which may hold corrections")
    return dict(status, rows=len(grammar.coref_rows()), draft=str(store.path(canticle, number)))

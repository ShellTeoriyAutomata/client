"""Server entry point for diploma-v2 SDK 3.2."""

from dataclasses import dataclass

from pydantic import JsonValue
from server.sdk import (
    AttemptPolicy, LabId, LabModule, PracticeAssignment, PracticeFieldKey,
    PracticeFieldResult, PracticeIssue, PracticeResult, PracticeWorkflow,
    PreparedPractice, SubmissionEvaluation, SubmissionInput,
)

from server.sdk.practice import Difficulty

from .model import Action, simulate

LAB_ID = LabId("pushdown-automaton")
VERSION = "0.1.0"
STAGE = "recognition"
FIELD = "outcome"


@dataclass(frozen=True)
class Variant:
    id: str
    alphabet: frozenset[str]
    classes: dict[str, frozenset[str]]
    template: str
    word: str


def issue_variant(
    variant: Variant, *, version: str = VERSION, difficulty: Difficulty = "easy",
) -> PracticeIssue:
    trace = simulate(
        alphabet=variant.alphabet, classes=variant.classes,
        template=variant.template, word=variant.word,
    )
    return PracticeIssue(
        assignment=PracticeAssignment(
            version=version,
            difficulty=difficulty,
            stages=[STAGE],
            condition={
                "alphabet": sorted(variant.alphabet),
                "classes": {key: sorted(value) for key, value in variant.classes.items()},
                "template": variant.template,
                "word": variant.word,
            },
        ),
        evaluation={"outcome": trace.steps[-1].action.value},
        initial_answers={FIELD: ""},
    )


def _project(answers: dict[str, JsonValue], stage: str) -> dict[str, JsonValue]:
    if stage != STAGE:
        raise ValueError(f"Unknown stage: {stage}")
    answer = answers.get(FIELD)
    return {FIELD: answer if isinstance(answer, str) else ""}


def _prepare(
    answers: dict[str, JsonValue], _current: dict[str, JsonValue],
    metadata: dict[str, JsonValue], _hard: bool,
) -> PreparedPractice:
    return PreparedPractice(answers=_project(answers, STAGE), metadata=metadata)


def _invalidate(
    _stage: str, _previous: dict[str, JsonValue], _next: dict[str, JsonValue],
) -> frozenset[str]:
    return frozenset()


async def evaluate(submission: SubmissionInput) -> SubmissionEvaluation:
    practice = submission.practice
    if practice is None:
        raise ValueError("An issued practice snapshot is required.")
    expected = Action(practice.evaluation[FIELD])
    accepted = submission.answers.get(FIELD) == expected.value
    return SubmissionEvaluation(
        accepted=accepted,
        practice=PracticeResult(
            fields=(PracticeFieldResult(key=PracticeFieldKey(name=FIELD), failed=not accepted),),
            details={},
            accepted_answers=_project(submission.answers, STAGE) if accepted else None,
        ),
    )


def practice_module(variants: tuple[Variant, ...], *, time_limit_seconds: int) -> LabModule:
    published = {variant.id: issue_variant(variant) for variant in variants}
    if len(published) != len(variants):
        raise ValueError("Duplicate variant ID.")

    def issue(variant_id: str) -> PracticeIssue:
        return published[variant_id].model_copy(deep=True)

    return LabModule(
        lab_id=LAB_ID, version=VERSION, uses_shared_theory=False,
        attempt_policy=AttemptPolicy(
            variants=tuple(published), time_limit_seconds=time_limit_seconds,
            issue_practice=issue, evaluate=evaluate,
            practice_workflow=PracticeWorkflow(_prepare, _project, _invalidate),
        ),
    )

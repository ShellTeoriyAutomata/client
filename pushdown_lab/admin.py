"""Authenticated publication of the address exercise."""

from fastapi import APIRouter, HTTPException, Request
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError

from server.core.lab_access_state import advance_catalog, notify_catalog
from server.core.practice_publication import PracticePublication, latest_publication
from server.core.roster.admin_route import AdminBodyRoute
from server.sdk.practice import Difficulty

from .sdk import LAB_ID, Variant, issue_variant


class Exercise(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    alphabet: str = Field(max_length=1024)
    classes: dict[
        Annotated[str, Field(pattern=r"^[A-Z]$")],
        Annotated[str, Field(min_length=1, max_length=256)],
    ] = Field(max_length=26)
    template: str = Field(min_length=1, max_length=256)
    word: str = Field(max_length=256)
    difficulty: Difficulty
    seconds: int = Field(ge=1, le=86400)


DEFAULT = Exercise(
    alphabet="Мираул.дкв, 0123456789", classes={"B": "Мира", "D": "0123456789"},
    template="ул. BBBB, д. DD, кв. DD", word="ул. Мира, д. 12, кв. 34",
    difficulty="easy", seconds=1200,
)
VARIANT_ID = "address"


def variant(content: Exercise) -> Variant:
    return Variant(
        VARIANT_ID, frozenset(content.alphabet),
        {name: frozenset(members) for name, members in content.classes.items()},
        content.template, content.word,
    )


class Publication(BaseModel):
    revision: int = Field(ge=0)
    exercise: Exercise


class PublicationRoute(AdminBodyRoute):
    max_bytes = 16_384
    size_error = "pushdown_request_size"


router = APIRouter(prefix="/api/v1/admin/pushdown", route_class=PublicationRoute)


@router.get("/address")
async def read_address(request: Request) -> Publication:
    async with request.app.state.readers() as db:
        previous = await latest_publication(db, LAB_ID, VARIANT_ID)
        if previous is None:
            return Publication(revision=0, exercise=DEFAULT)
        return Publication(revision=previous.revision, exercise=Exercise.model_validate(previous.content))


@router.put("/address")
async def publish_address(edit: Publication, request: Request) -> Publication:
    version = edit.revision + 1
    try:
        snapshot = issue_variant(variant(edit.exercise), version=f"address-{version}", difficulty=edit.exercise.difficulty)
    except ValueError as error:
        raise HTTPException(422, detail=str(error)) from error
    try:
        async with request.app.state.sessions.begin() as db:
            previous = await latest_publication(db, LAB_ID, VARIANT_ID)
            current = previous.revision if previous else 0
            content = edit.exercise.model_dump(mode="json")
            if previous is not None and current == version and previous.content == content:
                return Publication(revision=current, exercise=edit.exercise)
            if current != edit.revision:
                raise HTTPException(409, detail="variant_revision_conflict")
            db.add(PracticePublication(
                lab_id=LAB_ID, variant=VARIANT_ID, revision=version,
                snapshot=snapshot.model_dump(mode="json"), content=content,
                time_limit_seconds=edit.exercise.seconds, requires_theory=False,
            ))
            await advance_catalog(db)
    except IntegrityError as error:
        raise HTTPException(409, detail="variant_revision_conflict") from error
    notify_catalog(request)
    return Publication(revision=version, exercise=edit.exercise)

"""Data contract for full module guides (guides/<MODULE_ID>.json).

A guide is structured text, never markup: the page renders every string with
escaping, and these models refuse angle brackets and control characters so a
bad guide fails the build instead of reaching the page.
"""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from .models import _MODULE_ID, _clean_text

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")

Short = Annotated[str, StringConstraints(min_length=1, max_length=200)]
Para = Annotated[str, StringConstraints(min_length=2, max_length=1200)]


def _query_text(value: str) -> str:
    """Searches need comparison operators, so angle brackets are allowed in search text only.

    They stay safe: the build escapes them in JSON and the page renders them as text.
    """
    if _CONTROL.search(value):
        raise ValueError("contains control characters")
    if value != value.strip():
        raise ValueError("has leading or trailing whitespace")
    return value


def _clean_all(values: list[str]) -> list[str]:
    return [_clean_text(v) for v in values]


class QueryPart(BaseModel):
    """One piece of a search and what it means, for line-by-line teaching."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    part: Short
    meaning: Para

    @field_validator("part")
    @classmethod
    def _part(cls, v: str) -> str:
        return _query_text(v)  # a fragment of a search, so operators are allowed

    @field_validator("meaning")
    @classmethod
    def _text(cls, v: str) -> str:
        return _clean_text(v)


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    label: Short
    query: Annotated[str, StringConstraints(min_length=3, max_length=600)]
    explain: list[QueryPart] = Field(min_length=1, max_length=12)

    @field_validator("label")
    @classmethod
    def _text(cls, v: str) -> str:
        return _clean_text(v)

    @field_validator("query")
    @classmethod
    def _query(cls, v: str) -> str:
        return _query_text(v)


class Section(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    heading: Short
    paragraphs: list[Para] = Field(default_factory=list, max_length=10)
    steps: list[Para] = Field(default_factory=list, max_length=15)
    queries: list[Query] = Field(default_factory=list, max_length=8)
    tip: Para | None = None

    @field_validator("heading", "tip")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        return None if v is None else _clean_text(v)

    @field_validator("paragraphs", "steps")
    @classmethod
    def _texts(cls, v: list[str]) -> list[str]:
        return _clean_all(v)

    @model_validator(mode="after")
    def _not_empty(self) -> Section:
        if not (self.paragraphs or self.steps or self.queries):
            raise ValueError(f"section '{self.heading}' has no paragraphs, steps or queries")
        return self


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    question: Para
    answer: Para

    @field_validator("question", "answer")
    @classmethod
    def _text(cls, v: str) -> str:
        return _clean_text(v)


class AttackPhase(BaseModel):
    """The red-team phase a learner runs first, before hunting what it left behind.

    Content stays at orchestration altitude: an objective, the published test or
    tool to run against the learner's own lab, and ordered run steps. It is not a
    place for novel exploit or evasion code, which the text validators also refuse.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    goal: Para
    steps: list[Para] = Field(min_length=1, max_length=16)
    tooling: Short | None = None

    @field_validator("goal", "tooling")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        return None if v is None else _clean_text(v)

    @field_validator("steps")
    @classmethod
    def _texts(cls, v: list[str]) -> list[str]:
        return _clean_all(v)


class Guide(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    module: str
    minutes: int = Field(ge=45, le=120)  # modules are designed for 1 to 1.5 hours
    objective: Para
    attack: AttackPhase | None = None
    sections: list[Section] = Field(min_length=2, max_length=12)
    answer_key: list[Answer] = Field(min_length=1, max_length=10)

    @field_validator("module")
    @classmethod
    def _module_id(cls, v: str) -> str:
        if not _MODULE_ID.match(v):
            raise ValueError("module must be a module id like F01")
        return v

    @field_validator("objective")
    @classmethod
    def _text(cls, v: str) -> str:
        return _clean_text(v)

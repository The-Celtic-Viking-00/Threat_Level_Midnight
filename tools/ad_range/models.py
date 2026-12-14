"""Data contracts for range content.

Every module file is untrusted input until it passes these models: the build
refuses to publish anything that does not. Pydantic v2 checks types and our
validators check the teaching rules (field names, ATT&CK IDs, length limits).
"""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from .udm_fields import EVENT_TYPES, UDM_FIELDS

TIER_IDS = ("F", "E", "A", "C", "P", "R")

# Anchored, no nested quantifiers: linear time on any input (no ReDoS).
_MODULE_ID = re.compile(r"^[FEACPR][0-9]{2}$")
_ATTACK_ID = re.compile(r"\bT[0-9]{4}(?:\.[0-9]{3})?\b")
_ATTACK_SHAPE = re.compile(r"\bT[0-9][0-9.]*")
_FIELD_PATH = re.compile(r"^([a-z_]+(?:\.[a-z_0-9]+)+)")
_EVENT_TYPE_EQ = re.compile(r'^metadata\.event_type = "([A-Z_]+)"$')
# Control characters (except none) and angle brackets are refused: content is text, never markup.
_FORBIDDEN = re.compile(r"[\x00-\x1f\x7f<>]")


def _clean_text(value: str) -> str:
    if _FORBIDDEN.search(value):
        raise ValueError("contains control characters or angle brackets")
    if value != value.strip():
        raise ValueError("has leading or trailing whitespace")
    return value


Text = Annotated[str, StringConstraints(min_length=2, max_length=300)]
LongText = Annotated[str, StringConstraints(min_length=2, max_length=600)]
# A single graded attack action: a short, lab-safe imperative label, one per
# real move the attacker makes. These are what the page scores, so each one is
# its own checkable task alongside the hunt steps.
AttackStep = Annotated[str, StringConstraints(min_length=4, max_length=160)]


class Tier(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    name: Text
    summary: Text
    points_per_task: int = Field(ge=1, le=500)
    planned: int = Field(ge=1, le=60)

    @field_validator("id")
    @classmethod
    def _tier_id(cls, v: str) -> str:
        if v not in TIER_IDS:
            raise ValueError(f"tier id must be one of {', '.join(TIER_IDS)}")
        return v


class Module(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    title: Text
    attack: Text
    host: Text
    learn: list[Text] = Field(min_length=2, max_length=6)
    # Kept short on purpose: the red side is an objective, not a how-to.
    red_objective: Annotated[str, StringConstraints(min_length=10, max_length=280)]
    # Optional: the attack broken into its individual graded moves. When present,
    # the page scores each step as its own task, so the red side carries weight
    # comparable to the hunt instead of counting as a single task.
    attack_steps: list[AttackStep] | None = Field(default=None, min_length=2, max_length=8)
    telemetry: Text
    udm_fields: list[Text] = Field(max_length=8)
    udm_note: Text | None = None
    hunt: list[LongText] = Field(min_length=3, max_length=5)
    write_up: LongText

    @field_validator("title", "attack", "host", "red_objective", "telemetry", "write_up", "udm_note")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        return None if v is None else _clean_text(v)

    @field_validator("learn", "hunt")
    @classmethod
    def _text_list(cls, v: list[str]) -> list[str]:
        return [_clean_text(x) for x in v]

    @field_validator("attack_steps")
    @classmethod
    def _attack_steps(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else [_clean_text(x) for x in v]

    @field_validator("id")
    @classmethod
    def _module_id(cls, v: str) -> str:
        if not _MODULE_ID.match(v):
            raise ValueError("module id must be a tier letter and two digits, like E07")
        return v

    @field_validator("attack")
    @classmethod
    def _attack_ids(cls, v: str) -> str:
        # Anything that looks like a technique ID must be a well-formed one.
        for token in _ATTACK_SHAPE.findall(v):
            if not _ATTACK_ID.fullmatch(token.rstrip(".")):
                raise ValueError(f"malformed ATT&CK technique id: {token}")
        return v

    @field_validator("udm_fields")
    @classmethod
    def _udm_fields(cls, v: list[str]) -> list[str]:
        for entry in v:
            _clean_text(entry)
            m = _FIELD_PATH.match(entry)
            if not m or m.group(1) not in UDM_FIELDS:
                raise ValueError(f"unknown UDM field path in: {entry}")
            et = _EVENT_TYPE_EQ.match(entry)
            if entry.startswith("metadata.event_type =") and (not et or et.group(1) not in EVENT_TYPES):
                raise ValueError(f"unknown metadata.event_type value in: {entry}")
        return v

    @model_validator(mode="after")
    def _fields_or_note(self) -> Module:
        if not self.udm_fields and not self.udm_note:
            raise ValueError("give udm_fields, or a udm_note explaining why there are none")
        return self


class TierFile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    tier: str
    modules: list[Module] = Field(max_length=60)

    @model_validator(mode="after")
    def _ids_match_tier(self) -> TierFile:
        seen: set[str] = set()
        for m in self.modules:
            if not m.id.startswith(self.tier):
                raise ValueError(f"module {m.id} is in the {self.tier} file but has another tier letter")
            if m.id in seen:
                raise ValueError(f"duplicate module id {m.id}")
            seen.add(m.id)
        return self


class TiersFile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    tiers: list[Tier] = Field(min_length=1, max_length=len(TIER_IDS))

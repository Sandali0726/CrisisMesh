from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

from .common import APIModel
from .common import Priority


class Assessment(APIModel):
    suggested_priority: Priority
    confirmed_priority: Priority | None
    rationale: str | None
    evidence_refs: list[dict[str, JsonValue]]


class Confirm(APIModel):
    confirmed_priority: Priority
    expected_version: Annotated[int, Field(ge=1, strict=True)]
    rationale: Annotated[str, Field(min_length=5, max_length=2000)]


class DemandUpdate(APIModel):
    low_quantity: Annotated[int, Field(ge=0, strict=True)]
    expected_quantity: Annotated[int, Field(ge=0, strict=True)]
    high_quantity: Annotated[int, Field(ge=0, strict=True)]
    expected_version: Annotated[int, Field(ge=1, strict=True)]

    @model_validator(mode="after")
    def check_constraints(self):
        if not (self.low_quantity <= self.expected_quantity <= self.high_quantity):
            raise ValueError('Demand must be ordered')
        return self


class Demand(APIModel):
    low_quantity: Annotated[int, Field(ge=0, strict=True)]
    expected_quantity: Annotated[int, Field(ge=0, strict=True)]
    high_quantity: Annotated[int, Field(ge=0, strict=True)]
    resource_type_id: UUID
    resource_code: str
    unit: str
    source: str
    incident_version: Annotated[int, Field(ge=1, strict=True)]

    @model_validator(mode="after")
    def check_constraints(self):
        if not (self.low_quantity <= self.expected_quantity <= self.high_quantity):
            raise ValueError('Demand must be ordered')
        return self


class DemandPage(APIModel):
    items: list[Demand]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]

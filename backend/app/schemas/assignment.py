from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

from .common import APIModel
from .common import AssignmentStatus


class Assignment(APIModel):
    id: UUID
    incident_id: UUID
    allocation_item_id: UUID
    resource_id: UUID | None
    inventory_id: UUID | None
    assigned_to: UUID | None
    quantity: Annotated[int, Field(ge=1, strict=True)]
    status: AssignmentStatus

    @model_validator(mode="after")
    def check_constraints(self):
        if not ((self.resource_id is None) != (self.inventory_id is None)):
            raise ValueError('Exactly one resource or inventory ID required')
        return self


class Assignee(APIModel):
    assigned_to: UUID


class Progress(APIModel):
    status: AssignmentStatus
    note: Annotated[str, Field(max_length=2000)] | None = None


class Update(APIModel):
    assignment_id: UUID
    status: AssignmentStatus
    note: str | None
    updated_at: AwareDatetime


class AssignmentPage(APIModel):
    items: list[Assignment]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]


class UpdatePage(APIModel):
    items: list[Update]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]

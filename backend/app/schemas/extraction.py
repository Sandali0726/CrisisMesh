from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

from .common import APIModel
from .common import JobStatus


class Job(APIModel):
    id: UUID
    report_id: UUID
    status: JobStatus
    attempt_count: Annotated[int, Field(ge=0, strict=True)]
    max_attempts: Annotated[int, Field(ge=1, strict=True)]
    available_at: AwareDatetime


class ExtractionResourceNeedsItem(APIModel):
    resource_code: str
    reason: str


class ExtractionImageObservationsItem(APIModel):
    description: str
    source: str


class Extraction(APIModel):
    report_id: UUID
    model_name: str
    language: str | None
    normalized_text: str | None
    incident_type: str | None
    people_count: Annotated[int, Field(ge=0, strict=True)] | None
    resource_needs: list[ExtractionResourceNeedsItem]
    urgency_signals: list[str]
    image_observations: list[ExtractionImageObservationsItem]
    evidence_refs: list[dict[str, JsonValue]]


class JobPage(APIModel):
    items: list[Job]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]

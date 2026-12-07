from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

from .common import APIModel
from .common import ConflictStatus
from .common import IncidentStatus
from .common import Priority
from .common import ReviewStatus


class IncidentPeopleCountSummary(APIModel):
    minimum_reported: Annotated[int, Field(ge=0, strict=True)] | None
    maximum_reported: Annotated[int, Field(ge=0, strict=True)] | None
    confirmed: Annotated[int, Field(ge=0, strict=True)] | None


class Incident(APIModel):
    id: UUID
    title: str
    incident_type: str
    status: IncidentStatus
    priority: Priority
    latitude: Annotated[float, Field(ge=-90, le=90, strict=True)]
    longitude: Annotated[float, Field(ge=-180, le=180, strict=True)]
    version: Annotated[int, Field(ge=1, strict=True)]
    report_count: Annotated[int, Field(ge=0, strict=True)]
    unresolved_conflict_count: Annotated[int, Field(ge=0, strict=True)]
    people_count_summary: IncidentPeopleCountSummary


class IncidentReport(APIModel):
    incident_id: UUID
    report_id: UUID
    relationship: Literal['duplicate', 'supporting', 'contradictory', 'update', 'unrelated', 'proposed_match']
    similarity_score: Annotated[float, Field(ge=0, le=1, strict=True)] | None
    review_status: ReviewStatus


class Claim(APIModel):
    id: UUID
    report_id: UUID
    field_name: str
    value_json: JsonValue
    observed_at: AwareDatetime | None
    evidence_ref: str | None


class Conflict(APIModel):
    id: UUID
    field_name: str
    status: ConflictStatus
    claims: list[Claim]
    resolution_json: dict[str, JsonValue] | None
    resolution_note: str | None


class Version(APIModel):
    expected_version: Annotated[int, Field(ge=1, strict=True)]


class Review(APIModel):
    expected_version: Annotated[int, Field(ge=1, strict=True)]
    review_status: Literal['approved', 'rejected']


class Resolve(APIModel):
    expected_version: Annotated[int, Field(ge=1, strict=True)]
    resolution_json: dict[str, JsonValue]
    resolution_note: Annotated[str, Field(min_length=5, max_length=2000)]


class Resolved(APIModel):
    status: Literal['resolved']
    incident_version: Annotated[int, Field(ge=1, strict=True)]
    resolution_json: dict[str, JsonValue]


class IncidentPage(APIModel):
    items: list[Incident]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]


class IncidentReportPage(APIModel):
    items: list[IncidentReport]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]


class ClaimPage(APIModel):
    items: list[Claim]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]


class ConflictPage(APIModel):
    items: list[Conflict]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]

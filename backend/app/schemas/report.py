from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

from .common import APIModel
from .common import JobStatus
from .common import ReportStatus


class ReportCreate(APIModel):
    description: Annotated[str, Field(min_length=5, max_length=5000)]
    reported_language: Literal['en', 'si', 'ta', 'unknown'] | None = None
    latitude: Annotated[float, Field(ge=-90, le=90, strict=True)]
    longitude: Annotated[float, Field(ge=-180, le=180, strict=True)]
    observed_at: AwareDatetime | None = None

    @field_validator("description", mode="before")
    @classmethod
    def trim_description(cls, value):
        return value.strip() if isinstance(value, str) else value


class ReportCreated(APIModel):
    id: UUID
    reference_code: str
    status: ReportStatus
    created_at: AwareDatetime


class Report(APIModel):
    id: UUID
    reference_code: str
    status: ReportStatus
    created_at: AwareDatetime
    description: Annotated[str, Field(min_length=5, max_length=5000)]
    reported_language: Literal['en', 'si', 'ta', 'unknown'] | None
    latitude: Annotated[float, Field(ge=-90, le=90, strict=True)]
    longitude: Annotated[float, Field(ge=-180, le=180, strict=True)]
    observed_at: AwareDatetime | None
    updated_at: AwareDatetime


class ReportProgress(APIModel):
    report_id: UUID
    status: ReportStatus
    processing_status: JobStatus | None


class Media(APIModel):
    id: UUID
    report_id: UUID
    mime_type: Literal['image/jpeg', 'image/png', 'image/webp']
    status: Literal['uploaded']
    signed_url: AnyUrl | None = None


class ReportPage(APIModel):
    items: list[Report]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]


class MediaPage(APIModel):
    items: list[Media]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]

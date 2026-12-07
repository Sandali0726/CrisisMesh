from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

from .common import APIModel


class Overview(APIModel):
    total_reports: Annotated[int, Field(ge=0, strict=True)]
    active_incidents: Annotated[int, Field(ge=0, strict=True)]
    critical_incidents: Annotated[int, Field(ge=0, strict=True)]
    pending_verification: Annotated[int, Field(ge=0, strict=True)]
    unresolved_conflicts: Annotated[int, Field(ge=0, strict=True)]
    available_resources: Annotated[int, Field(ge=0, strict=True)]
    active_assignments: Annotated[int, Field(ge=0, strict=True)]
    pending_allocation_plans: Annotated[int, Field(ge=0, strict=True)]


class MapFeaturesItemGeometry(APIModel):
    type: Literal['Point']
    coordinates: Annotated[list[Annotated[float, Field(strict=True)]], Field(min_length=2, max_length=2)]

    @model_validator(mode="after")
    def check_constraints(self):
        if not (-180 <= self.coordinates[0] <= 180 and -90 <= self.coordinates[1] <= 90):
            raise ValueError('Invalid GeoJSON coordinates')
        return self


class MapFeaturesItem(APIModel):
    type: Literal['Feature']
    geometry: MapFeaturesItemGeometry
    properties: dict[str, JsonValue]


class Map(APIModel):
    type: Literal['FeatureCollection']
    features: list[MapFeaturesItem]


class Analytics(APIModel):
    priority_counts: dict[str, Annotated[int, Field(ge=0, strict=True)]]


class Activity(APIModel):
    items: list[dict[str, JsonValue]]

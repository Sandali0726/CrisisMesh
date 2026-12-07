from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

from .common import APIModel
from .allocation import Metrics
from .common import SimulationStatus


class DemandOverride(APIModel):
    incident_id: UUID
    resource_type_id: UUID
    low_quantity: Annotated[int, Field(ge=0, strict=True)]
    expected_quantity: Annotated[int, Field(ge=0, strict=True)]
    high_quantity: Annotated[int, Field(ge=0, strict=True)]

    @model_validator(mode="after")
    def check_constraints(self):
        if not (self.low_quantity <= self.expected_quantity <= self.high_quantity):
            raise ValueError('Demand must be ordered')
        return self


class Overrides(APIModel):
    unavailable_resource_ids: list[UUID] = Field(default_factory=list)
    demand_overrides: list[DemandOverride] = Field(default_factory=list)


class SimulationCreate(APIModel):
    name: Annotated[str, Field(min_length=3, max_length=150)]
    baseline_plan_id: UUID
    overrides: Overrides


class Simulation(APIModel):
    id: UUID
    status: SimulationStatus
    baseline_result: Metrics | None
    simulation_result: Metrics | None
    comparison: dict[str, JsonValue]
    operational_state_changed: Literal[False]


class SimulationPage(APIModel):
    items: list[Simulation]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]

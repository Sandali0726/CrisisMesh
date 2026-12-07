from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

from .common import APIModel
from .common import PlanStatus


class Weights(APIModel):
    travel_cost: Annotated[float, Field(ge=0, le=1000, strict=True)] = 1
    expected_unmet_demand: Annotated[float, Field(le=1000, gt=0, strict=True)] = 10
    high_unmet_demand: Annotated[float, Field(ge=0, le=1000, strict=True)] = 5


class Generate(APIModel):
    incident_ids: Annotated[list[UUID], Field(min_length=1, max_length=100)]
    strategy: Literal['expected_demand', 'uncertainty_aware'] = "uncertainty_aware"
    weights: Weights = Field(default_factory=Weights)

    @model_validator(mode="after")
    def check_constraints(self):
        if not (len(set(self.incident_ids)) == len(self.incident_ids)):
            raise ValueError('Duplicate incident IDs')
        return self


class AllocationItem(APIModel):
    incident_id: UUID
    resource_id: UUID | None
    inventory_id: UUID | None
    resource_code: str
    quantity: Annotated[int, Field(ge=1, strict=True)]
    capacity: Annotated[int, Field(ge=1, strict=True)]

    @model_validator(mode="after")
    def check_constraints(self):
        if not ((self.resource_id is None) != (self.inventory_id is None)):
            raise ValueError('Exactly one resource or inventory ID required')
        return self


class MetricsByResourceTypeItem(APIModel):
    resource_type_id: UUID
    unit: str
    expected_demand: Annotated[int, Field(ge=0, strict=True)]
    high_demand: Annotated[int, Field(ge=0, strict=True)]
    allocated_capacity: Annotated[int, Field(ge=0, strict=True)]
    expected_unmet_demand: Annotated[int, Field(ge=0, strict=True)]
    high_unmet_demand: Annotated[int, Field(ge=0, strict=True)]


class Metrics(APIModel):
    by_resource_type: list[MetricsByResourceTypeItem]


class Plan(APIModel):
    id: UUID
    status: PlanStatus
    solver_status: str
    snapshot_version: str
    items: list[AllocationItem]
    metrics: Metrics
    explanation: dict[str, JsonValue]


class Approve(APIModel):
    snapshot_version: Annotated[str, Field(min_length=1, max_length=256)]


class Approved(APIModel):
    plan_id: UUID
    status: Literal['approved']
    assignments_created: Annotated[int, Field(ge=0, strict=True)]


class PlanPage(APIModel):
    items: list[Plan]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]

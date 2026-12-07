from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

from .common import APIModel
from .common import ResourceKind
from .common import ResourceStatus


class ResourceType(APIModel):
    id: UUID
    code: str
    name: str
    kind: ResourceKind
    unit: str


class ResourceCreate(APIModel):
    resource_type_id: UUID
    code: str
    name: str
    capacity: Annotated[int, Field(ge=1, strict=True)]
    status: ResourceStatus = ResourceStatus.available
    latitude: Annotated[float, Field(ge=-90, le=90, strict=True)] | None = None
    longitude: Annotated[float, Field(ge=-180, le=180, strict=True)] | None = None

    @model_validator(mode="after")
    def check_constraints(self):
        if not ((self.latitude is None) == (self.longitude is None)):
            raise ValueError('Coordinates must be paired')
        return self


class Resource(APIModel):
    id: UUID
    resource_type_id: UUID
    code: str
    name: str
    capacity: Annotated[int, Field(ge=1, strict=True)]
    status: ResourceStatus
    latitude: Annotated[float, Field(ge=-90, le=90, strict=True)] | None
    longitude: Annotated[float, Field(ge=-180, le=180, strict=True)] | None
    version: Annotated[int, Field(ge=1, strict=True)]

    @model_validator(mode="after")
    def check_constraints(self):
        if not ((self.latitude is None) == (self.longitude is None)):
            raise ValueError('Coordinates must be paired')
        return self


class ResourcePatch(APIModel):
    expected_version: Annotated[int, Field(ge=1, strict=True)]
    status: ResourceStatus = None  # omitted field; explicit null is rejected
    latitude: Annotated[float, Field(ge=-90, le=90, strict=True)] | None = None
    longitude: Annotated[float, Field(ge=-180, le=180, strict=True)] | None = None

    @model_validator(mode="after")
    def check_constraints(self):
        if not (("latitude" in self.model_fields_set) == ("longitude" in self.model_fields_set) and (self.latitude is None) == (self.longitude is None)):
            raise ValueError('Coordinates must be patched together')
        return self


class Inventory(APIModel):
    id: UUID
    resource_type_id: UUID
    site_code: str
    quantity_available: Annotated[int, Field(ge=0, strict=True)]
    latitude: Annotated[float, Field(ge=-90, le=90, strict=True)] | None
    longitude: Annotated[float, Field(ge=-180, le=180, strict=True)] | None
    version: Annotated[int, Field(ge=1, strict=True)]

    @model_validator(mode="after")
    def check_constraints(self):
        if not ((self.latitude is None) == (self.longitude is None)):
            raise ValueError('Coordinates must be paired')
        return self


class InventoryPatch(APIModel):
    expected_version: Annotated[int, Field(ge=1, strict=True)]
    quantity_available: Annotated[int, Field(ge=0, strict=True)]


class ResourceTypePage(APIModel):
    items: list[ResourceType]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]


class ResourcePage(APIModel):
    items: list[Resource]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]


class InventoryPage(APIModel):
    items: list[Inventory]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]

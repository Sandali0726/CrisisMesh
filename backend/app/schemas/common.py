from __future__ import annotations
from typing import Annotated, Literal, Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, AnyUrl, JsonValue, model_validator, field_validator
from enum import Enum

class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True, allow_inf_nan=False)



class Role(str, Enum):
    citizen = 'citizen'
    coordinator = 'coordinator'
    responder = 'responder'
    admin = 'admin'


class ReportStatus(str, Enum):
    submitted = 'submitted'
    processing = 'processing'
    processed = 'processed'
    failed = 'failed'
    pending_review = 'pending_review'
    linked = 'linked'


class JobStatus(str, Enum):
    pending = 'pending'
    running = 'running'
    completed = 'completed'
    failed = 'failed'


class IncidentStatus(str, Enum):
    detected = 'detected'
    under_review = 'under_review'
    verified = 'verified'
    assigned = 'assigned'
    in_progress = 'in_progress'
    resolved = 'resolved'
    rejected = 'rejected'


class Priority(str, Enum):
    p1 = 'p1'
    p2 = 'p2'
    p3 = 'p3'
    p4 = 'p4'
    unknown = 'unknown'


class ReviewStatus(str, Enum):
    pending = 'pending'
    approved = 'approved'
    rejected = 'rejected'


class ConflictStatus(str, Enum):
    unresolved = 'unresolved'
    resolved = 'resolved'
    dismissed = 'dismissed'


class ResourceStatus(str, Enum):
    available = 'available'
    reserved = 'reserved'
    assigned = 'assigned'
    in_use = 'in_use'
    unavailable = 'unavailable'


class PlanStatus(str, Enum):
    proposed = 'proposed'
    approved = 'approved'
    rejected = 'rejected'
    stale = 'stale'
    superseded = 'superseded'
    active = 'active'
    completed = 'completed'
    cancelled = 'cancelled'


class AssignmentStatus(str, Enum):
    reserved = 'reserved'
    assigned = 'assigned'
    in_progress = 'in_progress'
    completed = 'completed'
    cancelled = 'cancelled'


class SimulationStatus(str, Enum):
    draft = 'draft'
    completed = 'completed'
    failed = 'failed'


class ResourceKind(str, Enum):
    reusable = 'reusable'
    consumable = 'consumable'


class Health(APIModel):
    status: str


class Ready(APIModel):
    database: Literal['ok']


class Profile(APIModel):
    id: UUID
    display_name: str | None
    role: Role


class Principal(APIModel):
    id: UUID
    role: Role


class Check(APIModel):
    authorized: Literal[True]


class ErrorDetail(APIModel):
    code: str
    message: str
    details: dict[str, JsonValue] = None  # omitted field; explicit null is rejected


class Error(APIModel):
    detail: str | ErrorDetail | list[dict[str, JsonValue]]


class ProfilePage(APIModel):
    items: list[Profile]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]


class RoleUpdate(APIModel):
    role: Role


class Audit(APIModel):
    id: UUID
    actor_id: UUID | None
    action: str
    entity_type: str
    entity_id: UUID | None
    details: dict[str, JsonValue]
    created_at: AwareDatetime


class AuditPage(APIModel):
    items: list[Audit]
    total: Annotated[int, Field(ge=0, strict=True)]
    limit: Annotated[int, Field(ge=1, strict=True)]
    offset: Annotated[int, Field(ge=0, strict=True)]

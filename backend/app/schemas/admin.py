from datetime import datetime
from uuid import UUID
from typing import Any
from pydantic import BaseModel, ConfigDict
from app.core.security import Role

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Profile(StrictModel):
    id: UUID
    display_name: str | None
    role: Role

class RoleUpdate(StrictModel):
    role: Role

class Audit(StrictModel):
    id: UUID
    actor_id: UUID | None
    action: str
    entity_type: str
    entity_id: UUID | None
    details: dict[str, Any]
    created_at: datetime

class ProfilePage(StrictModel):
    items: list[Profile]
    total: int
    limit: int
    offset: int

class AuditPage(StrictModel):
    items: list[Audit]
    total: int
    limit: int
    offset: int

from uuid import UUID
from fastapi import APIRouter, Depends, Query
from app.core.security import Principal, Role, require_roles
from app.schemas.admin import Profile, ProfilePage, RoleUpdate, AuditPage
from app.services import admin_service

router = APIRouter(tags=['admin'], prefix='/admin')
admin_only = require_roles(Role.admin)

@router.get('/users', response_model=ProfilePage)
def users(limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0), user: Principal = Depends(admin_only)):
    return admin_service.list_users(user.id, limit, offset)

@router.patch('/users/{id}/role', response_model=Profile)
def update_role(id: UUID, body: RoleUpdate, user: Principal = Depends(admin_only)):
    return admin_service.change_role(user.id, id, body.role)

@router.get('/audit-logs', response_model=AuditPage)
def audit_logs(limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0), user: Principal = Depends(admin_only)):
    return admin_service.list_audit(user.id, limit, offset)

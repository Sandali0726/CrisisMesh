from enum import Enum
from uuid import UUID
import httpx
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from .config import settings
from .database import get_db

class Role(str, Enum):
    citizen = 'citizen'
    coordinator = 'coordinator'
    responder = 'responder'
    admin = 'admin'

class Principal(BaseModel):
    id: UUID
    role: Role

bearer = HTTPBearer(auto_error=False)

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> Principal:
    if not credentials:
        raise HTTPException(401, 'Bearer token required', headers={'WWW-Authenticate':'Bearer'})
    cfg = settings()
    try:
        response = httpx.get(str(cfg.supabase_url).rstrip('/') + '/auth/v1/user', headers={'apikey':cfg.supabase_publishable_key.get_secret_value(), 'Authorization':f'Bearer {credentials.credentials}'}, timeout=5, follow_redirects=False)
    except httpx.RequestError:
        raise HTTPException(503, 'Authentication service unavailable')
    if response.status_code in (400, 401, 403):
        raise HTTPException(401, 'Invalid or expired token', headers={'WWW-Authenticate':'Bearer'})
    if response.status_code != 200:
        raise HTTPException(503, 'Authentication service unavailable')
    try:
        user_id = UUID(response.json()['id'])
    except (ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(503, 'Invalid authentication service response')
    role = db.execute(text('SELECT role FROM public.profiles WHERE id = :id'), {'id':user_id}).scalar_one_or_none()
    if role is None:
        raise HTTPException(403, 'Application profile not provisioned')
    try:
        validated_role = Role(role)
    except (ValueError, TypeError):
        raise HTTPException(403, 'Invalid application role') from None
    return Principal(id=user_id, role=validated_role)

def require_roles(*roles: Role):
    def check(user: Principal = Depends(current_user)) -> Principal:
        if user.role not in roles:
            raise HTTPException(403, 'Insufficient permissions')
        return user
    return check

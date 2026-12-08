from uuid import UUID

from fastapi import APIRouter, Depends, Query

from ...core.security import Role, require_roles
from ...schemas.incident import IncidentPage, Incident, IncidentReport, IncidentReportPage, ClaimPage, ConflictPage, Review, Resolve, Resolved, Version
from ...services import incident_service as svc

router = APIRouter(tags=["incidents"])
coordinator = require_roles(Role.coordinator)


@router.get('/incidents', response_model=IncidentPage, operation_id='get_incidents')
def listing(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user=Depends(coordinator)):
    return svc.page(limit, offset)


@router.get('/incidents/{id}', response_model=Incident, operation_id='get_incidents_id')
def detail(id: UUID, user=Depends(require_roles(Role.coordinator, Role.responder))):
    return svc.detail(id, user)


@router.get('/incidents/{id}/reports', response_model=IncidentReportPage, operation_id='get_incidents_id_reports')
def reports(id: UUID, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user=Depends(coordinator)):
    return svc.report_links(id, limit, offset)


@router.get('/incidents/{id}/claims', response_model=ClaimPage, operation_id='get_incidents_id_claims')
def claims(id: UUID, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user=Depends(coordinator)):
    return svc.claims(id, limit, offset)


@router.get('/incidents/{id}/conflicts', response_model=ConflictPage, operation_id='get_incidents_id_conflicts')
def conflicts(id: UUID, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user=Depends(coordinator)):
    return svc.conflicts(id, limit, offset)


@router.patch('/incidents/{id}/reports/{report_id}/review', response_model=IncidentReport, operation_id='patch_incidents_id_reports_report_id_review')
def review(id: UUID, report_id: UUID, body: Review, user=Depends(coordinator)):
    return svc.review_report(id, report_id, body, user)


@router.patch('/incidents/{id}/conflicts/{conflict_id}/resolve', response_model=Resolved, operation_id='patch_incidents_id_conflicts_conflict_id_resolve')
def resolve(id: UUID, conflict_id: UUID, body: Resolve, user=Depends(coordinator)):
    return svc.resolve_conflict(id, conflict_id, body, user)


@router.post('/incidents/{id}/verify', response_model=Incident, operation_id='post_incidents_id_verify')
def verify(id: UUID, body: Version, user=Depends(coordinator)):
    return svc.set_lifecycle(id, body, user, 'verified')


@router.post('/incidents/{id}/reject', response_model=Incident, operation_id='post_incidents_id_reject')
def reject(id: UUID, body: Version, user=Depends(coordinator)):
    return svc.set_lifecycle(id, body, user, 'rejected')

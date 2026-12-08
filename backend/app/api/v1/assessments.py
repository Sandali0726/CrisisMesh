from uuid import UUID

from fastapi import APIRouter, Depends, Query

from ...core.security import Role, require_roles
from ...schemas.assessment import Assessment, Confirm, Demand, DemandPage, DemandUpdate
from ...schemas.incident import Version
from ...services import incident_service as svc

router = APIRouter(tags=["assessments"])
coordinator = require_roles(Role.coordinator)


@router.get('/incidents/{id}/assessment', response_model=Assessment, operation_id='get_incidents_id_assessment')
def get_assessment(id: UUID, user=Depends(coordinator)):
    return svc.assessment(id)


@router.post('/incidents/{id}/assessment/generate', response_model=Assessment, operation_id='post_incidents_id_assessment_generate')
def generate_assessment(id: UUID, body: Version, user=Depends(coordinator)):
    return svc.generate_assessment(id, body.expected_version, user)


@router.patch('/incidents/{id}/assessment/confirm', response_model=Assessment, operation_id='patch_incidents_id_assessment_confirm')
def confirm_assessment(id: UUID, body: Confirm, user=Depends(coordinator)):
    return svc.confirm_assessment(id, body, user)


@router.get('/incidents/{id}/demands', response_model=DemandPage, operation_id='get_incidents_id_demands')
def get_demands(id: UUID, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user=Depends(coordinator)):
    return svc.demands(id, limit, offset)


@router.put('/incidents/{id}/demands/{resource_type_id}', response_model=Demand, operation_id='put_incidents_id_demands_resource_type_id')
def update_demand(id: UUID, resource_type_id: UUID, body: DemandUpdate, user=Depends(coordinator)):
    return svc.upsert_demand(id, resource_type_id, body, user)

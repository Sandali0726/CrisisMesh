from uuid import UUID

from fastapi import APIRouter, Depends, Query

from ...core.security import Role, require_roles
from ...schemas.extraction import Extraction, Job, JobPage
from ...services import report_service as svc

router = APIRouter(tags=["processing"])
coordinator = require_roles(Role.coordinator)


@router.get('/reports/{id}/extraction', response_model=Extraction, operation_id='get_reports_id_extraction')
def extraction(id: UUID, user=Depends(coordinator)):
    return svc.extraction(user, id)


@router.get('/processing/jobs', response_model=JobPage, operation_id='get_processing_jobs')
def listing(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user=Depends(coordinator)):
    return svc.jobs(user, limit, offset)


@router.get('/processing/jobs/{id}', response_model=Job, operation_id='get_processing_jobs_id')
def detail(id: UUID, user=Depends(coordinator)):
    return svc.job(user, id)


@router.post('/reports/{id}/retry-processing', response_model=Job, status_code=202, operation_id='post_reports_id_retry_processing')
def retry(id: UUID, user=Depends(coordinator)):
    return svc.retry_processing(user, id)

from uuid import UUID
from fastapi import APIRouter,Depends,Query
from sqlalchemy import text
from ...core.security import Role,require_roles
from ...core.transactions import transaction
from ...core.exceptions import BusinessError
from ...schemas.extraction import Job,JobPage,Extraction
router=APIRouter(tags=['processing'],dependencies=[Depends(require_roles(Role.coordinator))])
COL='id,report_id,status,attempt_count,max_attempts,available_at'
def one(db,sql,p):
    r=db.execute(text(sql),p).mappings().one_or_none()
    if r is None: raise BusinessError(404,'NOT_FOUND','Record not found')
    return dict(r)
@router.get('/reports/{id}/extraction',response_model=Extraction,operation_id='get_reports_id_extraction')
def extraction(id:UUID):
    with transaction() as db: return one(db,'SELECT report_id,model_name,language,normalized_text,incident_type,people_count,resource_needs,urgency_signals,image_observations,evidence_refs FROM public.report_extractions WHERE report_id=:id',{'id':id})
@router.get('/processing/jobs',response_model=JobPage,operation_id='get_processing_jobs')
def listing(limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    with transaction() as db: return dict(items=[dict(r) for r in db.execute(text(f'SELECT {COL} FROM public.processing_jobs ORDER BY created_at DESC,id LIMIT :l OFFSET :o'),{'l':limit,'o':offset}).mappings()],total=db.execute(text('SELECT count(*) FROM public.processing_jobs')).scalar_one(),limit=limit,offset=offset)
@router.get('/processing/jobs/{id}',response_model=Job,operation_id='get_processing_jobs_id')
def detail(id:UUID):
    with transaction() as db: return one(db,f'SELECT {COL} FROM public.processing_jobs WHERE id=:id',{'id':id})
@router.post('/reports/{id}/retry-processing',response_model=Job,status_code=202,operation_id='post_reports_id_retry_processing')
def retry(id:UUID):
    with transaction() as db:
        row=one(db,f'SELECT {COL} FROM public.processing_jobs WHERE report_id=:id AND job_type=\'process_report\' FOR UPDATE',{'id':id})
        if row['status']!='failed': raise BusinessError(409,'NOT_FAILED','Only failed jobs may be retried')
        result=one(db,f"UPDATE public.processing_jobs SET status='pending',attempt_count=0,available_at=now(),completed_at=NULL,last_error=NULL,locked_at=NULL,lease_owner=NULL WHERE id=:id RETURNING {COL}",{'id':row['id']})
        db.execute(text("UPDATE public.reports SET status='submitted',updated_at=now() WHERE id=:id"),{'id':id}); return result

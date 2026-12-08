from hashlib import sha256
from uuid import uuid4
from sqlalchemy import text
from ..core.transactions import transaction
from ..core.exceptions import BusinessError
from ..repositories import report_repository as repo, job_repository
from . import storage_service as storage

def create(user,body,key):
    args=body.model_dump(); args['uid']=user.id; args['key']=sha256(f'{user.id}:{key}'.encode()).hexdigest() if key else None
    with transaction() as db:
        row=db.execute(text('''INSERT INTO public.reports(reporter_id,description,reported_language,latitude,longitude,observed_at,idempotency_key) VALUES (:uid,:description,:reported_language,:latitude,:longitude,:observed_at,:key) ON CONFLICT(idempotency_key) DO NOTHING RETURNING id,reference_code,status,created_at'''),args).mappings().one_or_none()
        if row: return dict(row)
        existing=db.execute(text(f'SELECT {repo.FIELDS} FROM public.reports WHERE idempotency_key=:key AND reporter_id=:uid'),args).mappings().one()
        if any(existing[k]!=v for k,v in body.model_dump().items()): raise BusinessError(409,'IDEMPOTENCY_CONFLICT','Key already used for different report')
        return {k:existing[k] for k in ('id','reference_code','status','created_at')}
def detail(user,id):
    with transaction() as db: return repo.get(db,id,user)
def listing(user,limit,offset):
    with transaction() as db: return repo.page(db,user,limit,offset)
def progress(user,id,submit=False):
    with transaction() as db:
        row=repo.get(db,id,user,lock=submit); status=repo.job(db,id)
        if submit and status is None:
            job_repository.enqueue(db,id); status='pending'
        return dict(report_id=id,status=row['status'],processing_status=status)
def add_media(user,id,data,mime):
    storage.validate(data,mime)
    with transaction() as db:
        repo.get(db,id,user,lock=True)
        if repo.job(db,id) is not None: raise BusinessError(409,'REPORT_FINALIZED','Report already finalized')
        # Content-derived path permits retry after a lost HTTP response.
        path=f'{id}/{sha256(data).hexdigest()}.{storage.MIMES[mime]}'
        row=db.execute(text('SELECT id,report_id,mime_type FROM public.report_media WHERE storage_path=:path'),{'path':path}).mappings().one_or_none()
        if row is None:
            count=db.execute(text('SELECT count(*) FROM public.report_media WHERE report_id=:id'),{'id':id}).scalar_one()
            if count>=5: raise BusinessError(409,'MEDIA_LIMIT','Maximum five images')
            storage.upload(path,data,mime)
            row=db.execute(text('INSERT INTO public.report_media(id,report_id,storage_path,mime_type) VALUES (:mid,:id,:path,:mime) RETURNING id,report_id,mime_type'),{'mid':uuid4(),'id':id,'path':path,'mime':mime}).mappings().one()
        return dict(row,status='uploaded',signed_url=None)
def media(user,id,limit,offset):
    with transaction() as db:
        repo.get(db,id,user)
        total=db.execute(text('SELECT count(*) FROM public.report_media WHERE report_id=:id'),{'id':id}).scalar_one()
        rows=db.execute(text('SELECT id,report_id,mime_type,storage_path FROM public.report_media WHERE report_id=:id ORDER BY created_at,id LIMIT :limit OFFSET :offset'),dict(id=id,limit=limit,offset=offset)).mappings().all()
    return dict(items=[dict(id=r['id'],report_id=id,mime_type=r['mime_type'],status='uploaded',signed_url=storage.signed(r['storage_path'])) for r in rows],total=total,limit=limit,offset=offset)

def extraction(user,id):
    with transaction() as db:
        repo.get(db,id,user)
        row=db.execute(text('''SELECT report_id,model_name,language,normalized_text,incident_type,people_count,
          resource_needs,urgency_signals,image_observations,evidence_refs
          FROM public.report_extractions WHERE report_id=:id'''),{'id':id}).mappings().one_or_none()
        if row is None: raise BusinessError(404,'EXTRACTION_NOT_FOUND','No extraction exists for this report')
    return dict(row)

def jobs(user,limit,offset):
    with transaction() as db:
        total=db.execute(text("SELECT count(*) FROM public.processing_jobs WHERE job_type='process_report'")).scalar_one()
        rows=db.execute(text("""SELECT id,report_id,status,attempt_count,max_attempts,available_at
          FROM public.processing_jobs WHERE job_type='process_report'
          ORDER BY created_at DESC,id DESC LIMIT :limit OFFSET :offset"""),{'limit':limit,'offset':offset}).mappings().all()
    return dict(items=[dict(r) for r in rows],total=total,limit=limit,offset=offset)

def job(user,id):
    with transaction() as db:
        row=db.execute(text("""SELECT id,report_id,status,attempt_count,max_attempts,available_at
          FROM public.processing_jobs WHERE id=:id AND job_type='process_report'"""),{'id':id}).mappings().one_or_none()
        if row is None: raise BusinessError(404,'JOB_NOT_FOUND','Processing job not found')
    return dict(row)

def retry_processing(user,id):
    with transaction() as db:
        repo.get(db,id,user)
        row=db.execute(text("""UPDATE public.processing_jobs SET status='pending',attempt_count=0,available_at=now(),
          locked_at=NULL,lease_owner=NULL,last_error=NULL,completed_at=NULL
          WHERE report_id=:id AND job_type='process_report' AND status IN ('failed','pending')
          RETURNING id,report_id,status,attempt_count,max_attempts,available_at"""),{'id':id}).mappings().one_or_none()
        if row is None:
            existing=db.execute(text("SELECT status FROM public.processing_jobs WHERE report_id=:id AND job_type='process_report'"),{'id':id}).scalar_one_or_none()
            if existing in ('running','completed'): raise BusinessError(409,'JOB_NOT_RETRYABLE','Processing job is already active or complete')
            jid=job_repository.enqueue(db,id)
            row=db.execute(text("SELECT id,report_id,status,attempt_count,max_attempts,available_at FROM public.processing_jobs WHERE id=:id"),{'id':jid}).mappings().one()
    return dict(row)

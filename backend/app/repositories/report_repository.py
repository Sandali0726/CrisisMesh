from sqlalchemy import text
from ..core.exceptions import BusinessError
from ..core.security import Role
FIELDS='id, reference_code, status, created_at, description, reported_language, latitude, longitude, observed_at, updated_at'
def get(db, id, user, lock=False):
    row=db.execute(text(f'SELECT {FIELDS}, reporter_id FROM public.reports WHERE id=:id'+(' FOR UPDATE' if lock else '')),{'id':id}).mappings().one_or_none()
    if row is None or (user.role==Role.citizen and row['reporter_id']!=user.id):
        raise BusinessError(404,'REPORT_NOT_FOUND','Report not found')
    if user.role==Role.coordinator and job(db,id) is None:
        raise BusinessError(404,'REPORT_NOT_FOUND','Report not found')
    return {k:v for k,v in row.items() if k!='reporter_id'}
def job(db,id):
    return db.execute(text("SELECT status FROM public.processing_jobs WHERE report_id=:id AND job_type='process_report'"),{'id':id}).scalar_one_or_none()
def page(db,user,limit,offset):
    where=' WHERE reporter_id=:uid' if user.role==Role.citizen else " WHERE EXISTS (SELECT 1 FROM public.processing_jobs j WHERE j.report_id=reports.id AND j.job_type='process_report')"
    args={'uid':user.id,'limit':limit,'offset':offset}
    total=db.execute(text('SELECT count(*) FROM public.reports'+where),args).scalar_one()
    rows=db.execute(text(f'SELECT {FIELDS} FROM public.reports'+where+' ORDER BY created_at DESC,id DESC LIMIT :limit OFFSET :offset'),args).mappings().all()
    return dict(items=[dict(r) for r in rows],total=total,limit=limit,offset=offset)

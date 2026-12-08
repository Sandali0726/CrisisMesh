from fastapi import APIRouter, Depends
from sqlalchemy import text
from ...core.security import Role, require_roles
from ...core.transactions import transaction
from ...schemas.dashboard import Overview, Map, Analytics, Activity
from ...schemas.common import Priority, IncidentStatus
router = APIRouter(tags=['dashboard'], dependencies=[Depends(require_roles(Role.coordinator))])

@router.get('/dashboard/overview', response_model=Overview)
def overview():
    with transaction() as db:
        return dict(db.execute(text('''SELECT
        (SELECT count(*) FROM public.reports r WHERE EXISTS (SELECT 1 FROM public.processing_jobs j WHERE j.report_id=r.id)) AS total_reports,
        (SELECT count(*) FROM public.incidents WHERE status NOT IN ('resolved','rejected')) AS active_incidents,
        (SELECT count(*) FROM public.incidents WHERE priority='p1' AND status NOT IN ('resolved','rejected')) AS critical_incidents,
        (SELECT count(*) FROM public.incidents WHERE status IN ('detected','under_review')) AS pending_verification,
        (SELECT count(*) FROM public.incident_conflicts WHERE status='unresolved') AS unresolved_conflicts,
        (SELECT count(*) FROM public.resources WHERE status='available') AS available_resources,
        (SELECT count(*) FROM public.assignments WHERE status IN ('reserved','assigned','in_progress')) AS active_assignments,
        (SELECT count(*) FROM public.allocation_plans WHERE status='proposed') AS pending_allocation_plans''')).mappings().one())

@router.get('/dashboard/map', response_model=Map)
def map_data(priority: Priority | None=None, status: IncidentStatus | None=None):
    with transaction() as db:
        rows=db.execute(text('''SELECT id,title,priority,status,latitude,longitude,incident_type FROM public.incidents
        WHERE (CAST(:p AS text) IS NULL OR priority::text=:p) AND (CAST(:s AS text) IS NULL OR status::text=:s)
        ORDER BY created_at DESC,id'''), {'p':priority.value if priority else None,'s':status.value if status else None}).mappings()
        return {'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'Point','coordinates':[r['longitude'],r['latitude']]},'properties':{'id':str(r['id']),'title':r['title'],'priority':r['priority'],'status':r['status'],'incident_type':r['incident_type']}} for r in rows]}

@router.get('/dashboard/analytics', response_model=Analytics)
def analytics():
    with transaction() as db:
        counts={p.value:0 for p in Priority}
        counts.update(dict(db.execute(text('SELECT priority::text,count(*) FROM public.incidents GROUP BY priority')).all()))
        return {'priority_counts':counts}

@router.get('/dashboard/activity', response_model=Activity)
def activity():
    with transaction() as db:
        rows=db.execute(text('SELECT id,action,entity_type,entity_id,created_at FROM public.audit_logs ORDER BY created_at DESC,id DESC LIMIT 30')).mappings()
        return {'items':[{'id':str(r['id']),'action':r['action'],'entity_type':r['entity_type'],'entity_id':str(r['entity_id']) if r['entity_id'] else None,'created_at':r['created_at'].isoformat()} for r in rows]}

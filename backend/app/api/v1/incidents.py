from uuid import UUID
from fastapi import APIRouter,Depends,Query
from sqlalchemy import text
import json
from ...core.security import Role,require_roles
from ...core.transactions import transaction
from ...core.exceptions import BusinessError
from ...schemas.incident import Incident,IncidentPage,IncidentReport,IncidentReportPage,ClaimPage,ConflictPage,Review,Resolve,Resolved,Version
from ...services.audit_service import record_audit
from .processing import one
router=APIRouter(tags=['incidents']); coordinator=require_roles(Role.coordinator)
BASE="""SELECT i.id,i.title,i.incident_type,i.status,i.priority,i.latitude,i.longitude,i.version,(SELECT count(*) FROM public.incident_reports WHERE incident_id=i.id AND review_status<>'rejected') AS report_count,(SELECT count(*) FROM public.incident_conflicts WHERE incident_id=i.id AND status='unresolved') AS unresolved_conflict_count,jsonb_build_object('minimum_reported',(SELECT min((value_json->>'value')::int) FROM public.incident_claims WHERE incident_id=i.id AND field_name='people_count'),'maximum_reported',(SELECT max((value_json->>'value')::int) FROM public.incident_claims WHERE incident_id=i.id AND field_name='people_count'),'confirmed',NULL) AS people_count_summary FROM public.incidents i"""
def detail(db,id): return one(db,BASE+' WHERE i.id=:id',{'id':id})
def lock(db,id,version):
    db.execute(text('SELECT pg_advisory_xact_lock(91302742)'))
    row=one(db,'SELECT id,version,status FROM public.incidents WHERE id=:id FOR UPDATE',{'id':id})
    if row['version']!=version: raise BusinessError(409,'STALE_VERSION','Reload incident')
    if row['status'] not in ('detected','under_review','verified'): raise BusinessError(409,'INCIDENT_LOCKED','Incident is operational or closed')
    return row

def bump(db,id,user,action):
    v=db.execute(text('UPDATE public.incidents SET version=version+1,updated_at=now() WHERE id=:id RETURNING version'),{'id':id}).scalar_one()
    record_audit(db,actor_id=user.id,action=action,entity_type='incident',entity_id=id);return v

def page(db,sql,count,p,limit,offset):
    return dict(items=[dict(r) for r in db.execute(text(sql+' LIMIT :l OFFSET :o'),{**p,'l':limit,'o':offset}).mappings()],total=db.execute(text(count),p).scalar_one(),limit=limit,offset=offset)
@router.get('/incidents',response_model=IncidentPage,operation_id='get_incidents')
def listing(user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    with transaction() as db:return page(db,BASE+' ORDER BY i.created_at DESC,i.id','SELECT count(*) FROM public.incidents',{},limit,offset)
@router.get('/incidents/{id}',response_model=Incident,operation_id='get_incidents_id')
def get(id:UUID,user=Depends(require_roles(Role.coordinator,Role.responder))):
    with transaction() as db:
        if user.role==Role.responder:
            one(db,"SELECT id FROM public.assignments WHERE incident_id=:id AND assigned_to=:u AND status IN ('assigned','in_progress') LIMIT 1",{'id':id,'u':user.id})
        return detail(db,id)
@router.get('/incidents/{id}/reports',response_model=IncidentReportPage,operation_id='get_incidents_id_reports')
def reports(id:UUID,user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    with transaction() as db:
        detail(db,id);return page(db,'SELECT incident_id,report_id,relationship,similarity_score,review_status FROM public.incident_reports WHERE incident_id=:id ORDER BY report_id','SELECT count(*) FROM public.incident_reports WHERE incident_id=:id',{'id':id},limit,offset)
CLAIMS='id,report_id,field_name,value_json,observed_at,evidence_ref'
@router.get('/incidents/{id}/claims',response_model=ClaimPage,operation_id='get_incidents_id_claims')
def claims(id:UUID,user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    with transaction() as db:
        detail(db,id);return page(db,f'SELECT {CLAIMS} FROM public.incident_claims WHERE incident_id=:id ORDER BY created_at,id','SELECT count(*) FROM public.incident_claims WHERE incident_id=:id',{'id':id},limit,offset)
@router.get('/incidents/{id}/conflicts',response_model=ConflictPage,operation_id='get_incidents_id_conflicts')
def conflicts(id:UUID,user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    with transaction() as db:
        detail(db,id);p=page(db,'SELECT id,field_name,status,resolution_json,resolution_note FROM public.incident_conflicts WHERE incident_id=:id ORDER BY created_at,id','SELECT count(*) FROM public.incident_conflicts WHERE incident_id=:id',{'id':id},limit,offset)
        for f in p['items']:f['claims']=[dict(r) for r in db.execute(text('SELECT '+','.join('c.'+k for k in CLAIMS.split(','))+' FROM public.incident_claims c JOIN public.conflict_claims cc ON cc.claim_id=c.id WHERE cc.conflict_id=:f'),{'f':f['id']}).mappings()]
        return p
@router.patch('/incidents/{id}/reports/{report_id}/review',response_model=IncidentReport,operation_id='patch_incidents_id_reports_report_id_review')
def review(id:UUID,report_id:UUID,body:Review,user=Depends(coordinator)):
    with transaction() as db:
        lock(db,id,body.expected_version);r=one(db,"UPDATE public.incident_reports SET review_status=CAST(:s AS public.review_status),reviewed_by=:u,reviewed_at=now() WHERE incident_id=:id AND report_id=:r AND review_status='pending' RETURNING incident_id,report_id,relationship,similarity_score,review_status",{'id':id,'r':report_id,'s':body.review_status,'u':user.id});bump(db,id,user,'report_reviewed');return r
@router.patch('/incidents/{id}/conflicts/{conflict_id}/resolve',response_model=Resolved,operation_id='patch_incidents_id_conflicts_conflict_id_resolve')
def resolve(id:UUID,conflict_id:UUID,body:Resolve,user=Depends(coordinator)):
    with transaction() as db:
        lock(db,id,body.expected_version);one(db,"UPDATE public.incident_conflicts SET status='resolved',resolution_json=CAST(:v AS jsonb),resolution_note=:n,resolved_by=:u,resolved_at=now() WHERE id=:f AND incident_id=:id AND status='unresolved' RETURNING id",{'id':id,'f':conflict_id,'v':json.dumps(body.resolution_json),'n':body.resolution_note,'u':user.id});return dict(status='resolved',incident_version=bump(db,id,user,'conflict_resolved'),resolution_json=body.resolution_json)
def finalize(id,body,user,status):
    with transaction() as db:
        row=lock(db,id,body.expected_version)
        if row['status'] not in ('detected','under_review'):raise BusinessError(409,'ALREADY_REVIEWED','Incident already reviewed')
        if status=='verified':
            if db.execute(text("SELECT EXISTS(SELECT 1 FROM public.incident_reports WHERE incident_id=:id AND review_status='pending') OR EXISTS(SELECT 1 FROM public.incident_conflicts WHERE incident_id=:id AND status='unresolved') OR NOT EXISTS(SELECT 1 FROM public.incident_reports WHERE incident_id=:id AND review_status='approved')"),{'id':id}).scalar_one():raise BusinessError(409,'REVIEW_REQUIRED','Approve evidence and resolve conflicts first')
        db.execute(text('UPDATE public.incidents SET status=CAST(:s AS public.incident_status),verified_by=:u,verified_at=now() WHERE id=:id'),{'s':status,'u':user.id,'id':id})
        if status=='verified':db.execute(text("UPDATE public.reports SET status='linked',updated_at=now() WHERE id IN (SELECT report_id FROM public.incident_reports WHERE incident_id=:id AND review_status='approved')"),{'id':id})
        bump(db,id,user,'incident_'+status);return detail(db,id)
@router.post('/incidents/{id}/verify',response_model=Incident,operation_id='post_incidents_id_verify')
def verify(id:UUID,body:Version,user=Depends(coordinator)):return finalize(id,body,user,'verified')
@router.post('/incidents/{id}/reject',response_model=Incident,operation_id='post_incidents_id_reject')
def reject(id:UUID,body:Version,user=Depends(coordinator)):return finalize(id,body,user,'rejected')

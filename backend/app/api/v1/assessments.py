from uuid import UUID
from fastapi import APIRouter,Depends,Query
from sqlalchemy import text
import json
from ...core.security import Role,require_roles
from ...core.transactions import transaction
from ...core.exceptions import BusinessError
from ...schemas.assessment import Assessment,Confirm,Demand,DemandPage,DemandUpdate
from ...schemas.incident import Version
from ...algorithms.priority import assess
from ...algorithms.demand import estimate
from .incidents import lock,bump,page,detail
from .processing import one
router=APIRouter(tags=['assessments']); coordinator=require_roles(Role.coordinator)
COL='suggested_priority,confirmed_priority,rationale,evidence_refs'
def latest(db,id):return one(db,f'SELECT {COL} FROM public.incident_assessments WHERE incident_id=:id ORDER BY created_at DESC,id DESC LIMIT 1',{'id':id})
@router.get('/incidents/{id}/assessment',response_model=Assessment,operation_id='get_incidents_id_assessment')
def get(id:UUID,user=Depends(coordinator)):
    with transaction() as db:return latest(db,id)
@router.post('/incidents/{id}/assessment/generate',response_model=Assessment,operation_id='post_incidents_id_assessment_generate')
def generate(id:UUID,body:Version,user=Depends(coordinator)):
    with transaction() as db:
        lock(db,id,body.expected_version)
        counts=list(db.execute(text("SELECT DISTINCT (c.value_json->>'value')::int FROM public.incident_claims c JOIN public.incident_reports r ON r.incident_id=c.incident_id AND r.report_id=c.report_id WHERE c.incident_id=:id AND c.field_name='people_count' AND r.review_status='approved'"),{'id':id}).scalars())
        factors={'people':(min(counts)/max(20,min(counts)),max(counts)/max(20,max(counts)))} if counts else {}
        a=assess(factors);p=a.model_dump(mode='json');p.update(id=id,u=user.id,refs=json.dumps(p['evidence_refs']))
        db.execute(text('INSERT INTO public.incident_assessments(incident_id,suggested_priority,rationale,evidence_refs,assessed_by) VALUES (:id,CAST(:suggested_priority AS public.priority_level),:rationale,CAST(:refs AS jsonb),:u)'),p)
        d=estimate(counts,expected_version=body.expected_version)
        if d:
            db.execute(text("""INSERT INTO public.incident_demands(incident_id,resource_type_id,low_quantity,expected_quantity,high_quantity,source) SELECT :id,id,:lo,:mid,:hi,'unverified_estimate' FROM public.resource_types WHERE code='BOAT' AND unit='persons' ON CONFLICT(incident_id,resource_type_id) DO UPDATE SET low_quantity=EXCLUDED.low_quantity,expected_quantity=EXCLUDED.expected_quantity,high_quantity=EXCLUDED.high_quantity WHERE incident_demands.verified_by IS NULL"""),{'id':id,'lo':d.low_quantity,'mid':d.expected_quantity,'hi':d.high_quantity})
        bump(db,id,user,'assessment_generated');return a
@router.patch('/incidents/{id}/assessment/confirm',response_model=Assessment,operation_id='patch_incidents_id_assessment_confirm')
def confirm(id:UUID,body:Confirm,user=Depends(coordinator)):
    with transaction() as db:
        lock(db,id,body.expected_version);a=latest(db,id)
        p={'id':id,'s':a['suggested_priority'],'p':body.confirmed_priority.value,'r':body.rationale,'u':user.id,'e':json.dumps(a['evidence_refs'])}
        db.execute(text('INSERT INTO public.incident_assessments(incident_id,suggested_priority,confirmed_priority,rationale,evidence_refs,assessed_by) VALUES (:id,CAST(:s AS public.priority_level),CAST(:p AS public.priority_level),:r,CAST(:e AS jsonb),:u)'),p)
        db.execute(text('UPDATE public.incidents SET priority=CAST(:p AS public.priority_level) WHERE id=:id'),p);bump(db,id,user,'priority_confirmed');return latest(db,id)
BASE='SELECT d.low_quantity,d.expected_quantity,d.high_quantity,d.resource_type_id,t.code AS resource_code,t.unit,d.source,i.version AS incident_version FROM public.incident_demands d JOIN public.resource_types t ON t.id=d.resource_type_id JOIN public.incidents i ON i.id=d.incident_id WHERE d.incident_id=:id'
@router.get('/incidents/{id}/demands',response_model=DemandPage,operation_id='get_incidents_id_demands')
def demands(id:UUID,user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    with transaction() as db:detail(db,id);return page(db,BASE+' ORDER BY t.code','SELECT count(*) FROM public.incident_demands WHERE incident_id=:id',{'id':id},limit,offset)
@router.put('/incidents/{id}/demands/{resource_type_id}',response_model=Demand,operation_id='put_incidents_id_demands_resource_type_id')
def update(id:UUID,resource_type_id:UUID,body:DemandUpdate,user=Depends(coordinator)):
    with transaction() as db:
        lock(db,id,body.expected_version);p=body.model_dump();p.update(id=id,t=resource_type_id,u=user.id)
        one(db,'SELECT id FROM public.resource_types WHERE id=:t',p)
        db.execute(text("""INSERT INTO public.incident_demands(incident_id,resource_type_id,low_quantity,expected_quantity,high_quantity,source,verified_by) VALUES (:id,:t,:low_quantity,:expected_quantity,:high_quantity,'coordinator_verified',:u) ON CONFLICT(incident_id,resource_type_id) DO UPDATE SET low_quantity=EXCLUDED.low_quantity,expected_quantity=EXCLUDED.expected_quantity,high_quantity=EXCLUDED.high_quantity,source=EXCLUDED.source,verified_by=EXCLUDED.verified_by"""),p)
        bump(db,id,user,'demand_verified');return one(db,BASE+' AND d.resource_type_id=:t',p)

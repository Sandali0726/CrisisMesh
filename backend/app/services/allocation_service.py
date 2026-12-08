import json
from sqlalchemy import text
from ..core.exceptions import BusinessError
from ..algorithms.optimizer import optimize
from ..algorithms.snapshot import snapshot_hash
from ..algorithms.similarity import distance_km
from .audit_service import record_audit

def rows(db,sql,p=None):
    return [dict(r) for r in db.execute(text(sql),p or {}).mappings()]
def one(db,sql,p=None):
    r=rows(db,sql,p)
    if not r: raise BusinessError(404,'NOT_FOUND','Record not found')
    return r[0]
def guard(db): db.execute(text('SELECT pg_advisory_xact_lock(91302742)'))
def fail(msg): raise BusinessError(409,'ALLOCATION_CONFLICT',msg)
def serial(v): return json.loads(json.dumps(v,default=str))
def dump(v): return json.dumps(v,allow_nan=False)
def snapshot(db,req):
    guard(db)
    p={'ids':list(req.incident_ids)}
    incidents=rows(db,"SELECT id,status,priority,version,latitude,longitude FROM public.incidents WHERE id=ANY(:ids) ORDER BY id FOR UPDATE",p)
    if len(incidents)!=len(req.incident_ids): fail('Incident missing')
    for i in incidents:
        a=rows(db,'SELECT confirmed_priority FROM public.incident_assessments WHERE incident_id=:id ORDER BY created_at DESC,id DESC LIMIT 1',i)
        if i['status']!='verified' or i['priority']=='unknown' or not a or a[0]['confirmed_priority']!=i['priority']: fail('Incident needs verified priority')
        if rows(db,"SELECT id FROM public.incident_conflicts WHERE incident_id=:id AND status='unresolved' LIMIT 1",i): fail('Resolve conflicts first')
    demands=rows(db,'SELECT incident_id,resource_type_id,low_quantity,expected_quantity,high_quantity,verified_by FROM public.incident_demands WHERE incident_id=ANY(:ids) AND verified_by IS NOT NULL ORDER BY incident_id,resource_type_id',p)
    if {d['incident_id'] for d in demands}!={i['id'] for i in incidents}: fail('Each incident needs verified demand')
    types=rows(db,'SELECT id,code,kind,unit,1 AS penalty FROM public.resource_types ORDER BY id')
    resources=rows(db,"SELECT id,resource_type_id,code,capacity,status,latitude,longitude,version FROM public.resources WHERE status='available' ORDER BY id FOR UPDATE")
    inventory=rows(db,'SELECT id,resource_type_id,quantity_available,latitude,longitude,version FROM public.resource_inventory ORDER BY id FOR UPDATE')
    edges=[]; keys={(d['incident_id'],d['resource_type_id']) for d in demands}
    for i in incidents:
        for r in resources+inventory:
            if (i['id'],r['resource_type_id']) in keys and r['latitude'] is not None:
                edges.append(dict(incident_id=i['id'],source_id=r['id'],cost=distance_km((i['latitude'],i['longitude']),(r['latitude'],r['longitude']))))
    return serial(dict(request=req.model_dump(mode='json'),incidents=incidents,types=types,resources=resources,inventory=inventory,demands=demands,edges=edges))
def solve(s):
    try: result=optimize(s)
    except ValueError as e: raise BusinessError(422,'INVALID_SNAPSHOT',str(e)) from e
    except ImportError as e: raise BusinessError(503,'SOLVER_UNAVAILABLE','Install OR-Tools') from e
    if result['metrics'] is None: raise BusinessError(503,'NO_SOLUTION','Solver did not produce a usable solution')
    return result

def plan(db,id,lock=False):
    r=one(db,'SELECT id,status,solver_status,snapshot_version,metrics,explanation FROM public.allocation_plans WHERE id=:id'+(' FOR UPDATE' if lock else ''),{'id':id})
    r['items']=r['explanation']['items'];return r

def create(db,s,result,user):
    e={**result['explanation'],'snapshot':s,'items':result['items'],'travel_note':'Straight-line distance, not safe route guidance'}
    p=dict(s=result['snapshot_version'],solver=result['solver_status'],obj=result['objective_value'],m=dump(result['metrics']),e=dump(e),u=user.id)
    id=db.execute(text('INSERT INTO public.allocation_plans(snapshot_version,solver_status,objective_value,metrics,explanation,created_by) VALUES (:s,:solver,:obj,CAST(:m AS jsonb),CAST(:e AS jsonb),:u) RETURNING id'),p).scalar_one()
    for item in result['items']:
        db.execute(text('INSERT INTO public.allocation_items(plan_id,incident_id,resource_id,inventory_id,quantity) VALUES (:p,:incident_id,:resource_id,:inventory_id,:quantity)'),dict(item,p=id))
    record_audit(db,actor_id=user.id,action='allocation_generated',entity_type='allocation_plan',entity_id=id)
    return plan(db,id)

def approve(db,id,version,user):
    from ..schemas.allocation import Generate
    guard(db);p=plan(db,id,True)
    if p['status']!='proposed' or version!=p['snapshot_version']: fail('Plan is not current')
    old=p['explanation']['snapshot'];new=snapshot(db,Generate.model_validate(old['request']))
    if snapshot_hash(new)!=version: fail('Snapshot changed; generate a new plan')
    items=rows(db,'SELECT id,incident_id,resource_id,inventory_id,quantity FROM public.allocation_items WHERE plan_id=:id ORDER BY id',{'id':id})
    for item in items:
        if item['resource_id']:
            r=db.execute(text("UPDATE public.resources SET status='reserved',version=version+1,updated_at=now() WHERE id=:resource_id AND status='available'"),item)
        else:
            r=db.execute(text('UPDATE public.resource_inventory SET quantity_available=quantity_available-:quantity,version=version+1 WHERE id=:inventory_id AND quantity_available>=:quantity'),item)
        if r.rowcount!=1: fail('Resource no longer available')
        aid=db.execute(text('INSERT INTO public.assignments(allocation_item_id,incident_id,resource_id,inventory_id,quantity,approved_by) VALUES (:id,:incident_id,:resource_id,:inventory_id,:quantity,:u) RETURNING id'),dict(item,u=user.id)).scalar_one()
        db.execute(text("INSERT INTO public.assignment_updates(assignment_id,status,updated_by) VALUES (:id,'reserved',:u)"),{'id':aid,'u':user.id})
    for iid in {i['incident_id'] for i in items}:
        db.execute(text("UPDATE public.incidents SET status='assigned',version=version+1,updated_at=now() WHERE id=:id"),{'id':iid})
    db.execute(text("UPDATE public.allocation_plans SET status='approved',approved_by=:u,approved_at=now() WHERE id=:id"),{'id':id,'u':user.id})
    record_audit(db,actor_id=user.id,action='allocation_approved',entity_type='allocation_plan',entity_id=id)
    return dict(plan_id=id,status='approved',assignments_created=len(items))

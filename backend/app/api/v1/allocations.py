from uuid import UUID
from fastapi import APIRouter,Depends,Query
from sqlalchemy import text
from ...core.security import Role,require_roles
from ...core.transactions import transaction
from ...schemas.allocation import Generate,Plan,PlanPage,Approve,Approved
from ...services import allocation_service as s
from ...services.audit_service import record_audit
router=APIRouter(tags=['allocations']); coordinator=require_roles(Role.coordinator)
@router.post('/allocation-plans/generate',response_model=Plan,status_code=201,operation_id='post_allocation_plans_generate')
def generate(body:Generate,user=Depends(coordinator)):
    with transaction() as db: snap=s.snapshot(db,body)
    result=s.solve(snap)
    with transaction() as db:return s.create(db,snap,result,user)
@router.get('/allocation-plans',response_model=PlanPage,operation_id='get_allocation_plans')
def listing(user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    with transaction() as db:
        ids=s.rows(db,'SELECT id FROM public.allocation_plans ORDER BY created_at DESC,id LIMIT :l OFFSET :o',dict(l=limit,o=offset));return dict(items=[s.plan(db,r['id']) for r in ids],total=db.execute(text('SELECT count(*) FROM public.allocation_plans')).scalar_one(),limit=limit,offset=offset)
@router.get('/allocation-plans/{id}',response_model=Plan,operation_id='get_allocation_plans_id')
def detail(id:UUID,user=Depends(coordinator)):
    with transaction() as db:return s.plan(db,id)
@router.post('/allocation-plans/{id}/approve',response_model=Approved,operation_id='post_allocation_plans_id_approve')
def approve(id:UUID,body:Approve,user=Depends(coordinator)):
    with transaction() as db:return s.approve(db,id,body.snapshot_version,user)
@router.post('/allocation-plans/{id}/reject',response_model=Plan,operation_id='post_allocation_plans_id_reject')
def reject(id:UUID,user=Depends(coordinator)):
    with transaction() as db:
        p=s.plan(db,id,True)
        if p['status']!='proposed':s.fail('Only proposed plans can be rejected')
        db.execute(text("UPDATE public.allocation_plans SET status='rejected' WHERE id=:id"),{'id':id});record_audit(db,actor_id=user.id,action='allocation_rejected',entity_type='allocation_plan',entity_id=id);return s.plan(db,id)

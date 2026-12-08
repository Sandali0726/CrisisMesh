from uuid import UUID
from fastapi import APIRouter, Depends, Query
from ...core.security import Role, require_roles, Principal
from ...core.transactions import transaction
from ...schemas.assignment import Assignment, AssignmentPage, Assignee, Progress, Update, UpdatePage
from ...services import assignment_service as svc
router=APIRouter(tags=['assignments'])
coordinator=require_roles(Role.coordinator)
responder=require_roles(Role.responder)
both=require_roles(Role.coordinator,Role.responder)

@router.get('/assignments',response_model=AssignmentPage)
def listing(limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0),user:Principal=Depends(coordinator)):
    with transaction() as db: return svc.page(db,user,limit,offset)

@router.get('/assignments/me',response_model=AssignmentPage)
def mine(limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0),user:Principal=Depends(responder)):
    with transaction() as db: return svc.page(db,user,limit,offset)

@router.get('/assignments/{id}',response_model=Assignment)
def detail(id:UUID,user:Principal=Depends(both)):
    with transaction() as db: return svc.get(db,id,user)

@router.patch('/assignments/{id}/assignee',response_model=Assignment)
def assignee(id:UUID,body:Assignee,user:Principal=Depends(coordinator)):
    with transaction() as db: return svc.assign(db,id,body.assigned_to,user)

@router.post('/assignments/{id}/updates',response_model=Update)
def progress(id:UUID,body:Progress,user:Principal=Depends(both)):
    with transaction() as db: return svc.progress(db,id,body.status.value,body.note,user)

@router.get('/assignments/{id}/updates',response_model=UpdatePage)
def history(id:UUID,limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0),user:Principal=Depends(both)):
    with transaction() as db: return svc.updates(db,id,user,limit,offset)

from uuid import UUID
from fastapi import APIRouter,Depends,Query
from sqlalchemy import text
from ...core.security import Role,require_roles
from ...core.transactions import transaction
from ...schemas.resource import ResourceTypePage,ResourcePage,InventoryPage,Resource,ResourceCreate,ResourcePatch,Inventory,InventoryPatch
from ...services import allocation_service as s
from ...services.audit_service import record_audit
router=APIRouter(tags=['resources']); coordinator=require_roles(Role.coordinator)
R='id,resource_type_id,code,name,capacity,status,latitude,longitude,version'; I='id,resource_type_id,site_code,quantity_available,latitude,longitude,version'
def page(table,fields,limit,offset):
    with transaction() as db:return dict(items=s.rows(db,f'SELECT {fields} FROM public.{table} ORDER BY id LIMIT :l OFFSET :o',dict(l=limit,o=offset)),total=db.execute(text(f'SELECT count(*) FROM public.{table}')).scalar_one(),limit=limit,offset=offset)
@router.get('/resource-types',response_model=ResourceTypePage,operation_id='get_resource_types')
def types(user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):return page('resource_types','id,code,name,kind,unit',limit,offset)
@router.get('/resources',response_model=ResourcePage,operation_id='get_resources')
def resources(user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):return page('resources',R,limit,offset)
@router.get('/inventory',response_model=InventoryPage,operation_id='get_inventory')
def inventory(user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):return page('resource_inventory',I,limit,offset)
@router.post('/resources',response_model=Resource,status_code=201,operation_id='post_resources')
def create(body:ResourceCreate,user=Depends(coordinator)):
    with transaction() as db:
        s.guard(db);p=body.model_dump();p['status']=body.status.value
        if p['status'] not in ('available','unavailable') or s.one(db,'SELECT kind FROM public.resource_types WHERE id=:resource_type_id',p)['kind']!='reusable':s.fail('Invalid resource type or initial status')
        r=s.one(db,f'INSERT INTO public.resources(resource_type_id,code,name,capacity,status,latitude,longitude) VALUES (:resource_type_id,:code,:name,:capacity,CAST(:status AS public.resource_status),:latitude,:longitude) RETURNING {R}',p);record_audit(db,actor_id=user.id,action='resource_created',entity_type='resource',entity_id=r['id']);return r
@router.patch('/resources/{id}',response_model=Resource,operation_id='patch_resources_id')
def patch(id:UUID,body:ResourcePatch,user=Depends(coordinator)):
    with transaction() as db:
        s.guard(db);r=s.one(db,f'SELECT {R} FROM public.resources WHERE id=:id FOR UPDATE',{'id':id})
        if r['version']!=body.expected_version or r['status'] not in ('available','unavailable'):s.fail('Resource locked or stale')
        p=body.model_dump(exclude_unset=True);p.pop('expected_version');r.update(p)
        if r['status'] not in ('available','unavailable'):s.fail('Invalid manual status')
        out=s.one(db,f'UPDATE public.resources SET status=CAST(:status AS public.resource_status),latitude=:latitude,longitude=:longitude,version=version+1,updated_at=now() WHERE id=:id RETURNING {R}',r);record_audit(db,actor_id=user.id,action='resource_updated',entity_type='resource',entity_id=id);return out
@router.patch('/inventory/{id}',response_model=Inventory,operation_id='patch_inventory_id')
def patch_inventory(id:UUID,body:InventoryPatch,user=Depends(coordinator)):
    with transaction() as db:
        s.guard(db);r=s.one(db,f'SELECT {I} FROM public.resource_inventory WHERE id=:id FOR UPDATE',{'id':id})
        if r['version']!=body.expected_version:s.fail('Inventory stale')
        out=s.one(db,f'UPDATE public.resource_inventory SET quantity_available=:q,version=version+1 WHERE id=:id RETURNING {I}',dict(id=id,q=body.quantity_available));record_audit(db,actor_id=user.id,action='inventory_updated',entity_type='inventory',entity_id=id);return out

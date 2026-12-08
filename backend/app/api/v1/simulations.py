from uuid import UUID,uuid4
from fastapi import APIRouter,Depends,Query
from sqlalchemy import text
from ...core.security import Role,require_roles
from ...core.transactions import transaction
from ...core.exceptions import BusinessError
from ...schemas.simulation import Simulation,SimulationCreate,SimulationPage
from ...algorithms.simulation import simulate
from ...services import allocation_service as s
router=APIRouter(tags=['simulations']); coordinator=require_roles(Role.coordinator)
FIELDS='id,status,baseline_result,simulation_result,overrides'
def view(r):return dict(id=r['id'],status=r['status'],baseline_result=r['baseline_result'],simulation_result=r['simulation_result'],comparison=r['overrides']['comparison'],operational_state_changed=False)
@router.post('/simulations',response_model=Simulation,status_code=201,operation_id='post_simulations')
def create(body:SimulationCreate,user=Depends(coordinator)):
    with transaction() as db:p=s.plan(db,body.baseline_plan_id)
    snap=p['explanation']['snapshot'];id=uuid4()
    try:r=simulate(snap,p,body,id).model_dump(mode='json')
    except ValueError as e:raise BusinessError(422,'INVALID_SCENARIO',str(e)) from e
    except ImportError as e:raise BusinessError(503,'SOLVER_UNAVAILABLE','Install OR-Tools') from e
    with transaction() as db:
        db.execute(text('INSERT INTO public.simulation_scenarios(id,name,status,baseline_snapshot,overrides,baseline_result,simulation_result,created_by) VALUES (:id,:name,CAST(:status AS public.simulation_status),CAST(:snap AS jsonb),CAST(:o AS jsonb),CAST(:b AS jsonb),CAST(:r AS jsonb),:u)'),dict(id=id,name=body.name,status=r['status'],snap=s.dump(snap),o=s.dump(dict(request=body.model_dump(mode='json'),comparison=r['comparison'])),b=s.dump(r['baseline_result']),r=s.dump(r['simulation_result']),u=user.id))
    return r
@router.get('/simulations',response_model=SimulationPage,operation_id='get_simulations')
def listing(user=Depends(coordinator),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    with transaction() as db:return dict(items=[view(r) for r in s.rows(db,f'SELECT {FIELDS} FROM public.simulation_scenarios ORDER BY created_at DESC,id LIMIT :l OFFSET :o',dict(l=limit,o=offset))],total=db.execute(text('SELECT count(*) FROM public.simulation_scenarios')).scalar_one(),limit=limit,offset=offset)
@router.get('/simulations/{id}',response_model=Simulation,operation_id='get_simulations_id')
def detail(id:UUID,user=Depends(coordinator)):
    with transaction() as db:return view(s.one(db,f'SELECT {FIELDS} FROM public.simulation_scenarios WHERE id=:id',{'id':id}))

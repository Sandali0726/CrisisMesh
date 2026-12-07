"""A7: no persistence or operational writes."""
from copy import deepcopy
from app.schemas.simulation import SimulationCreate, Simulation
from app.schemas.allocation import Metrics
from .optimizer import optimize,validate
from .snapshot import snapshot_hash


def simulate(snapshot,baseline_plan,request,simulation_id,*,time_limit=5):
    request=SimulationCreate.model_validate(request)
    if str(request.baseline_plan_id)!=str(baseline_plan['id']) or baseline_plan['snapshot_version']!=snapshot_hash(snapshot): raise ValueError('Baseline mismatch')
    if baseline_plan['solver_status'] not in ('OPTIMAL','FEASIBLE'): raise ValueError('Baseline has no usable solution')
    baseline=Metrics.model_validate(baseline_plan['metrics']).model_dump(mode='json')
    s=deepcopy(snapshot);validate(s)
    ids=[str(x) for x in request.overrides.unavailable_resource_ids]
    if len(ids)!=len(set(ids)) or not set(ids)<=set(r['id'] for r in s['resources']): raise ValueError('Invalid resource overrides')
    for r in s['resources']:
        if r['id'] in ids:r['status']='unavailable'
    demands={(d['incident_id'],d['resource_type_id']):d for d in s['demands']};seen=set()
    for o in request.overrides.demand_overrides:
        k=str(o.incident_id),str(o.resource_type_id)
        if k in seen or k not in demands: raise ValueError('Invalid demand override')
        seen.add(k);demands[k].update(o.model_dump(include={'low_quantity','expected_quantity','high_quantity'}))
    result=optimize(s,time_limit=time_limit);new=result['metrics'];comparison={'solver_status':result['solver_status'],'baseline_solver_status':baseline_plan['solver_status']}
    if new is not None:
        old={r['resource_type_id']:r for r in baseline['by_resource_type']};comparison['by_resource_type']=[{'resource_type_id':r['resource_type_id'],**{f:r[f]-old[r['resource_type_id']][f] for f in ('expected_unmet_demand','high_unmet_demand','allocated_capacity','expected_demand','high_demand')}} for r in new['by_resource_type']]
    return Simulation(id=simulation_id,status='completed' if new is not None else 'failed',baseline_result=baseline,simulation_result=new,comparison=comparison,operational_state_changed=False)

"""A6: pure CP-SAT solver; snapshot must be built by authorized service."""
from collections import defaultdict
from math import isfinite
from time import monotonic
from uuid import UUID
from app.schemas.allocation import Generate, AllocationItem, Metrics
from .snapshot import snapshot_hash

PRIORITY={'p1':10,'p2':5,'p3':2,'p4':1}
SCALE=10000

def integer(v,minimum=0):
    if type(v) is not int or not minimum<=v<=2147483647: raise ValueError('Invalid integer')
    return v

def index(rows,key='id'):
    out={}
    for row in rows:
        k=row[key]; UUID(k)
        if k in out: raise ValueError('Duplicate ID')
        out[k]=row
    return out

def validate(s):
    req=Generate.model_validate(s['request']); ids=index(s['incidents']); types=index(s['types']); resources=index(s['resources']); inventory=index(s['inventory'])
    if set(ids)!=set(map(str,req.incident_ids)): raise ValueError('Incident selection mismatch')
    if set(resources)&set(inventory): raise ValueError('Source ID collision')
    for i in ids.values():
        if i['status']!='verified' or i['priority'] not in PRIORITY: raise ValueError('Incident not eligible')
        integer(i['version'],1)
    for t in types.values():
        if t['kind'] not in ('reusable','consumable') or not t['unit'] or not isfinite(t['penalty']) or t['penalty']<=0: raise ValueError('Invalid resource type')
    for rows,kind,field in ((resources,'reusable','capacity'),(inventory,'consumable','quantity_available')):
        for r in rows.values():
            if types[r['resource_type_id']]['kind']!=kind: raise ValueError('Resource kind mismatch')
            integer(r[field],1 if kind=='reusable' else 0);integer(r['version'],1)
    demands={}
    for d in s['demands']:
        k=(d['incident_id'],d['resource_type_id'])
        if k in demands or k[0] not in ids or k[1] not in types or not d.get('verified_by'): raise ValueError('Unverified or duplicate demand')
        UUID(d['verified_by'])
        l,e,h=[integer(d[f]) for f in ('low_quantity','expected_quantity','high_quantity')]
        if not l<=e<=h: raise ValueError('Unordered demand')
        demands[k]=(l,e,h)
    if set(i for i,k in demands)!=set(ids): raise ValueError('Missing verified demand')
    edges={}
    for edge in s['edges']:
        i,r=edge['incident_id'],edge['source_id']; source=resources.get(r) or inventory.get(r)
        if source is None or i not in ids or (i,r) in edges: raise ValueError('Invalid edge')
        cost=edge['cost']
        if not isfinite(cost) or cost<0: raise ValueError('Invalid cost')
        edges[i,r]=cost
    return req,ids,types,resources,inventory,demands,edges

def metrics_for(types,demands,items):
    capacity=defaultdict(int)
    for item in items:
        capacity[item['incident_id'],item['resource_type_id']]+=item['capacity']
    totals={}
    for (i,k),(_,e,h) in demands.items():
        row=totals.setdefault(k,dict(resource_type_id=k,unit=types[k]['unit'],expected_demand=0,high_demand=0,allocated_capacity=0,expected_unmet_demand=0,high_unmet_demand=0))
        a=capacity[i,k];row['expected_demand']+=e;row['high_demand']+=h;row['allocated_capacity']+=a;row['expected_unmet_demand']+=max(0,e-a);row['high_unmet_demand']+=max(0,h-a)
    return Metrics.model_validate({'by_resource_type':[totals[k] for k in sorted(totals)]})

def optimize(s,*,time_limit=5):
    from ortools.sat.python import cp_model
    if not isfinite(time_limit) or time_limit<=0: raise ValueError('Invalid time limit')
    req,ids,types,resources,inventory,demands,edges=validate(s)
    m=cp_model.CpModel(); variables={}; capacities=defaultdict(list); usage=defaultdict(list); terms=[]; bound=0
    def term(coef,var,upper):
        nonlocal bound
        scaled=round(coef*SCALE)
        if scaled<0 or scaled*upper+bound>=2**60: raise ValueError('Objective exceeds safe integer bounds')
        if coef>0 and scaled==0: raise ValueError('Coefficient below scaling resolution')
        bound+=scaled*upper;terms.append(scaled*var)
    for (i,r),cost in sorted(edges.items()):
        reusable=r in resources; source=(resources if reusable else inventory)[r]; k=source['resource_type_id']; d=demands.get((i,k))
        if not d or not d[2] or (reusable and source['status']!='available'): continue
        upper=1 if reusable else min(source['quantity_available'],d[2]); cap=source['capacity'] if reusable else 1
        if not upper: continue
        v=m.NewIntVar(0,upper,f'x_{i}_{r}');variables[i,r]=(v,source,k,reusable,cap);capacities[i,k].append(cap*v);usage[r].append(v);term(req.weights.travel_cost*cost,v,upper)
    for r,vs in usage.items(): m.Add(sum(vs)<= (1 if r in resources else inventory[r]['quantity_available']))
    for (i,k),(_,e,h) in sorted(demands.items()):
        a=sum(capacities[i,k]);
        if types[k]['kind']=='consumable': m.Add(a<=h)
        for label,d,w in [('e',e,req.weights.expected_unmet_demand),('h',h,req.weights.high_unmet_demand if req.strategy=='uncertainty_aware' else 0)]:
            u=m.NewIntVar(0,d,f'u_{label}_{i}_{k}');m.AddMaxEquality(u,[0,d-a]);term(w*PRIORITY[ids[i]['priority']]*types[k]['penalty'],u,d)
    objective=sum(terms);m.Minimize(objective);solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=time_limit;solver.parameters.num_search_workers=1;solver.parameters.random_seed=0
    start=monotonic();status=solver.Solve(m);name=solver.StatusName(status)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE): return {'solver_status':name,'items':[],'metrics':None,'snapshot_version':snapshot_hash(s)}
    primary=solver.Value(objective); chosen={k:solver.Value(v[0]) for k,v in variables.items()};tie_status='not_run'
    remaining=time_limit-(monotonic()-start)
    if status==cp_model.OPTIMAL and remaining>0 and variables:
        m.Add(objective==primary);m.Minimize(sum(v[0] for v in variables.values()));solver.parameters.max_time_in_seconds=remaining
        second=solver.Solve(m);tie_status=solver.StatusName(second)
        if second in (cp_model.OPTIMAL,cp_model.FEASIBLE): chosen={k:solver.Value(v[0]) for k,v in variables.items()}
    items=[]; internal=[]
    for (i,r),n in chosen.items():
        if not n: continue
        _,source,k,reusable,cap=variables[i,r]
        item=AllocationItem(incident_id=i,resource_id=r if reusable else None,inventory_id=None if reusable else r,resource_code=source['code'] if reusable else types[k]['code'],quantity=n,capacity=n*cap).model_dump(mode='json')
        items.append(item);internal.append(dict(item,resource_type_id=k))
    return {'solver_status':name,'items':items,'metrics':metrics_for(types,demands,internal).model_dump(mode='json'),'objective_value':primary/SCALE,'snapshot_version':snapshot_hash(s),'explanation':{'objective_scale':SCALE,'tie_break_status':tie_status,'strategy':req.strategy}}

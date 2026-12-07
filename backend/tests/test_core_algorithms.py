import unittest, importlib.util
from datetime import datetime,timezone
from uuid import UUID
from copy import deepcopy
from app.algorithms.similarity import score,rank_candidates
from app.algorithms.contradiction import compare
from app.algorithms.priority import assess
from app.algorithms.demand import estimate
from app.algorithms.optimizer import optimize,validate,metrics_for
from app.algorithms.snapshot import snapshot_hash
from app.algorithms.simulation import simulate

def uid(n):return str(UUID(int=n))
def fixture():
    return dict(request={'incident_ids':[uid(1),uid(2)]},incidents=[dict(id=uid(i),status='verified',priority=p,version=1) for i,p in [(1,'p1'),(2,'p2')]],types=[dict(id=uid(3),kind='reusable',unit='persons',code='BOAT',penalty=1)],resources=[dict(id=uid(i),resource_type_id=uid(3),code=f'B{i}',capacity=6,status='available',version=1) for i in (4,5)],inventory=[],demands=[dict(incident_id=uid(i),resource_type_id=uid(3),low_quantity=l,expected_quantity=e,high_quantity=h,verified_by=uid(9)) for i,l,e,h in [(1,5,8,12),(2,2,4,6)]],edges=[dict(incident_id=uid(i),source_id=uid(r),cost=0) for i in (1,2) for r in (4,5)])

class Core(unittest.TestCase):
    def test_similarity(self):
        a=[1]+[0]*383;t=datetime.now(timezone.utc);r=score(a,a,(6,79),(6,79),t,t);self.assertAlmostEqual(r['score'],1);self.assertEqual(rank_candidates({'a':r})['decision'],'strong_provisional')
        self.assertFalse(score(a,a,(6,79),(7,79),t,t)['eligible'])
        with self.assertRaises(ValueError):score([0]*384,a,(6,79),(6,79),t,t)
    def test_conflicts(self):
        self.assertEqual(compare('people_count',5,12,comparable=True)['status'],'conflict');self.assertEqual(compare('people_count',5,12,comparable=True,possible_update=True)['status'],'possible_update');self.assertEqual(compare('road_access','blocked','accessible',comparable=True)['status'],'conflict');self.assertEqual(compare('people_count',None,12,comparable=True)['status'],'not_comparable')
    def test_priority(self):
        self.assertEqual(assess({}).suggested_priority,'unknown');self.assertEqual(assess({},immediate_threat=True).suggested_priority,'p1');self.assertEqual(assess(dict(life_threat=.7,people=.6,hazard=.7,vulnerability=.5,waiting=.5)).suggested_priority,'p2')
    def test_demand(self):
        d=estimate([5,8,12]);self.assertEqual((d.low_quantity,d.expected_quantity,d.high_quantity),(5,8,12));self.assertIsNone(estimate([]));self.assertEqual(estimate([5,8],coefficient=2).expected_quantity,14)
    def test_snapshot(self):
        s=fixture();h=snapshot_hash(s);s['resources'].reverse();self.assertEqual(h,snapshot_hash(s));s['resources'][0]['version']=2;self.assertNotEqual(h,snapshot_hash(s))
    def test_validation(self):
        s=fixture();validate(s);s['demands'][0]['verified_by']=None
        with self.assertRaises(ValueError):validate(s)
    def test_metrics(self):
        _,_,types,_,_,demands,_=validate(fixture());m=metrics_for(types,demands,[dict(incident_id=uid(1),resource_type_id=uid(3),capacity=12)]).by_resource_type[0];self.assertEqual(m.expected_unmet_demand,4);self.assertEqual(m.high_unmet_demand,6)

@unittest.skipUnless(importlib.util.find_spec('ortools'),'Install requirements-ai.txt to run CP-SAT tests')
class Solver(unittest.TestCase):
    def test_worked_example(self):
        r=optimize(fixture());self.assertEqual(r['solver_status'],'OPTIMAL');self.assertEqual(r['objective_value'],350);self.assertEqual(len(r['items']),2);self.assertTrue(all(x['incident_id']==uid(1) for x in r['items']))
    def test_simulation(self):
        s=fixture();original=deepcopy(s);r=optimize(s);r['id']=uid(20);out=simulate(s,r,dict(name='Boat outage',baseline_plan_id=uid(20),overrides={'unavailable_resource_ids':[uid(4)]}),uid(21));self.assertFalse(out.operational_state_changed);self.assertEqual(s,original);self.assertEqual(out.status,'completed')
    def test_no_resources(self):
        s=fixture();s['resources']=[];s['edges']=[];r=optimize(s);self.assertEqual(r['metrics']['by_resource_type'][0]['expected_unmet_demand'],12)
    def test_inventory(self):
        s=fixture();s['types'].append(dict(id=uid(6),kind='consumable',unit='packs',code='FOOD',penalty=.5));s['inventory']=[dict(id=uid(7),resource_type_id=uid(6),quantity_available=10,version=1)]
        for i in (1,2):
            s['demands'].append(dict(incident_id=uid(i),resource_type_id=uid(6),low_quantity=5,expected_quantity=8,high_quantity=9,verified_by=uid(9)));s['edges'].append(dict(incident_id=uid(i),source_id=uid(7),cost=0))
        r=optimize(s);self.assertLessEqual(sum(x['quantity'] for x in r['items'] if x['inventory_id']),10)

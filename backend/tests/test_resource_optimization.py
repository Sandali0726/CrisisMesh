import unittest
from uuid import uuid4
from app.algorithms.snapshot import snapshot_hash
from app.algorithms.optimizer import validate,metrics_for
from app.schemas.allocation import Generate
from app.api.v1 import allocations,resources,simulations
from app.algorithms.simulation import simulate
from unittest.mock import patch
from copy import deepcopy
class OptimizationTests(unittest.TestCase):
    def fixture(self):
        i,t,r,u=map(str,[uuid4(),uuid4(),uuid4(),uuid4()]);return dict(request=Generate(incident_ids=[i]).model_dump(mode='json'),incidents=[dict(id=i,status='verified',priority='p1',version=1)],types=[dict(id=t,kind='reusable',unit='persons',penalty=1)],resources=[dict(id=r,resource_type_id=t,capacity=6,version=1,status='available',code='BOAT')],inventory=[],demands=[dict(incident_id=i,resource_type_id=t,verified_by=u,low_quantity=4,expected_quantity=8,high_quantity=12)],edges=[dict(incident_id=i,source_id=r,cost=1)])
    def test_snapshot_changes(self):
        s=self.fixture();old=snapshot_hash(s);s['resources'][0]['version']+=1;self.assertNotEqual(old,snapshot_hash(s))
    def test_unverified_rejected(self):
        s=self.fixture();s['demands'][0]['verified_by']=None
        with self.assertRaises(ValueError):validate(s)
    def test_metrics(self):
        s=self.fixture();_,_,t,_,_,d,_=validate(s);m=metrics_for(t,d,[]);self.assertEqual(m.by_resource_type[0].high_unmet_demand,12)
    def test_simulation_isolation(self):
        s=self.fixture();old=deepcopy(s);_,_,t,_,_,d,_=validate(s);m=metrics_for(t,d,[]).model_dump(mode='json');pid=str(uuid4());p=dict(id=pid,snapshot_version=snapshot_hash(s),solver_status='OPTIMAL',metrics=m)
        def fake(snapshot,**kwargs):
            self.assertEqual(snapshot['resources'][0]['status'],'unavailable');return dict(metrics=m,solver_status='OPTIMAL')
        with patch('app.algorithms.simulation.optimize',fake):
            result=simulate(s,p,dict(name='Test',baseline_plan_id=pid,overrides=dict(unavailable_resource_ids=[s['resources'][0]['id']])),uuid4())
        self.assertFalse(result.operational_state_changed);self.assertEqual(s,old)
    def test_routes(self):
        self.assertEqual(sum(len(x.router.routes) for x in (allocations,resources,simulations)),14)

import unittest
from uuid import uuid4
from pydantic import ValidationError, TypeAdapter
from app.schemas.report import ReportCreate
from app.schemas.assessment import DemandUpdate
from app.schemas.resource import ResourceCreate, ResourcePatch
from app.schemas.allocation import Generate, AllocationItem
from app.schemas.simulation import Simulation
from app.schemas.assignment import Assignment
import importlib

MODELS = {'Role': 'common', 'ReportStatus': 'common', 'JobStatus': 'common', 'IncidentStatus': 'common', 'Priority': 'common', 'ReviewStatus': 'common', 'ConflictStatus': 'common', 'ResourceStatus': 'common', 'PlanStatus': 'common', 'AssignmentStatus': 'common', 'SimulationStatus': 'common', 'ResourceKind': 'common', 'Health': 'common', 'Ready': 'common', 'Profile': 'common', 'Check': 'common', 'Error': 'common', 'ProfilePage': 'common', 'RoleUpdate': 'common', 'Audit': 'common', 'AuditPage': 'common', 'ReportCreate': 'report', 'ReportCreated': 'report', 'Report': 'report', 'ReportProgress': 'report', 'Media': 'report', 'ReportPage': 'report', 'MediaPage': 'report', 'Job': 'extraction', 'Extraction': 'extraction', 'JobPage': 'extraction', 'Incident': 'incident', 'IncidentReport': 'incident', 'Claim': 'incident', 'Conflict': 'incident', 'Version': 'incident', 'Review': 'incident', 'Resolve': 'incident', 'Resolved': 'incident', 'IncidentPage': 'incident', 'IncidentReportPage': 'incident', 'ClaimPage': 'incident', 'ConflictPage': 'incident', 'Assessment': 'assessment', 'Confirm': 'assessment', 'DemandUpdate': 'assessment', 'Demand': 'assessment', 'DemandPage': 'assessment', 'ResourceType': 'resource', 'ResourceCreate': 'resource', 'Resource': 'resource', 'ResourcePatch': 'resource', 'Inventory': 'resource', 'InventoryPatch': 'resource', 'ResourceTypePage': 'resource', 'ResourcePage': 'resource', 'InventoryPage': 'resource', 'Weights': 'allocation', 'Generate': 'allocation', 'AllocationItem': 'allocation', 'Metrics': 'allocation', 'Plan': 'allocation', 'Approve': 'allocation', 'Approved': 'allocation', 'PlanPage': 'allocation', 'Overview': 'dashboard', 'Map': 'dashboard', 'Analytics': 'dashboard', 'Activity': 'dashboard', 'Assignment': 'assignment', 'Assignee': 'assignment', 'Progress': 'assignment', 'Update': 'assignment', 'AssignmentPage': 'assignment', 'UpdatePage': 'assignment', 'DemandOverride': 'simulation', 'Overrides': 'simulation', 'SimulationCreate': 'simulation', 'Simulation': 'simulation', 'SimulationPage': 'simulation'}

class SchemaTests(unittest.TestCase):
    def test_all_contract_models(self):
        for name, module in MODELS.items():
            with self.subTest(name=name):
                cls = getattr(importlib.import_module('app.schemas.'+module), name)
                TypeAdapter(cls).json_schema()

    def test_report(self):
        self.assertEqual(ReportCreate(description='  Flooding  ', latitude=6.9, longitude=79.9).description, 'Flooding')
        for changes in ({'latitude':91}, {'description':'   '}, {'reporter_id':str(uuid4())}, {'observed_at':'2026-12-08T00:00:00'}):
            with self.assertRaises(ValidationError):
                ReportCreate(**({'description':'Flooding','latitude':6.9,'longitude':79.9}|changes))

    def test_demand(self):
        DemandUpdate(low_quantity=1,expected_quantity=2,high_quantity=3,expected_version=1)
        with self.assertRaises(ValidationError):
            DemandUpdate(low_quantity=3,expected_quantity=2,high_quantity=3,expected_version=1)

    def test_coordinates(self):
        with self.assertRaises(ValidationError):
            ResourceCreate(resource_type_id=uuid4(),code='B',name='Boat',capacity=6,latitude=6.9)
        with self.assertRaises(ValidationError):
            ResourcePatch(expected_version=1,latitude=None)

    def test_duplicate_incidents(self):
        i=uuid4()
        with self.assertRaises(ValidationError):
            Generate(incident_ids=[i,i])
        self.assertEqual(Generate(incident_ids=[i]).weights.travel_cost,1)

    def test_allocation_reference(self):
        base=dict(incident_id=uuid4(),resource_code='B',quantity=1,capacity=6)
        AllocationItem(**base,resource_id=uuid4(),inventory_id=None)
        for a,b in [(None,None),(uuid4(),uuid4())]:
            with self.assertRaises(ValidationError):
                AllocationItem(**base,resource_id=a,inventory_id=b)

    def test_simulation_isolation_flag(self):
        with self.assertRaises(ValidationError):
            Simulation(id=uuid4(),status='completed',baseline_result=None,simulation_result=None,comparison={},operational_state_changed=True)

if __name__ == '__main__': unittest.main()

import os, unittest
from unittest.mock import MagicMock
from uuid import uuid4
os.environ.setdefault('DATABASE_URL','postgresql+psycopg://test:test@localhost/test')
os.environ.setdefault('SUPABASE_URL','https://example.com')
os.environ.setdefault('SUPABASE_PUBLISHABLE_KEY','test')
from app.main import app
from app.core.security import Role, Principal
from app.core.database import get_db
from app.core.exceptions import BusinessError
from app.services.assignment_service import transition_allowed,get
from fastapi.testclient import TestClient

class Dev3Tests(unittest.TestCase):
    def test_transitions(self):
        self.assertTrue(transition_allowed('assigned','in_progress',Role.responder))
        self.assertTrue(transition_allowed('in_progress','completed',Role.responder))
        self.assertFalse(transition_allowed('reserved','completed',Role.coordinator))
        self.assertFalse(transition_allowed('assigned','cancelled',Role.responder))
        self.assertTrue(transition_allowed('reserved','cancelled',Role.coordinator))
        self.assertFalse(transition_allowed('completed','assigned',Role.coordinator))
    def test_ownership(self):
        db=MagicMock();db.execute.return_value.mappings.return_value.one_or_none.return_value={'assigned_to':uuid4()}
        with self.assertRaises(BusinessError) as e:get(db,uuid4(),Principal(id=uuid4(),role=Role.responder))
        self.assertEqual(e.exception.status,404)
    def test_routes(self):
        paths=app.openapi()['paths']; expected={'/dashboard/overview':['get'],'/dashboard/map':['get'],'/dashboard/analytics':['get'],'/dashboard/activity':['get'],'/assignments':['get'],'/assignments/me':['get'],'/assignments/{id}':['get'],'/assignments/{id}/assignee':['patch'],'/assignments/{id}/updates':['get','post']}
        for p,methods in expected.items():
            for m in methods:self.assertTrue(paths['/api/v1'+p][m]['security'])
    def test_anonymous(self):
        app.dependency_overrides[get_db]=lambda: MagicMock()
        try:
            c=TestClient(app)
            for p in ['/dashboard/overview','/assignments','/assignments/me']:
                self.assertEqual(c.get('/api/v1'+p).status_code,401)
        finally:
            app.dependency_overrides.pop(get_db,None)

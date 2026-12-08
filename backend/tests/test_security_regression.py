"""No network or database access: mock external boundaries, use real app routing."""
import os
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4
import httpx
from fastapi.testclient import TestClient

with patch.dict(os.environ, {'DATABASE_URL':'postgresql://unused', 'SUPABASE_URL':'https://example.com', 'SUPABASE_PUBLISHABLE_KEY':'test', 'CORS_ORIGINS':'http://localhost:3000'}):
    from app.main import app
from app.core.database import get_db
from app.core import security
from app.services import admin_service

class SecurityRegression(unittest.TestCase):
    def setUp(self):
        self.db = MagicMock()
        self.uid = uuid4()
        self.previous = app.dependency_overrides.copy()
        app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.addCleanup(self.restore)
        self.headers = {'Authorization':'Bearer fake-test-token'}

    def restore(self):
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous)

    def test_anonymous_routes(self):
        with patch.object(security.httpx, 'get') as remote:
            for path in ['/auth/me','/auth/coordinator-check','/admin/users','/admin/audit-logs']:
                self.assertEqual(self.client.get('/api/v1'+path).status_code,401,path)
            self.assertEqual(self.client.patch(f'/api/v1/admin/users/{self.uid}/role',json={'role':'admin'}).status_code,401)
            remote.assert_not_called()
            self.db.execute.assert_not_called()

    def test_invalid_and_unavailable_token(self):
        with patch.object(security.httpx,'get') as remote:
            for upstream, expected in [(400,401),(401,401),(403,401),(500,503)]:
                remote.return_value = httpx.Response(upstream)
                self.assertEqual(self.client.get('/api/v1/auth/me',headers=self.headers).status_code,expected)
            remote.side_effect = httpx.ConnectError('offline')
            self.assertEqual(self.client.get('/api/v1/auth/me',headers=self.headers).status_code,503)
            self.db.execute.assert_not_called()

    def test_missing_profile(self):
        with patch.object(security.httpx,'get',return_value=httpx.Response(200,json={'id':str(self.uid)})):
            self.db.execute.return_value.scalar_one_or_none.return_value=None
            self.assertEqual(self.client.get('/api/v1/auth/me',headers=self.headers).status_code,403)

    def test_role_matrix(self):
        with patch.object(security.httpx,'get',return_value=httpx.Response(200,json={'id':str(self.uid),'role':'admin'})), patch.object(admin_service,'list_users',return_value={'items':[],'total':0,'limit':25,'offset':0}) as users:
            for role in security.Role:
                self.db.execute.return_value.scalar_one_or_none.return_value=role.value
                self.assertEqual(self.client.get('/api/v1/auth/coordinator-check',headers=self.headers).status_code,200 if role==security.Role.coordinator else 403)
                self.assertEqual(self.client.get('/api/v1/admin/users',headers=self.headers).status_code,200 if role==security.Role.admin else 403)
            users.assert_called_once_with(self.uid,25,0)

    def test_cors(self):
        headers={'Origin':'http://localhost:3000','Access-Control-Request-Method':'PUT','Access-Control-Request-Headers':'Idempotency-Key, Authorization'}
        self.assertEqual(self.client.options('/api/v1/reports',headers=headers).status_code,200)
        headers['Origin']='https://untrusted.invalid'
        response=self.client.options('/api/v1/reports',headers=headers)
        self.assertEqual(response.status_code,400)
        self.assertNotIn('access-control-allow-origin',response.headers)

    def test_registered_admin_contract(self):
        paths=self.client.get('/openapi.json').json()['paths']
        for path, method in [('/admin/users','get'),('/admin/users/{id}/role','patch'),('/admin/audit-logs','get')]:
            operation=paths['/api/v1'+path][method]
            self.assertTrue(operation.get('security'),path)

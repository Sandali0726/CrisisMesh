"""Regression checks for implemented routes; no external services required."""
import os
import unittest
from unittest.mock import patch
from fastapi.routing import APIRoute

with patch.dict(os.environ, {'DATABASE_URL':'postgresql://unused','SUPABASE_URL':'https://example.com','SUPABASE_PUBLISHABLE_KEY':'test','CORS_ORIGINS':'http://localhost:3000'}):
    from app.main import app

class RouteContractTests(unittest.TestCase):
    def test_unique_operations(self):
        seen = set()
        for route in app.routes:
            if isinstance(route, APIRoute):
                for method in route.methods:
                    key = (method, route.path)
                    self.assertNotIn(key, seen, f'Duplicate operation: {key}')
                    seen.add(key)

    def test_required_foundation_operations(self):
        paths = app.openapi()['paths']
        for method, path in [('get','/health'),('get','/ready'),('get','/auth/me'),('get','/auth/coordinator-check'),('get','/admin/users'),('get','/admin/audit-logs'),('patch','/admin/users/{id}/role')]:
            with self.subTest(path=path, method=method):
                self.assertIn(method, paths['/api/v1'+path])

    def test_registered_operations_declare_authentication(self):
        public = {('get','/api/v1/health'),('get','/api/v1/ready')}
        for path, operations in app.openapi()['paths'].items():
            for method, operation in operations.items():
                if method not in {'get','post','put','patch','delete','head','options','trace'}:
                    continue
                if (method,path) not in public:
                    with self.subTest(path=path,method=method):
                        self.assertTrue(operation.get('security'), 'Missing security declaration')
                        self.assertNotIn({}, operation['security'], 'Anonymous alternative declared')

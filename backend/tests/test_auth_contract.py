import os
import unittest
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
from pydantic import ValidationError
with patch.dict(os.environ, {'DATABASE_URL':'postgresql://unused','SUPABASE_URL':'https://example.com','SUPABASE_PUBLISHABLE_KEY':'test','CORS_ORIGINS':'http://localhost:3000'}):
    from app.main import app
from app.core.security import current_user, Principal, Role
from app.schemas.common import Check, Profile

class AuthContractTests(unittest.TestCase):
    def setUp(self):
        self.uid = uuid4()
        previous = app.dependency_overrides.copy()
        self.addCleanup(lambda: (app.dependency_overrides.clear(), app.dependency_overrides.update(previous)))
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_principal_response(self):
        for role in Role:
            app.dependency_overrides[current_user] = lambda: Principal(id=self.uid, role=role)
            response = self.client.get('/api/v1/auth/me')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {'id':str(self.uid),'role':role.value})

    def test_coordinator_response(self):
        for role in Role:
            app.dependency_overrides[current_user] = lambda: Principal(id=self.uid, role=role)
            response = self.client.get('/api/v1/auth/coordinator-check')
            self.assertEqual(response.status_code, 200 if role == Role.coordinator else 403)
            if role == Role.coordinator:
                self.assertEqual(response.json(), {'authorized':True})

    def test_runtime_schema(self):
        spec = app.openapi()
        for path, fields in [('/auth/me', {'id','role'}),('/auth/coordinator-check', {'authorized'})]:
            operation = spec['paths']['/api/v1'+path]['get']
            ref = operation['responses']['200']['content']['application/json']['schema']['$ref']
            schema = spec['components']['schemas'][ref.rsplit('/',1)[-1]]
            self.assertEqual(set(schema['required']), fields)
            self.assertEqual(set(schema['properties']), fields)
            self.assertTrue(operation['security'])
        self.assertIs(spec['components']['schemas']['Check']['properties']['authorized']['const'], True)

    def test_check_and_profile_validation(self):
        for value in ({}, {'authorized':False}, {'status':'ok'}):
            with self.assertRaises(ValidationError): Check.model_validate(value)
        self.assertEqual(Profile(id=self.uid, display_name=None, role='admin').display_name, None)

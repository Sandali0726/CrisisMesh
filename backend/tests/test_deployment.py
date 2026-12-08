import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.core.config import Settings
from app.core.deployment import validate
with patch.dict(os.environ, {'DATABASE_URL':'postgresql://unused','SUPABASE_URL':'https://example.com','SUPABASE_PUBLISHABLE_KEY':'test','CORS_ORIGINS':'http://localhost:3000'}):
    from app.main import app

class DeploymentTests(unittest.TestCase):
    def config(self, **changes):
        return Settings(**({'database_url':'postgresql+psycopg://user:pass@localhost/db','supabase_url':'https://example.com','supabase_publishable_key':'test','cors_origins':'http://localhost:3000'} | changes))
    def test_valid(self):
        validate(self.config())
    def test_invalid(self):
        for changes in [{'database_url':'sqlite:///bad'},{'cors_origins':'*'},{'supabase_publishable_key':''}]:
            with self.assertRaises(ValueError): validate(self.config(**changes))
    def test_request_id_and_privacy(self):
        with TestClient(app) as client, self.assertLogs('uvicorn.error',level='INFO') as logs:
            r=client.get('/api/v1/health?secret=private-value',headers={'Authorization':'Bearer private-token'})
            self.assertEqual(r.status_code,200)
            self.assertEqual(len(r.headers['x-request-id']),32)
            self.assertNotIn('private-',str(logs.output))

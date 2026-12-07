import os
import unittest
from unittest.mock import patch, MagicMock
from uuid import uuid4
from sqlalchemy import create_engine, text
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.core.transactions import transaction
from app.core.exceptions import BusinessError, business_error_handler
from app.repositories.job_repository import JobLease
from app.workers import processing_worker as worker

class FoundationTests(unittest.TestCase):
    def test_transaction_commit_and_rollback(self):
        engine=create_engine('sqlite://')
        with transaction(engine) as db: db.execute(text('CREATE TABLE sample (n INTEGER)'))
        with transaction(engine) as db: db.execute(text('INSERT INTO sample VALUES (1)'))
        with self.assertRaises(ValueError):
            with transaction(engine) as db:
                db.execute(text('INSERT INTO sample VALUES (2)'))
                raise ValueError()
        with transaction(engine) as db: self.assertEqual(db.execute(text('SELECT n FROM sample')).scalars().all(),[1])
        engine.dispose()
    def test_business_error(self):
        app=FastAPI(); app.add_exception_handler(BusinessError,business_error_handler)
        @app.get('/')
        def endpoint(): raise BusinessError(409,'STALE','Refresh')
        response=TestClient(app).get('/')
        self.assertEqual(response.status_code,409)
        self.assertEqual(response.json()['detail']['code'],'STALE')
    def test_routes_and_cors(self):
        with patch.dict(os.environ,{'DATABASE_URL':'postgresql://unused','SUPABASE_URL':'https://example.com','SUPABASE_PUBLISHABLE_KEY':'test','CORS_ORIGINS':'http://localhost:3000'}):
            from app.main import app
            client=TestClient(app)
            self.assertEqual(client.get('/api/v1/health').json(),{'status':'ok'})
            from app.core.database import get_db
            app.dependency_overrides[get_db] = lambda: None
            try:
                self.assertEqual(client.get('/api/v1/auth/me').status_code,401)
            finally:
                app.dependency_overrides.pop(get_db, None)
            response=client.options('/api/v1/reports',headers={'Origin':'http://localhost:3000','Access-Control-Request-Method':'PUT','Access-Control-Request-Headers':'Idempotency-Key'})
            self.assertEqual(response.status_code,200)
    def test_worker_order(self):
        job=JobLease(uuid4(),uuid4(),'lease',1,3)
        with patch.object(worker,'transaction') as tx, patch.object(worker,'jobs') as jobs:
            jobs.claim.return_value=job
            db=tx.return_value.__enter__.return_value
            prepare=MagicMock(return_value='result'); persist=MagicMock()
            self.assertTrue(worker.run_once(prepare,persist))
            prepare.assert_called_once_with(job); persist.assert_called_once_with(db,job,'result')
            jobs.complete.assert_called_once_with(db,job,300)
    def test_worker_empty(self):
        with patch.object(worker,'transaction'), patch.object(worker,'jobs') as jobs:
            jobs.claim.return_value=None
            prepare=MagicMock(); self.assertFalse(worker.run_once(prepare,MagicMock())); prepare.assert_not_called()
    def test_worker_failure(self):
        job=JobLease(uuid4(),uuid4(),'lease',1,3)
        with patch.object(worker,'transaction'), patch.object(worker,'jobs') as jobs:
            jobs.claim.return_value=job
            self.assertTrue(worker.run_once(MagicMock(side_effect=ValueError()),MagicMock()))
            jobs.fail.assert_called_once(); jobs.complete.assert_not_called()

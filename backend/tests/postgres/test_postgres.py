import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app.core.transactions import transaction
from app.core.exceptions import BusinessError
from app.core.security import Role
from app.repositories import job_repository as jobs
from app.services import admin_service as admin
from db_support import setup_engine, report, profile

class PostgreSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = setup_engine()
        cls.addClassCleanup(cls.engine.dispose)

    def setUp(self):
        # Only delete rows in the dedicated database initialized above.
        with transaction(self.engine) as db:
            db.execute(text('TRUNCATE public.audit_logs, public.reports, auth.users CASCADE'))

    def scalar(self, sql, **params):
        with transaction(self.engine) as db:
            return db.execute(text(sql), params).scalar_one()

    def enqueue(self):
        rid = report(self.engine)
        with transaction(self.engine) as db:
            jid = jobs.enqueue(db, rid)
        return rid, jid

    def claim(self):
        with transaction(self.engine) as db:
            return jobs.claim(db, 30)

    def race(self, a, b):
        barrier = Barrier(2, timeout=5)
        def run(fn):
            barrier.wait()
            return fn()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(run, fn) for fn in (a,b)]
            return [f.result(timeout=20) for f in futures]

    def test_transaction_commit_rollback(self):
        report(self.engine)
        with self.assertRaises(RuntimeError):
            with transaction(self.engine) as db:
                db.execute(text("INSERT INTO public.reports(description,latitude,longitude) VALUES ('Rollback test',0,0)"))
                raise RuntimeError('rollback')
        self.assertEqual(self.scalar('SELECT count(*) FROM public.reports'),1)

    def test_constraints(self):
        with self.assertRaises(IntegrityError):
            with transaction(self.engine) as db:
                db.execute(text("INSERT INTO public.reports(description,latitude,longitude) VALUES ('Invalid location',91,0)"))
        self.assertEqual(self.scalar('SELECT count(*) FROM public.reports'),0)

    def test_duplicate_enqueue(self):
        rid = report(self.engine)
        def enqueue():
            with transaction(self.engine) as db:
                return jobs.enqueue(db,rid)
        a,b = self.race(enqueue,enqueue)
        self.assertEqual(a,b)
        self.assertEqual(self.scalar('SELECT count(*) FROM public.processing_jobs'),1)

    def test_competing_claims(self):
        self.enqueue()
        a,b = self.race(self.claim,self.claim)
        self.assertEqual(sum(x is not None for x in (a,b)),1)
        self.assertEqual(self.scalar('SELECT attempt_count FROM public.processing_jobs'),1)

    def test_expired_lease_fencing(self):
        self.enqueue()
        old = self.claim()
        with transaction(self.engine) as db:
            db.execute(text("UPDATE public.processing_jobs SET locked_at=now()-interval '60 seconds'"))
        new = self.claim()
        self.assertNotEqual(old.lease_owner,new.lease_owner)
        with self.assertRaises(BusinessError) as ctx:
            with transaction(self.engine) as db:
                jobs.complete(db,old,30)
        self.assertEqual(ctx.exception.detail['code'],'JOB_LEASE_LOST')
        with transaction(self.engine) as db:
            jobs.complete(db,new,30)
        self.assertEqual(self.scalar('SELECT status FROM public.processing_jobs'),'completed')

    def test_retry_and_terminal_failure(self):
        self.enqueue()
        with transaction(self.engine) as db:
            db.execute(text('UPDATE public.processing_jobs SET max_attempts=2'))
        first=self.claim()
        with transaction(self.engine) as db:
            jobs.fail(db,first,30)
        self.assertEqual(self.scalar('SELECT status FROM public.processing_jobs'),'pending')
        self.assertIsNone(self.claim())
        with transaction(self.engine) as db:
            db.execute(text("UPDATE public.processing_jobs SET available_at=now()-interval '1 second'"))
        second=self.claim()
        with transaction(self.engine) as db:
            jobs.fail(db,second,30)
        self.assertEqual(self.scalar('SELECT status FROM public.processing_jobs'),'failed')
        self.assertEqual(self.scalar('SELECT status FROM public.reports'),'failed')

    def test_expired_final_attempt(self):
        self.enqueue()
        with transaction(self.engine) as db:
            db.execute(text('UPDATE public.processing_jobs SET max_attempts=1'))
        self.claim()
        with transaction(self.engine) as db:
            db.execute(text("UPDATE public.processing_jobs SET locked_at=now()-interval '60 seconds'"))
        self.assertIsNone(self.claim())
        self.assertEqual(self.scalar('SELECT status FROM public.processing_jobs'),'failed')
        self.assertEqual(self.scalar('SELECT status FROM public.reports'),'failed')

    def test_admin_concurrency(self):
        a,b=profile(self.engine),profile(self.engine)
        def change(actor,target):
            try:
                admin.change_role(actor,target,Role.citizen)
                return 'ok'
            except BusinessError as exc:
                return exc.detail['code']
        with patch.object(admin,'transaction',lambda:transaction(self.engine)):
            results=self.race(lambda:change(a,b),lambda:change(b,a))
        self.assertCountEqual(results,['ok','ADMIN_REQUIRED'])
        self.assertEqual(self.scalar("SELECT count(*) FROM public.profiles WHERE role='admin'"),1)
        self.assertEqual(self.scalar('SELECT count(*) FROM public.audit_logs'),1)

    def test_audit_rollback(self):
        a,b=profile(self.engine),profile(self.engine,'citizen')
        with patch.object(admin,'transaction',lambda:transaction(self.engine)), patch.object(admin,'record_audit',side_effect=RuntimeError('audit failed')):
            with self.assertRaises(RuntimeError):
                admin.change_role(a,b,Role.responder)
        self.assertEqual(self.scalar('SELECT role FROM public.profiles WHERE id=:id',id=b),'citizen')
        self.assertEqual(self.scalar('SELECT count(*) FROM public.audit_logs'),0)

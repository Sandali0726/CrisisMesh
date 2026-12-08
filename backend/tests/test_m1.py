import os, unittest
from unittest.mock import patch, MagicMock
from uuid import uuid4
os.environ.setdefault('DATABASE_URL','postgresql+psycopg://test:test@localhost/test')
os.environ.setdefault('SUPABASE_URL','https://example.com')
os.environ.setdefault('SUPABASE_PUBLISHABLE_KEY','test')
from app.services import storage_service as storage, report_service as svc
from app.repositories import report_repository as repo
from app.core.security import Principal, Role
from app.core.exceptions import BusinessError
from app.schemas.report import ReportCreate
from app.api.v1.reports import router
class M1Tests(unittest.TestCase):
    def test_routes(self):
        self.assertEqual(len(router.routes),8)
    def test_validation(self):
        storage.validate(b'\xff\xd8\xffabc\xff\xd9','image/jpeg')
        for data,mime,code in [(b'bad','image/png',415),(b'x'*(storage.MAX_BYTES+1),'image/jpeg',413)]:
            with self.assertRaises(BusinessError) as e: storage.validate(data,mime)
            self.assertEqual(e.exception.status,code)
    def test_owner(self):
        db=MagicMock();db.execute.return_value.mappings.return_value.one_or_none.return_value={'reporter_id':uuid4()}
        with self.assertRaises(BusinessError) as e: repo.get(db,uuid4(),Principal(id=uuid4(),role=Role.citizen))
        self.assertEqual(e.exception.status,404)
    def test_submit_once(self):
        user=Principal(id=uuid4(),role=Role.citizen);id=uuid4()
        with patch.object(svc,'transaction') as tx,patch.object(repo,'get',return_value={'status':'submitted'}),patch.object(repo,'job',side_effect=[None,'pending']),patch.object(svc.job_repository,'enqueue') as enqueue:
            self.assertEqual(svc.progress(user,id,True)['processing_status'],'pending')
            self.assertEqual(svc.progress(user,id,True)['processing_status'],'pending')
            enqueue.assert_called_once()
    def test_finalized_media(self):
        with patch.object(svc,'transaction'),patch.object(repo,'get'),patch.object(repo,'job',return_value='pending'),patch.object(storage,'upload') as upload:
            with self.assertRaises(BusinessError): svc.add_media(Principal(id=uuid4(),role=Role.citizen),uuid4(),b'\xff\xd8\xffabc\xff\xd9','image/jpeg')
            upload.assert_not_called()

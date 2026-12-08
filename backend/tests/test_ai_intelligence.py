import unittest,os
from datetime import datetime,timezone
os.environ.setdefault('DATABASE_URL','postgresql+psycopg://test:test@localhost/test')
os.environ.setdefault('SUPABASE_URL','https://example.com')
os.environ.setdefault('SUPABASE_PUBLISHABLE_KEY','test')
from app.algorithms.similarity import score,rank_candidates
from app.algorithms.priority import assess
from app.algorithms.demand import estimate
from app.main import app
class IntelligenceTests(unittest.TestCase):
    def test_similarity(self):
        v=[1.]+[0.]*383;t=datetime.now(timezone.utc)
        s=score(v,v,(7,80),(7,80),t,t)
        self.assertEqual(rank_candidates({'a':s})['decision'],'strong_provisional')
        self.assertFalse(score(v,v,(7,80),(8,80),t,t)['eligible'])
    def test_uncertainty(self):
        self.assertEqual(assess({}).suggested_priority,'unknown')
        d=estimate([4,8,10]);self.assertEqual((d.low_quantity,d.expected_quantity,d.high_quantity),(4,8,10))
    def test_routes(self):
        paths=app.openapi()['paths']; self.assertIn('/api/v1/reports/{id}/extraction',paths)
        self.assertIn('put',paths['/api/v1/incidents/{id}/demands/{resource_type_id}'])
        self.assertIn('post',paths['/api/v1/reports/{id}/submit'])

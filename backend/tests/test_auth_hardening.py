import os
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4
import httpx
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from app.core import security

class AuthHardening(unittest.TestCase):
    def invoke(self, payload, role='citizen'):
        db=MagicMock()
        db.execute.return_value.scalar_one_or_none.return_value=role
        with patch.dict(os.environ,{'DATABASE_URL':'postgresql://unused','SUPABASE_URL':'https://example.com','SUPABASE_PUBLISHABLE_KEY':'test'}), patch.object(security.httpx,'get',return_value=httpx.Response(200,json=payload)):
            return security.current_user(HTTPAuthorizationCredentials(scheme='Bearer',credentials='test'),db)

    def test_malformed_id(self):
        for payload in ({'id':123},{'id':None},{'id':[]},{'id':'invalid'},[],{}):
            with self.subTest(payload=payload), self.assertRaises(HTTPException) as ctx:
                self.invoke(payload)
            self.assertEqual(ctx.exception.status_code,503)

    def test_invalid_database_role(self):
        with self.assertRaises(HTTPException) as ctx:
            self.invoke({'id':str(uuid4())},'unexpected')
        self.assertEqual(ctx.exception.status_code,403)

    def test_valid_database_role(self):
        uid=uuid4()
        principal=self.invoke({'id':str(uid),'role':'admin'},'citizen')
        self.assertEqual(principal.id,uid)
        self.assertEqual(principal.role,security.Role.citizen)

import unittest
from unittest.mock import patch, MagicMock
from uuid import uuid4
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.admin import router
from app.core.security import current_user, Principal, Role
from app.core.exceptions import BusinessError, business_error_handler
from app.services import admin_service

class AdminTests(unittest.TestCase):
    def setUp(self):
        self.actor=uuid4(); self.target=uuid4()
        self.app=FastAPI(); self.app.include_router(router); self.app.add_exception_handler(BusinessError,business_error_handler)
        self.client=TestClient(self.app)
    def role(self,role):
        self.app.dependency_overrides[current_user]=lambda: Principal(id=self.actor,role=role)
    def test_nonadmins(self):
        for role in (Role.citizen,Role.coordinator,Role.responder):
            self.role(role)
            self.assertEqual(self.client.get('/admin/users').status_code,403)
            self.assertEqual(self.client.get('/admin/audit-logs').status_code,403)
            self.assertEqual(self.client.patch(f'/admin/users/{self.target}/role',json={'role':'admin'}).status_code,403)
    def test_list_and_validation(self):
        self.role(Role.admin)
        with patch.object(admin_service,'list_users',return_value=dict(items=[],total=0,limit=25,offset=0)) as fn:
            self.assertEqual(self.client.get('/admin/users').status_code,200)
            fn.assert_called_once_with(self.actor,25,0)
            self.assertEqual(self.client.get('/admin/users?limit=101').status_code,422)
    def test_invalid_role(self):
        self.role(Role.admin)
        self.assertEqual(self.client.patch(f'/admin/users/{self.target}/role',json={'role':'owner'}).status_code,422)
    def test_self_change(self):
        with patch.object(admin_service,'transaction') as tx:
            db=tx.return_value.__enter__.return_value
            db.execute.return_value.scalar_one_or_none.return_value='admin'
            db.execute.return_value.mappings.return_value.one_or_none.return_value={'id':self.actor,'display_name':'A','role':'admin'}
            with self.assertRaises(BusinessError) as err: admin_service.change_role(self.actor,self.actor,Role.citizen)
            self.assertEqual(err.exception.detail['code'],'SELF_ROLE_CHANGE')
    def test_role_change_audited(self):
        with patch.object(admin_service,'transaction') as tx, patch.object(admin_service,'record_audit') as audit:
            db=tx.return_value.__enter__.return_value
            db.execute.return_value.scalar_one_or_none.return_value='admin'
            db.execute.return_value.mappings.return_value.one_or_none.return_value={'id':self.target,'display_name':'B','role':'citizen'}
            db.execute.return_value.mappings.return_value.one.return_value={'id':self.target,'display_name':'B','role':'responder'}
            self.assertEqual(admin_service.change_role(self.actor,self.target,Role.responder)['role'],'responder')
            audit.assert_called_once_with(db,actor_id=self.actor,action='role_changed',entity_type='profile',entity_id=self.target,details={'old_role':'citizen','new_role':'responder'})

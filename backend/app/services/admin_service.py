from sqlalchemy import text
from app.core.security import Role
from app.core.exceptions import BusinessError
from app.core.transactions import transaction
from app.services.audit_service import record_audit

# All application role writers must use this lock protocol.
ROLE_LOCK = 91302741

def ensure_admin(db, actor):
    role = db.execute(text('SELECT role FROM public.profiles WHERE id=:id'), {'id':actor}).scalar_one_or_none()
    if role != Role.admin.value:
        raise BusinessError(403,'ADMIN_REQUIRED','Administrator access required.')

def list_users(actor, limit, offset):
    with transaction() as db:
        ensure_admin(db, actor)
        total = db.execute(text('SELECT count(*) FROM public.profiles')).scalar_one()
        rows = db.execute(text('SELECT id, display_name, role FROM public.profiles ORDER BY id LIMIT :limit OFFSET :offset'), {'limit':limit,'offset':offset}).mappings().all()
        return dict(items=[dict(r) for r in rows], total=total, limit=limit, offset=offset)

def change_role(actor, target, role):
    with transaction() as db:
        db.execute(text('SELECT pg_advisory_xact_lock(:key)'), {'key':ROLE_LOCK})
        ensure_admin(db, actor)
        row = db.execute(text('SELECT id, display_name, role FROM public.profiles WHERE id=:id FOR UPDATE'), {'id':target}).mappings().one_or_none()
        if row is None:
            raise BusinessError(404,'PROFILE_NOT_FOUND','Profile not found.')
        old = row['role']
        if old == role.value:
            return dict(row)
        if actor == target:
            raise BusinessError(409,'SELF_ROLE_CHANGE','Ask another administrator to change your role.')
        if old == 'admin' and role != Role.admin:
            count = db.execute(text("SELECT count(*) FROM public.profiles WHERE role='admin'")).scalar_one()
            if count <= 1:
                raise BusinessError(409,'LAST_ADMIN','Cannot remove the last administrator.')
        result = db.execute(text('UPDATE public.profiles SET role=CAST(:role AS public.user_role) WHERE id=:id RETURNING id, display_name, role'), {'role':role.value,'id':target}).mappings().one()
        record_audit(db, actor_id=actor, action='role_changed', entity_type='profile', entity_id=target, details={'old_role':old,'new_role':role.value})
        return dict(result)

def list_audit(actor, limit, offset):
    with transaction() as db:
        ensure_admin(db, actor)
        total = db.execute(text('SELECT count(*) FROM public.audit_logs')).scalar_one()
        rows = db.execute(text('SELECT id, actor_id, action, entity_type, entity_id, details, created_at FROM public.audit_logs ORDER BY created_at DESC, id DESC LIMIT :limit OFFSET :offset'), {'limit':limit,'offset':offset}).mappings().all()
        items=[]
        for row in rows:
            item=dict(row)
            # Expose only known safe role-change fields; other details are withheld.
            raw=item['details'] or {}
            item['details']={k:raw[k] for k in ('old_role','new_role') if isinstance(raw.get(k), str) and raw[k] in {r.value for r in Role}} if item['action']=='role_changed' and isinstance(raw,dict) else {}
            items.append(item)
        return dict(items=items,total=total,limit=limit,offset=offset)

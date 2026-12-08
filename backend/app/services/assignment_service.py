from sqlalchemy import text
from ..core.exceptions import BusinessError
from ..core.security import Role
from .audit_service import record_audit

FIELDS='id,incident_id,allocation_item_id,resource_id,inventory_id,assigned_to,quantity,status'
ACTIVE=('reserved','assigned','in_progress')

def get(db,id,user,lock=False):
    row=db.execute(text(f'SELECT {FIELDS} FROM public.assignments WHERE id=:id'+(' FOR UPDATE' if lock else '')),{'id':id}).mappings().one_or_none()
    if row is None or (user.role==Role.responder and row['assigned_to']!=user.id):
        raise BusinessError(404,'ASSIGNMENT_NOT_FOUND','Assignment not found.')
    return dict(row)

def page(db,user,limit,offset):
    where=' WHERE assigned_to=:uid' if user.role==Role.responder else ''
    params={'uid':user.id,'limit':limit,'offset':offset}
    total=db.execute(text('SELECT count(*) FROM public.assignments'+where),params).scalar_one()
    rows=db.execute(text(f'SELECT {FIELDS} FROM public.assignments'+where+' ORDER BY approved_at DESC,id LIMIT :limit OFFSET :offset'),params).mappings()
    return dict(items=[dict(r) for r in rows],total=total,limit=limit,offset=offset)

def transition_allowed(old,new,role):
    return (old,new) in {('assigned','in_progress'),('in_progress','completed')} or (role==Role.coordinator and old in ACTIVE and new=='cancelled')

def log_update(db,id,status,note,user):
    row=db.execute(text('''INSERT INTO public.assignment_updates(assignment_id,status,note,updated_by)
    VALUES (:id,CAST(:status AS public.assignment_status),:note,:uid) RETURNING assignment_id,status,note,created_at AS updated_at'''),dict(id=id,status=status,note=note,uid=user.id)).mappings().one()
    record_audit(db,actor_id=user.id,action='assignment_updated',entity_type='assignment',entity_id=id,details={'status':status})
    return dict(row)

def assign(db,id,target,user):
    row=get(db,id,user,True)
    if row['status'] not in ('reserved','assigned'):
        raise BusinessError(409,'INVALID_TRANSITION','Assignment cannot be reassigned.')
    role=db.execute(text('SELECT role FROM public.profiles WHERE id=:id FOR SHARE'),{'id':target}).scalar_one_or_none()
    if role!='responder': raise BusinessError(422,'INVALID_ASSIGNEE','Select a responder profile.')
    if row['assigned_to']==target and row['status']=='assigned': return row
    db.execute(text("UPDATE public.assignments SET assigned_to=:target,status='assigned' WHERE id=:id"),dict(id=id,target=target))
    if row['resource_id']:
        change_resource(db,row['resource_id'],('reserved','assigned'),'assigned')
    log_update(db,id,'assigned',None,user)
    return get(db,id,user)

def change_resource(db,id,allowed,new):
    current=db.execute(text('SELECT status FROM public.resources WHERE id=:id FOR UPDATE'),{'id':id}).scalar_one_or_none()
    if current not in allowed: raise BusinessError(409,'RESOURCE_STATE_CONFLICT','Resource state changed; review allocation.')
    db.execute(text('UPDATE public.resources SET status=CAST(:s AS public.resource_status),version=version+1,updated_at=now() WHERE id=:id'),dict(s=new,id=id))

def progress(db,id,status,note,user):
    row=get(db,id,user,True)
    if not transition_allowed(row['status'],status,user.role): raise BusinessError(409,'INVALID_TRANSITION','Invalid assignment status transition.')
    if row['resource_id']:
        allowed={'reserved':('reserved',),'assigned':('assigned',),'in_progress':('in_use',)}[row['status']]
        change_resource(db,row['resource_id'],allowed,'in_use' if status=='in_progress' else 'available')
    db.execute(text('''UPDATE public.assignments SET status=CAST(:s AS public.assignment_status),
    completed_at=CASE WHEN :s IN ('completed','cancelled') THEN now() ELSE NULL END WHERE id=:id'''),dict(s=status,id=id))
    return log_update(db,id,status,note,user)

def updates(db,id,user,limit,offset):
    get(db,id,user)
    params=dict(id=id,limit=limit,offset=offset)
    total=db.execute(text('SELECT count(*) FROM public.assignment_updates WHERE assignment_id=:id'),params).scalar_one()
    rows=db.execute(text('SELECT assignment_id,status,note,created_at AS updated_at FROM public.assignment_updates WHERE assignment_id=:id ORDER BY created_at DESC,id DESC LIMIT :limit OFFSET :offset'),params).mappings()
    return dict(items=[dict(r) for r in rows],total=total,limit=limit,offset=offset)

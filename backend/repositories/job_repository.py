from dataclasses import dataclass
from uuid import UUID, uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from ..core.exceptions import BusinessError

@dataclass(frozen=True)
class JobLease:
    id: UUID
    report_id: UUID
    lease_owner: str
    attempt_count: int
    max_attempts: int

def enqueue(db: Session, report_id: UUID) -> UUID:
    # Caller must lock the report and check ownership before finalization.
    return db.execute(text("""
      INSERT INTO public.processing_jobs(report_id) VALUES (:report)
      ON CONFLICT (report_id, job_type) DO UPDATE SET report_id=EXCLUDED.report_id
      RETURNING id
    """), {'report':report_id}).scalar_one()

def claim(db: Session, lease_seconds: int = 300) -> JobLease | None:
    if lease_seconds < 1: raise ValueError('lease_seconds must be positive')
    # Expired final attempts are terminal; update report in same transaction.
    db.execute(text("""
      WITH expired AS (
        UPDATE public.processing_jobs SET status='failed', lease_owner=NULL,
          locked_at=NULL, completed_at=now(), last_error='LEASE_EXPIRED'
        WHERE job_type='process_report' AND status='running'
          AND locked_at <= now()-(:ttl * interval '1 second') AND attempt_count>=max_attempts
        RETURNING report_id
      ) UPDATE public.reports SET status='failed', updated_at=now()
        WHERE id IN (SELECT report_id FROM expired)
    """), {'ttl':lease_seconds})
    row=db.execute(text("""
      WITH candidate AS (
        SELECT id FROM public.processing_jobs WHERE job_type='process_report'
          AND attempt_count<max_attempts AND ((status='pending' AND available_at<=now())
          OR (status='running' AND locked_at<=now()-(:ttl * interval '1 second')))
        ORDER BY available_at, created_at, id LIMIT 1 FOR UPDATE SKIP LOCKED
      ) UPDATE public.processing_jobs j SET status='running', attempt_count=j.attempt_count+1,
        locked_at=now(), lease_owner=:owner, completed_at=NULL
        FROM candidate c WHERE j.id=c.id
        RETURNING j.id,j.report_id,j.lease_owner,j.attempt_count,j.max_attempts
    """), {'ttl':lease_seconds,'owner':str(uuid4())}).mappings().one_or_none()
    if row is None: return None
    db.execute(text("UPDATE public.reports SET status='processing', updated_at=now() WHERE id=:id"), {'id':row['report_id']})
    return JobLease(**row)

def lock_lease(db: Session, job: JobLease, lease_seconds: int):
    valid=db.execute(text("""
      SELECT id FROM public.processing_jobs WHERE id=:id AND status='running'
        AND lease_owner=:owner AND locked_at>now()-(:ttl * interval '1 second') FOR UPDATE
    """), {'id':job.id,'owner':job.lease_owner,'ttl':lease_seconds}).scalar_one_or_none()
    if valid is None: raise BusinessError(409,'JOB_LEASE_LOST','Processing lease expired or replaced.')

def complete(db: Session, job: JobLease, lease_seconds: int):
    lock_lease(db,job,lease_seconds)
    db.execute(text("""UPDATE public.processing_jobs SET status='completed', completed_at=now(),
      locked_at=NULL, lease_owner=NULL, last_error=NULL WHERE id=:id"""), {'id':job.id})
    # Handler owns report status (processed/pending_review/linked).

def fail(db: Session, job: JobLease, lease_seconds: int):
    lock_lease(db,job,lease_seconds)
    terminal=job.attempt_count>=job.max_attempts
    db.execute(text("""UPDATE public.processing_jobs SET status=CAST(:status AS public.job_status),
      locked_at=NULL, lease_owner=NULL, last_error='PROCESSING_FAILED',
      available_at=now()+(:delay * interval '1 second'),
      completed_at=CASE WHEN :terminal THEN now() ELSE NULL END WHERE id=:id"""),
      {'status':'failed' if terminal else 'pending','delay':min(60,2**min(job.attempt_count,6)), 'terminal':terminal,'id':job.id})
    db.execute(text("UPDATE public.reports SET status=CAST(:status AS public.report_status), updated_at=now() WHERE id=:id"),
      {'status':'failed' if terminal else 'submitted','id':job.report_id})

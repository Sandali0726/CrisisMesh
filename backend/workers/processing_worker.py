"""Worker orchestration. No jobs are consumed without a real handler."""
import logging
import time
from ..core.transactions import transaction
from ..core.exceptions import BusinessError
from ..repositories import job_repository as jobs

log=logging.getLogger(__name__)

def run_once(prepare, persist, lease_seconds=300):
    # prepare(job) performs external work without writes; persist(db, job, result)
    # performs all durable writes, including report status, in the fenced transaction.
    with transaction() as db:
        job=jobs.claim(db,lease_seconds)
    if job is None: return False
    try:
        result=prepare(job)
        with transaction() as db:
            jobs.lock_lease(db,job,lease_seconds)
            persist(db,job,result)
            jobs.complete(db,job,lease_seconds)
    except Exception:
        log.warning('Processing failed for job %s',job.id)
        try:
            with transaction() as db:
                jobs.fail(db,job,lease_seconds)
        except BusinessError as exc:
            if exc.detail['code']!='JOB_LEASE_LOST': raise
    return True

def run_forever(prepare,persist,lease_seconds=300,poll_seconds=2):
    if poll_seconds<=0: raise ValueError('poll_seconds must be positive')
    while True:
        if not run_once(prepare,persist,lease_seconds): time.sleep(poll_seconds)

if __name__=='__main__':
    raise SystemExit('Worker handler not installed. Dev 4 must wire prepare and persist before starting.')

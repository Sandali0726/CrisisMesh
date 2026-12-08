from .processing_worker import run_forever
from ..services.extraction_service import prepare as extract
from ..services.embedding_service import embed,model
from ..services.fusion_service import persist

def prepare(job):
    report,e=extract(job)
    return report,e,embed(e.normalized_text or report['description'])

if __name__=='__main__':
    model() # load before claiming a lease
    run_forever(prepare,persist,lease_seconds=600)

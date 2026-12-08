import json
from sqlalchemy import text
from ..algorithms.similarity import score,rank_candidates

def persist(db,job,result):
    report,e,vector=result
    p=e.model_dump(mode='json'); p['embedding']=vector
    for k in ('resource_needs','urgency_signals','image_observations','evidence_refs','embedding'): p[k]=json.dumps(p[k])
    db.execute(text('SELECT pg_advisory_xact_lock(91302742)'))
    db.execute(text('''INSERT INTO public.report_extractions(report_id,model_name,language,normalized_text,incident_type,people_count,resource_needs,urgency_signals,image_observations,evidence_refs,embedding) VALUES (:report_id,:model_name,:language,:normalized_text,:incident_type,:people_count,CAST(:resource_needs AS jsonb),CAST(:urgency_signals AS jsonb),CAST(:image_observations AS jsonb),CAST(:evidence_refs AS jsonb),CAST(:embedding AS jsonb))'''),p)
    candidates=db.execute(text('''SELECT i.id,i.incident_type,r.latitude,r.longitude,coalesce(r.observed_at,r.created_at) AS time,e.embedding FROM public.incidents i JOIN public.incident_reports ir ON ir.incident_id=i.id JOIN public.reports r ON r.id=ir.report_id JOIN public.report_extractions e ON e.report_id=r.id WHERE i.status IN ('detected','under_review') AND ir.review_status<>'rejected' AND e.embedding IS NOT NULL AND (ir.review_status='approved' OR ir.relationship='supporting') AND extensions.ST_DWithin(i.location,extensions.ST_SetSRID(extensions.ST_MakePoint(:lon,:lat),4326)::extensions.geography,2000)'''),{'lat':report['latitude'],'lon':report['longitude']}).mappings()
    scores={}
    for c in candidates:
        s=score(vector,c['embedding'],(report['latitude'],report['longitude']),(c['latitude'],c['longitude']),report['observed_at'] or report['created_at'],c['time'],compatible=c['incident_type']==(e.incident_type or 'unknown'))
        if s['eligible'] and s['score']>scores.get(c['id'],{}).get('score',-1): scores[c['id']]=s
    ranked=rank_candidates(scores); matches=ranked['candidates']; relation='proposed_match'
    if ranked['decision']=='strong_provisional': iid,similarity=matches[0]
    else:
        iid=db.execute(text("INSERT INTO public.incidents(title,incident_type,status,latitude,longitude) VALUES (:title,:kind,'under_review',:lat,:lon) RETURNING id"),{'title':(e.incident_type or 'Unknown incident')[:120],'kind':e.incident_type or 'unknown','lat':report['latitude'],'lon':report['longitude']}).scalar_one(); similarity=None; relation='supporting'
    args={'i':iid,'r':job.report_id,'rel':relation,'s':similarity}
    db.execute(text('INSERT INTO public.incident_reports(incident_id,report_id,relationship,similarity_score) VALUES (:i,:r,:rel,:s)'),args)
    if e.people_count is not None:
        value={'value':e.people_count,'unit':'persons','scope':'reported incident'}
        args.update(v=json.dumps(value),time=report['observed_at'],ref=str(job.report_id))
        claim=db.execute(text("INSERT INTO public.incident_claims(incident_id,report_id,field_name,value_json,observed_at,evidence_ref) VALUES (:i,:r,'people_count',CAST(:v AS jsonb),:time,:ref) RETURNING id"),args).scalar_one()
        for old in db.execute(text("SELECT id,value_json,observed_at FROM public.incident_claims WHERE incident_id=:i AND field_name='people_count' AND id<>:c"),{'i':iid,'c':claim}).mappings():
            value=old['value_json']
            n=value.get('value') if isinstance(value,dict) else value
            m=e.people_count
            if isinstance(n,int) and old['observed_at']==report['observed_at'] and abs(n-m)>=1 and abs(n-m)/max(n,m,1)>=.2:
                conflict=db.execute(text("INSERT INTO public.incident_conflicts(incident_id,field_name) VALUES (:i,'people_count') RETURNING id"),args).scalar_one()
                for cid in (claim,old['id']): db.execute(text('INSERT INTO public.conflict_claims(conflict_id,incident_id,claim_id) VALUES (:f,:i,:c)'),{'f':conflict,'i':iid,'c':cid})
    db.execute(text('UPDATE public.incidents SET version=version+1,updated_at=now() WHERE id=:i'),args)
    db.execute(text("UPDATE public.reports SET status='pending_review',updated_at=now() WHERE id=:r"),args)

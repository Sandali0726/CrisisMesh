"""A4: prototype only, not validated emergency triage."""
from decimal import Decimal
from app.schemas.assessment import Assessment

WEIGHTS={'life_threat':.4,'people':.2,'hazard':.2,'vulnerability':.1,'waiting':.1}

def category(v):
    return 'p1' if v>=.75 else 'p2' if v>=.5 else 'p3' if v>=.25 else 'p4'

def assess(factors,*,immediate_threat=False):
    if set(factors)-set(WEIGHTS): raise ValueError('Unknown factor')
    lo=hi=Decimal(0); refs=[]
    for k,w in WEIGHTS.items():
        v=factors.get(k); a,b=(0,1) if v is None else v if isinstance(v,(tuple,list)) else (v,v)
        if not 0<=a<=b<=1: raise ValueError('Invalid factor interval')
        l,h=Decimal(str(w))*Decimal(str(a)),Decimal(str(w))*Decimal(str(b));lo+=l;hi+=h
        refs.append({'factor':k,'weight':w,'lower':a,'upper':b,'contribution_low':float(l),'contribution_high':float(h)})
    p='p1' if immediate_threat else category(float(lo)) if category(float(lo))==category(float(hi)) else 'unknown'
    refs.append({'score_low':float(lo),'score_high':float(hi),'immediate_threat_override':immediate_threat})
    return Assessment(suggested_priority=p,confirmed_priority=None,rationale=f'Prototype risk interval {lo}–{hi}; coordinator review required.',evidence_refs=refs)

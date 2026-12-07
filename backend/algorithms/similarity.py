"""Stage 07 A2: pure pair scoring; database candidate retrieval is external."""
from math import sin, cos, radians, asin, sqrt, exp, isfinite, hypot
from datetime import datetime


def distance_km(a, b):
    for lat, lon in (a, b):
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError('Invalid coordinates')
    p, q = radians(a[0]), radians(b[0])
    h = sin((q-p)/2)**2 + cos(p)*cos(q)*sin(radians(b[1]-a[1])/2)**2
    return 12742*asin(sqrt(min(1,max(0,h))))


def cosine(a,b):
    if len(a)!=384 or len(b)!=384 or not all(isfinite(x) for x in (*a,*b)):
        raise ValueError('Expected finite 384-D vectors')
    na,nb=hypot(*a),hypot(*b)
    if not na or not nb: raise ValueError('Zero embedding')
    return max(0,min(1,sum((x/na)*(y/nb) for x,y in zip(a,b))))


def score(a,b,location_a,location_b,time_a:datetime,time_b:datetime,*,compatible=True,active=True):
    if any(t.utcoffset() is None for t in (time_a,time_b)):
        raise ValueError('Timezone required')
    d=distance_km(location_a,location_b)
    t=abs((time_a-time_b).total_seconds())/60
    s=cosine(a,b)
    g,h=exp(-d/.5),exp(-t/120)
    value=.5*s+.3*g+.2*h
    eligible=compatible and active and d<=2 and t<=360
    return {'score':value,'semantic':s,'spatial':g,'temporal':h,'eligible':eligible}


def rank_candidates(scores):
    """Input incident ID -> best eligible representative score after cluster gates."""
    ranked=sorted(((k,v['score']) for k,v in scores.items() if v['eligible'] and v['score']>=.6),key=lambda x:(-x[1],str(x[0])))
    if not ranked: return {'decision':'separate','candidates':[]}
    ambiguous=len(ranked)>1 and ranked[0][1]-ranked[1][1]<.05
    return {'decision':'review' if ambiguous or ranked[0][1]<.8 else 'strong_provisional','candidates':ranked}

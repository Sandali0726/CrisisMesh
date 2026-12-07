"""A3: compare claims only after caller establishes common scope and context."""
from math import isfinite

INCOMPATIBLE={'road_access':{frozenset(('blocked','accessible'))},'building_occupied':{frozenset((True,False))},'boat_required':{frozenset((True,False))}}


def compare(field,a,b,*,comparable=False,possible_update=False):
    if not comparable or a is None or b is None: return {'status':'not_comparable'}
    if possible_update: return {'status':'possible_update'}
    if field=='people_count':
        if any(type(v) is not int or v<0 for v in (a,b)): raise ValueError('Invalid count')
        delta=abs(a-b); relative=delta/max(a,b,1)
        return {'status':'conflict' if delta>=1 and relative>=.2 else 'no_conflict','relative':relative,'absolute':delta}
    if field in INCOMPATIBLE:
        if field=='road_access' and not all(isinstance(v,str) for v in (a,b)): raise ValueError('Invalid road value')
        if field!='road_access' and not all(type(v) is bool for v in (a,b)): raise ValueError('Invalid Boolean claim')
        return {'status':'conflict' if frozenset((a,b)) in INCOMPATIBLE[field] else 'no_conflict'}
    return {'status':'unsupported_field'}

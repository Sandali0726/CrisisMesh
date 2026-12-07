"""A5: input counts must be comparable and deduplicated by evidence identity."""
from statistics import median
from math import ceil,isfinite
from app.schemas.assessment import DemandUpdate


def estimate(counts,*,coefficient=1,expected_version=1):
    values=list(counts)
    if not values: return None
    if any(type(v) is not int or v<0 for v in values): raise ValueError('Invalid count')
    if not isfinite(coefficient) or coefficient<0: raise ValueError('Invalid coefficient')
    low,expected,high=min(values),ceil(median(values)),max(values)
    return DemandUpdate(low_quantity=ceil(low*coefficient),expected_quantity=ceil(expected*coefficient),high_quantity=ceil(high*coefficient),expected_version=expected_version)

"""Canonical snapshot for JSON-compatible validated solver inputs."""
import hashlib,json
from copy import deepcopy

def canonical(snapshot):
    data=deepcopy(snapshot)
    for key,fields in {'incidents':('id',),'resources':('id',),'inventory':('id',),'types':('id',),'demands':('incident_id','resource_type_id'),'edges':('incident_id','source_id')}.items():
        data[key]=sorted(data.get(key,[]),key=lambda row:tuple(str(row[f]) for f in fields))
    return json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False)

def snapshot_hash(snapshot):
    return hashlib.sha256(canonical(snapshot).encode()).hexdigest()

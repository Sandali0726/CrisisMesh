"""Read-only deployment smoke test; no credentials or mutations."""
import argparse
import json
from urllib.request import urlopen
from urllib.error import HTTPError

def check(api, frontend, readiness=True):
    for path, expected in [('health', {'status':'ok'})] + ([('ready',{'database':'ok'})] if readiness else []):
        with urlopen(f'{api}/{path}',timeout=10) as r:
            if r.status != 200 or json.load(r) != expected: raise RuntimeError(f'{path} failed')
    for path in ['auth/me','admin/users']:
        try:
            with urlopen(f'{api}/{path}',timeout=10): pass
        except HTTPError as e:
            if e.code == 401: continue
            raise
        raise RuntimeError('Protected endpoint accepted anonymous request')
    with urlopen(frontend+'/login',timeout=10) as r:
        if r.status != 200: raise RuntimeError('Frontend unavailable')
    print('Smoke checks passed')

if __name__ == '__main__':
    p=argparse.ArgumentParser(); p.add_argument('--api',default='http://localhost:8001/api/v1'); p.add_argument('--frontend',default='http://localhost:3000'); p.add_argument('--skip-ready',action='store_true'); a=p.parse_args(); check(a.api.rstrip('/'),a.frontend.rstrip('/'),not a.skip_ready)

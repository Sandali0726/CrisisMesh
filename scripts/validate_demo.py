"""Explicit, read-only demo database check. Never prints credentials or user IDs."""
import argparse, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
def main():
    p=argparse.ArgumentParser();p.add_argument('--confirm-demo',action='store_true',required=True);p.parse_args()
    import os
    os.chdir(ROOT/'backend')
    from sqlalchemy import text
    from app.core.database import engine
    checks=[('demo roles',"SELECT count(*)=4 FROM public.profiles p JOIN auth.users u ON u.id=p.id WHERE (u.email,p.role::text) IN (('citizen@example.com','citizen'),('coordinator@example.com','coordinator'),('responder@example.com','responder'),('admin@example.com','admin'))"),('resource types',"SELECT count(*)=3 FROM public.resource_types WHERE (code,kind::text,unit) IN (('BOAT','reusable','persons'),('FOOD','consumable','packs'),('WATER','consumable','litres'))"),('available demo boats',"SELECT count(*)=2 FROM public.resources r JOIN public.resource_types t ON t.id=r.resource_type_id WHERE t.code='BOAT' AND r.code IN ('BOAT-DEMO-01','BOAT-DEMO-02') AND r.capacity=6 AND r.status='available'"),('demo inventory',"SELECT count(*)=2 FROM public.resource_inventory i JOIN public.resource_types t ON t.id=i.resource_type_id WHERE i.site_code='DEMO-SITE-A' AND (t.code,i.quantity_available) IN (('FOOD',100),('WATER',200))")]
    ok=True
    try:
        with engine().connect() as c:
            with c.begin():
                c.execute(text('SET TRANSACTION READ ONLY'))
                for name,sql in checks:
                    passed=bool(c.execute(text(sql)).scalar_one());ok &= passed;print(f'{name}: {"PASS" if passed else "FAIL"}')
    except Exception:
        print('Demo validation unavailable; check connection and read permissions.',file=sys.stderr);return 1
    return 0 if ok else 1
if __name__=='__main__': sys.exit(main())

# Batch 3 — isolated PostgreSQL and security tests
Baseline 4736baf. No production migration or shared database changes. Install alongside D1-10.3; security.py is the only replaced application file.

From repository root, with Docker Desktop running:

```powershell
docker compose -f compose.test.yml up -d --wait
$env:CRISISMESH_TEST_DATABASE_URL = 'postgresql+psycopg://cm_test:cm_test_local_only@127.0.0.1:55432/crisismesh_test'
cd backend
python -m unittest discover -s tests/postgres -v
cd ..
docker compose -f compose.test.yml down
Remove-Item Env:CRISISMESH_TEST_DATABASE_URL
```

Recreate the container before every integration run; setup refuses an existing schema. Never point the test URL at a shared database or tunnel. The fixture uses a minimal auth.users table and role stubs, not actual Supabase Auth or Storage. The real initial migration is applied unchanged. Optional vector/storage migrations are outside scope. The local password is a disposable test credential, not a production secret. No DATABASE_URL override is required. Ordinary unit discovery does not recurse into tests/postgres (no __init__.py). The new CI workflow runs separately and fails if setup or tests fail. Add its status check when enabling branch protection later.

Security changes: malformed upstream UUID values produce 503; unexpected stored roles produce 403. Existing role and response contracts are preserved. Tests use mocked HTTP for authentication and actual SQL for integration. Admin audit rollback injects an audit failure; no external auth service is contacted. Concurrency tests use independent sessions and bounded waits. These tests do not prove all possible schedules or protect against direct database role writes. Worker persistence callback and other modules remain future integration gates.

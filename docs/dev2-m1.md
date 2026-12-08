# M1 citizen reporting
Baseline main ee1c954. Extract ZIP into repository root on feature/citizen-reporting. No migration or shared dependency changes. Dev 4 owns extraction and retry processing; add its extraction route without replacing this router.

## Configuration
Use Dev 1 setup scripts and existing backend/.env and frontend/.env.local. Set the legacy Supabase service_role JWT in the backend process environment only (not frontend, not git). PowerShell: `$env:SUPABASE_STORAGE_SERVICE_ROLE_KEY = Read-Host 'Storage service role key' -MaskInput` (PowerShell 7); bash: `read -rs SUPABASE_STORAGE_SERVICE_ROLE_KEY; export SUPABASE_STORAGE_SERVICE_ROLE_KEY`. Start backend from backend directory in same shell. Existing private report-evidence bucket required. Do not reset DB. Docker compose users must explicitly inject the variable into backend container. The REST adapter expects Supabase signedURL relative to /storage/v1; verify on demo project.

## Run
From root activate .venv; `cd backend; python -m uvicorn app.main:app --port 8001`. Separate terminal `cd frontend; npm ci; npm run dev`. Login as citizen. Create report, manually enter coordinates or use geolocation, attach up to five images, review and submit. Track history and status. Coordinator GET /reports lists finalized reports only. No public tracking tokens. Draft status is represented by absence of job; submitted is existing DB enum. Dev 4 worker must be running for progression beyond pending.

## Test
From backend `python -m unittest discover -s tests -v`; from frontend `npm run test; npm run typecheck; npm run build`. Use demo accounts only. Verify two citizen accounts cannot access each other's IDs, coordinator sees finalized only, repeated create with same key and same body returns same ID, changed body returns 409, repeated submit produces one job, post-submit upload returns 409, oversized and wrong signature files rejected, signed link expires after five minutes. Check real upload and signed URL in demo project. No live storage or PostgreSQL integration run was performed in package generation. Browser CI admin failures are pre-existing.

## Limitations
Image validation checks signatures, not full decoding or malware scanning; deploy with ingress body limits, rate limiting and image scanning before public use. Storage and DB are not atomic: deterministic content paths allow retry with same bytes; orphan cleanup is a future maintenance task. Upload holds report lock during bounded storage call. Retry state is in memory, not persisted across reload; history allows finalizing existing draft but not resuming missing uploads. No offline submission, image preview, map picker, observed-time input or translated raw server status enum in this version. Translation review by native speakers recommended. Frontend build/typecheck and real provider behavior need verification. No privileged credentials included.

## Git
Use your own identity. `git switch -c feature/citizen-reporting` (or switch existing branch). Review `git status` and `git diff`; stage only package files, commit `feat(m1): implement citizen reporting and evidence tracking`, push `git push -u origin feature/citizen-reporting`. Open PR to main; coordinate with Dev 1. Do not stage .env or test output.

# CrisisMesh

CrisisMesh is an AI-assisted disaster response coordination platform for multilingual citizen reports, evidence review, uncertainty-aware resource allocation, responder assignments, and isolated what-if simulations.

AI analyzes, optimization recommends, and humans authorize.

## Run locally on Windows PowerShell

Requirements: Python 3.12, Node.js 22.13+, npm, and a configured Supabase/Postgres database. The frontend uses the public Supabase key only; the backend uses the database connection and server-only storage key.

From the repository root:

```powershell
.\scripts\setup.ps1
```

Fill `backend/.env` with `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, and `SUPABASE_STORAGE_SERVICE_ROLE_KEY`. Keep `backend/.env` and `frontend/.env.local` out of Git.

Start the backend in terminal 1:

```powershell
Set-Location .\backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

If Windows blocks port 8000, use the included launcher instead:

```powershell
.\scripts\start-backend.ps1
```

Add `-Reload` when you want automatic reloads during development.

Start the frontend in terminal 2:

```powershell
Set-Location .\frontend
npm run dev
```

Open http://localhost:3000. The API docs are at http://localhost:8001/docs, health is http://localhost:8001/api/v1/health, and readiness is http://localhost:8001/api/v1/ready.

The frontend is an installable PWA for both citizen and operations workspaces. In Chrome or Edge, open the running site and choose **Install CrisisMesh** or **Add to home screen**. The mobile shell includes bottom navigation, safe-area spacing, an install prompt, offline fallback, and does not cache authenticated API responses.

If `GEMINI_API_KEY` is configured, start the processing worker in terminal 3:

```powershell
Set-Location .\backend
..\.venv\Scripts\python.exe -m app.workers.ai_processing
```

The worker extracts structured evidence, preserves source claims, creates a reviewable incident, and never verifies or dispatches automatically.

## Verification

```powershell
Set-Location .\backend
..\.venv\Scripts\python.exe -m unittest discover -s tests -v

Set-Location ..\frontend
npm run generate:api
npm run typecheck
npm run build
npm test
```

The frontend test script requires Node 22 because it uses `--experimental-strip-types`. Use fictional demo data only. Do not claim real emergency-response readiness from this prototype without completing the database, AI, evaluation, and operational safety checks documented in `docs/`.

If PR #5 reports merge conflicts, run `.\scripts\resolve-pr5.ps1` from a clean writable clone after committing the local UI/PWA changes. It merges `origin/main`, resolves the listed files in favor of the newer incident-processing implementation, and pushes `Optimization_simulation`.

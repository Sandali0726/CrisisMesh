# Dev 1 Batch 4 — deployment and demo
Baseline e201dd970a535641d0a58508e6b2300853e9ac44. PostgreSQL job 147205190536 failed before tests because psycopg parsed SQL format %I. Execute the static migration with no_parameters and recreate preinstalled PostGIS in extensions in the guarded disposable database only. Never apply this fixture to the hosted database. Recreate the test container before reruns.

## Local container deployment (PowerShell)
Keep backend/.env and frontend/.env.local outside Git. Backend uses existing DATABASE_URL, SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, CORS_ORIGINS=http://localhost:3000. Frontend uses only public settings; never supply a service role key. Stop existing servers on ports 8001 and 3000 before starting containers.

```
docker compose --env-file frontend/.env.local -f compose.deploy.yml up -d --build
python scripts/smoke.py
docker compose --env-file frontend/.env.local -f compose.deploy.yml logs --tail 50
docker compose --env-file frontend/.env.local -f compose.deploy.yml down
```

The browser uses localhost:8001, not the Docker service name. Public frontend values are embedded at build time; rebuild when they change. Backend startup validates config, not database connectivity. /health is liveness, /ready checks database. No migrations or seed operations run at startup. Use the existing demo environment only. CI builds both images and tests anonymous access, liveness and frontend login; skips database readiness because no hosted credentials are supplied. Separate PostgreSQL CI exercises database behavior. Request metadata logs contain generated ID, status and duration; default access logging is disabled in the container. Unhandled exception traces from the server and future module logs may still contain sensitive information; review before external deployment.

## Hosted deployment
Use the Dockerfiles with HTTPS reverse proxy or container host. Set backend runtime secrets through host secret settings, CORS to exact frontend HTTPS origin, and frontend build args to public HTTPS API and auth URLs. Do not publish raw database credentials. The local Compose binds loopback only. No hosted service is provisioned by this package. Configure TLS, backups, rate limiting and operational monitoring before real use. Worker is not launched until Dev 4 supplies real handlers.

## Demo checklist
Use fictional accounts and data, never real emergency reports. Verify all four role logins, admin listing, and health/readiness. After other modules merge, rehearse citizen report → extraction → conflict review → verified demand → allocation approval → responder update → isolated simulation. Demonstrate contradictory counts and uncertainty; clearly label simulated results. Do not claim operational dispatch or validated rescue prioritization. Existing seed data can be reused; no additional data is inserted automatically. Record commit and CI links, prepare screenshots/video fallback, and verify no secrets in recordings. Full demo remains blocked on operational modules.

# CrisisMesh — Stage 05 Database Schema

Repository: https://github.com/Sandali0726/CrisisMesh

## Current repository status

The backend foundation is committed. The live Supabase database has 21 application tables, PostGIS, pgcrypto and pgvector in the extensions schema, and the private report-evidence bucket. These scripts preserve the original Stage 05 baseline; they are not a full catalog dump. Do not rerun the initial schema on the existing project.

## ER diagram (core)

```mermaid
erDiagram
    PROFILES ||--o{ REPORTS : submits
    REPORTS ||--o{ REPORT_MEDIA : includes
    REPORTS ||--o{ PROCESSING_JOBS : queues
    REPORTS ||--o| REPORT_EXTRACTIONS : produces
    INCIDENTS ||--o{ INCIDENT_REPORTS : groups
    REPORTS ||--o{ INCIDENT_REPORTS : linked_in
    INCIDENTS ||--o{ INCIDENT_CLAIMS : has
    REPORTS ||--o{ INCIDENT_CLAIMS : sources
    INCIDENTS ||--o{ INCIDENT_CONFLICTS : identifies
    INCIDENT_CONFLICTS ||--o{ CONFLICT_CLAIMS : includes
    INCIDENT_CLAIMS ||--o{ CONFLICT_CLAIMS : cited_by
    INCIDENTS ||--o{ INCIDENT_ASSESSMENTS : evaluated_by
    INCIDENTS ||--o{ INCIDENT_DEMANDS : requires
    RESOURCE_TYPES ||--o{ INCIDENT_DEMANDS : classifies
    RESOURCE_TYPES ||--o{ RESOURCES : classifies
    RESOURCE_TYPES ||--o{ RESOURCE_INVENTORY : classifies
    ALLOCATION_PLANS ||--o{ ALLOCATION_ITEMS : contains
    INCIDENTS ||--o{ ALLOCATION_ITEMS : targets
    RESOURCES ||--o{ ALLOCATION_ITEMS : proposed
    RESOURCE_INVENTORY ||--o{ ALLOCATION_ITEMS : proposed
    ALLOCATION_ITEMS ||--o| ASSIGNMENTS : approved_as
    ASSIGNMENTS ||--o{ ASSIGNMENT_UPDATES : history
    PROFILES ||--o{ AUDIT_LOGS : performs
```

## Database domains

1. Identity: `profiles`
2. Incoming reports and processing: `reports`, `report_media`, `processing_jobs`, `report_extractions`
3. Evidence and incident intelligence: `incidents`, `incident_reports`, `incident_claims`, `incident_conflicts`, `conflict_claims`, `incident_assessments`, `incident_demands`
4. Resource inventory: `resource_types`, `resources`, `resource_inventory`
5. Decision support: `allocation_plans`, `allocation_items`, `simulation_scenarios`
6. Coordination: `assignments`, `assignment_updates`, `audit_logs`

## Key schema decisions

- UUID primary keys, `timestamptz` timestamps, and PostgreSQL enum states.
- Both raw reports and consolidated incidents retain geospatial coordinates in latitude and longitude, with computed PostGIS geography points for efficient spatial filtering.
- Original report content and original uploaded images stay separate from AI-produced extractions.
- `incident_claims` tracks individual facts from reports; `incident_conflicts` and `conflict_claims` link incompatible evidence for coordinator resolution.
- Report embeddings retain JSONB and the live database also has an embedding_vector column. The original vector migration specifies 384 dimensions.
- Demand has low/expected/high quantities, with `low <= expected <= high` enforced.
- Reusable resources (boats, ambulances) and divisible consumables (food, water) use separate tables.
- An indexed invariant prevents a reusable resource from appearing in multiple active assignments.
- Simulation scenarios save a snapshot and override JSON but never modify operational state.
- All tables have RLS enabled with direct `anon` and `authenticated` grants revoked. FastAPI is the only privileged application data gateway. Implement and test role/ownership authorization in the API before deployment.

## Setup

1. Create a Supabase project and keep its database credentials secret.
2. Open **SQL Editor** in the Supabase dashboard as an administrator.
3. Run `001_initial_schema.sql` once.
4. Run `002_seed_demo.sql` once to populate fictional resource types and inventory. Run `003_optional_pgvector.sql` to reproduce the current vector-enabled baseline, then `004_storage_setup.sql` to create the private bucket.
5. Configure FastAPI as the only data access layer for operational tables. Verify JWT claims and roles server-side. Configure private media storage bucket and signed upload/access URLs.
6. Inspect data through the Supabase table editor or `psql` with administrative privileges.
7. Implement approval transactions that lock resources, revalidate versions, reserve inventory quantities and record audit entries. A database constraint alone cannot guarantee correct consumer-stock reservation.

## Boundaries and remaining work

- Original scripts were used for the live setup; the current package has not been replayed on a disposable database. Live table names and columns, extension locations and bucket configuration were inspected, not every constraint or grant. These are numbered SQL Editor scripts, not CLI-generated migration history.
- `report_extractions.embedding` JSONB remains a fallback; evaluate a vector index when data volume warrants it.
- A `processing_jobs` poller should atomically claim jobs using `FOR UPDATE SKIP LOCKED`, recover expired leases, and enforce idempotency.
- The `incident_claims.report_id` must correspond to a report linked to the same incident; enforce this in the application service or introduce a composite foreign key/trigger after finalizing the merge-approval lifecycle. `conflict_claims` already uses composite FKs to keep the conflict and claim within one incident.
- Validate all incident plan snapshot versions and current capacity inside one database transaction when approving an allocation.
- Implement rate limiting, media validation, contact data encryption and retention before any real citizen reports are accepted.
- The seed data is fictional and should never be shown as real emergency incidents.

## Storage and authentication

The report-evidence bucket is private, limited to 10 MiB per file and JPEG, PNG and WebP. The setup script does not overwrite an existing bucket; inspect its configuration if already present. No client storage policies are installed by this script. Backend upload and signed URL authorization remain pending. Create demo Auth users separately through the dashboard and assign profiles administratively; never export passwords, tokens or auth.users rows into Git.

## Verification

Run the read-only checks in supabase/verify_database.sql. Compare results with the expected baseline: 21 application tables, RLS enabled, vector column, private bucket and fictional seed inventory. Do not use these files to reset the existing database.

# CrisisMesh API specification — Stage 06

Draft contract v0.1.0 | FastAPI / Supabase | five developers

Base URL: `http://localhost:8001/api/v1`. JSON, UUID identifiers, UTC ISO 8601 timestamps, bearer JWT. Login through Supabase Auth. P0 = demo core, P1 = follow-up, P2 = optional. Lists use limit/offset. Ownership and assigned access are checked server-side; admin does not inherit coordinator.

## Endpoint catalogue
| Owner | Method | Path | Roles | Priority | Request | Response | Status |
|---|---|---|---|---|---|---|---|
| Dev 1 / Core | GET | `/health` | public | P0 | — | Health | 200 |
| Dev 1 / Core | GET | `/ready` | public | P0 | — | Ready | 200 |
| Dev 1 / Core | GET | `/auth/me` | authenticated | P0 | — | Principal | 200 |
| Dev 1 / Core | GET | `/auth/coordinator-check` | coordinator | P0 | — | Check | 200 |
| Dev 1 / Core | GET | `/admin/users` | admin | P2 | — | ProfilePage | 200 |
| Dev 1 / Core | PATCH | `/admin/users/{id}/role` | admin | P2 | RoleUpdate | Profile | 200 |
| Dev 1 / Core | GET | `/admin/audit-logs` | admin | P2 | — | AuditPage | 200 |
| Dev 2 / M1 | POST | `/reports` | citizen | P0 | ReportCreate | ReportCreated | 201 |
| Dev 2 / M1 | GET | `/reports/me` | citizen | P0 | — | ReportPage | 200 |
| Dev 2 / M1 | GET | `/reports` | coordinator | P0 | — | ReportPage | 200 |
| Dev 2 / M1 | GET | `/reports/{id}` | citizen:owner,coordinator | P0 | — | Report | 200 |
| Dev 2 / M1 | POST | `/reports/{id}/media` | citizen:owner | P0 | upload | Media | 201 |
| Dev 2 / M1 | GET | `/reports/{id}/media` | citizen:owner,coordinator | P0 | — | MediaPage | 200 |
| Dev 2 / M1 | GET | `/reports/{id}/status` | citizen:owner,coordinator | P0 | — | ReportProgress | 200 |
| Dev 2 / M1 | POST | `/reports/{id}/submit` | citizen:owner | P0 | — | ReportProgress | 202 |
| Dev 4 / M2–M4 | GET | `/reports/{id}/extraction` | coordinator | P0 | — | Extraction | 200 |
| Dev 4 / M2–M4 | GET | `/processing/jobs` | coordinator | P1 | — | JobPage | 200 |
| Dev 4 / M2–M4 | GET | `/processing/jobs/{id}` | coordinator | P1 | — | Job | 200 |
| Dev 4 / M2–M4 | POST | `/reports/{id}/retry-processing` | coordinator | P1 | — | Job | 202 |
| Dev 4 / M2–M4 | GET | `/incidents` | coordinator | P0 | — | IncidentPage | 200 |
| Dev 4 / M2–M4 | GET | `/incidents/{id}` | coordinator,responder:assigned | P0 | — | Incident | 200 |
| Dev 4 / M2–M4 | GET | `/incidents/{id}/reports` | coordinator | P0 | — | IncidentReportPage | 200 |
| Dev 4 / M2–M4 | GET | `/incidents/{id}/claims` | coordinator | P0 | — | ClaimPage | 200 |
| Dev 4 / M2–M4 | GET | `/incidents/{id}/conflicts` | coordinator | P0 | — | ConflictPage | 200 |
| Dev 4 / M2–M4 | PATCH | `/incidents/{id}/reports/{report_id}/review` | coordinator | P0 | Review | IncidentReport | 200 |
| Dev 4 / M2–M4 | PATCH | `/incidents/{id}/conflicts/{conflict_id}/resolve` | coordinator | P0 | Resolve | Resolved | 200 |
| Dev 4 / M2–M4 | POST | `/incidents/{id}/verify` | coordinator | P0 | Version | Incident | 200 |
| Dev 4 / M2–M4 | POST | `/incidents/{id}/reject` | coordinator | P1 | Version | Incident | 200 |
| Dev 4 / M2–M4 | GET | `/incidents/{id}/assessment` | coordinator | P0 | — | Assessment | 200 |
| Dev 4 / M2–M4 | POST | `/incidents/{id}/assessment/generate` | coordinator | P0 | Version | Assessment | 200 |
| Dev 4 / M2–M4 | PATCH | `/incidents/{id}/assessment/confirm` | coordinator | P0 | Confirm | Assessment | 200 |
| Dev 4 / M2–M4 | GET | `/incidents/{id}/demands` | coordinator | P0 | — | DemandPage | 200 |
| Dev 4 / M2–M4 | PUT | `/incidents/{id}/demands/{resource_type_id}` | coordinator | P0 | DemandUpdate | Demand | 200 |
| Dev 5 / M5–M8 | GET | `/resource-types` | coordinator | P0 | — | ResourceTypePage | 200 |
| Dev 5 / M5–M8 | GET | `/resources` | coordinator | P0 | — | ResourcePage | 200 |
| Dev 5 / M5–M8 | POST | `/resources` | coordinator | P1 | ResourceCreate | Resource | 201 |
| Dev 5 / M5–M8 | PATCH | `/resources/{id}` | coordinator | P0 | ResourcePatch | Resource | 200 |
| Dev 5 / M5–M8 | GET | `/inventory` | coordinator | P0 | — | InventoryPage | 200 |
| Dev 5 / M5–M8 | PATCH | `/inventory/{id}` | coordinator | P0 | InventoryPatch | Inventory | 200 |
| Dev 5 / M5–M8 | POST | `/allocation-plans/generate` | coordinator | P0 | Generate | Plan | 201 |
| Dev 5 / M5–M8 | GET | `/allocation-plans` | coordinator | P0 | — | PlanPage | 200 |
| Dev 5 / M5–M8 | GET | `/allocation-plans/{id}` | coordinator | P0 | — | Plan | 200 |
| Dev 5 / M5–M8 | POST | `/allocation-plans/{id}/approve` | coordinator | P0 | Approve | Approved | 200 |
| Dev 5 / M5–M8 | POST | `/allocation-plans/{id}/reject` | coordinator | P1 | — | Plan | 200 |
| Dev 3 / M6–M7 | GET | `/dashboard/overview` | coordinator | P0 | — | Overview | 200 |
| Dev 3 / M6–M7 | GET | `/dashboard/map` | coordinator | P0 | — | Map | 200 |
| Dev 3 / M6–M7 | GET | `/dashboard/analytics` | coordinator | P1 | — | Analytics | 200 |
| Dev 3 / M6–M7 | GET | `/dashboard/activity` | coordinator | P1 | — | Activity | 200 |
| Dev 3 / M6–M7 | GET | `/assignments` | coordinator | P0 | — | AssignmentPage | 200 |
| Dev 3 / M6–M7 | GET | `/assignments/me` | responder | P0 | — | AssignmentPage | 200 |
| Dev 3 / M6–M7 | GET | `/assignments/{id}` | coordinator,responder:assigned | P0 | — | Assignment | 200 |
| Dev 3 / M6–M7 | PATCH | `/assignments/{id}/assignee` | coordinator | P0 | Assignee | Assignment | 200 |
| Dev 3 / M6–M7 | POST | `/assignments/{id}/updates` | coordinator,responder:assigned | P0 | Progress | Update | 200 |
| Dev 3 / M6–M7 | GET | `/assignments/{id}/updates` | coordinator,responder:assigned | P1 | — | UpdatePage | 200 |
| Dev 5 / M5–M8 | POST | `/simulations` | coordinator | P0 | SimulationCreate | Simulation | 201 |
| Dev 5 / M5–M8 | GET | `/simulations` | coordinator | P1 | — | SimulationPage | 200 |
| Dev 5 / M5–M8 | GET | `/simulations/{id}` | coordinator | P0 | — | Simulation | 200 |
## Service rules and database alignment
- M1: reports, report_media, processing_jobs. Create stores submitted status but does not enqueue until explicit submit; job presence marks finalization. Lock report during upload/finalization; reject uploads after finalization. Idempotency key is globally unique in SQL: scope stored key to authenticated user and reject changed payload. Private bucket, 10 MiB JPEG/PNG/WebP, validate bytes; signed URLs only after ownership checks.
- M2: processing_jobs, report_extractions. Claim jobs transactionally with leases; retry updates existing unique report/job row. Validate AI output; unknown values remain null; embedding stays internal.
- M3: incidents, incident_reports, incident_claims, incident_conflicts, conflict_claims. Preserve claims, verify nested IDs, lock incident and compare version before review/resolve/verify; increment version and audit. Assigned responders receive only operational incident fields, not raw evidence.
- M4: incident_assessments, incident_demands. Enforce low <= expected <= high; use resource type unit; confirm priority separately from AI suggestion. Lock incident and increment version on demand/assessment changes.
- M5: resource_types, resources, resource_inventory, allocation_plans, allocation_items. Exactly one resource_id or inventory_id; reusable quantity one; enforce resource kind and coordinate pair. Metrics grouped by resource type to avoid summing incompatible units. Persist solver input snapshot in explanation JSON (no dedicated snapshot column). Approval locks plan, incidents and resources/inventory; recompute snapshot hash, check status and availability, create assignments and audit atomically. No reservations during generation. No approval for failed solver.
- M6: aggregate authorized tables; GeoJSON longitude then latitude; poll every 10 seconds.
- M7: assignments, assignment_updates. Reserved → assigned → in_progress → completed; coordinator-only cancellation. Validate responder role and ownership, lock assignment; release reusable resources safely, never automatically restore consumed inventory.
- M8: simulation_scenarios. baseline_plan_id is API input, store ID and immutable inputs in baseline_snapshot JSON. Run solver against copied snapshot, never mutate live resources.
- Core: profiles and audit_logs. Existing role enum matches contract. Admin role changes audited; no direct client table grants.
## Error handling
401 missing/invalid token; 403 role denied; 404 absent or inaccessible record; 409 stale version or resource conflict; 413 oversized media; 415 invalid image; 422 invalid request; 429 rate limit; 503 dependency unavailable. FastAPI detail may be string, array or structured object. Do not expose secrets or stack traces.
## Example requests and responses (synthetic)
### `/reports`
Request:
```json
{
  "description": "Five people trapped near school",
  "reported_language": "en",
  "latitude": 6.934,
  "longitude": 79.982
}
```
Response:
```json
{
  "id": "11111111-1111-4111-8111-111111111111",
  "reference_code": "CM-A123456789",
  "status": "submitted",
  "created_at": "2026-12-08T03:35:00Z"
}
```
### `/incidents/{id}/conflicts/{conflict_id}/resolve`
Request:
```json
{
  "expected_version": 2,
  "resolution_json": {
    "confirmed_count": 8
  },
  "resolution_note": "Confirmed by field coordinator."
}
```
Response:
```json
{
  "status": "resolved",
  "incident_version": 3,
  "resolution_json": {
    "confirmed_count": 8
  }
}
```
### `/incidents/{id}/demands/{resource_type_id}`
Request:
```json
{
  "low_quantity": 5,
  "expected_quantity": 8,
  "high_quantity": 12,
  "expected_version": 3
}
```
### `/allocation-plans/generate`
Request:
```json
{
  "incident_ids": [
    "33333333-3333-4333-8333-333333333333"
  ],
  "strategy": "uncertainty_aware",
  "weights": {
    "travel_cost": 1,
    "expected_unmet_demand": 10,
    "high_unmet_demand": 5
  }
}
```
### `/simulations`
Request:
```json
{
  "name": "One boat unavailable",
  "baseline_plan_id": "55555555-5555-4555-8555-555555555555",
  "overrides": {
    "unavailable_resource_ids": [
      "66666666-6666-4666-8666-666666666666"
    ],
    "demand_overrides": []
  }
}
```
## Schema reference
The accompanying openapi.yaml is the machine-readable source of all request and response fields. Cross-field and transaction rules above require service-layer implementation.
## Acceptance and limitations
Test ownership, invalid coordinates/media, duplicate submissions, contradictory claims, stale versions, concurrent approval, inventory limits, responder isolation and simulation non-mutation. All new endpoints are proposed; no live endpoint tests or fresh migration replay performed. Existing core response shapes are provisional pending comparison with main.py. No database changes required for the proposed mapping, but snapshot persistence and idempotency semantics must be implemented explicitly.

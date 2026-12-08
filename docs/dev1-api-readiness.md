# API integration readiness

Baseline: main commit 5a718854249c6bd5334051d122971421bd338761.

Run from backend: `python -m unittest discover -s tests -p test_route_contract.py -v`.
The checks detect duplicate exact method/path registrations, missing foundation routes and missing OpenAPI security declarations on implemented routes. They do not prove role checks, ownership checks, route ordering, or full specification compliance. Only health and readiness are currently approved public operations. Any future public route needs explicit review.

## Known contract drift
- GET /auth/me returns id and role, while docs/openapi.yaml references Profile (also requires display_name). Preserve runtime; introduce a separate Principal schema in the specification and regenerate frontend types in a coordinated follow-up.
- GET /auth/coordinator-check returns authorized: true, while Check describes status. Preserve runtime; align Check and generated types in a coordinated follow-up.
- Nine operational routers are scaffolds at baseline. Missing planned endpoints are not failures in this incremental test. Compare implemented operations against docs/openapi.yaml as each module lands.

## Merge gate for each module
1. Run backend and frontend CI; inspect new routes and verify role and object ownership tests.
2. Check request/response schemas and error statuses against docs/openapi.yaml; regenerate API types when contract changes.
3. Test transactions, concurrency and storage against an isolated database, not shared demo data.
4. Run relevant INT scenarios in dev1-system-integration.md.

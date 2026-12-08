# D1-10 integration gates
Baseline: 74e7100142cca170b12615f6556a74fe927f801a. Both configured CI workflows passed. Operational M1–M8 routers were empty at review.

## Run
From backend with the existing virtual environment: `python -m unittest discover -s tests -p test_security_regression.py -v`. Tests mock auth HTTP and DB access, never use live credentials. Run the complete suite and frontend CI afterward. No new dependencies.

## Acceptance tests after module merges
Use a separate disposable PostgreSQL/Supabase environment and fictional accounts. Do not reset the shared database. Record commit, role, request, expected/actual result and pass/fail for each case.

| Gate | Expected result |
|---|---|
| Citizen create, upload, submit, retry | One report per idempotency key, one job; reject another citizen's ID and post-submit uploads |
| Worker retry and lease expiry | No duplicate extraction or stale worker persistence; bounded retries |
| Fusion | Preserve original conflicting claims; review before operational use |
| Assessment | Reject stale incident version and unordered demand ranges |
| Allocation | Only verified demands; concurrent approvals cannot double reserve or overspend; stale snapshot rejected |
| Dashboard | Correct counts and coordinates; coordinator only |
| Assignment | Responder sees only own assignments; invalid transitions rejected |
| Simulation | Same baseline reproducible; operational tables unchanged |
| Admin | Concurrent role changes preserve administrator; failed audit rolls back role change |
| Evidence | Private bucket, short-lived signed URLs, MIME/size checks, no cross-user access |

## Release gates
Compare runtime OpenAPI paths/methods and request/response schemas with docs/openapi.yaml; missing endpoints remain failures for release, not for early foundation CI. Verify object-level authorization, not just role checks. Check `/auth/me` and coordinator-check response contract discrepancies before changing shared clients. Confirm no secrets in Git, logs or browser bundles. Protect main with both CI checks and one review. No real emergency dispatch or personal data in demo.

Known limitations: mocked regression tests do not establish PostgreSQL concurrency, storage privacy, real token validation, or end-to-end correctness. CORS is not authorization. No live database tests are run by this package.

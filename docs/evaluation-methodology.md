# CrisisMesh — Stage 07: Evaluation methodology

**Status:** Proposed evaluation plan; no measured results.  
**Companion:** [AI algorithms](ai-algorithms.md), [API contract](openapi.yaml), [database design](database-design.md).

## 1. Objectives and dataset

Evaluate extraction accuracy across languages, fusion accuracy, contradiction preservation, priority explainability, allocation quality and simulation isolation. Demonstrate improvement over explicit baselines rather than claim real-world emergency readiness.

| Component | Proposed target |
|---|---:|
| Fictional incidents | 20 |
| Citizen reports | 100 |
| English / Sinhala / Tamil reports | 40 / 30 / 30 |
| Reports with images (subset) | 30 |
| Annotated contradictory claim pairs | 30 |
| Optimization scenarios | 20 |
| What-if scenarios | 10 |

Use fictional reports and synthetic or appropriately licensed images; avoid personal information and actual emergency dispatch. Include duplicate reports, paraphrases, code-switching, similar nearby distinct incidents, time-separated updates, missing counts, contradictory claims, misleading image context, scarce resources and unavailable resources. Label negative conflict pairs as well as positives. Keep original text and translation; bilingual reviewers should check language labels and meaning.

Suggested dataset fields: report_id, ground_truth_incident_id, language, text, media reference, coordinates, observed_at, expected extraction fields, evidence spans, claim scope, conflict/update labels, priority label and demand scenarios. Solver fixtures include incident IDs, priorities, demand tuples, resource types/units, capacities, inventory, eligibility, distances and expected feasibility. Use stable fictional UUIDs and fixed random seeds.

Split by incident group, not report: proposed 8 tuning incidents and 12 held-out evaluation incidents, stratified where possible. Tune thresholds only on tuning groups; freeze configuration before held-out run. Small sample sizes limit generalization. Record actual counts and deviations. Team labels are prototype labels, not expert clinical/disaster triage; seek independent domain review if possible.

## 2. A1 — Extraction

Compare text-only extraction against multimodal extraction on paired examples with informative images; compare normalized-text and direct multilingual embeddings separately in fusion. Evaluate each language and image/no-image subgroup.

$$Accuracy=\frac{\text{correct fields}}{\text{evaluated fields}}$$

$$MAE=\frac1N\sum_i|n_i-\hat n_i|$$

Compute count MAE only on known counts with numeric predictions; separately report missing predictions, unknown detection and unsupported count generation to avoid optimistic selection bias.

$$Precision=TP/(TP+FP),\quad Recall=TP/(TP+FN),\quad F1=2PR/(P+R)$$

Use micro and per-language F1 for resource codes and urgency signals; document exact matching and normalization rules. Unsupported claim rate = unsupported extracted claims / all extracted claims. Schema validity = valid outputs / all attempted extractions; report first-pass and after-retry separately. Measure latency p50/p95, retries, failures and model version. Verify source excerpts and media references against originals. Unknown/empty denominator metrics are N/A, not zero.

## 3. A2 — Fusion

| Baseline | Inputs |
|---|---|
| B1 | Spatial only |
| B2 | Semantic only |
| B3 | Semantic + spatial |
| Proposed | Semantic + spatial + temporal |

Use the same held-out reports and arrival order, comparable candidate eligibility, tune baseline thresholds separately on tuning data; report gates explicitly (also compare ungated candidate recall). Pairwise TP = predicted same incident and truly same; FP = predicted same but distinct; FN = predicted distinct but same. Report precision, recall, F1, false merge rate FP/(TP+FP), false split rate FN/(TP+FN), candidate recall, manual-review rate and latency. Report pending links separately; evaluate both pre-review proposals and post-review outcomes without conflating human and model accuracy. Include nearby independent emergencies and chain-merging tests. Repeat with alternative arrival order if time permits.

## 4. A3 — Contradictions

Compare latest-report-wins, simple aggregation and claim-preserving conflict detection. The first two may have no explicit conflict predictions; report evidence retention and mark conflict metrics N/A unless a detection rule is defined. Annotate comparable claim pairs as conflict, consistent, temporal update or non-comparable. Compute conflict precision/recall/F1 and false flags on legitimate updates. Evidence retention = preserved original claims / original claims received. Verify source IDs, original values and resolution notes remain after human resolution. Test 5 vs 12 people, same values, missing values, different groups, different units, temporal updates and text-image ambiguity. Measure false negative and false positive counts.

## 5. A4/A5 — Priority and demand

Compare rule-based suggestions with independently annotated prototype labels. Report macro-F1, per-class recall (especially p1), confusion matrix, unknown/defer rate and correctness of deferral. Evaluate immediate-threat override and missing-factor bounds. Check explanation contributions sum to the score and reference actual evidence. Record coordinator overrides separately. For demand, verify 0 <= low <= expected <= high, correct units, duplicate handling and unknown-versus-zero distinction. Compare central estimate MAE and fraction of known realized demand within scenario bounds; do not call this calibrated confidence coverage. Check that verified changes invalidate stale plans.

## 6. A6 — Optimization

Compare greedy priority-first allocation (stable nearest eligible resource tie-break), expected-demand CP-SAT (gamma=0) and uncertainty-aware CP-SAT (gamma=5 default). Use identical snapshots, constraints, priorities, cost coefficients and time budgets. Evaluate each plan on the same low/expected/high realized scenarios, plus independently specified realized demands if available. Do not give the proposed method privileged knowledge of realized demand.

For type k and scenario s:

$$U_k^s=\sum_i\max(0,d_{ik}^s-A_{ik})$$

$$Coverage_k^s=1-U_k^s/\sum_i d_{ik}^s$$

$$Improvement_k=100(U_{baseline,k}^H-U_{proposed,k}^H)/U_{baseline,k}^H$$

Zero denominators are N/A. Compute unmet demand per incident before aggregation. Do not sum persons, packs and litres as if interchangeable. Report priority-weighted shortfall with explicit normalization coefficients, travel/proximity cost, total allocations, unused/oversupplied capacity, runtime, solver status, objective and best bound/gap where available. Compare objective values only under a common evaluation objective. Report trade-offs: high-demand protection may increase cost or unweighted shortfall elsewhere.

Required scenarios: sufficient stock, scarce stock, zero available resources, unavailable boat, two competing priorities, indivisible capacity, mixed resource types, zero demand, invalid demand, stale snapshot, simultaneous approval and solver timeout. For tiny cases enumerate feasible assignments to verify optimality. Example: two six-person boats, A p1 E8/H12, B p2 E4/H6; zero travel cost; uncertainty-aware objective 350 for both A vs 500 for one each. Expected-only ties at 200. This is a mathematical fixture, not measured solver performance.

## 7. A7 — Simulation

Compare stored baseline and scenario metrics per resource type. Check expected/high unmet deltas, capacity and scenario status. Test one boat removed (E8/H12, capacity 12 -> 6, unmet 0/0 -> 2/6), all resources removed, increased/decreased demand, invalid IDs, duplicate overrides, repeated identical scenarios and baseline changed in live operations after snapshot creation. Verify solver configuration and snapshot hash remain stable. Compare operational tables before/after in an isolated test database, excluding intentional simulation/audit writes; require zero operational mutations. Ensure no assignment or approval route is invoked by simulation. A response flag alone is insufficient proof.

## 8. Test matrix and acceptance targets

| Test | Expected outcome |
|---|---|
| Invalid extraction JSON / invented evidence | Reject or bounded retry; original preserved |
| Missing/zero embedding | Manual review, no fabricated score |
| Similar reports beyond gates | No automatic merge |
| Conflicting claims and later update | Preserve all; distinguish possible conflict/update |
| Unknown priority factor | Risk interval and review, not zero risk |
| Unordered demand | Validation failure |
| Resource assigned twice / stock exceeded | Zero violations |
| Stale or concurrent plan approval | 409 or safe retry; atomic rollback |
| Citizen accesses coordinator endpoint | 403 |
| Missing/invalid token | 401 |
| Responder accesses another assignment | Denied |
| Simulation attempts operational mutation | Test fails; no operational writes |

| Metric | Proposed target (not measured) |
|---|---|
| Structured extraction validity | >=95% |
| Resource extraction F1 | >=0.80 |
| Fusion pairwise F1 | >=0.85 |
| Conflict detection F1 | >=0.80 |
| Evidence retention | 100% |
| Constraint violations / duplicate active assignments | 0 |
| Simulation operational mutations | 0 |
| Small-demo solver latency | Under 5 seconds target (report actual wall time) |

Priority recall and unsupported-claim rate must be reported even without numerical targets. A failed safety invariant blocks the affected demo workflow; do not hide failures. Accuracy targets are aspirational and not deployment approval criteria.

## 9. Execution and reproducibility

1. Dev 1 prepares isolated test DB, auth fixtures and run manifest; never run destructive tests on live Supabase.
2. Dev 2 prepares fictional multilingual reports and media; Dev 3 prepares evaluation displays and reviews evidence visibility.
3. Dev 4 labels/tunes extraction, fusion, conflicts and priority/demand with another reviewer; freeze parameters.
4. Dev 5 runs baseline and proposed solvers on fixed snapshots and verifies constraints independently.
5. Run held-out evaluation, transaction/RBAC tests and simulation isolation tests; capture failures and actual sample counts.
6. Record Git SHA, model identifier, embedding revision, dependency versions, solver settings, hardware, seed, dataset version and timestamp. Redact secrets and private evidence.
7. Report results by language, incident and resource type, including denominators and uncertainty due to small sample sizes. Do not claim statistical significance without appropriate analysis.

Suggested outputs: `evaluation/fixtures/`, `evaluation/results/metrics.json`, `evaluation/results/summary.md` (future files, not included). Automated tests should run with `python -m unittest discover -s tests -v` from backend once implemented. Existing Stage 06 schema tests are not evidence that Stage 07 algorithms work.

### Results template (unfilled)

| Metric | Baseline | Proposed | Sample size | Notes |
|---|---|---|---|---|
| Extraction F1 by language | TBD | TBD | TBD | |
| Fusion pairwise F1 | TBD | TBD | TBD | |
| Conflict F1 / evidence retention | TBD | TBD | TBD | |
| P1 recall / deferral | TBD | TBD | TBD | |
| High unmet by resource type | TBD | TBD | TBD | |
| Priority-weighted shortfall / cost | TBD | TBD | TBD | |
| Solver p50/p95 latency | TBD | TBD | TBD | |
| Constraint violations | TBD | TBD | TBD | |
| Simulation mutations | TBD | TBD | TBD | |

## 10. Limitations

Synthetic data, small samples, team-created labels, model variability, uncalibrated thresholds, proximity rather than travel safety, and single-horizon allocation limit conclusions. A successful hackathon demo does not validate real disaster-response deployment. Human oversight remains mandatory. No evaluation has been executed as part of this documentation package.

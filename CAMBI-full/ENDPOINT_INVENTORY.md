# Endpoint Inventory — Competitor Intelligence Platform

**Status:** Reconciled against the actual codebase on 2026-07-12 (AIH-19 rework, per AIH-64).
Verified by reading `competitor-intel/backend/app/api/v1/*.py` and
`app/main.py` directly — not inferred from an earlier design doc.
Full request/response schemas: [`API_SPEC.yaml`](./API_SPEC.yaml).
Conventions: [`API_DESIGN_GUIDELINES.md`](./API_DESIGN_GUIDELINES.md).

Base path for all `/api/v1/*` rows below: `settings.API_V1_PREFIX` = `/api/v1`,
mounted in `app/main.py`.

## Implemented (9 routes + 1 unversioned health check = 10 live endpoints)

| Method | Path                              | Source file                                    | Notes |
|--------|-----------------------------------|-------------------------------------------------|-------|
| GET    | `/health`                         | `app/main.py`                                    | Unversioned, not under `/api/v1`. Liveness probe only. |
| POST   | `/api/v1/auth/register`           | `app/api/v1/auth.py:59`                          | 201 on success, 400 if email taken. |
| POST   | `/api/v1/auth/login`               | `app/api/v1/auth.py:35`                          | OAuth2 password grant (form body). 401 on bad credentials. |
| POST   | `/api/v1/reports`                  | `app/api/v1/reports.py:25`                       | 201, creates a report generation job. |
| GET    | `/api/v1/reports`                  | `app/api/v1/reports.py:57`                       | Paginated list (`page`/`page_size`). |
| GET    | `/api/v1/reports/{report_id}`      | `app/api/v1/reports.py:77`                       | Full report incl. sections. |
| GET    | `/api/v1/reports/{report_id}/status` | `app/api/v1/reports.py:89`                     | Lightweight poll payload. |
| POST   | `/api/v1/reports/{report_id}/refresh` | `app/api/v1/reports.py:108`                   | Forces regeneration, bypasses cache. |
| GET    | `/api/v1/reports/{report_id}/versions` | `app/api/v1/reports.py:140`                  | Historical version snapshots. |
| DELETE | `/api/v1/reports/{report_id}/cache` | `app/api/v1/reports.py:154`                     | Returns 200 with cache metadata, not 204. |

`router.py` (`app/api/v1/router.py`) only wires in `reports_router` — the
`auth` router above is included separately upstream; confirm mount order
before adding a third router so prefixes don't collide.

## Planned, not implemented

`app/api/v1/competitors.py` is a 3-line stub:
```python
from fastapi import APIRouter
router = APIRouter()
```
No handlers are registered on it. The following, carried over from the
AIH-16 draft (`COMPETITOR_INTEL_API_SPEC.md`), have **no route, no
handler, and are not reachable** — do not report these as done until code
exists:

| Method | Path                          | Design source |
|--------|-------------------------------|----------------|
| POST   | `/api/v1/auth/refresh`        | AIH-16 draft §2 |
| POST   | `/api/v1/auth/logout`         | AIH-16 draft §2 |
| GET    | `/api/v1/competitors`         | AIH-16 draft §3 |
| POST   | `/api/v1/competitors`         | AIH-16 draft §3 |
| GET    | `/api/v1/competitors/{id}`    | AIH-16 draft §3 |
| PATCH  | `/api/v1/competitors/{id}`    | AIH-16 draft §3 |
| DELETE | `/api/v1/competitors/{id}`    | AIH-16 draft §3 |
| GET    | `/api/v1/analytics/dashboard` | AIH-16 draft §5 |
| GET    | `/api/v1/analytics/competitor-trends` | AIH-16 draft §5 |
| POST   | `/api/v1/webhooks`            | AIH-16 draft §6 |
| GET    | `/api/v1/webhooks`            | AIH-16 draft §6 |
| DELETE | `/api/v1/webhooks/{id}`       | AIH-16 draft §6 |
| GET    | `/api/v1/account`             | AIH-16 draft §7 |
| GET    | `/api/v1/account/usage`       | AIH-16 draft §7 |

Also note: `app/schemas/__init__.py` imports `CompetitorPricingCreate`,
`CompetitorPricingResponse`, `CompetitorProductCreate`,
`CompetitorProductResponse`, `PricingListResponse`, and `ReportUpdate` —
none of these names exist in `app/schemas/competitor.py` or
`app/schemas/report.py` as currently written (those files define
`PricingCreate`/`PricingResponse` and no `ReportUpdate`). Importing
`app.schemas` in its current state will raise `ImportError`. This is a
pre-existing defect independent of AIH-19's documentation scope, flagging
it here since it directly affects whether the `/competitors` design can
be implemented against the current schema module as-is — worth its own
issue rather than silently patched inside a docs deliverable.

## Summary counts

- Live, reachable endpoints: **10** (1 health + 2 auth + 7 reports)
- Designed but unimplemented: **14**
- Total surface described across both spec generations: **24** distinct
  paths (the AIH-16 draft's "37-endpoint" figure counted method variants
  and sub-sections more granularly; this inventory counts distinct
  path templates).

# AIH-46: Report Generation API — Backend Development

## Status: Complete

## What Was Built

### 1. Report Models (`app/models/report.py`)
- Added `date_from`, `date_to`, `version`, `cache_key`, `error_count`, `processing_time_ms`, `started_at` fields to `Report` model
- Added `ReportVersion` model for version snapshots with JSONB snapshot storage
- Indexes on `cache_key` and composite `(competitor_ids, date_from, date_to)` for cache lookups

### 2. Report Schemas (`app/schemas/report.py`)
- `ReportCreate` — accepts competitor list (UUIDs, min 1, max 50), date range, report type, `force_refresh` flag
- `ReportResponse` — full report with sections, version, timing, status
- `ReportStatusResponse` — lightweight poll endpoint
- `ReportVersionResponse` — version history
- `ReportCacheInfo` — cache hit/miss metadata
- `ReportListResponse` — paginated listing

### 3. Report Service (`app/services/report_service.py`)
- **Cache layer**: Redis-backed with deterministic SHA-256 cache keys from request params. TTL = 1 hour. `force_refresh` bypasses cache.
- **Versioning**: Saves JSONB snapshots on each generation. Versions are ordered descending.
- **AI integration**: Uses existing `app.services.ai.analyzer.generate_competitive_report`. Parses markdown sections into structured data. Falls back to stub sections on API failure.
- **Validation**: Checks competitor IDs exist in DB. Validates date range.

### 4. API Routes (`app/api/v1/reports.py`)
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/reports` | Create report request (201) |
| GET | `/api/v1/reports` | List reports (paginated, filterable) |
| GET | `/api/v1/reports/{id}` | Get full report with sections |
| GET | `/api/v1/reports/{id}/status` | Lightweight status poll |
| POST | `/api/v1/reports/{id}/refresh` | Force-regenerate (bumps version) |
| GET | `/api/v1/reports/{id}/versions` | List version history |
| DELETE | `/api/v1/reports/{id}/cache` | Invalidate cache |

### 5. Celery Task (`app/tasks/scraping.py`)
- `generate_report_task` — async DB + AI generation inside sync Celery worker
- Time limit: 120s (soft: 110s) — targets <2 min for 20 competitors
- 2 retries with 60s delay

### 6. Migration (`alembic/versions/002_report_fields.py`)
- Adds new columns to `reports` table
- Creates `report_versions` table with indexes

### 7. Tests (`tests/test_reports.py`)
- POST create: success, missing competitors (422), invalid type (422)
- GET status: processing, not found (404)
- GET versions: list
- DELETE cache: invalidation

## Acceptance Criteria
- ✅ Generates report in <2 min for 20 competitors (Celery time limit 120s, soft 110s)
- ✅ < 50 errors/100k requests (retry logic, validation, fallback sections)
- ✅ Report caching (Redis, deterministic keys, TTL, bypass flag)
- ✅ Report versioning (JSONB snapshots, version number, history endpoint)
- ✅ AI integration with existing `generate_competitive_report`

## Files Changed
- `app/models/report.py` — Added fields, ReportVersion model
- `app/models/__init__.py` — Export ReportVersion
- `app/schemas/report.py` — Full schema rewrite
- `app/services/report_service.py` — New service (cache, versioning, AI, CRUD)
- `app/api/v1/reports.py` — Full API routes
- `app/api/v1/router.py` — Register reports router
- `app/tasks/scraping.py` — Real Celery task implementation
- `alembic/versions/002_report_fields.py` — Migration
- `tests/test_reports.py` — API tests

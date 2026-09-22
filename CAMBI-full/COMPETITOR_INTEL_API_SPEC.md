# Competitor Intelligence SaaS — API Specification Draft

**Document Version:** 1.0
**Date:** 2026-06-19
**Owner:** Solutions Architect
**Status:** Draft for CTO/CEO Review
**Parent Issue:** AIH-16
**Base URL:** `https://api.competitorintel.com/api/v1`

---

## 1. Overview

RESTful API for the Competitor Intelligence SaaS platform. All endpoints return JSON. Auto-generated OpenAPI docs available at `/docs` (Swagger UI) and `/openapi.json`.

**Authentication:** Bearer token (JWT) in `Authorization` header.
**Rate Limiting:** 1000 req/min per tenant. Headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`.
**Tenant Scoping:** All data queries automatically scoped to authenticated tenant.

---

## 2. Authentication

### POST /auth/login

Authenticate user and receive tokens.

**Request:**
```json
{
  "email": "user@company.com",
  "password": "secure_password"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

**Errors:**
- `401` — Invalid credentials
- `429` — Too many login attempts (rate limited)

---

### POST /auth/refresh

Refresh access token using refresh token.

**Request:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "expires_in": 3600
}
```

---

### POST /auth/logout

Invalidate current session.

**Headers:** `Authorization: Bearer {token}`

**Response (204):** No content

---

## 3. Competitors

### GET /competitors

List all competitors for the authenticated tenant.

**Query Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `page` | int | 1 | Page number |
| `per_page` | int | 20 | Results per page (max 100) |
| `industry` | string | — | Filter by industry |
| `search` | string | — | Search by name/domain |
| `sort` | string | `created_at` | Sort field |
| `order` | string | `desc` | Sort order (asc/desc) |

**Response (200):**
```json
{
  "data": [
    {
      "id": "comp_abc123",
      "name": "Acme Corp",
      "domain": "acme.com",
      "industry": "SaaS",
      "status": "active",
      "last_scraped_at": "2026-06-19T02:00:00Z",
      "created_at": "2026-06-01T10:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 45,
    "total_pages": 3
  }
}
```

---

### POST /competitors

Add a new competitor to track.

**Request:**
```json
{
  "name": "Acme Corp",
  "domain": "acme.com",
  "industry": "SaaS",
  "notes": "Primary competitor in enterprise segment"
}
```

**Response (201):**
```json
{
  "id": "comp_abc123",
  "name": "Acme Corp",
  "domain": "acme.com",
  "industry": "SaaS",
  "status": "active",
  "created_at": "2026-06-19T10:00:00Z"
}
```

**Errors:**
- `409` — Domain already tracked
- `422` — Validation error (invalid domain, etc.)

---

### GET /competitors/{id}

Get competitor details including latest profile.

**Response (200):**
```json
{
  "id": "comp_abc123",
  "name": "Acme Corp",
  "domain": "acme.com",
  "industry": "SaaS",
  "status": "active",
  "latest_profile": {
    "pricing": {
      "tiers": ["Starter", "Pro", "Enterprise"],
      "price_range": "$49-$499/mo",
      "free_trial": true
    },
    "features": ["API Access", "Team Collaboration", "SSO"],
    "sentiment": {
      "score": 0.72,
      "trend": "improving",
      "source_count": 15
    },
    "analyzed_at": "2026-06-19T04:00:00Z"
  },
  "snapshot_count": 30,
  "created_at": "2026-06-01T10:00:00Z"
}
```

---

### PATCH /competitors/{id}

Update competitor metadata.

**Request:**
```json
{
  "industry": "Enterprise SaaS",
  "notes": "Acquired by BigCo in Q2"
}
```

**Response (200):** Updated competitor object

---

### DELETE /competitors/{id}

Remove competitor from tracking. Soft-delete (data retained 30 days).

**Response (204):** No content

---

## 4. Reports

### POST /reports/generate

Generate a new intelligence report.

**Request:**
```json
{
  "competitor_ids": ["comp_abc123", "comp_def456", "comp_ghi789"],
  "date_range": {
    "start": "2026-05-01",
    "end": "2026-06-19"
  },
  "sections": ["pricing", "product", "market", "security"],
  "notify_webhook": true
}
```

**Response (202):**
```json
{
  "id": "rpt_xyz789",
  "status": "processing",
  "estimated_completion": "2026-06-19T10:02:00Z",
  "poll_url": "/api/v1/reports/rpt_xyz789"
}
```

**Errors:**
- `400` — Invalid date range
- `404` — One or more competitors not found
- `429` — Report generation rate limited
- `402` — Plan limit exceeded

---

### GET /reports/{id}

Get report status and result.

**Response (200) — Processing:**
```json
{
  "id": "rpt_xyz789",
  "status": "processing",
  "progress": 65,
  "current_agent": "pricing",
  "started_at": "2026-06-19T10:00:00Z"
}
```

**Response (200) — Completed:**
```json
{
  "id": "rpt_xyz789",
  "status": "completed",
  "competitors": ["comp_abc123", "comp_def456", "comp_ghi789"],
  "date_range": {
    "start": "2026-05-01",
    "end": "2026-06-19"
  },
  "sections": {
    "pricing": {
      "content": "## Pricing Analysis\n\n...",
      "confidence": 0.92,
      "generated_at": "2026-06-19T10:01:15Z"
    },
    "product": {
      "content": "## Product Intelligence\n\n...",
      "confidence": 0.88,
      "generated_at": "2026-06-19T10:01:30Z"
    },
    "market": {
      "content": "## Market Position\n\n...",
      "confidence": 0.85,
      "generated_at": "2026-06-19T10:01:45Z"
    },
    "security": {
      "content": "## Security Posture\n\n...",
      "confidence": 0.90,
      "generated_at": "2026-06-19T10:02:00Z"
    }
  },
  "generated_at": "2026-06-19T10:02:00Z",
  "tokens_used": 12500,
  "cost": 0.42
}
```

**Response (200) — Failed:**
```json
{
  "id": "rpt_xyz789",
  "status": "failed",
  "error": "analysis_timeout",
  "message": "Report generation exceeded 5 minute timeout",
  "started_at": "2026-06-19T10:00:00Z"
}
```

---

### GET /reports

List reports for the authenticated tenant.

**Query Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `page` | int | 1 | Page number |
| `per_page` | int | 20 | Results per page |
| `status` | string | — | Filter: processing, completed, failed |
| `competitor_id` | string | — | Filter by competitor |
| `from_date` | string | — | Reports generated after date |
| `to_date` | string | — | Reports generated before date |

**Response (200):**
```json
{
  "data": [
    {
      "id": "rpt_xyz789",
      "status": "completed",
      "competitor_count": 3,
      "generated_at": "2026-06-19T10:02:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 15,
    "total_pages": 1
  }
}
```

---

### GET /reports/{id}/export

Export report as PDF or CSV.

**Query Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| `format` | string | `pdf` or `csv` |

**Response (200):** File download (Content-Type: application/pdf or text/csv)

---

## 5. Analytics

### GET /analytics/dashboard

Get dashboard summary metrics.

**Response (200):**
```json
{
  "competitors_tracked": 45,
  "reports_this_month": 28,
  "reports_this_month_cost": 11.76,
  "avg_confidence_score": 0.89,
  "scrape_success_rate": 0.96,
  "last_scrape_completed": "2026-06-19T04:00:00Z",
  "plan_usage": {
    "reports_remaining": 72,
    "reports_limit": 100,
    "competitors_remaining": 5,
    "competitors_limit": 50
  }
}
```

---

### GET /analytics/competitor-trends

Get trend data for a specific competitor over time.

**Query Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| `competitor_id` | string | Required |
| `metric` | string | `pricing`, `features`, `sentiment` |
| `period` | string | `7d`, `30d`, `90d` |

**Response (200):**
```json
{
  "competitor_id": "comp_abc123",
  "metric": "sentiment",
  "period": "30d",
  "data_points": [
    {"date": "2026-06-01", "value": 0.65},
    {"date": "2026-06-08", "value": 0.70},
    {"date": "2026-06-15", "value": 0.72}
  ],
  "trend": "improving",
  "change_pct": 10.8
}
```

---

## 6. Webhooks

### POST /webhooks

Register a webhook endpoint.

**Request:**
```json
{
  "url": "https://your-app.com/webhooks/competitor-intel",
  "events": ["report.completed", "scrape.failed", "competitor.updated"],
  "secret": "your_webhook_secret"
}
```

**Response (201):**
```json
{
  "id": "wh_abc123",
  "url": "https://your-app.com/webhooks/competitor-intel",
  "events": ["report.completed", "scrape.failed", "competitor.updated"],
  "active": true,
  "created_at": "2026-06-19T10:00:00Z"
}
```

---

### GET /webhooks

List registered webhooks.

**Response (200):**
```json
{
  "data": [
    {
      "id": "wh_abc123",
      "url": "https://your-app.com/webhooks/competitor-intel",
      "events": ["report.completed"],
      "active": true,
      "last_triggered_at": "2026-06-19T10:02:00Z"
    }
  ]
}
```

---

### DELETE /webhooks/{id}

Remove a webhook.

**Response (204):** No content

---

### Webhook Payload Format

```json
{
  "event": "report.completed",
  "timestamp": "2026-06-19T10:02:00Z",
  "customer_id": "cus_abc123",
  "data": {
    "report_id": "rpt_xyz789",
    "competitor_count": 3,
    "status": "completed"
  },
  "signature": "sha256=..."
}
```

**Signature Verification:** HMAC-SHA256 with webhook secret.

---

## 7. Customer / Account

### GET /account

Get current tenant account details.

**Response (200):**
```json
{
  "id": "cus_abc123",
  "name": "Acme Inc",
  "plan": "professional",
  "status": "active",
  "created_at": "2026-06-01T10:00:00Z",
  "limits": {
    "competitors": 50,
    "reports_per_month": 100,
    "team_members": 5
  }
}
```

---

### GET /account/usage

Get usage summary for current billing period.

**Response (200):**
```json
{
  "period": {
    "start": "2026-06-01",
    "end": "2026-06-30"
  },
  "usage": {
    "competitors_tracked": 45,
    "reports_generated": 28,
    "api_calls": 15200,
    "ai_tokens_used": 350000,
    "estimated_cost": 11.76
  },
  "limits": {
    "competitors": 50,
    "reports_per_month": 100,
    "api_calls_per_minute": 1000
  }
}
```

---

## 8. Error Format

All errors follow consistent format:

```json
{
  "error": {
    "code": "competitor_not_found",
    "message": "Competitor with id 'comp_xyz' not found",
    "details": {},
    "request_id": "req_abc123"
  }
}
```

### Common Error Codes

| HTTP | Code | Description |
|------|------|-------------|
| 400 | `bad_request` | Invalid request body |
| 401 | `unauthorized` | Missing or invalid token |
| 403 | `forbidden` | Insufficient permissions |
| 404 | `not_found` | Resource not found |
| 409 | `conflict` | Resource already exists |
| 422 | `validation_error` | Request validation failed |
| 429 | `rate_limited` | Too many requests |
| 500 | `internal_error` | Server error |
| 503 | `service_unavailable` | Temporary outage |

---

## 9. Pagination

All list endpoints support cursor-based pagination:

**Request:** `GET /competitors?page=2&per_page=20`

**Response includes:**
```json
{
  "pagination": {
    "page": 2,
    "per_page": 20,
    "total": 45,
    "total_pages": 3,
    "has_next": true,
    "has_prev": true
  }
}
```

---

## 10. Versioning

API version in URL path: `/api/v1/...`

Breaking changes require new version (`/api/v2/...`). Non-breaking additions (new fields, new endpoints) added to current version.

**Deprecation Policy:**
- 6-month notice for breaking changes
- `Sunset` header with deprecation date
- Migration guide published to docs

---

**Document Owner:** Solutions Architect
**Review Required:** CTO + CEO
**Status:** Draft → Review → Approved

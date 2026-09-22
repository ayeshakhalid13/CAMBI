# Competitor Intelligence Platform — API Documentation

**Version:** 1.0  
**Base URL:** `https://api.competitorintel.io/v1`  
**Authentication:** Bearer token (OAuth 2.0)

---

## 1. Authentication

### Obtaining an API Key

1. Log in to your account
2. Go to **Settings > API Keys**
3. Click **+ Generate Key**
4. Copy key and store securely (you cannot retrieve it later)

### Using Your API Key

Include the key in the `Authorization` header:

```
Authorization: Bearer YOUR_API_KEY
```

All requests must use HTTPS. HTTP requests are rejected.

---

## 2. Rate Limiting

- **Free Plan:** 100 requests/hour
- **Professional Plan:** 1,000 requests/hour
- **Enterprise Plan:** Custom (contact sales)

Rate limit headers:

```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 987
X-RateLimit-Reset: 1716201600
```

When limit exceeded, API returns `429 Too Many Requests`. Retry after `X-RateLimit-Reset` timestamp.

---

## 3. Core Endpoints

### 3.1 Competitors

#### List Competitors

```
GET /competitors
```

**Parameters:**

| Name | Type | Description |
|------|------|-------------|
| `watchlist_id` | string (optional) | Filter by watchlist |
| `limit` | integer (optional, default 50) | Results per page (max 100) |
| `offset` | integer (optional, default 0) | Pagination offset |

**Response:**

```json
{
  "data": [
    {
      "id": "comp_123abc",
      "name": "CompetitorCo",
      "website": "https://competitor.io",
      "status": "active",
      "last_update": "2026-06-19T10:30:00Z",
      "pricing_model": "freemium",
      "headcount_estimated": 145,
      "founded_year": 2021
    }
  ],
  "pagination": {
    "limit": 50,
    "offset": 0,
    "total": 320
  }
}
```

#### Get Competitor Details

```
GET /competitors/{competitor_id}
```

**Response:**

```json
{
  "id": "comp_123abc",
  "name": "CompetitorCo",
  "website": "https://competitor.io",
  "status": "active",
  "last_update": "2026-06-19T10:30:00Z",
  "profile": {
    "founded_year": 2021,
    "funding_total_usd": 15000000,
    "headcount_estimated": 145,
    "locations": ["San Francisco, CA", "Remote"]
  },
  "pricing": {
    "model": "freemium",
    "tiers": [
      {
        "name": "Free",
        "price_usd": 0,
        "features": ["up to 5 projects", "basic analytics"]
      },
      {
        "name": "Pro",
        "price_usd": 99,
        "billing_interval": "monthly",
        "features": ["unlimited projects", "advanced analytics", "API access"]
      }
    ],
    "last_change_detected": "2026-06-10T14:22:00Z"
  },
  "products": {
    "current_features": ["dashboard", "reporting", "alerts", "API"],
    "recent_launches": [
      {
        "feature": "Automated Reports",
        "date": "2026-06-01",
        "description": "Schedule recurring reports"
      }
    ]
  },
  "hiring": {
    "open_positions_count": 12,
    "recent_hires_30days": 8,
    "departments": {
      "engineering": 45,
      "sales": 28,
      "operations": 22
    }
  }
}
```

#### Add Competitor

```
POST /competitors
```

**Request:**

```json
{
  "name": "NewCompetitor",
  "website": "https://newcomp.io"
}
```

**Response:** 201 Created, with full competitor object

#### Remove Competitor

```
DELETE /competitors/{competitor_id}
```

**Response:** 204 No Content

---

### 3.2 Reports

#### Generate Report

```
POST /reports
```

**Request:**

```json
{
  "competitors": ["comp_123abc", "comp_456def"],
  "type": "pricing_comparison",
  "date_range": {
    "start": "2026-05-19",
    "end": "2026-06-19"
  },
  "include_sources": true
}
```

**Report types:** `pricing_comparison`, `product_overview`, `hiring_growth`, `market_positioning`, `executive_summary`

**Response:** 201 Created

```json
{
  "id": "report_789ghi",
  "status": "pending",
  "created_at": "2026-06-19T11:15:00Z",
  "type": "pricing_comparison",
  "competitors": ["comp_123abc", "comp_456def"],
  "expires_at": "2026-07-19T11:15:00Z"
}
```

#### Get Report

```
GET /reports/{report_id}
```

**Response:**

```json
{
  "id": "report_789ghi",
  "status": "completed",
  "type": "pricing_comparison",
  "created_at": "2026-06-19T11:15:00Z",
  "generated_at": "2026-06-19T11:17:30Z",
  "competitors": ["comp_123abc", "comp_456def"],
  "summary": "CompetitorCo maintains pricing premium vs. NewCompetitor. Price increase detected on Pro tier (+$20/mo effective 2026-06-10).",
  "sections": [
    {
      "title": "Pricing Overview",
      "content": "...",
      "confidence": "high"
    },
    {
      "title": "Price Changes Detected",
      "content": "...",
      "confidence": "medium"
    }
  ],
  "sources": [
    {
      "url": "https://competitor.io/pricing",
      "type": "pricing_page",
      "fetched_at": "2026-06-19T10:45:00Z"
    }
  ]
}
```

#### Export Report

```
GET /reports/{report_id}/export
```

**Query parameters:**

| Name | Type | Values |
|------|------|--------|
| `format` | string | `pdf`, `csv`, `json` |

**Response:** File download (PDF, CSV, or JSON)

#### List Reports

```
GET /reports
```

**Parameters:**

| Name | Type | Description |
|------|------|-------------|
| `limit` | integer (optional, default 50) | Results per page |
| `offset` | integer (optional, default 0) | Pagination offset |
| `status` | string (optional) | `pending`, `completed`, `failed` |

---

### 3.3 Watchlists

#### Create Watchlist

```
POST /watchlists
```

**Request:**

```json
{
  "name": "Direct Competitors",
  "description": "Main market competitors"
}
```

**Response:** 201 Created

```json
{
  "id": "wl_123abc",
  "name": "Direct Competitors",
  "description": "Main market competitors",
  "competitors": []
}
```

#### Add Competitor to Watchlist

```
POST /watchlists/{watchlist_id}/competitors
```

**Request:**

```json
{
  "competitor_id": "comp_123abc"
}
```

**Response:** 201 Created

#### List Watchlists

```
GET /watchlists
```

**Response:**

```json
{
  "data": [
    {
      "id": "wl_123abc",
      "name": "Direct Competitors",
      "competitor_count": 5
    }
  ]
}
```

---

### 3.4 Alerts

#### Create Alert

```
POST /alerts
```

**Request:**

```json
{
  "type": "price_change",
  "competitors": ["comp_123abc"],
  "frequency": "real_time",
  "threshold": {
    "percentage_change": 5
  },
  "notification_email": "user@company.com"
}
```

**Alert types:** `price_change`, `product_feature`, `hiring_surge`, `news_mention`, `sentiment_shift`

**Response:** 201 Created

#### List Alerts

```
GET /alerts
```

**Response:**

```json
{
  "data": [
    {
      "id": "alert_789ghi",
      "type": "price_change",
      "competitors": ["comp_123abc"],
      "frequency": "real_time",
      "created_at": "2026-06-19T10:00:00Z"
    }
  ]
}
```

#### Delete Alert

```
DELETE /alerts/{alert_id}
```

**Response:** 204 No Content

---

## 4. Error Handling

All errors follow this format:

```json
{
  "error": {
    "code": "INVALID_COMPETITOR_ID",
    "message": "Competitor not found",
    "details": "Competitor ID 'comp_invalid' does not exist"
  }
}
```

**Common error codes:**

| Code | Status | Description |
|------|--------|-------------|
| `INVALID_API_KEY` | 401 | API key missing or invalid |
| `RATE_LIMIT_EXCEEDED` | 429 | Rate limit exceeded |
| `INVALID_COMPETITOR_ID` | 404 | Competitor not found |
| `INVALID_REPORT_TYPE` | 400 | Report type not recognized |
| `INTERNAL_ERROR` | 500 | Server error; retry after 60 seconds |

---

## 5. Pagination

Endpoints returning lists use cursor-based pagination:

```json
{
  "data": [...],
  "pagination": {
    "limit": 50,
    "offset": 0,
    "total": 320,
    "has_more": true
  }
}
```

To get next page, increment `offset` by `limit`.

---

## 6. Webhooks (Enterprise)

Receive real-time notifications for events:

```
POST /webhooks
```

**Event types:** `price_changed`, `feature_launched`, `hiring_spike`, `news_published`, `report_ready`

**Example webhook payload:**

```json
{
  "event": "price_changed",
  "competitor_id": "comp_123abc",
  "timestamp": "2026-06-19T14:30:00Z",
  "data": {
    "previous_price": 99,
    "new_price": 119,
    "tier_name": "Pro"
  }
}
```

---

## 7. Example: Pricing Comparison Script

```python
import requests

API_KEY = "your_api_key"
BASE_URL = "https://api.competitorintel.io/v1"

headers = {"Authorization": f"Bearer {API_KEY}"}

# List competitors
competitors = requests.get(f"{BASE_URL}/competitors", headers=headers).json()
comp_ids = [c["id"] for c in competitors["data"][:5]]

# Generate pricing report
report_req = {
    "competitors": comp_ids,
    "type": "pricing_comparison",
    "date_range": {
        "start": "2026-05-19",
        "end": "2026-06-19"
    }
}
report = requests.post(f"{BASE_URL}/reports", json=report_req, headers=headers).json()

# Poll for completion
import time
report_id = report["id"]
while True:
    report = requests.get(f"{BASE_URL}/reports/{report_id}", headers=headers).json()
    if report["status"] == "completed":
        print(report["summary"])
        break
    time.sleep(5)
```

---

## 8. Support & Feedback

**API Status:** [status.competitorintel.io](#)  
**Support:** support@competitorintel.io  
**Changelog:** [api.competitorintel.io/changelog](#)

---

**Last Updated:** 2026-06-19  
**Next Review:** 2026-09-19

# AIH-28: Error Handling & Retry Logic — Deliverable

## Summary

Implemented retry logic (3 attempts), structured error logging, and failure alerts across the backend.

## Files Created / Modified

### New Files
| File | Purpose |
|------|---------|
| `backend/app/core/retry.py` | `@retry` decorator (sync/async), `retry_call` helper, `RetryExhausted` exception |
| `backend/app/core/logging_config.py` | JSON + console formatters, `setup_logging()` for app-wide config |
| `backend/app/core/alerts.py` | Multi-channel failure alerts: webhooks (Slack/PagerDuty), email (SMTP), structured logs |
| `backend/app/core/test_retry.py` | 20+ tests covering retry, backoff, alert integration, config |

### Modified Files
| File | Change |
|------|--------|
| `backend/app/core/config.py` | Added `RETRY_MAX_ATTEMPTS`, `RETRY_BACKOFF_BASE`, `RETRY_BACKOFF_MAX`, `ALERT_*`, `LOG_*` settings |
| `backend/app/core/database.py` | Added `db_retry_operation()` for transient DB errors (OperationalError, InterfaceError, DBAPIError) |
| `competitor-intel/app/agents/pricing_agent.py` | Added logging, retry on `run_pricing_analysis()`, failure alerts |
| `docker-compose.yml` | Added retry/alert env vars to api and worker services |

## Design

### Retry Logic (`retry.py`)
- **Decorator**: `@retry(max_attempts=3, backoff_base=1.0, backoff_max=30.0)` — works on sync and async functions
- **Backoff**: Exponential: `delay = min(base * 2^(attempt-1), max)` → 1s, 2s, 4s, capped at 30s
- **Configurable exceptions**: `retryable_exceptions` tuple filters what triggers retry
- **Alert on failure**: When all attempts exhausted, calls `send_failure_alert()` if enabled
- **Helper**: `retry_call(fn, *args, ...)` for dynamic retry at call site

### Error Logging (`logging_config.py`)
- **Production**: JSON formatter — structured fields: timestamp, level, logger, module, function, line, exception
- **Development**: Colored console formatter with timestamps
- **Extra fields**: `component`, `tenant_id`, `request_id`, `alert_id` injected via `extra={}`
- **Noise reduction**: Quieted `uvicorn.access`, `httpx`, `httpcore`, `sqlalchemy.engine`

### Failure Alerts (`alerts.py`)
- **Webhooks**: POST JSON to `ALERT_WEBHOOK_URLS` (comma-separated) — works with Slack, PagerDuty, custom
- **Email**: SMTP with TLS — configurable via `ALERT_EMAIL_*` env vars
- **Always-on**: Structured `logger.critical()` fires for every alert regardless of channel config
- **Alert payload**: `alert_id`, `timestamp`, `severity`, `component`, `error_type`, `error_message`, `context`

### Database Retry (`database.py`)
- `db_retry_operation(operation)` — wraps any `AsyncSession`-based operation with retry
- Only retries transient DB errors: `OperationalError`, `InterfaceError`, `DBAPIError`
- Non-retryable errors: logged and alerted, then re-raised immediately

### Config (`config.py`)
All settings read from environment variables with sensible defaults:
```
RETRY_MAX_ATTEMPTS=3        # Total attempts including first
RETRY_BACKOFF_BASE=1.0      # Base delay in seconds
RETRY_BACKOFF_MAX=30.0      # Max delay cap
ALERT_WEBHOOK_URLS=""        # Comma-separated webhook URLs
ALERT_EMAIL_ENABLED=false   # Enable email alerts
ALERT_EMAIL_SMTP_HOST=""     # SMTP server
ALERT_EMAIL_TO=""            # Recipients
LOG_LEVEL=INFO               # DEBUG/INFO/WARNING/ERROR/CRITICAL
LOG_JSON_OUTPUT=false        # true for production
```

## Usage Examples

### With decorator
```python
from app.core.retry import retry

@retry(max_attempts=3, alert_on_failure=True, alert_component="scraper")
async def scrape_competitor(url: str) -> dict:
    ...
```

### With helper
```python
from app.core.retry import retry_call

result = await retry_call(
    my_api_client.fetch,
    url="https://example.com",
    max_attempts=3,
    alert_component="api_client",
)
```

### Database operations
```python
from app.core.database import db_retry_operation

result = await db_retry_operation(
    lambda session: session.execute(select(Competitor)),
    operation_name="list_competitors",
)
```

## Acceptance Criteria

- [x] Retry logic with 3 attempts (configurable)
- [x] Exponential backoff between retries
- [x] Error logging with structured format
- [x] Failure alerts (webhook + email + structured log)
- [x] Database operation retry for transient errors
- [x] Pricing agent wrapped with retry + logging + alerts
- [x] Configuration via environment variables
- [x] Tests for all retry paths

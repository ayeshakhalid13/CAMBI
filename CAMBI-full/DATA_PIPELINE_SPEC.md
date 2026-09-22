# Data Pipeline for AI Analysis — Technical Specification

**Document Version:** 1.0  
**Date:** 2026-06-20  
**Owner:** AI Architect  
**Status:** Draft  
**Parent Issue:** AIH-38  
**Milestone:** Sprint 3 (Weeks 11-13)  
**Acceptance Criteria:** Cost per report <$2, latency P95 <60 sec

---

## 1. Purpose

Transform raw scraped competitor data into structured, token-efficient input for Claude API analysis agents. This pipeline bridges Workstream 3A (Scraping) output to Workstream 3D (AI Analysis) input.

**Data Flow:**
```
Scraped Data (raw JSONB) → Normalize → Deduplicate → Feature Extract → Compress → AI Input
```

---

## 2. Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         INGESTION LAYER                                      │
│                                                                              │
│  scrape_results (raw) ──→ Dedup Check (data_hash) ──→ Raw Queue            │
│  competitor_data (latest) ──────────────────────────→ Enrichment Queue      │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                       TRANSFORMATION LAYER                                   │
│                                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                   │
│  │  Normalizer   │───▶│  Deduplicator │───▶│  Feature     │                   │
│  │  (Celery)     │    │  (Celery)     │    │  Extractor   │                   │
│  └──────────────┘    └──────────────┘    └──────┬───────┘                   │
└─────────────────────────────────────────────────┬───────────────────────────┘
                                                  │
┌─────────────────────────────────────────────────▼───────────────────────────┐
│                        COMPRESSION LAYER                                     │
│                                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                   │
│  │  Token        │───▶│  Context     │───▶│  Cache       │                   │
│  │  Counter      │    │  Builder     │    │  Writer      │                   │
│  └──────────────┘    └──────────────┘    └──────┬───────┘                   │
└─────────────────────────────────────────────────┬───────────────────────────┘
                                                  │
┌─────────────────────────────────────────────────▼───────────────────────────┐
│                          AI INPUT LAYER                                      │
│                                                                              │
│  Redis Cache ──→ Report Generator ──→ Claude API (4 Agents)                 │
│                  (token budget aware)                                         │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Pipeline Stages

### Stage 1: Ingestion

**Input:** `scrape_results` table (raw JSONB)  
**Output:** Validated records in processing queue

```python
# Celery task: pipeline.ingest
@app.task(queue='pipeline', bind=True, max_retries=3)
def ingest_scrape_results(self, scrape_job_id: str):
    """
    Pull raw scrape results, validate schema, push to transformation queue.
    """
    results = db.query(ScrapeResult).filter(
        ScrapeResult.job_id == scrape_job_id,
        ScrapeResult.status == 'raw'
    ).all()
    
    for result in results:
        # Validate raw data has minimum required fields
        if not validate_raw_schema(result.raw_data):
            result.status = 'invalid'
            dead_letter_queue.send(result, reason='schema_validation_failed')
            continue
        
        # Check for duplicates via content hash
        if is_duplicate(result.data_hash, result.competitor_id):
            result.status = 'duplicate'
            continue
        
        # Push to transformation queue
        transform_scrape_result.delay(result.id)
        result.status = 'queued'
    
    db.commit()
```

**Validation Rules:**
- `raw_data` must contain `url`, `scraped_at`, `content` (or `data`)
- `competitor_id` must be resolvable
- `source_id` must reference active data source
- `data_hash` must be unique within 24-hour window

---

### Stage 2: Normalization

**Input:** Raw JSONB from `scrape_results`  
**Output:** Standardized format in `competitor_data`

```python
@app.task(queue='pipeline')
def normalize_scrape_result(scrape_result_id: str):
    """
    Normalize raw scraped data into standard schema.
    Handles: pricing formats, date formats, currency, competitor names.
    """
    result = db.query(ScrapeResult).get(scrape_result_id)
    raw = result.raw_data
    
    # Detect data type from source config
    source = db.query(DataSource).get(result.source_id)
    data_type = detect_data_type(source, raw)
    
    # Normalize based on type
    normalized = {
        'data_type': data_type,
        'normalized_at': datetime.utcnow(),
        'source_id': str(result.source_id),
        'raw_hash': result.data_hash,
    }
    
    match data_type:
        case 'pricing':
            normalized['data'] = normalize_pricing(raw)
        case 'features':
            normalized['data'] = normalize_features(raw)
        case 'news':
            normalized['data'] = normalize_news(raw)
        case 'hiring':
            normalized['data'] = normalize_hiring(raw)
        case _:
            normalized['data'] = normalize_generic(raw)
    
    # Write to competitor_data
    competitor_data = CompetitorData(
        competitor_id=result.competitor_id,
        tenant_id=result.tenant_id,
        data_type=data_type,
        data=normalized['data'],
        source_id=result.source_id,
        confidence_score=calculate_confidence(normalized)
    )
    db.add(competitor_data)
    
    # Update scrape result status
    result.status = 'normalized'
    result.normalized_data = normalized
    db.commit()
    
    # Queue for feature extraction
    extract_features.delay(str(competitor_data.id))
```

**Normalization Rules:**

| Data Type | Transformations |
|-----------|-----------------|
| Pricing | Extract tiers, normalize currency, parse "$49/mo" → `{amount: 49, period: "monthly", currency: "USD"}` |
| Features | Categorize (core/integration/security), detect status (available/beta/planned) |
| News | Extract entities, sentiment, date, source credibility score |
| Hiring | Parse job titles to roles, extract location, detect remote/hybrid |

---

### Stage 3: Deduplication

**Input:** Normalized `competitor_data` records  
**Output:** Deduplicated records with entity resolution

```python
@app.task(queue='pipeline')
def deduplicate_competitor_data(competitor_data_id: str):
    """
    Cross-source deduplication using fuzzy matching + embedding similarity.
    """
    record = db.query(CompetitorData).get(competitor_data_id)
    
    # Check exact hash match
    existing = db.query(CompetitorData).filter(
        CompetitorData.competitor_id == record.competitor_id,
        CompetitorData.data_type == record.data_type,
        CompetitorData.data_hash == record.data_hash,
        CompetitorData.id != record.id
    ).first()
    
    if existing:
        # Exact duplicate - update timestamp, discard new record
        record.status = 'duplicate'
        existing.valid_from = existing.valid_from  # Keep original
        db.commit()
        return
    
    # Fuzzy match for similar records (same competitor, same type)
    candidates = db.query(CompetitorData).filter(
        CompetitorData.competitor_id == record.competitor_id,
        CompetitorData.data_type == record.data_type,
        CompetitorData.valid_to.is_(None)
    ).all()
    
    for candidate in candidates:
        similarity = calculate_data_similarity(record.data, candidate.data)
        if similarity > 0.95:
            # Near-duplicate - merge into existing
            merge_competitor_data(candidate.id, record.id)
            record.status = 'merged'
            db.commit()
            return
    
    # New unique record - mark as valid
    record.status = 'active'
    db.commit()
    
    # Queue for feature extraction
    extract_features.delay(competitor_data_id)
```

---

### Stage 4: Feature Extraction

**Input:** Active `competitor_data` records  
**Output:** Structured features in `competitor_features`

```python
@app.task(queue='pipeline')
def extract_features(competitor_data_id: str):
    """
    Extract structured features from normalized data.
    Populates competitor_features table for AI consumption.
    """
    record = db.query(CompetitorData).get(competitor_data_id)
    competitor = db.query(Competitor).get(record.competitor_id)
    
    features = []
    
    match record.data_type:
        case 'pricing':
            # Extract pricing tiers
            for tier in record.data.get('tiers', []):
                features.append(CompetitorFeature(
                    competitor_id=competitor.id,
                    tenant_id=competitor.tenant_id,
                    feature_name=f"pricing_tier_{tier['name']}",
                    feature_category='pricing',
                    description=f"{tier['name']}: ${tier['price']}/{tier['period']}",
                    status='available',
                    metadata={
                        'price': tier['price'],
                        'period': tier['period'],
                        'features': tier.get('features', [])
                    }
                ))
        
        case 'features':
            # Extract product features
            for feature in record.data.get('features', []):
                features.append(CompetitorFeature(
                    competitor_id=competitor.id,
                    tenant_id=competitor.tenant_id,
                    feature_name=feature['name'],
                    feature_category=feature.get('category', 'general'),
                    description=feature.get('description', ''),
                    status=feature.get('status', 'available'),
                    source_url=feature.get('source_url')
                ))
        
        case 'news':
            # Extract sentiment and key topics
            features.append(CompetitorFeature(
                competitor_id=competitor.id,
                tenant_id=competitor.tenant_id,
                feature_name=f"news_sentiment_{record.data.get('date')}",
                feature_category='market',
                description=f"Sentiment: {record.data['sentiment']}, Topics: {', '.join(record.data['topics'])}",
                metadata={
                    'sentiment_score': record.data['sentiment_score'],
                    'topics': record.data['topics'],
                    'source_count': record.data['source_count']
                }
            ))
    
    db.bulk_save_objects(features)
    record.status = 'featured'
    db.commit()
    
    # Update competitor profile cache
    update_competitor_profile_cache.delay(competitor.id)
```

---

### Stage 5: AI Input Compression

**Input:** Competitor features + historical data  
**Output:** Token-efficient context for Claude API

```python
@app.task(queue='pipeline')
def build_ai_input(competitor_id: str, date_range: dict) -> dict:
    """
    Build compressed, token-efficient input for AI analysis agents.
    Target: ~1500 tokens per competitor (from architecture spec).
    """
    competitor = db.query(Competitor).get(competitor_id)
    
    # Fetch latest features by category
    features = db.query(CompetitorFeature).filter(
        CompetitorFeature.competitor_id == competitor_id,
        CompetitorFeature.detected_at >= date_range['start'],
        CompetitorFeature.detected_at <= date_range['end']
    ).all()
    
    # Group by category
    grouped = defaultdict(list)
    for f in features:
        grouped[f.feature_category].append(f)
    
    # Build compressed context
    context = {
        'competitor': {
            'name': competitor.name,
            'domain': competitor.domain,
            'industry': competitor.industry,
        },
        'pricing': compress_pricing(grouped.get('pricing', [])),
        'product': compress_features(grouped.get('product', [])),
        'market': compress_market(grouped.get('market', [])),
        'security': compress_security(grouped.get('security', [])),
        'metadata': {
            'data_freshness': calculate_freshness(features),
            'source_reliability': calculate_reliability(features),
            'feature_count': len(features),
        }
    }
    
    # Validate token count
    token_count = count_tokens(json.dumps(context))
    if token_count > 2000:
        context = further_compress(context, target=1500)
    
    # Cache for report generation
    cache_key = f"ai_input:{competitor_id}:{date_range['start']}:{date_range['end']}"
    redis.setex(cache_key, 3600, json.dumps(context))  # 1 hour TTL
    
    return context
```

**Compression Strategies:**

| Data Type | Raw Size | Compressed Size | Strategy |
|-----------|----------|-----------------|----------|
| Pricing | ~500 tokens | ~150 tokens | Summary: tiers + price range, not full details |
| Features | ~800 tokens | ~200 tokens | Category counts + top 3 per category |
| News | ~600 tokens | ~100 tokens | Sentiment score + top 3 headlines |
| Hiring | ~400 tokens | ~80 tokens | Role distribution + growth % |

---

### Stage 6: Batch Aggregation

**Input:** Multiple competitor AI inputs  
**Output:** Batched request groups for Claude API

```python
@app.task(queue='pipeline')
def batch_ai_requests(report_id: str, competitor_ids: list[str], date_range: dict):
    """
    Aggregate multiple competitor inputs into optimized batches.
    Target: 5 competitors per batch, ~7500 tokens total.
    """
    BATCH_SIZE = 5
    MAX_TOKENS_PER_BATCH = 7500
    
    batches = []
    current_batch = []
    current_tokens = 0
    
    for comp_id in competitor_ids:
        ai_input = build_ai_input(comp_id, date_range)
        comp_tokens = count_tokens(json.dumps(ai_input))
        
        if current_tokens + comp_tokens > MAX_TOKENS_PER_BATCH and current_batch:
            batches.append(current_batch)
            current_batch = []
            current_tokens = 0
        
        current_batch.append({
            'competitor_id': comp_id,
            'input': ai_input,
            'tokens': comp_tokens
        })
        current_tokens += comp_tokens
    
    if current_batch:
        batches.append(current_batch)
    
    # Queue each batch for parallel processing
    for i, batch in enumerate(batches):
        process_ai_batch.delay(
            report_id=report_id,
            batch_index=i,
            batch_data=batch,
            total_batches=len(batches)
        )
    
    # Update report status
    report = db.query(Report).get(report_id)
    report.status = 'processing'
    report.metadata = {
        'total_batches': len(batches),
        'total_competitors': len(competitor_ids),
        'estimated_tokens': sum(b['tokens'] for batch in batches for b in batch)
    }
    db.commit()
    
    return {'batches': len(batches), 'total_tokens': report.metadata['estimated_tokens']}
```

---

## 4. Data Models

### 4.1 Pipeline Job Tracking

```sql
CREATE TABLE pipeline_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    report_id UUID REFERENCES reports(id),
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    stage VARCHAR(50), -- ingest, normalize, deduplicate, extract, compress, batch
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT,
    metrics JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_pipeline_jobs_report ON pipeline_jobs(report_id);
CREATE INDEX idx_pipeline_jobs_status ON pipeline_jobs(status);
```

### 4.2 Pipeline Stage Metrics

```sql
CREATE TABLE pipeline_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES pipeline_jobs(id),
    stage VARCHAR(50) NOT NULL,
    records_processed INTEGER DEFAULT 0,
    records_failed INTEGER DEFAULT 0,
    duration_ms INTEGER,
    tokens_generated INTEGER,
    cost_cents INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_pipeline_metrics_job ON pipeline_metrics(job_id);
CREATE INDEX idx_pipeline_metrics_stage ON pipeline_metrics(stage, created_at DESC);
```

---

## 5. Error Handling

### 5.1 Dead Letter Queue

```python
# Dead letter queue for failed records
DEAD_LETTER_QUEUE = 'pipeline:dead_letter'

def dead_letter_handler(record_id: str, stage: str, error: Exception):
    """
    Handle failed pipeline records. Log, alert, and optionally retry.
    """
    dlq_entry = {
        'record_id': record_id,
        'stage': stage,
        'error': str(error),
        'traceback': traceback.format_exc(),
        'timestamp': datetime.utcnow().isoformat(),
        'retry_count': get_retry_count(record_id)
    }
    
    # Push to Redis DLQ
    redis.lpush(DEAD_LETTER_QUEUE, json.dumps(dlq_entry))
    
    # Alert if retry count exceeded
    if dlq_entry['retry_count'] >= 3:
        alert_operations(
            severity='warning',
            message=f'Pipeline record {record_id} failed at stage {stage} after 3 retries',
            context=dlq_entry
        )
```

### 5.2 Retry Strategy

| Stage | Max Retries | Backoff | Alert Threshold |
|-------|-------------|---------|-----------------|
| Ingest | 3 | Exponential (1s, 2s, 4s) | After 3 failures |
| Normalize | 3 | Exponential (2s, 4s, 8s) | After 3 failures |
| Deduplicate | 2 | Linear (5s, 10s) | After 2 failures |
| Feature Extract | 3 | Exponential (1s, 2s, 4s) | After 3 failures |
| Compress | 2 | Linear (2s, 4s) | After 2 failures |

---

## 6. Monitoring & Metrics

### 6.1 Key Metrics

| Metric | Description | Target |
|--------|-------------|--------|
| `pipeline_throughput` | Records processed per minute | >100/min |
| `pipeline_latency_p95` | End-to-end latency (scrape → AI input) | <5 min |
| `pipeline_error_rate` | Failed records / total records | <1% |
| `token_efficiency` | AI input tokens / raw data tokens | >0.3 |
| `dedup_rate` | Duplicate records detected / total | Track only |

### 6.2 Prometheus Metrics

```python
from prometheus_client import Counter, Histogram, Gauge

# Counters
pipeline_records_total = Counter(
    'pipeline_records_total',
    'Total records processed',
    ['stage', 'status']
)

pipeline_errors_total = Counter(
    'pipeline_errors_total',
    'Total pipeline errors',
    ['stage', 'error_type']
)

# Histograms
pipeline_duration = Histogram(
    'pipeline_duration_seconds',
    'Pipeline stage duration',
    ['stage'],
    buckets=[0.1, 0.5, 1, 2, 5, 10, 30, 60, 120, 300]
)

pipeline_tokens = Histogram(
    'pipeline_tokens_per_competitor',
    'Tokens generated per competitor',
    buckets=[500, 1000, 1500, 2000, 2500, 3000]
)

# Gauges
pipeline_queue_size = Gauge(
    'pipeline_queue_size',
    'Current queue size',
    ['queue_name']
)
```

### 6.3 Dashboard Queries

```sql
-- Pipeline throughput (last 24h)
SELECT 
    stage,
    COUNT(*) as records,
    AVG(duration_ms) as avg_duration_ms,
    SUM(tokens_generated) as total_tokens
FROM pipeline_metrics
WHERE created_at > NOW() - INTERVAL '24 hours'
GROUP BY stage
ORDER BY stage;

-- Error rate by stage
SELECT 
    stage,
    COUNT(*) as errors,
    SUM(CASE WHEN error_message LIKE '%timeout%' THEN 1 ELSE 0 END) as timeout_errors,
    SUM(CASE WHEN error_message LIKE '%validation%' THEN 1 ELSE 0 END) as validation_errors
FROM pipeline_jobs
WHERE status = 'failed'
    AND created_at > NOW() - INTERVAL '7 days'
GROUP BY stage;

-- Token efficiency trend
SELECT 
    DATE_TRUNC('day', created_at) as date,
    AVG(tokens_generated) as avg_tokens,
    COUNT(DISTINCT competitor_id) as competitors
FROM pipeline_metrics
WHERE stage = 'compress'
    AND created_at > NOW() - INTERVAL '30 days'
GROUP BY DATE_TRUNC('day', created_at)
ORDER BY date;
```

---

## 7. Cost Optimization

### 7.1 Token Budget Management

```python
class TokenBudget:
    """Track and enforce token budgets per report."""
    
    def __init__(self, max_tokens: int = 100_000, max_cost_cents: int = 200):
        self.max_tokens = max_tokens
        self.max_cost_cents = max_cost_cents
        self.used_tokens = 0
        self.used_cost_cents = 0
    
    def can_add(self, competitor_tokens: int) -> bool:
        """Check if adding competitor stays within budget."""
        estimated_cost = self.calculate_cost(competitor_tokens)
        return (
            self.used_tokens + competitor_tokens <= self.max_tokens and
            self.used_cost_cents + estimated_cost <= self.max_cost_cents
        )
    
    def add(self, competitor_tokens: int):
        """Record token usage."""
        self.used_tokens += competitor_tokens
        self.used_cost_cents += self.calculate_cost(competitor_tokens)
    
    def calculate_cost(self, tokens: int) -> int:
        """Calculate cost in cents (Claude 3.5 Sonnet pricing)."""
        # Input: $3/MTok, Output: $15/MTok
        # Assume 80% input, 20% output
        input_cost = tokens * 0.8 * 3 / 1_000_000
        output_cost = tokens * 0.2 * 15 / 1_000_000
        return int((input_cost + output_cost) * 100)
```

### 7.2 Caching Strategy

```python
# Cache AI inputs to avoid recomputation
CACHE_TTL = {
    'pricing': 3600,      # 1 hour (prices change slowly)
    'features': 1800,     # 30 min (features update more often)
    'news': 900,          # 15 min (news is time-sensitive)
    'hiring': 7200,       # 2 hours (hiring data is stable)
}

def get_or_build_ai_input(competitor_id: str, data_type: str, date_range: dict) -> dict:
    """Fetch from cache or build fresh AI input."""
    cache_key = f"ai_input:{competitor_id}:{data_type}:{hash(date_range)}"
    
    cached = redis.get(cache_key)
    if cached:
        return json.loads(cached)
    
    ai_input = build_ai_input(competitor_id, data_type, date_range)
    ttl = CACHE_TTL.get(data_type, 1800)
    redis.setex(cache_key, ttl, json.dumps(ai_input))
    
    return ai_input
```

---

## 8. API Endpoints

### 8.1 Pipeline Status

```
GET /api/v1/pipeline/status/{report_id}
```

**Response:**
```json
{
  "report_id": "rpt_xyz789",
  "status": "processing",
  "stages": {
    "ingest": {"status": "completed", "records": 45, "duration_ms": 1200},
    "normalize": {"status": "completed", "records": 45, "duration_ms": 2300},
    "deduplicate": {"status": "completed", "records": 42, "duplicates": 3},
    "extract": {"status": "in_progress", "records": 30, "remaining": 12},
    "compress": {"status": "pending"},
    "batch": {"status": "pending"}
  },
  "progress": 67,
  "estimated_completion": "2026-06-20T10:02:00Z",
  "tokens_used": 45000,
  "estimated_cost_cents": 18
}
```

### 8.2 Pipeline Metrics

```
GET /api/v1/pipeline/metrics?period=24h
```

**Response:**
```json
{
  "period": "24h",
  "throughput": {
    "records_per_minute": 125,
    "competitors_per_hour": 450
  },
  "latency": {
    "p50_ms": 45000,
    "p95_ms": 120000,
    "p99_ms": 180000
  },
  "errors": {
    "total": 12,
    "rate": 0.008,
    "by_stage": {
      "ingest": 2,
      "normalize": 8,
      "extract": 2
    }
  },
  "tokens": {
    "total": 1250000,
    "per_competitor_avg": 1450,
    "efficiency": 0.34
  }
}
```

---

## 9. Celery Configuration

```python
# celery_config.py

CELERY_BROKER_URL = "redis://localhost:6379/0"
CELERY_RESULT_BACKEND = "redis://localhost:6379/1"

CELERY_TASK_ROUTES = {
    'pipeline.ingest': {'queue': 'pipeline'},
    'pipeline.normalize': {'queue': 'pipeline'},
    'pipeline.deduplicate': {'queue': 'pipeline'},
    'pipeline.extract': {'queue': 'pipeline'},
    'pipeline.compress': {'queue': 'pipeline'},
    'pipeline.batch': {'queue': 'pipeline'},
    'analysis.*': {'queue': 'analysis'},
}

CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_ACCEPT_CONTENT = ['json']

# Pipeline queue: 4 workers for parallel processing
CELERY_CONCURRENCY = {
    'pipeline': 4,
    'analysis': 5,
    'default': 2,
}

# Task time limits
CELERY_TASK_TIME_LIMITS = {
    'pipeline.ingest': 300,      # 5 min
    'pipeline.normalize': 600,   # 10 min
    'pipeline.deduplicate': 300, # 5 min
    'pipeline.extract': 600,     # 10 min
    'pipeline.compress': 300,    # 5 min
    'pipeline.batch': 120,       # 2 min
}
```

---

## 10. Implementation Checklist

### Sprint 3 (Weeks 11-13)

- [ ] **Week 11:** Pipeline core
  - [ ] Implement `ingest_scrape_results` task
  - [ ] Implement `normalize_scrape_result` task
  - [ ] Implement `deduplicate_competitor_data` task
  - [ ] Create `pipeline_jobs` and `pipeline_metrics` tables
  - [ ] Unit tests for each stage

- [ ] **Week 12:** Feature extraction + compression
  - [ ] Implement `extract_features` task
  - [ ] Implement `build_ai_input` with compression
  - [ ] Implement `batch_ai_requests` for parallel processing
  - [ ] Token budget management
  - [ ] Integration tests with mock Claude API

- [ ] **Week 13:** Optimization + monitoring
  - [ ] Add Prometheus metrics
  - [ ] Implement caching strategy
  - [ ] Pipeline status API endpoint
  - [ ] Performance testing (target: P95 <60s)
  - [ ] Cost tracking and logging

---

## 11. Acceptance Criteria

| Criterion | Target | Measurement |
|-----------|--------|-------------|
| Cost per report | <$2 | Average across 20 competitors |
| Latency P95 | <60 sec | End-to-end from request to AI input ready |
| Token efficiency | >0.3 | Compressed tokens / raw data tokens |
| Error rate | <1% | Failed records / total records |
| Throughput | >100 records/min | Pipeline processing rate |

---

## 12. Dependencies

| Dependency | Owner | Status | Blocker? |
|------------|-------|--------|----------|
| `scrape_results` table populated | Backend Engineer | Sprint 1 | Yes |
| `competitor_data` table populated | Backend Engineer | Sprint 2 | Yes |
| `competitor_features` table created | Backend Engineer | Sprint 2 | Yes |
| Redis cache available | DevOps | Sprint 1 | Yes |
| Claude API access | AI Architect | Sprint 1 | No |
| Celery workers configured | DevOps | Sprint 1 | No |

---

## 13. Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| Token count exceeds budget | Medium | High | Implement aggressive compression, cap at 2000 tokens/competitor |
| Deduplication misses | Low | Medium | Fuzzy matching + embedding similarity, manual review queue |
| Pipeline latency exceeds target | Medium | High | Parallel processing, batch optimization, cache hits |
| Cost overrun | Low | High | Token budget enforcement, cache strategy, model selection |

---

**Document Owner:** AI Architect  
**Last Updated:** 2026-06-20  
**Next Review:** Sprint 3 kickoff (2026-07-24)

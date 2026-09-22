# Paperclip Platform: Technical Architecture & System Design
**Document Version**: 1.0  
**Date**: 2026-06-19  
**Status**: Final Design  

---

## Executive Summary

The Paperclip platform is a multi-tenant SaaS system designed to automate AI-powered agent hiring, management, and orchestration across organizations. The architecture supports real-time agent provisioning, complex workflow execution, role-based task allocation, and comprehensive analytics across multiple business divisions.

**Core Components**: Scraping & Data Ingestion → Data Pipeline & Processing → AI Analysis Engine → SaaS Dashboard & API

---

## 1. System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    CLIENT LAYER                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ Web Portal   │  │ CLI (Claude  │  │ Mobile Apps  │          │
│  │ Dashboard    │  │ Code)        │  │ (Future)     │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
└─────────┼──────────────────┼──────────────────┼──────────────────┘
          │                  │                  │
          └──────────────────┼──────────────────┘
                             │
            ┌────────────────▼────────────────┐
            │   API GATEWAY & AUTH LAYER      │
            │  (GraphQL + REST Endpoints)     │
            │  (OAuth 2.0 / JWT Auth)         │
            └────────────────┬────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼────────┐  ┌───────▼────────┐  ┌───────▼────────┐
│   SCRAPING &   │  │   DATA          │  │   AI ANALYSIS  │
│   INGESTION    │  │   PIPELINE      │  │   ENGINE       │
│   LAYER        │  │   & PROCESSING  │  │                │
└───────┬────────┘  └───────┬────────┘  └───────┬────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            │
            ┌───────────────▼───────────────┐
            │   PERSISTENCE LAYER           │
            │  ┌─────────┐  ┌─────────┐     │
            │  │ Primary │  │ Cache   │     │
            │  │ DB      │  │ Layer   │     │
            │  └─────────┘  └─────────┘     │
            └───────────────┬───────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
┌───────▼────────┐  ┌───────▼────────┐  ┌───────▼────────┐
│ Message Queue  │  │ Event Stream   │  │ Analytics &    │
│ (Job Queue)    │  │ (Real-time)    │  │ Monitoring     │
└────────────────┘  └────────────────┘  └────────────────┘
```

---

## 2. Detailed Layer Specifications

### 2.1 Client Layer

**Web Portal Dashboard**
- React 18+ with TypeScript
- Real-time updates via WebSocket
- Component library: Shadcn/ui + Tailwind CSS
- State management: TanStack Query + Zustand
- Accessibility: WCAG 2.1 AA compliance

**CLI Tool (Claude Code Integration)**
- Node.js-based CLI
- Direct API integration
- Local agent state caching
- Terminal UI: Chalk + Ink

**Authentication & Authorization**
- OAuth 2.0 provider integration (Google, GitHub)
- JWT-based session tokens (HS256)
- Role-Based Access Control (RBAC): Admin, Manager, Agent, Viewer
- Multi-tenant isolation at application layer

---

### 2.2 Scraping & Data Ingestion Layer

**Responsibilities**
- Collect job postings, organizational data, skill requirements
- Integrate with external APIs (LinkedIn, GitHub, internal HR systems)
- Handle data normalization and validation
- Implement retry logic with exponential backoff

**Technology Stack**
- **Web Scraping**: Playwright (headless browser) + Cheerio (DOM parsing)
- **API Clients**: Axios with interceptors for rate limiting
- **Data Validation**: Zod for runtime schema validation
- **Scheduling**: Node-cron for recurring ingestion jobs
- **Error Handling**: Structured logging with Winston

**Key Workflows**
```
External Data Sources → Validation → Normalization → Enrichment → Message Queue
     ↓
   (LinkedIn APIs, GitHub, etc.)
```

**Rate Limiting Strategy**
- Token bucket algorithm per API endpoint
- Exponential backoff with jitter
- Maintain API quotas in Redis

---

### 2.3 Data Pipeline & Processing Layer

**Responsibilities**
- Transform ingested data into structured formats
- Enrich with metadata and computed fields
- Orchestrate complex multi-step transformations
- Handle backpressure and error recovery

**Architecture**
- **Orchestrator**: Apache Kafka for distributed stream processing
- **Processing Workers**: Node.js workers with Bull queue for parallelization
- **Transformation Language**: JavaScript/TypeScript with type safety
- **State Management**: PostgreSQL with version control

**Data Flow**
```
Raw Data → Schema Validation → Enrichment → Aggregation → Feature Engineering → ML Ready Data
```

**Key Components**

1. **Data Validators**
   - Type: Zod schemas
   - Runs on ingress and egress
   - Reusable across services

2. **Enrichment Engine**
   - Adds computed fields (scores, classifications)
   - Calls external lookup services
   - Caches results for 24 hours

3. **Aggregation Service**
   - Combines data from multiple sources
   - Handles deduplication
   - Maintains audit trails

**Processing Patterns**
- **Batch Processing**: Scheduled nightly aggregations (2 AM UTC)
- **Stream Processing**: Real-time event updates (< 100ms latency)
- **Micro-batching**: 5-second windows for efficiency

---

### 2.4 AI Analysis Engine

**Responsibilities**
- Analyze job/candidate fit using LLMs
- Generate role recommendations and agent profiles
- Score and rank potential agents
- Maintain model versions and A/B testing capability

**Core Components**

1. **LLM Integration Layer**
   - **Primary**: Claude API (Opus 4.8 for complex analysis, Sonnet 4.6 for speed)
   - **Fallback**: Open-source LLama 3 (self-hosted on GPU cluster)
   - Prompt versioning with semantic versioning
   - Token counting and cost tracking

2. **Agent Profiling Engine**
   - Extract capabilities and constraints
   - Generate structured agent profiles
   - Maintain agent state and history

3. **Matching & Ranking System**
   - Vector embeddings: OpenAI's text-embedding-3-small
   - Semantic similarity: Cosine distance in 1536D space
   - ML-based ranking: XGBoost with training data

4. **Quality Assurance**
   - Manual human review queue
   - Confidence scoring (0-1 scale)
   - Flagging mechanism for edge cases
   - A/B testing framework

**Analysis Pipeline**
```
Structured Data → Feature Engineering → LLM Analysis → Scoring → Ranking → QA Review
                                            ↓
                                      Embedding Generation
                                            ↓
                                      Vector Store (Pinecone)
```

**LLM Prompting Strategy**
- **System Prompts**: Role-based (hiring manager, technical reviewer)
- **Few-shot Examples**: 3-5 examples per task type
- **Temperature**: 0.3 for deterministic outputs
- **Max Tokens**: Task-specific limits (512-2048)

---

### 2.5 SaaS Dashboard & API Layer

**API Architecture**
- **Protocol**: REST (primary) + GraphQL (analytics)
- **Framework**: Express.js with middleware stack
- **Schema Validation**: Zod with automatic OpenAPI generation
- **Rate Limiting**: 1000 req/min per tenant
- **Monitoring**: Prometheus metrics + OpenTelemetry spans

**Endpoints Structure**

```
/api/v1/
├── /auth              (login, refresh, logout)
├── /agents            (list, create, update, delete)
├── /roles             (templates, creation workflow)
├── /tasks             (assignment, status, results)
├── /analytics         (dashboards, metrics, exports)
├── /companies         (tenant management, billing)
└── /webhooks          (event subscriptions, notifications)
```

**Dashboard Features**
1. **Real-time Agent Dashboard**
   - Agent status overview
   - Task assignment interface
   - Performance metrics
   - Cost tracking

2. **Role Management Console**
   - Role template library
   - Hiring wizard (multi-step)
   - Skill matrix visualization
   - Team organization tree

3. **Analytics & Reporting**
   - Agent utilization metrics
   - Task completion rates
   - Cost per agent/task
   - Custom report builder
   - Export to CSV/PDF

4. **Notification System**
   - Email alerts (daily digest)
   - Slack/Teams integration (webhook)
   - In-app notifications (real-time)
   - Notification preferences per user

---

## 3. Data Model & Persistence

### 3.1 Primary Database (PostgreSQL)

**Core Tables**

```sql
-- Multi-tenancy
companies (id, name, tier, created_at, config)
divisions (id, company_id, name, lead_agent_id)

-- Authentication
users (id, company_id, email, role, oauth_provider)
api_keys (id, user_id, secret_hash, last_used, created_at)

-- Core entities
agents (id, company_id, role, status, capabilities, hourly_rate, created_at)
roles (id, company_id, title, description, required_skills, created_at)
tasks (id, company_id, agent_id, status, result, deadline, created_at)

-- Analytics
task_metrics (id, task_id, duration_ms, success, confidence_score)
agent_metrics (id, agent_id, period, utilization, cost, performance_score)

-- Audit
audit_logs (id, company_id, user_id, action, resource, before, after, timestamp)
```

**Indexing Strategy**
- Composite indexes: (company_id, created_at), (agent_id, status)
- Partial indexes for active records: WHERE status != 'archived'
- B-tree for equality/range queries

**Replication & Backup**
- Primary-replica setup (async replication)
- Daily snapshots to S3
- Point-in-time recovery: 30-day window

### 3.2 Cache Layer (Redis)

**Key Patterns**
```
agent:{agent_id}:state         → Agent current status
role:{role_id}:embedding       → Vector embeddings
task:{task_id}:result          → Computation cache
company:{company_id}:config    → Tenant config
rate_limit:{api_key}           → Token bucket state
session:{session_id}           → User session (TTL: 24h)
```

**Strategy**
- Cache-aside pattern for queries
- Write-through for critical updates
- LRU eviction with 4GB per instance
- Replication: 3-node Redis Cluster

---

## 4. Tech Stack Decisions

### 4.1 Backend Services

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| **Runtime** | Node.js 20 LTS | Fast I/O, JavaScript ecosystem, TypeScript support |
| **Framework** | Express.js | Lightweight, mature, large middleware ecosystem |
| **Database** | PostgreSQL 15 | ACID compliance, JSON support, proven at scale |
| **Cache** | Redis 7 | Sub-ms latency, rich data structures, pub/sub |
| **Job Queue** | Bull/Redis | Simple, no separate infrastructure, built-in retries |
| **Async Tasks** | Node Workers | Multi-core processing, isolated context |
| **API Gateway** | Nginx | Reverse proxy, SSL termination, rate limiting |
| **Message Broker** | Kafka | Scalable streaming, durability, consumer groups |

### 4.2 Frontend Stack

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| **Framework** | React 18 | Industry standard, ecosystem, DevX |
| **Language** | TypeScript | Type safety, better IDE support, fewer bugs |
| **Build Tool** | Vite | Fast cold starts, instant HMR |
| **State Mgmt** | Zustand + TanStack Query | Simple, performant, separation of concerns |
| **UI Components** | Shadcn/ui | Composable, accessible, customizable |
| **Styling** | Tailwind CSS | Utility-first, consistent design system |
| **Charts** | Recharts | React-native, accessible, interactive |

### 4.3 AI/ML Infrastructure

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| **LLM Primary** | Claude API | SOTA reasoning, low latency, API reliability |
| **LLM Fallback** | LLama 3 (self-hosted) | Cost control, low-latency access, privacy |
| **Embeddings** | text-embedding-3-small | Fast, cost-effective, good quality (1536D) |
| **Vector DB** | Pinecone | Managed, auto-scaling, fast retrieval |
| **GPU Cluster** | NVIDIA A100 (3x) | LLama inference, future model fine-tuning |

### 4.4 Infrastructure & DevOps

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| **Container** | Docker | Standardization, reproducibility |
| **Orchestration** | Kubernetes (EKS) | Auto-scaling, self-healing, multi-region |
| **CI/CD** | GitHub Actions | Integrated, no separate system, matrix builds |
| **Monitoring** | Prometheus + Grafana | Industry standard, rich visualization |
| **Tracing** | Jaeger + OpenTelemetry | Distributed tracing, performance insights |
| **Logging** | ELK Stack + Datadog | Centralized, searchable, alerting |
| **Secrets** | AWS Secrets Manager | Encryption, rotation, audit trail |

---

## 5. Deployment Architecture

### 5.1 Multi-Region Setup

**Primary**: us-east-1 (N. Virginia)  
**Secondary**: eu-west-1 (Ireland)  
**Tertiary**: ap-southeast-1 (Singapore)  

**Traffic Distribution**
- Primary: 70% traffic (warm standby)
- Secondary: 20% traffic
- Tertiary: 10% traffic
- Failover: Automatic on health check failure

### 5.2 Kubernetes Architecture

```
┌─────────────────────────────────────┐
│  Ingress Controller (ALB)            │
│  (SSL termination, path-based routing) │
└────────────────┬────────────────────┘
                 │
  ┌──────────────┼──────────────┐
  │              │              │
┌─▼────────┐ ┌──▼────────┐ ┌──▼────────┐
│ API Pods │ │Analytics │ │Worker Pods │
│ (n=3)    │ │Pods(n=2) │ │ (n=5)      │
└──────────┘ └──────────┘ └────────────┘
  │              │              │
  └──────────────┼──────────────┘
                 │
        ┌────────┴────────┐
        │                 │
  ┌─────▼──────┐   ┌─────▼──────┐
  │PostgreSQL  │   │Redis Cluster│
  │(RDS)       │   │(Managed)    │
  └────────────┘   └─────────────┘
```

**Pod Specs**
- API Service: 2 CPU, 2GB RAM, min 3 replicas
- Worker Service: 4 CPU, 4GB RAM, min 5 replicas
- Auto-scaling: CPU > 70%, Memory > 80%

### 5.3 Environment Configuration

**Development**
- Single-node K8s (Docker Desktop)
- SQLite for PostgreSQL
- No rate limiting

**Staging**
- 2-node K8s cluster
- RDS PostgreSQL (single-AZ)
- Full feature parity with production

**Production**
- 6+ node K8s cluster
- RDS PostgreSQL (multi-AZ)
- All monitoring and redundancy enabled

---

## 6. Security Architecture

### 6.1 Authentication & Authorization

**OAuth 2.0 Flow**
```
Client → Browser Login → OAuth Provider → Redirect with Code
       → Backend Token Exchange → JWT Issued
       → Stored in HTTPOnly Cookie
```

**JWT Structure**
```json
{
  "sub": "user_id",
  "company_id": "tenant_id",
  "role": "admin|manager|agent|viewer",
  "permissions": ["agents:read", "tasks:write"],
  "iat": 1716100697,
  "exp": 1716187097
}
```

### 6.2 Data Protection

- **Encryption in Transit**: TLS 1.3
- **Encryption at Rest**: AES-256 for sensitive fields (API keys, tokens)
- **Field-level Encryption**: Secrets Manager for external credentials

### 6.3 Network Security

- **VPC Isolation**: Private subnets for databases
- **Security Groups**: Principle of least privilege
- **WAF Rules**: AWS WAF for DDoS and SQL injection
- **API Rate Limiting**: Token bucket (1000 req/min)

### 6.4 Audit & Compliance

- **Audit Logging**: All mutations logged with user context
- **Data Retention**: 90 days detailed, 1 year summary
- **GDPR**: Right to deletion, data portability
- **SOC 2 Type II**: Regular audits and attestation

---

## 7. Scalability & Performance

### 7.1 Expected Load

| Metric | Value | Notes |
|--------|-------|-------|
| **Concurrent Users** | 10,000 | Per region |
| **Agents** | 1M+ | Distributed globally |
| **Requests/sec** | 50,000 | Peak traffic |
| **Data Ingestion** | 10 GB/day | Daily data volume |
| **Task Completion Rate** | 1,000/sec | Parallel processing |

### 7.2 Optimization Strategies

**Database**
- Connection pooling: PgBouncer (500 connections)
- Query optimization: Indexes on hot paths
- Materialized views for analytics
- Partitioning by company_id for large tables

**Caching**
- HTTP caching (ETag, Cache-Control)
- Application-level caching (Redis)
- CDN for static assets (CloudFront)
- Browser caching (1 year for versioned assets)

**API**
- Pagination: Default 50 items, max 500
- Field selection: GraphQL aliases reduce response size
- Compression: gzip/brotli on all responses
- Batching: Support batch endpoints for bulk operations

**Frontend**
- Code splitting: Route-based chunks
- Lazy loading: Images with Intersection Observer
- Service workers: Offline support, background sync
- Web fonts: WOFF2, system fonts as fallback

### 7.3 Monitoring & Alerting

**Key Metrics**
- **P95 Latency**: Target < 200ms
- **Error Rate**: Target < 0.1%
- **Queue Depth**: Alert if > 10k jobs
- **Database Connections**: Alert if > 80% utilized

**Dashboards**
- Real-time service health
- Error rate trends
- Database performance
- API response times

---

## 8. Implementation Phases

### Phase 1: MVP (Weeks 1-4)
- [ ] API foundation + Auth
- [ ] Basic agent CRUD
- [ ] Role template system
- [ ] Simple dashboard
- [ ] PostgreSQL persistence

### Phase 2: Core Features (Weeks 5-8)
- [ ] Data ingestion pipeline
- [ ] AI analysis engine integration
- [ ] Task assignment workflow
- [ ] Real-time updates (WebSocket)
- [ ] Basic analytics

### Phase 3: Scale & Polish (Weeks 9-12)
- [ ] Performance optimization
- [ ] Multi-region deployment
- [ ] Advanced analytics
- [ ] Integrations (Slack, Teams)
- [ ] Production hardening

### Phase 4: Enterprise (Weeks 13+)
- [ ] SSO/SAML support
- [ ] Advanced RBAC
- [ ] Data export/compliance
- [ ] Custom integrations
- [ ] SLA guarantees

---

## 9. Risk Mitigation

| Risk | Impact | Mitigation |
|------|--------|-----------|
| LLM API downtime | High | Self-hosted fallback, queuing |
| Database failure | Critical | Multi-AZ RDS, automated backups |
| Data breach | Critical | Encryption, audit logging, WAF |
| Scaling bottleneck | High | Horizontal scaling, caching strategy |
| Cold start latency | Medium | Containers warm pool, Lambda provisioned concurrency |

---

## 10. Success Metrics

- **Performance**: P95 latency < 200ms, 99.95% uptime
- **Adoption**: 1000 agents deployed in first month
- **Quality**: LLM confidence score > 0.85
- **Cost**: < $0.10 per completed task (all-in)
- **Developer Velocity**: 2-week sprint cycles

---

## Appendix: Future Roadmap

**Q3 2026**
- Mobile app launch
- Advanced ML ranking
- Multi-language support

**Q4 2026**
- GraphQL full API migration
- Federated learning for partner models
- Blockchain audit trail (optional)

**2027+**
- Vertical-specific solutions (healthcare, finance)
- Marketplace for agent skills
- Partner ecosystem

---

**Document Approval**: Solutions Architect  
**Last Updated**: 2026-06-19  
**Next Review**: 2026-07-19

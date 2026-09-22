# Competitor Intelligence SaaS — DevOps & Deployment Pipeline

**Document Version:** 1.0
**Date:** 2026-06-19
**Owner:** DevOps Engineer
**Parent Issue:** AIH-22

---

## 1. Infrastructure Overview

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Compute | AWS ECS Fargate | Serverless containers — no EC2 management |
| CI/CD | GitHub Actions | Build, test, deploy pipeline |
| IaC | Terraform | Reproducible infrastructure across environments |
| Container Registry | AWS ECR | Docker image storage |
| CDN/Static | AWS CloudFront + S3 | React SPA hosting |
| Database | AWS RDS PostgreSQL 15 | Managed relational DB |
| Cache/Queue | AWS ElastiCache Redis 7 | Session cache + Celery broker |
| Storage | AWS S3 | Report files, scraped data archives |
| Monitoring | CloudWatch + Datadog | Metrics, logs, alerts |
| Secrets | AWS Secrets Manager | DB creds, API keys, tokens |

---

## 2. Architecture — Deployment View

```
                         ┌─────────────┐
                         │ CloudFront  │
                         │   (CDN)     │
                         └──────┬──────┘
                                │
                    ┌───────────┴───────────┐
                    │                       │
              ┌─────▼─────┐         ┌───────▼───────┐
              │    S3     │         │  ALB (HTTPS)  │
              │ (React)   │         └───────┬───────┘
              └───────────┘                 │
                              ┌─────────────┼─────────────┐
                              │             │             │
                        ┌─────▼─────┐ ┌─────▼─────┐ ┌─────▼─────┐
                        │ API (x2)  │ │Worker (x2)│ │ Frontend  │
                        │ Fargate   │ │ Fargate   │ │ (static)  │
                        └─────┬─────┘ └─────┬─────┘ └───────────┘
                              │             │
                    ┌─────────┴─────────────┴─────────┐
                    │                                 │
              ┌─────▼─────┐  ┌──────────┐  ┌────────▼────────┐
              │ RDS Postgres│  │ElastiCache│  │      S3        │
              │ (Multi-AZ) │  │  Redis   │  │  (Reports)     │
              └───────────┘  └──────────┘  └─────────────────┘
```

---

## 3. Environments

| Environment | Purpose | ECS Cluster | DB Instance | Scaling |
|-------------|---------|-------------|-------------|---------|
| `dev` | Active development | `ci-dev` | db.t3.micro (spot) | 1 task per service |
| `staging` | Pre-prod validation | `ci-staging` | db.t3.small | 1-2 tasks per service |
| `prod` | Live traffic | `ci-prod` | db.r6g.large (Multi-AZ) | 2-10 tasks per service (auto-scale) |

**Environment isolation:**
- Separate AWS accounts per env (org-level) OR separate VPCs within one account
- Separate ECR repositories: `ci-api-dev`, `ci-api-staging`, `ci-api-prod`
- Separate RDS instances with unique credentials
- Secrets per environment in Secrets Manager

---

## 4. Services & Containers

### 4.1 API Service (`ci-api`)

- **Image:** Python 3.12 + FastAPI + uvicorn
- **Port:** 8000
- **Health check:** `GET /health` → 200
- **CPU/Memory:** 512 MB / 1 vCPU (dev), 1024 MB / 0.5 vCPU (prod)
- **Auto-scale:** Target tracking on CPU 70%, min 2 / max 10 (prod)
- **Environment variables:** `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`, `AWS_REGION`

### 4.2 Worker Service (`ci-worker`)

- **Image:** Same as API (different entrypoint: `celery -A app.celery worker`)
- **Port:** N/A (no inbound)
- **CPU/Memory:** 1024 MB / 0.5 vCPU (prod)
- **Auto-scale:** Target tracking on queue depth (Redis), min 2 / max 20
- **Environment variables:** Same as API + `CELERY_BROKER_URL`

### 4.3 Beat Scheduler (`ci-beat`)

- **Image:** Same as worker (entrypoint: `celery -A app.celery beat`)
- **CPU/Memory:** 256 MB / 0.25 vCPU
- **Scaling:** Single instance (singleton)

### 4.4 Frontend (`ci-frontend`)

- **Hosting:** S3 + CloudFront (not ECS)
- **Build:** `npm run build` → static files uploaded to S3
- **Cache:** CloudFront TTL 1 hour, invalidation on deploy

---

## 5. CI/CD Pipeline (GitHub Actions)

### 5.1 Pipeline Stages

```
Push to main ──► Build ──► Test ──► Build Docker ──► Push ECR ──► Deploy Staging ──► Smoke Test ──► Deploy Prod
Push to PR    ──► Build ──► Test ──► Build Docker ──► (no push)
```

### 5.2 Trigger Events

| Event | Action |
|-------|--------|
| `push` to `main` | Full pipeline → staging → prod |
| `push` to `develop` | Full pipeline → dev environment |
| Pull request | Build + test only (no deploy) |
| Tag `v*` | Full pipeline + GitHub Release |

### 5.3 Build Matrix

| Component | Build Command | Test Command | Dockerfile |
|-----------|--------------|-------------|-----------|
| API | `uv sync` | `pytest -x --cov` | `Dockerfile.api` |
| Worker | `uv sync` | `pytest -x --cov` | `Dockerfile.worker` |
| Frontend | `npm ci && npm run build` | `npm test` | N/A (S3) |

### 5.4 Deployment Strategy

- **Staging:** Rolling update (0 downtime)
- **Production:** Blue-green via ECS service update with `CODEDeployment`:
  1. New task definition registered
  2. New tasks started (blue = old, green = new)
  3. ALB shifts traffic 10% → 50% → 100%
  4. Old tasks drained and stopped

### 5.5 Rollback

- Automatic rollback if health check fails post-deploy
- Manual rollback via: `aws ecs update-service --task-definition <previous-revision>`
- GitHub Actions caches last 5 task definitions for quick revert

---

## 6. Terraform Structure

```
terraform/
├── modules/
│   ├── ecs/              # ECS cluster, services, task definitions
│   ├── rds/              # PostgreSQL instance, subnet group
│   ├── redis/            # ElastiCache cluster
│   ├── vpc/              # VPC, subnets, NAT, routes
│   ├── alb/              # Application Load Balancer
│   ├── s3/               # Buckets (frontend, reports)
│   ├── ecr/              # Container registries
│   ├── cloudfront/       # CDN distribution
│   ├── iam/              # Roles, policies
│   └── secrets/          # Secrets Manager entries
├── environments/
│   ├── dev/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── terraform.tfvars
│   ├── staging/
│   └── prod/
└── backend.tf            # S3 state backend
```

**State management:**
- Remote state in S3 with DynamoDB locking
- State per environment: `s3://ci-terraform-state-{env}/terraform.tfstate`
- Encryption at rest (AES-256)

---

## 7. Monitoring & Alerting

### 7.1 Metrics (CloudWatch + Datadog)

| Metric | Threshold | Action |
|--------|-----------|--------|
| ECS CPU Utilization | > 80% for 5 min | Scale up + Slack alert |
| ECS Memory Utilization | > 85% for 5 min | Scale up + Slack alert |
| API Response Time P95 | > 2s for 5 min | Page on-call |
| API Error Rate (5xx) | > 1% for 3 min | Page on-call |
| RDS CPU Utilization | > 75% for 10 min | Alert + evaluate scale |
| RDS Connections | > 80% max | Alert |
| Redis Memory | > 80% max | Alert |
| Celery Queue Depth | > 1000 for 10 min | Alert + scale workers |
| Celery Task Failure Rate | > 5% in 15 min | Alert |

### 7.2 Log Aggregation

- **ECS logs:** CloudWatch Logs → Datadog (structured JSON)
- **ALB access logs:** S3 → Athena for ad-hoc queries
- **RDS slow query log:** CloudWatch → Datadog
- **Log retention:** 30 days (dev), 90 days (staging), 365 days (prod)

### 7.3 Alerting Channels

| Severity | Channel | Response Time |
|----------|---------|---------------|
| P1 (outage) | PagerDuty + Slack #incidents | 15 min |
| P2 (degraded) | Slack #alerts + email | 1 hour |
| P3 (warning) | Slack #monitoring | Next business day |

---

## 8. Security

- **Image scanning:** Trivy in CI pipeline; block deploy on CRITICAL/HIGH findings
- **Secrets:** Never in env vars from code; always from Secrets Manager or ECS task definition Secrets
- **Network:** Private subnets for ECS tasks; ALB in public subnets; RDS in private subnet
- **TLS:** ACM certificates on ALB; redirect HTTP → HTTPS
- **IAM:** Least-privilege roles per service; no shared credentials
- **Container:** Non-root user in Dockerfile; read-only root filesystem where possible

---

## 9. Local Development

```bash
# Start all services
docker compose up -d

# View logs
docker compose logs -f api worker

# Run tests
docker compose exec api pytest

# Seed database
docker compose exec api python scripts/seed_db.py
```

Local stack mirrors production:
- PostgreSQL via container (port 5432)
- Redis via container (port 6379)
- API with hot-reload (uvicorn --reload)
- Worker with debug logging

---

## 10. Cost Estimates (Monthly)

| Resource | Dev | Staging | Prod |
|----------|-----|---------|------|
| ECS Fargate (tasks) | $15 | $60 | $300-600 |
| RDS | $15 | $50 | $250 |
| ElastiCache Redis | $15 | $30 | $120 |
| S3 + CloudFront | $1 | $5 | $20-50 |
| ALB | $0 | $20 | $20-40 |
| ECR | $1 | $5 | $10 |
| CloudWatch/Datadog | $0 | $15 | $50 |
| **Total** | **~$47** | **~$185** | **~$800-1100** |

---

## 11. Deliverables Checklist

| Deliverable | Status | Location |
|-------------|--------|----------|
| DEVOPS_SETUP.md | ✅ Complete | This file |
| Dockerfile.api | ✅ Complete | `Dockerfile.api` |
| Dockerfile.worker | ✅ Complete | `Dockerfile.worker` |
| docker-compose.yml | ✅ Complete | `docker-compose.yml` |
| GitHub Actions CI workflow | ✅ Complete | `.github/workflows/ci.yml` |
| GitHub Actions Deploy workflow | ✅ Complete | `.github/workflows/deploy.yml` |
| Terraform — VPC module | ✅ Complete | `terraform/modules/vpc/main.tf` |
| Terraform — ECS module | ✅ Complete | `terraform/modules/ecs/main.tf` |
| Terraform — RDS module | ✅ Complete | `terraform/modules/rds/main.tf` |
| Terraform — Redis module | ✅ Complete | `terraform/modules/redis/main.tf` |
| Terraform — ALB module | ✅ Complete | `terraform/modules/alb/main.tf` |
| Terraform — ECR module | ✅ Complete | `terraform/modules/ecr/main.tf` |
| Terraform — IAM module | ✅ Complete | `terraform/modules/iam/main.tf` |
| Terraform — S3 module | ✅ Complete | `terraform/modules/s3/main.tf` |
| Terraform — Secrets module | ✅ Complete | `terraform/modules/secrets/main.tf` |
| Terraform — Backend (S3+DynamoDB) | ✅ Complete | `terraform/backend.tf` |
| Terraform — Dev environment | ✅ Complete | `terraform/environments/dev/` |
| Terraform — Staging environment | ✅ Complete | `terraform/environments/staging/` |
| Terraform — Prod environment | ✅ Complete | `terraform/environments/prod/` |

---

## Remaining

- [ ] CTO review and sign-off on infrastructure design
- [ ] Create AWS accounts for dev/staging/prod
- [ ] Set up GitHub Actions secrets (AWS credentials, ECR URL)
- [ ] First `terraform apply` for dev environment
- [ ] Wire up Datadog API key after account creation

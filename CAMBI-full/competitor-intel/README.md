# Competitor Intelligence SaaS Platform

An AI-powered SaaS platform for automated competitor intelligence gathering, analysis, and reporting.

## Architecture

- **Backend**: Python/FastAPI with async PostgreSQL
- **Frontend**: React 18 + TypeScript + Tailwind CSS
- **AI**: Claude API for intelligent analysis
- **Infrastructure**: Docker, Redis, Celery for background tasks

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node.js 18+

### 1. Clone and configure
```bash
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start services
```bash
docker-compose up -d
```

### 3. Run migrations
```bash
docker-compose exec api alembic upgrade head
```

### 4. Access
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Frontend**: http://localhost:3000

## Project Structure

```
competitor-intel/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/v1/         # API routes
│   │   ├── core/           # Config, security, database
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   │   ├── ai/         # Claude AI integration
│   │   │   └── scrapers/   # Data scrapers
│   │   └── tasks/          # Celery background tasks
│   ├── alembic/            # Database migrations
│   └── tests/              # Pytest tests
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── api/            # API client
│   │   ├── hooks/          # React hooks
│   │   └── types/          # TypeScript types
│   └── public/
├── docker-compose.yml      # Docker services
└── README.md
```

## API Endpoints

- `POST /api/v1/auth/login` - Authenticate user
- `POST /api/v1/auth/register` - Register new user
- `GET /api/v1/competitors` - List competitors
- `POST /api/v1/competitors` - Create competitor
- `GET /api/v1/competitors/{id}` - Get competitor
- `PATCH /api/v1/competitors/{id}` - Update competitor
- `DELETE /api/v1/competitors/{id}` - Delete competitor
- `GET /api/v1/reports` - List reports
- `POST /api/v1/reports` - Create report
- `GET /api/v1/reports/{id}` - Get report

## Development

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Tests
```bash
cd backend
pytest
```

## Environment Variables

See `.env.example` for all required configuration.

## License

Proprietary - Internal Use Only

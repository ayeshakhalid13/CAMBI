# Competitor Intelligence API

FastAPI scaffold with dependency injection pattern.

## Project Structure

```
competitor_intel_api/
├── app/
│   ├── main.py              # FastAPI app factory
│   ├── api/routes.py        # Route definitions
│   ├── core/config.py       # Settings via pydantic-settings
│   ├── deps/__init__.py     # DI providers (get_settings)
│   ├── models/schemas.py    # Pydantic response models
│   └── services/greeting.py # Example service with DI
├── tests/
│   └── test_api.py          # Smoke tests
└── requirements.txt
```

## DI Pattern

Services receive dependencies via FastAPI's `Depends()`:

```python
# Provider function
def get_greeting_service(settings: Settings = Depends(get_settings)) -> GreetingService:
    return GreetingService(prefix="Welcome" if not settings.debug else "Yo")

# Route uses it
@router.get("/greet/{name}")
async def greet(name: str, svc: GreetingService = Depends(get_greeting_service)):
    return {"message": svc.greet(name)}
```

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Test

```bash
pytest tests/ -v
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/hello` | Hello with app name from Settings |
| GET | `/greet/{name}` | Greet using GreetingService (DI) |

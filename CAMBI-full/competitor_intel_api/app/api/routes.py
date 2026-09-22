"""API routes."""
from fastapi import APIRouter, Depends

from app.deps import Settings, get_settings
from app.services.greeting import GreetingService, get_greeting_service

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/hello")
async def hello(settings: Settings = Depends(get_settings)):
    return {"message": f"Hello from {settings.app_name} v{settings.version}"}


@router.get("/greet/{name}")
async def greet(
    name: str,
    svc: GreetingService = Depends(get_greeting_service),
):
    return {"message": svc.greet(name)}

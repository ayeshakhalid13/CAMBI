"""Greeting service — demonstrates DI pattern."""
from fastapi import Depends

from app.deps import Settings, get_settings


class GreetingService:
    def __init__(self, prefix: str = "Hello") -> None:
        self.prefix = prefix

    def greet(self, name: str) -> str:
        return f"{self.prefix}, {name}!"


def get_greeting_service(settings: Settings = Depends(get_settings)) -> GreetingService:
    prefix = "Welcome" if not settings.debug else "Yo"
    return GreetingService(prefix=prefix)

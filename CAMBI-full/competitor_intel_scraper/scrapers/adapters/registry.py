"""
Adapter registry — maps domain patterns to adapter classes.
"""
from typing import Type
from scrapers.adapters.base import BaseAdapter


class AdapterRegistry:
    """Registry for adapter classes. Maps domain patterns to adapter implementations."""

    _adapters: dict[str, Type[BaseAdapter]] = {}

    @classmethod
    def register(cls, adapter_class: Type[BaseAdapter]) -> Type[BaseAdapter]:
        """Register an adapter class. Use as decorator."""
        cls._adapters[adapter_class.source_name] = adapter_class
        return adapter_class

    @classmethod
    def get(cls, source_name: str) -> Type[BaseAdapter] | None:
        return cls._adapters.get(source_name)

    @classmethod
    def get_for_domain(cls, domain: str) -> Type[BaseAdapter] | None:
        """Find the adapter that handles a given domain."""
        for adapter_cls in cls._adapters.values():
            if domain in adapter_cls.allowed_domains:
                return adapter_cls
        return None

    @classmethod
    def all(cls) -> dict[str, Type[BaseAdapter]]:
        return dict(cls._adapters)

    @classmethod
    def list_sources(cls) -> list[str]:
        return list(cls._adapters.keys())

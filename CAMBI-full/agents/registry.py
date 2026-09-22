"""
Agent registry: plugin-style discovery and registration.

Agents register themselves at import time via @AgentRegistry.register decorator,
or are registered manually. Pipelines are built from registry lookups.
"""

import logging
from typing import Any, Optional

from .base import BaseAgent
from .config import AgentConfig

logger = logging.getLogger(__name__)


class AgentRegistry:
    """Global registry for agent classes."""

    _agents: dict[str, type[BaseAgent]] = {}

    @classmethod
    def register(cls, name: Optional[str] = None):
        """Decorator to register an agent class."""
        def decorator(agent_cls: type[BaseAgent]):
            agent_name = name or agent_cls.name
            cls._agents[agent_name] = agent_cls
            logger.debug(f"Registered agent: {agent_name}")
            return agent_cls
        return decorator

    @classmethod
    def get(cls, name: str) -> Optional[type[BaseAgent]]:
        """Get an agent class by name."""
        return cls._agents.get(name)

    @classmethod
    def create(cls, name: str, config: Optional[AgentConfig] = None, **kwargs) -> BaseAgent:
        """Instantiate a registered agent by name."""
        agent_cls = cls._agents.get(name)
        if not agent_cls:
            raise KeyError(f"Agent '{name}' not registered. Available: {list(cls._agents.keys())}")
        return agent_cls(config=config, **kwargs)

    @classmethod
    def list_agents(cls) -> dict[str, str]:
        """List all registered agents with their descriptions."""
        return {name: a.description for name, a in cls._agents.items()}

    @classmethod
    def clear(cls):
        """Clear all registrations (for testing)."""
        cls._agents.clear()

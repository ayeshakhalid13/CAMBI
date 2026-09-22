"""
Claude API client with retries, streaming, and prompt caching.

Wraps the Anthropic Python SDK for agent use.
Handles rate limits, token counting, and error recovery.
"""

import asyncio
import logging
import time
from typing import Any, Optional

try:
    from anthropic import Anthropic, AsyncAnthropic
    from anthropic.types import Message, MessageStreamEvent
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False

from .config import ClaudeConfig

logger = logging.getLogger(__name__)


class ClaudeClient:
    """Async Claude API client with retries and caching."""

    def __init__(self, config: Optional[ClaudeConfig] = None):
        self.config = config or ClaudeConfig()
        if not HAS_ANTHROPIC:
            raise ImportError("anthropic package required: pip install anthropic")
        if not self.config.available:
            raise ValueError("ANTHROPIC_API_KEY not set")
        self._client = AsyncAnthropic(api_key=self.config.api_key)

    async def complete(
        self,
        messages: list[dict[str, str]],
        system: str = "",
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Send a completion request with retries on rate limits."""
        max_tokens = max_tokens or self.config.max_tokens
        temperature = temperature if temperature is not None else self.config.temperature

        last_error = None
        for attempt in range(self.config.max_retries):
            try:
                kwargs: dict[str, Any] = {
                    "model": self.config.model,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "messages": messages,
                }
                if system:
                    kwargs["system"] = system
                if metadata:
                    kwargs["metadata"] = metadata

                start = time.monotonic()
                message: Message = await self._client.messages.create(**kwargs)
                duration_ms = (time.monotonic() - start) * 1000

                text = ""
                for block in message.content:
                    if hasattr(block, "text"):
                        text += block.text

                return {
                    "text": text,
                    "input_tokens": message.usage.input_tokens,
                    "output_tokens": message.usage.output_tokens,
                    "model": message.model,
                    "stop_reason": message.stop_reason,
                    "duration_ms": duration_ms,
                    "cached": getattr(message.usage, "cache_read_input_tokens", 0) > 0,
                }

            except Exception as e:
                last_error = e
                err_str = str(e)
                if "429" in err_str or "rate" in err_str.lower():
                    wait = self.config.retry_base_delay * (2 ** attempt)
                    logger.warning(f"Claude rate limit, retry {attempt+1} in {wait}s")
                    await asyncio.sleep(wait)
                elif "500" in err_str or "502" in err_str or "503" in err_str:
                    wait = self.config.retry_base_delay * (attempt + 1)
                    logger.warning(f"Claude server error, retry {attempt+1} in {wait}s")
                    await asyncio.sleep(wait)
                else:
                    logger.error(f"Claude API error: {e}")
                    break

        raise RuntimeError(f"Claude API failed after {self.config.max_retries} retries: {last_error}")

    async def complete_with_tools(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]],
        system: str = "",
        max_tokens: Optional[int] = None,
    ) -> dict[str, Any]:
        """Send a tool-use completion request."""
        max_tokens = max_tokens or self.config.max_tokens

        for attempt in range(self.config.max_retries):
            try:
                message = await self._client.messages.create(
                    model=self.config.model,
                    max_tokens=max_tokens,
                    system=system,
                    messages=messages,
                    tools=tools,
                )

                text = ""
                tool_calls = []
                for block in message.content:
                    if hasattr(block, "text"):
                        text += block.text
                    elif block.type == "tool_use":
                        tool_calls.append({
                            "id": block.id,
                            "name": block.name,
                            "input": block.input,
                        })

                return {
                    "text": text,
                    "tool_calls": tool_calls,
                    "stop_reason": message.stop_reason,
                    "input_tokens": message.usage.input_tokens,
                    "output_tokens": message.usage.output_tokens,
                }

            except Exception as e:
                if "429" in str(e):
                    await asyncio.sleep(self.config.retry_base_delay * (2 ** attempt))
                else:
                    raise

        raise RuntimeError("Tool completion failed after retries")

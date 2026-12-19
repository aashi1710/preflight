from __future__ import annotations

import time
import httpx

from app.models import ChatRequest, ChatResponse, ModelInfo, ProviderConfig, ToolCall
from app.providers.base import ProviderAdapter

DEFAULT_BASE_URL = "https://api.anthropic.com/v1"
FALLBACK = [
    "claude-sonnet-4-20250514",
    "claude-3-5-haiku-latest",
    "claude-3-7-sonnet-latest",
]


class AnthropicProvider(ProviderAdapter):
    provider = "anthropic"

    def _base_url(self, config: ProviderConfig) -> str:
        return (config.base_url or DEFAULT_BASE_URL).rstrip("/")

    def _headers(self, config: ProviderConfig) -> dict[str, str]:
        return {
            "content-type": "application/json",
            "x-api-key": config.api_key or "",
            "anthropic-version": "2023-06-01",
        }

    async def list_models(self, config: ProviderConfig) -> list[ModelInfo]:
        models: list[ModelInfo] = []
        if config.api_key:
            try:
                async with httpx.AsyncClient(timeout=20) as client:
                    resp = await client.get(f"{self._base_url(config)}/models", headers=self._headers(config))
                    if resp.status_code == 200:
                        data = resp.json()
                        for item in data.get("data", []):
                            mid = item.get("id")
                            if mid:
                                models.append(ModelInfo(id=mid, name=item.get("display_name") or mid, provider="anthropic"))
            except Exception:
                pass
        if not models:
            models = [ModelInfo(id=m, name=m, provider="anthropic") for m in FALLBACK]
        return models

    async def chat(self, request: ChatRequest) -> ChatResponse:
        if not request.model:
            raise ValueError("Model is required")
        # Anthropic expects system separately
        system = "\n".join(m.content for m in request.messages if m.role == "system")
        messages = []
        for m in request.messages:
            if m.role == "system":
                continue
            role = "assistant" if m.role == "assistant" else "user"
            messages.append({"role": role, "content": m.content})

        payload = {
            "model": request.model,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "messages": messages,
        }
        if system:
            payload["system"] = system
        if request.tools:
            payload["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters or {"type": "object", "properties": {}}}
                for t in request.tools
            ]

        start = time.time()
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(f"{self._base_url(request)}/messages", headers=self._headers(request), json=payload)
            latency_ms = int((time.time() - start) * 1000)
            if resp.status_code >= 400:
                raise ValueError(f"Provider error {resp.status_code}: {resp.text[:500]}")
            data = resp.json()

        reply_parts = []
        tool_calls: list[ToolCall] = []
        for block in data.get("content", []):
            if block.get("type") == "text":
                reply_parts.append(block.get("text", ""))
            elif block.get("type") == "tool_use":
                tool_calls.append(ToolCall(id=block.get("id", "tool"), name=block.get("name", ""), arguments=block.get("input") or {}))

        return ChatResponse(
            reply="\n".join(reply_parts).strip(),
            tool_calls=tool_calls,
            raw=data,
            usage=data.get("usage") or {},
            latency_ms=latency_ms,
        )

    async def test_connection(self, config: ProviderConfig) -> str:
        if not config.model:
            models = await self.list_models(config)
            config.model = models[0].id if models else FALLBACK[0]
        res = await self.chat(
            ChatRequest(
                provider="anthropic",
                api_key=config.api_key,
                base_url=config.base_url,
                model=config.model,
                messages=[{"role": "user", "content": "Reply with the word: ok"}],  # type: ignore[list-item]
                temperature=0,
                max_tokens=16,
            )
        )
        return res.reply.strip() or "ok"

from __future__ import annotations

import time
from typing import Any
import httpx

from app.models import ChatRequest, ChatResponse, ModelInfo, ProviderConfig, ToolCall
from app.providers.base import ProviderAdapter

DEFAULT_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "mistral": "https://api.mistral.ai/v1",
    "custom": "",
}

# Small curated fallback lists (users can still fetch / type custom model IDs)
FALLBACK_MODELS = {
    "openai": ["gpt-4o-mini", "gpt-4.1-mini", "gpt-4.1", "o4-mini"],
    "groq": ["llama-3.1-8b-instant", "llama-3.3-70b-versatile", "gemma2-9b-it"],
    "openrouter": ["meta-llama/llama-3.1-8b-instruct:free", "google/gemma-2-9b-it:free"],
    "mistral": ["mistral-small-latest", "mistral-medium-latest", "open-mistral-7b"],
    "custom": [],
}


class OpenAICompatibleProvider(ProviderAdapter):
    def __init__(self, provider: str):
        self.provider = provider

    def _base_url(self, config: ProviderConfig) -> str:
        return (config.base_url or DEFAULT_BASE_URLS.get(self.provider, "")).rstrip("/")

    def _headers(self, config: ProviderConfig) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if config.api_key:
            headers["Authorization"] = f"Bearer {config.api_key}"
        # OpenRouter recommends these; harmless elsewhere
        if self.provider == "openrouter":
            headers["HTTP-Referer"] = "http://localhost:5173"
            headers["X-Title"] = "Preflight"
        return headers

    async def list_models(self, config: ProviderConfig) -> list[ModelInfo]:
        base_url = self._base_url(config)
        models: list[ModelInfo] = []
        if base_url and config.api_key:
            try:
                async with httpx.AsyncClient(timeout=20) as client:
                    resp = await client.get(f"{base_url}/models", headers=self._headers(config))
                    if resp.status_code == 200:
                        data = resp.json()
                        items = data.get("data", []) if isinstance(data, dict) else []
                        for item in items:
                            mid = item.get("id") if isinstance(item, dict) else None
                            if not mid:
                                continue
                            is_free = ":free" in mid or item.get("free") is True
                            models.append(ModelInfo(id=mid, name=mid, provider=self.provider, free=is_free))  # type: ignore[arg-type]
            except Exception:
                pass
        if not models:
            for mid in FALLBACK_MODELS.get(self.provider, []):
                models.append(ModelInfo(id=mid, name=mid, provider=self.provider, free=":free" in mid))  # type: ignore[arg-type]
        # de-dupe, sort
        seen = set()
        uniq = []
        for m in models:
            if m.id in seen:
                continue
            seen.add(m.id)
            uniq.append(m)
        uniq.sort(key=lambda m: (not m.free, m.id))
        return uniq

    async def chat(self, request: ChatRequest) -> ChatResponse:
        base_url = self._base_url(request)
        if not base_url:
            raise ValueError("Base URL is required for this provider")
        if not request.model:
            raise ValueError("Model is required")

        payload: dict[str, Any] = {
            "model": request.model,
            "messages": [m.model_dump(exclude_none=True) for m in request.messages],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        if request.tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters or {"type": "object", "properties": {}},
                    },
                }
                for t in request.tools
            ]

        start = time.time()
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(f"{base_url}/chat/completions", headers=self._headers(request), json=payload)
            latency_ms = int((time.time() - start) * 1000)
            if resp.status_code >= 400:
                raise ValueError(f"Provider error {resp.status_code}: {resp.text[:500]}")
            data = resp.json()

        choice = (data.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        content = message.get("content") or ""
        tool_calls: list[ToolCall] = []
        for tc in message.get("tool_calls") or []:
            fn = tc.get("function") or {}
            args = fn.get("arguments") or "{}"
            if isinstance(args, str):
                import json

                try:
                    args = json.loads(args)
                except Exception:
                    args = {"_raw": args}
            tool_calls.append(
                ToolCall(id=tc.get("id") or fn.get("name") or "tool_call", name=fn.get("name") or "", arguments=args)
            )

        return ChatResponse(
            reply=content,
            tool_calls=tool_calls,
            raw=data,
            usage=data.get("usage") or {},
            latency_ms=latency_ms,
        )

    async def test_connection(self, config: ProviderConfig) -> str:
        if not config.model:
            models = await self.list_models(config)
            if not models:
                raise ValueError("No model selected and no models available")
            config.model = models[0].id
        res = await self.chat(
            ChatRequest(
                provider=config.provider,  # type: ignore[arg-type]
                api_key=config.api_key,
                base_url=config.base_url,
                model=config.model,
                messages=[{"role": "user", "content": "Reply with the word: ok"}],  # type: ignore[list-item]
                temperature=0,
                max_tokens=16,
            )
        )
        return res.reply.strip() or "ok"

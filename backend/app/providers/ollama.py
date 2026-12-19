from __future__ import annotations

import time
import httpx

from app.models import ChatRequest, ChatResponse, ModelInfo, ProviderConfig, ToolCall
from app.providers.base import ProviderAdapter

DEFAULT_BASE_URL = "http://localhost:11434"


class OllamaProvider(ProviderAdapter):
    provider = "ollama"

    def _base_url(self, config: ProviderConfig) -> str:
        return (config.base_url or DEFAULT_BASE_URL).rstrip("/")

    async def list_models(self, config: ProviderConfig) -> list[ModelInfo]:
        models: list[ModelInfo] = []
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(f"{self._base_url(config)}/api/tags")
                if resp.status_code == 200:
                    data = resp.json()
                    for item in data.get("models", []):
                        name = item.get("name") or item.get("model")
                        if name:
                            models.append(ModelInfo(id=name, name=name, provider="ollama", free=True))
        except Exception:
            pass
        return models

    async def chat(self, request: ChatRequest) -> ChatResponse:
        if not request.model:
            raise ValueError("Model is required")
        payload = {
            "model": request.model,
            "messages": [m.model_dump(exclude_none=True) for m in request.messages],
            "stream": False,
            "options": {"temperature": request.temperature, "num_predict": request.max_tokens},
        }
        # Ollama tool calling support varies by model; pass tools when present
        if request.tools:
            payload["tools"] = [
                {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters or {"type": "object", "properties": {}}}}
                for t in request.tools
            ]

        start = time.time()
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(f"{self._base_url(request)}/api/chat", json=payload)
            latency_ms = int((time.time() - start) * 1000)
            if resp.status_code >= 400:
                raise ValueError(f"Provider error {resp.status_code}: {resp.text[:500]}")
            data = resp.json()

        message = data.get("message") or {}
        tool_calls: list[ToolCall] = []
        for tc in message.get("tool_calls") or []:
            fn = tc.get("function") or {}
            tool_calls.append(ToolCall(id=fn.get("name") or "tool", name=fn.get("name") or "", arguments=fn.get("arguments") or {}))
        return ChatResponse(
            reply=message.get("content") or "",
            tool_calls=tool_calls,
            raw=data,
            usage={"eval_count": data.get("eval_count"), "prompt_eval_count": data.get("prompt_eval_count")},
            latency_ms=latency_ms,
        )

    async def test_connection(self, config: ProviderConfig) -> str:
        if not config.model:
            models = await self.list_models(config)
            if not models:
                raise ValueError("No local Ollama models found. Run `ollama pull llama3.1:8b` first.")
            config.model = models[0].id
        res = await self.chat(
            ChatRequest(
                provider="ollama",
                api_key=None,
                base_url=config.base_url,
                model=config.model,
                messages=[{"role": "user", "content": "Reply with the word: ok"}],  # type: ignore[list-item]
                temperature=0,
                max_tokens=16,
            )
        )
        return res.reply.strip() or "ok"

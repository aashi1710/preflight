from __future__ import annotations

import time
import httpx

from app.models import ChatRequest, ChatResponse, ModelInfo, ProviderConfig, ToolCall
from app.providers.base import ProviderAdapter

DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
FALLBACK = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"]


class GeminiProvider(ProviderAdapter):
    provider = "gemini"

    def _base_url(self, config: ProviderConfig) -> str:
        return (config.base_url or DEFAULT_BASE_URL).rstrip("/")

    async def list_models(self, config: ProviderConfig) -> list[ModelInfo]:
        models: list[ModelInfo] = []
        if config.api_key:
            try:
                async with httpx.AsyncClient(timeout=20) as client:
                    resp = await client.get(f"{self._base_url(config)}/models", params={"key": config.api_key})
                    if resp.status_code == 200:
                        data = resp.json()
                        for item in data.get("models", []):
                            name = item.get("name", "")  # e.g. models/gemini-1.5-flash
                            mid = name.replace("models/", "")
                            methods = item.get("supportedGenerationMethods", [])
                            if mid and ("generateContent" in methods or not methods):
                                models.append(ModelInfo(id=mid, name=item.get("displayName") or mid, provider="gemini"))
            except Exception:
                pass
        if not models:
            models = [ModelInfo(id=m, name=m, provider="gemini") for m in FALLBACK]
        return models

    async def chat(self, request: ChatRequest) -> ChatResponse:
        if not request.model:
            raise ValueError("Model is required")
        if not request.api_key:
            raise ValueError("API key is required for Gemini")

        system = "\n".join(m.content for m in request.messages if m.role == "system")
        contents = []
        for m in request.messages:
            if m.role == "system":
                continue
            role = "model" if m.role == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m.content}]})

        payload: dict = {
            "contents": contents,
            "generationConfig": {"temperature": request.temperature, "maxOutputTokens": request.max_tokens},
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}

        url = f"{self._base_url(request)}/models/{request.model}:generateContent"
        start = time.time()
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, params={"key": request.api_key}, json=payload)
            latency_ms = int((time.time() - start) * 1000)
            if resp.status_code >= 400:
                raise ValueError(f"Provider error {resp.status_code}: {resp.text[:500]}")
            data = resp.json()

        reply_parts = []
        for cand in data.get("candidates", []):
            for part in (cand.get("content") or {}).get("parts", []):
                if "text" in part:
                    reply_parts.append(part["text"])
        usage = data.get("usageMetadata") or {}
        return ChatResponse(
            reply="\n".join(reply_parts).strip(),
            tool_calls=[],
            raw=data,
            usage=usage,
            latency_ms=latency_ms,
        )

    async def test_connection(self, config: ProviderConfig) -> str:
        if not config.model:
            models = await self.list_models(config)
            config.model = models[0].id if models else FALLBACK[0]
        res = await self.chat(
            ChatRequest(
                provider="gemini",
                api_key=config.api_key,
                base_url=config.base_url,
                model=config.model,
                messages=[{"role": "user", "content": "Reply with the word: ok"}],  # type: ignore[list-item]
                temperature=0,
                max_tokens=16,
            )
        )
        return res.reply.strip() or "ok"

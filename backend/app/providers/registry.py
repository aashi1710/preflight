from __future__ import annotations

from app.models import ProviderType
from app.providers.base import ProviderAdapter
from app.providers.openai_compat import OpenAICompatibleProvider
from app.providers.anthropic import AnthropicProvider
from app.providers.gemini import GeminiProvider
from app.providers.ollama import OllamaProvider


def get_provider(provider: ProviderType) -> ProviderAdapter:
    if provider in ("openai", "groq", "openrouter", "mistral", "custom"):
        return OpenAICompatibleProvider(provider)
    if provider == "anthropic":
        return AnthropicProvider()
    if provider == "gemini":
        return GeminiProvider()
    if provider == "ollama":
        return OllamaProvider()
    raise ValueError(f"Unsupported provider: {provider}")


PROVIDER_META = [
    {"id": "openai", "name": "OpenAI", "needsKey": True, "defaultBaseUrl": "https://api.openai.com/v1"},
    {"id": "anthropic", "name": "Anthropic", "needsKey": True, "defaultBaseUrl": "https://api.anthropic.com/v1"},
    {"id": "gemini", "name": "Google Gemini", "needsKey": True, "defaultBaseUrl": "https://generativelanguage.googleapis.com/v1beta"},
    {"id": "groq", "name": "Groq", "needsKey": True, "defaultBaseUrl": "https://api.groq.com/openai/v1"},
    {"id": "openrouter", "name": "OpenRouter", "needsKey": True, "defaultBaseUrl": "https://openrouter.ai/api/v1"},
    {"id": "mistral", "name": "Mistral", "needsKey": True, "defaultBaseUrl": "https://api.mistral.ai/v1"},
    {"id": "ollama", "name": "Ollama (Local)", "needsKey": False, "defaultBaseUrl": "http://localhost:11434"},
    {"id": "custom", "name": "Custom (OpenAI-compatible)", "needsKey": True, "defaultBaseUrl": ""},
]

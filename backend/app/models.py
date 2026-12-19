from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


ProviderType = Literal[
    "openai",
    "anthropic",
    "gemini",
    "groq",
    "openrouter",
    "mistral",
    "ollama",
    "custom",
]


class ProviderConfig(BaseModel):
    provider: ProviderType
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: Optional[str] = None


class ModelInfo(BaseModel):
    id: str
    name: str
    provider: ProviderType
    free: bool = False


class ModelsRequest(ProviderConfig):
    pass


class ModelsResponse(BaseModel):
    models: list[ModelInfo]


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    name: Optional[str] = None
    tool_call_id: Optional[str] = None


class TestConnectionRequest(ProviderConfig):
    prompt: str = "Reply with the word: ok"


class TestConnectionResponse(BaseModel):
    ok: bool
    provider: ProviderType
    model: Optional[str] = None
    reply: str = ""
    latency_ms: int = 0
    error: Optional[str] = None


class ToolDef(BaseModel):
    name: str
    description: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)


class ChatRequest(ProviderConfig):
    messages: list[ChatMessage]
    tools: list[ToolDef] = Field(default_factory=list)
    temperature: float = 0.2
    max_tokens: int = 1024


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    reply: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict)
    usage: dict[str, Any] = Field(default_factory=dict)
    latency_ms: int = 0

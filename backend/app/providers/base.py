from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from app.models import ChatRequest, ChatResponse, ModelInfo, ProviderConfig


class ProviderAdapter(ABC):
    provider: str

    @abstractmethod
    async def list_models(self, config: ProviderConfig) -> list[ModelInfo]:
        raise NotImplementedError

    @abstractmethod
    async def chat(self, request: ChatRequest) -> ChatResponse:
        raise NotImplementedError

    @abstractmethod
    async def test_connection(self, config: ProviderConfig) -> str:
        raise NotImplementedError

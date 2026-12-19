from __future__ import annotations

import time
from fastapi import APIRouter, HTTPException

from app.models import ChatRequest, ChatResponse
from app.providers.registry import get_provider

router = APIRouter(prefix="/api/play", tags=["play"])


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    try:
        provider = get_provider(req.provider)
        return await provider.chat(req)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

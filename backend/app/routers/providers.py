from __future__ import annotations

import time
from fastapi import APIRouter, HTTPException

from app.models import ModelsRequest, ModelsResponse, TestConnectionRequest, TestConnectionResponse
from app.providers.registry import get_provider, PROVIDER_META

router = APIRouter(prefix="/api/providers", tags=["providers"])


@router.get("")
def list_providers():
    return {"providers": PROVIDER_META}


@router.post("/models", response_model=ModelsResponse)
async def list_models(req: ModelsRequest):
    try:
        provider = get_provider(req.provider)
        models = await provider.list_models(req)
        return ModelsResponse(models=models)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/test", response_model=TestConnectionResponse)
async def test_connection(req: TestConnectionRequest):
    start = time.time()
    try:
        provider = get_provider(req.provider)
        reply = await provider.test_connection(req)
        return TestConnectionResponse(
            ok=True,
            provider=req.provider,
            model=req.model,
            reply=reply,
            latency_ms=int((time.time() - start) * 1000),
        )
    except Exception as e:
        return TestConnectionResponse(
            ok=False,
            provider=req.provider,
            model=req.model,
            reply="",
            latency_ms=int((time.time() - start) * 1000),
            error=str(e),
        )

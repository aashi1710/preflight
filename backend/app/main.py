from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.providers import router as providers_router
from app.routers.play import router as play_router

app = FastAPI(title="Preflight API", version="0.1.0", description="Build, play, test, and safety-check LLM agents before you ship.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(providers_router)
app.include_router(play_router)


@app.get("/api/health")
def health():
    return {"status": "ok", "name": "preflight"}

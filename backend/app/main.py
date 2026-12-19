from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.routers.providers import router as providers_router
from app.routers.play import router as play_router

app = FastAPI(title="Preflight API", version="0.1.0", description="Build, play, test, and safety-check LLM agents before you ship.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(providers_router)
app.include_router(play_router)


@app.get("/api/health")
def health():
    return {"status": "ok", "name": "preflight"}


# Serve built frontend (for Docker/HF Spaces single-service deploy)
_CANDIDATES = [
    Path(__file__).resolve().parents[1] / "static",   # backend/static
    Path(__file__).resolve().parents[2] / "frontend" / "dist",  # frontend/dist
    Path("/app/static"),
]
FRONTEND_DIST = next((p for p in _CANDIDATES if p.exists() and (p / "index.html").exists()), None)
if FRONTEND_DIST:
    assets = FRONTEND_DIST / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api"):
            return {"detail": "Not found"}
        file_path = FRONTEND_DIST / full_path
        if full_path and file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(FRONTEND_DIST / "index.html")

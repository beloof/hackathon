import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import logging

from src.api.routes import memories, viewport, diary, admin
from src.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Memory Constellations API",
    description="Vector search backend for memory visualization",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_memories_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "memories")
app.mount("/files", StaticFiles(directory=_memories_dir), name="files")

app.include_router(memories.router, prefix="/api/memories", tags=["memories"])
app.include_router(viewport.router, prefix="/api/viewport", tags=["viewport"])
app.include_router(diary.router, prefix="/api/diary", tags=["diary"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])

@app.get("/")
async def root():
    return {
        "service": "Memory Constellations Backend",
        "status": "operational",
        "qdrant": f"connected to {settings.qdrant_host}:{settings.qdrant_port}"
    }

@app.get("/health")
async def health():
    try:
        from src.database.qdrant_manager import qdrant_manager
        qdrant_manager.client.get_collections()
        return {"status": "healthy", "qdrant": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )

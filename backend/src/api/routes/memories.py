import os
import random
import time
from fastapi import APIRouter, HTTPException, UploadFile, File
from src.database.qdrant_manager import qdrant_manager
from src.services.embedding_service import embedding_service

router = APIRouter()

_MEMORIES_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "memories")
)
_UMAP_MODEL_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "umap_model.pkl")
)


def _project(vector: list) -> tuple[float, float]:
    """Project a new vector using the saved UMAP model. Falls back to nearest-neighbor."""
    if not os.path.exists(_UMAP_MODEL_PATH):
        return None, None
    try:
        import joblib
        m = joblib.load(_UMAP_MODEL_PATH)
        reducer, lo, hi, spread = m["reducer"], m["lo"], m["hi"], m["spread"]
        if reducer is None:
            return None, None
        raw = reducer.transform([vector])[0]
        coords = []
        for i in range(2):
            if hi[i] != lo[i]:
                c = (raw[i] - lo[i]) / (hi[i] - lo[i]) * 2 * spread - spread
                c = max(-spread, min(spread, c))
            else:
                c = 0.0
            coords.append(c)
        return coords[0], coords[1]
    except Exception as e:
        print(f"[upload] UMAP transform failed: {e}")
        return None, None

_TEXT_EXTS  = {".txt", ".md"}
_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
_AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".m4a"}
_ALLOWED    = _TEXT_EXTS | _IMAGE_EXTS | _AUDIO_EXTS

_MEMORY_TYPE = {
    ".txt": "text",  ".md": "text",
    ".jpg": "photo", ".jpeg": "photo", ".png": "photo", ".webp": "photo",
    ".mp3": "audio", ".wav": "audio", ".ogg": "audio", ".m4a": "audio",
}

_uploads_since_refit = 0
_last_refit_time = 0.0
_REFIT_COOLDOWN = 60.0
_REFIT_THRESHOLD = 0.10


@router.post("/upload")
async def upload_memory(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in _ALLOWED:
        raise HTTPException(400, f"Unsupported file type: {ext}")

    save_path = os.path.join(_MEMORIES_DIR, file.filename)
    contents = await file.read()
    with open(save_path, "wb") as f:
        f.write(contents)

    full_text = ""
    if ext in _TEXT_EXTS:
        full_text = contents.decode("utf-8", errors="ignore").strip()[:2000]
        vector = embedding_service.embed_text(full_text or " ")
    elif ext in _IMAGE_EXTS:
        vector = embedding_service.embed_image(save_path)
    else:
        vector = embedding_service.embed_audio(save_path)

    neighbors = qdrant_manager.search_similar_memories(vector, limit=3, score_threshold=0.0)
    if neighbors:
        total_sim = sum(n["score"] for n in neighbors)
        x = sum(n["score"] * float(n.get("x_coord", 0)) for n in neighbors) / total_sim
        y = sum(n["score"] * float(n.get("y_coord", 0)) for n in neighbors) / total_sim
        x += random.uniform(-2, 2)
        y += random.uniform(-2, 2)
    else:
        x, y = random.uniform(-40, 40), random.uniform(-40, 40)

    payload = {
        "title": file.filename,
        "full_text": full_text,
        "file_path": save_path,
        "timestamp": int(time.time()),
        "x_coord": x,
        "y_coord": y,
        "memory_type": _MEMORY_TYPE.get(ext, "text"),
        "cluster_id": -1,
        "connections": [],
        "intensity": 0.3,
        "emotion": "wonder",
    }
    new_id = qdrant_manager.insert_memory(vector=vector, payload=payload)

    global _uploads_since_refit, _last_refit_time
    _uploads_since_refit += 1
    total = qdrant_manager.count_memories()
    should_refit = (
        total > 0
        and _uploads_since_refit / total > _REFIT_THRESHOLD
        and time.time() - _last_refit_time > _REFIT_COOLDOWN
    )
    if should_refit:
        _uploads_since_refit = 0
        _last_refit_time = time.time()

    return {"id": new_id, "x": x, "y": y, "should_refit": should_refit}


@router.get("/{memory_id}")
async def get_memory(memory_id: str):
    memory = qdrant_manager.get_memory_by_id(memory_id)
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    file_path = memory.get("file_path", "")
    filename = os.path.basename(file_path) if file_path else None
    return {
        "id": memory["id"],
        "title": memory.get("title", ""),
        "memory_type": memory.get("memory_type", "text"),
        "full_text": memory.get("full_text", ""),
        "emotion": memory.get("emotion", ""),
        "timestamp": memory.get("timestamp"),
        "file_url": f"/files/{filename}" if filename else None,
    }

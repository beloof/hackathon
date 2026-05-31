from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from src.services.embedding_service import embedding_service
from src.database.qdrant_manager import qdrant_manager
from src.utils.geometry import SpatialIndex
import os
import time

router = APIRouter()

_UMAP_MODEL_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "umap_model.pkl")
)

def _project(vector: list) -> tuple[float, float]:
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
        print(f"[diary/search] UMAP transform failed: {e}")
        return None, None

class DiaryEntry(BaseModel):
    text: str
    photo_url: Optional[str] = None
    audio_url: Optional[str] = None

class InjectedMedia(BaseModel):
    memory_id: str
    title: str
    similarity_score: float
    media_url: Optional[str]
    memory_type: str

@router.post("/inject")
async def inject_similar_memories(entry: DiaryEntry):
    if not entry.text:
        raise HTTPException(status_code=400, detail="Text is required")
    vector = embedding_service.embed_text(entry.text)
    similar_memories = qdrant_manager.search_similar_memories(
        vector=vector,
        limit=5,
        score_threshold=0.6
    )
    position = SpatialIndex.random_position_in_square(radius=15)

    # find nearby stars by 2D proximity then filter by similarity
    nearby = qdrant_manager.get_memories_in_bbox(
        x_min=position[0] - 20, x_max=position[0] + 20,
        y_min=position[1] - 20, y_max=position[1] + 20,
        limit=10,
    )
    similar_nearby = qdrant_manager.search_similar_memories(
        vector=vector, limit=5, score_threshold=0.60
    )
    similar_ids = {s["id"] for s in similar_nearby}
    connections = [s["id"] for s in nearby if s["id"] in similar_ids][:3]

    new_memory_payload = {
        "title": entry.text[:50] + "..." if len(entry.text) > 50 else entry.text,
        "full_text": entry.text,
        "timestamp": int(time.time()),
        "x_coord": position[0],
        "y_coord": position[1],
        "memory_type": "diary_entry",
        "cluster_id": -1,
        "connections": connections,
        "intensity": round(0.3 + len(connections) * 0.2, 3),
        "has_photo": bool(entry.photo_url),
        "has_audio": bool(entry.audio_url),
    }
    if entry.photo_url:
        new_memory_payload["photo_url"] = entry.photo_url
    if entry.audio_url:
        new_memory_payload["audio_url"] = entry.audio_url
    new_memory_id = qdrant_manager.insert_memory(
        vector=vector,
        payload=new_memory_payload,
    )
    injected = []
    for mem in similar_memories:
        injected.append(InjectedMedia(
            memory_id=mem["id"],
            title=mem.get("title", "Memory"),
            similarity_score=mem["score"],
            media_url=mem.get("photo_url") or mem.get("audio_url"),
            memory_type=mem.get("memory_type", "text")
        ))
    return {
        "new_memory_id": new_memory_id,
        "new_memory_position": position,
        "injected_media": injected,
        "message": f"Found {len(injected)} related memories to inject"
    }


class SearchRequest(BaseModel):
    text: str


@router.post("/search")
async def search_related_memories(req: SearchRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text is required")

    vector = embedding_service.embed_text(req.text)
    x, y = _project(vector)

    results = qdrant_manager.search_similar_memories(
        vector=vector,
        limit=5,
        score_threshold=0.2,
    )

    matches = []
    for mem in results:
        file_path = mem.get("file_path", "")
        filename = os.path.basename(file_path) if file_path else None
        matches.append({
            "id": mem["id"],
            "memory_type": mem.get("memory_type", "text"),
            "filename": filename,
            "content": (mem.get("full_text") or "")[:120],
            "similarity": mem["score"],
            "x": mem.get("x_coord"),
            "y": mem.get("y_coord"),
        })

    return {
        "position": {"x": x, "y": y},
        "matches": matches,
    }

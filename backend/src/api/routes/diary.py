from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from src.services.embedding_service import embedding_service
from src.database.qdrant_manager import qdrant_manager
from src.utils.geometry import SpatialIndex
import time

router = APIRouter()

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

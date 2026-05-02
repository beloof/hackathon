from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from src.services.embedding_service import embedding_service
from src.database.qdrant_client import qdrant_manager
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
    position = SpatialIndex.random_position_in_cube(radius=15)
    new_memory_payload = {
        "title": entry.text[:50] + "..." if len(entry.text) > 50 else entry.text,
        "full_text": entry.text,
        "timestamp": int(time.time()),
        "x_coord": position[0],
        "y_coord": position[1],
        "z_coord": position[2],
        "memory_type": "diary_entry",
        "color": "#FFA500",
        "has_photo": bool(entry.photo_url),
        "has_audio": bool(entry.audio_url)
    }
    if entry.photo_url:
        new_memory_payload["photo_url"] = entry.photo_url
    if entry.audio_url:
        new_memory_payload["audio_url"] = entry.audio_url
    new_memory_id = qdrant_manager.insert_memory(
        vector=vector,
        payload=new_memory_payload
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

import os
from fastapi import APIRouter, HTTPException
from src.database.qdrant_manager import qdrant_manager

router = APIRouter()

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

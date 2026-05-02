from fastapi import APIRouter, HTTPException
from src.database.qdrant_client import qdrant_manager

router = APIRouter()

@router.get("/{memory_id}")
async def get_memory(memory_id: str):
    memory = qdrant_manager.get_memory_by_id(memory_id)
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    return memory

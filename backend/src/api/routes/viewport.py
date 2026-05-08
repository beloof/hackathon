from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.database.qdrant_manager import qdrant_manager

router = APIRouter()

class ViewBounds(BaseModel):
    x_min: float
    x_max: float
    y_min: float
    y_max: float

@router.post("/visible-stars")
async def get_visible_stars(bounds: ViewBounds):
    stars = qdrant_manager.get_memories_in_bbox(
        x_min=bounds.x_min,
        x_max=bounds.x_max,
        y_min=bounds.y_min,
        y_max=bounds.y_max,
        limit=10000,
    )
    return {
        "stars": stars,
        "count": len(stars),
    }

@router.post("/nearby-stars")
async def get_nearby_stars(star_id: str, radius: float = 5.0, limit: int = 20):
    target_star = qdrant_manager.get_memory_by_id(star_id)
    if not target_star:
        raise HTTPException(status_code=404, detail="Star not found")
    x = target_star.get("x_coord")
    y = target_star.get("y_coord")
    nearby = qdrant_manager.get_memories_in_bbox(
        x_min=x - radius,
        x_max=x + radius,
        y_min=y - radius,
        y_max=y + radius,
        limit=limit
    )
    return {"nearby_stars": nearby}

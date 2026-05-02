from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from src.database.qdrant_client import qdrant_manager

router = APIRouter()

class ViewBounds(BaseModel):
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    z_min: float = -50
    z_max: float = 50
    zoom_level: int = 3
    limit: Optional[int] = None

@router.post("/visible-stars")
async def get_visible_stars(bounds: ViewBounds):
    if bounds.zoom_level <= 2:
        limit = 150
    elif bounds.zoom_level <= 4:
        limit = 500
    else:
        limit = 2000
    if bounds.limit:
        limit = min(bounds.limit, limit)
    stars = qdrant_manager.get_memories_in_bbox(
        x_min=bounds.x_min,
        x_max=bounds.x_max,
        y_min=bounds.y_min,
        y_max=bounds.y_max,
        z_min=bounds.z_min,
        z_max=bounds.z_max,
        limit=limit
    )
    for star in stars:
        star["intensity"] = 0.5 + (hash(star["id"]) % 100) / 200
    return {
        "stars": stars,
        "bounds": bounds.dict(),
        "count": len(stars),
        "zoom_level": bounds.zoom_level
    }

@router.post("/nearby-stars")
async def get_nearby_stars(star_id: str, radius: float = 5.0, limit: int = 20):
    target_star = qdrant_manager.get_memory_by_id(star_id)
    if not target_star:
        raise HTTPException(status_code=404, detail="Star not found")
    x = target_star.get("x_coord")
    y = target_star.get("y_coord")
    z = target_star.get("z_coord")
    nearby = qdrant_manager.get_memories_in_bbox(
        x_min=x - radius,
        x_max=x + radius,
        y_min=y - radius,
        y_max=y + radius,
        z_min=z - radius,
        z_max=z + radius,
        limit=limit
    )
    return {"nearby_stars": nearby}

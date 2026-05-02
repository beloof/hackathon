from pydantic import BaseModel
from typing import Optional

class MemoryPayload(BaseModel):
    id: str
    title: str
    full_text: Optional[str] = None
    timestamp: Optional[int] = None
    x_coord: float
    y_coord: float
    z_coord: float
    file_path: Optional[str] = None
    memory_type: Optional[str] = "text"
    emotion: Optional[str] = None

from typing import Tuple
from src.utils.geometry import SpatialIndex as GeometrySpatialIndex

class SpatialIndexService:
    @staticmethod
    def random_position_in_cube(center_x: float = 0, center_y: float = 0, center_z: float = 0, radius: float = 10) -> Tuple[float, float, float]:
        return GeometrySpatialIndex.random_position_in_cube(center_x, center_y, center_z, radius)

    @staticmethod
    def position_from_timestamp(timestamp: int, time_scale: float = 0.01) -> Tuple[float, float, float]:
        return GeometrySpatialIndex.position_from_timestamp(timestamp, time_scale)

spatial_index_service = SpatialIndexService()

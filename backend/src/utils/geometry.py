import math
import random
from typing import Tuple

class SpatialIndex:
    @staticmethod
    def random_position_in_square(
        center_x: float = 0,
        center_y: float = 0,
        radius: float = 10
    ) -> Tuple[float, float]:
        x = random.uniform(center_x - radius, center_x + radius)
        y = random.uniform(center_y - radius, center_y + radius)
        return (x, y)

    @staticmethod
    def position_from_timestamp(
        timestamp: int,
        time_scale: float = 0.001,
        max_radius: float = 50
    ) -> Tuple[float, float]:
        t = timestamp * time_scale

        angle = t
        radius = min(t, max_radius)

        x = radius * math.cos(angle)
        y = radius * math.sin(angle)

        return (x, y)

    @staticmethod
    def gaussian_noise_intensity(base_intensity: float, seed: int = None) -> float:
        if seed is not None:
            random.seed(seed)
        noise = random.gauss(0, 0.15)
        return max(0.3, min(1.0, base_intensity + noise))

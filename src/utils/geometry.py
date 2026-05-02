import math
import random
from typing import Tuple

class SpatialIndex:
    @staticmethod
    def random_position_in_cube(
        center_x: float = 0,
        center_y: float = 0,
        center_z: float = 0,
        radius: float = 10
    ) -> Tuple[float, float, float]:
        theta = random.uniform(0, 2 * math.pi)
        phi = math.acos(2 * random.uniform(0, 1) - 1)
        r = radius * math.cbrt(random.uniform(0, 1))
        x = center_x + r * math.sin(phi) * math.cos(theta)
        y = center_y + r * math.sin(phi) * math.sin(theta)
        z = center_z + r * math.cos(phi)
        return (x, y, z)

    @staticmethod
    def position_from_timestamp(timestamp: int, time_scale: float = 0.01) -> Tuple[float, float, float]:
        angle = timestamp * 0.001
        radius = timestamp * time_scale
        x = math.cos(angle) * radius
        y = math.sin(angle) * radius
        z = math.sin(angle * 2) * (radius / 2)
        return (x, y, z)

    @staticmethod
    def gaussian_noise_intensity(base_intensity: float, seed: int = None) -> float:
        if seed is not None:
            random.seed(seed)
        noise = random.gauss(0, 0.15)
        return max(0.3, min(1.0, base_intensity + noise))

import numpy as np
from typing import Optional, Tuple
from config.settings import VIRTUAL_SCREEN_Z, DEFAULT_CAMERA_Z

class RayProjector:
    def __init__(self, screen_width: int, screen_height: int):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self._last_valid = None

    def project(self, landmarks: np.ndarray) -> Optional[Tuple[float, float]]:
        # Multi-finger averaging
        v_index = landmarks[8] - landmarks[5]
        v_middle = landmarks[12] - landmarks[9]
        direction = (v_index + v_middle) / 2

        magnitude = np.linalg.norm(direction)
        if magnitude < 1e-6:
            return None
        
        direction_norm = direction / magnitude

        if abs(direction_norm[2]) < 1e-6:
            return self._last_valid

        t = (VIRTUAL_SCREEN_Z - DEFAULT_CAMERA_Z) / direction_norm[2]
        if t < 0:
            return self._last_valid

        projected_x = direction_norm[0] * t
        projected_y = direction_norm[1] * t

        screen_x = (projected_x + 0.5) * self.screen_width
        screen_y = (projected_y + 0.5) * self.screen_height

        screen_x = np.clip(screen_x, 0, self.screen_width)
        screen_y = np.clip(screen_y, 0, self.screen_height)

        self._last_valid = (screen_x, screen_y)
        return self._last_valid

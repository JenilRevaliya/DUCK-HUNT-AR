import cv2
import numpy as np
from typing import Tuple
from config.settings import (
    EMA_ALPHA, EMA_ALPHA_EDGE, KALMAN_PROCESS_NOISE, KALMAN_MEASUREMENT_NOISE,
    VELOCITY_GATE_THRESHOLD, STABILITY_BUFFER_FRAMES, STABILITY_RADIUS
)


class AimFilter:
    def __init__(self):
        self._ema_prev = None
        self._prev_pos = None
        self._buffer = []
        self._last_stable = None
        self._alpha = EMA_ALPHA
        self._init_kalman()

    def _init_kalman(self):
        self.kf = cv2.KalmanFilter(4, 2)
        self.kf.transitionMatrix = np.array([
            [1, 0, 1, 0],
            [0, 1, 0, 1],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
        ], dtype=np.float32)
        self.kf.measurementMatrix = np.array([
            [1, 0, 0, 0],
            [0, 1, 0, 0]
        ], dtype=np.float32)
        self.kf.processNoiseCov = np.eye(4, dtype=np.float32) * KALMAN_PROCESS_NOISE
        self.kf.measurementNoiseCov = np.eye(2, dtype=np.float32) * KALMAN_MEASUREMENT_NOISE

    def set_edge_mode(self, near_edge: bool):
        """Reduce smoothing near edges for faster response."""
        self._alpha = EMA_ALPHA_EDGE if near_edge else EMA_ALPHA

    def _ema(self, x: float, y: float) -> Tuple[float, float]:
        if self._ema_prev is None:
            self._ema_prev = (x, y)
            return x, y
        sx = self._alpha * self._ema_prev[0] + (1 - self._alpha) * x
        sy = self._alpha * self._ema_prev[1] + (1 - self._alpha) * y
        self._ema_prev = (sx, sy)
        return sx, sy

    def _kalman(self, x: float, y: float) -> Tuple[float, float]:
        measurement = np.array([[x], [y]], dtype=np.float32)
        self.kf.correct(measurement)
        prediction = self.kf.predict()
        # prediction is shape (4, 1) — extract scalars safely
        return float(prediction[0, 0]), float(prediction[1, 0])

    def _velocity_gate(self, x: float, y: float) -> Tuple[float, float]:
        if self._prev_pos is not None:
            velocity = np.sqrt((x - self._prev_pos[0])**2 + (y - self._prev_pos[1])**2)
            if velocity > VELOCITY_GATE_THRESHOLD:
                return self._prev_pos
        self._prev_pos = (x, y)
        return x, y

    def _stability_buffer(self, x: float, y: float) -> Tuple[float, float]:
        self._buffer.append((x, y))
        if len(self._buffer) > STABILITY_BUFFER_FRAMES:
            self._buffer.pop(0)

        if len(self._buffer) >= STABILITY_BUFFER_FRAMES:
            positions = np.array(self._buffer)
            spread = np.max(positions, axis=0) - np.min(positions, axis=0)
            if np.all(spread < STABILITY_RADIUS):
                self._last_stable = tuple(np.mean(positions, axis=0))
                return self._last_stable

        return self._last_stable if self._last_stable is not None else (x, y)

    def apply(self, raw_x: float, raw_y: float) -> Tuple[float, float]:
        rx, ry = self._ema(raw_x, raw_y)
        rx, ry = self._kalman(rx, ry)
        rx, ry = self._velocity_gate(rx, ry)
        rx, ry = self._stability_buffer(rx, ry)
        return rx, ry

    def reset(self):
        self._ema_prev = None
        self._prev_pos = None
        self._buffer = []
        self._last_stable = None
        self._alpha = EMA_ALPHA
        self._init_kalman()

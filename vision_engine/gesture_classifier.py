import numpy as np
import time
from dataclasses import dataclass
from config.settings import (
    GUN_PROBABILITY_THRESHOLD, GUN_STABILITY_FRAMES,
    TRIGGER_Z_THRESHOLD, TRIGGER_THUMB_VELOCITY_MAX, TRIGGER_COOLDOWN_MS
)


@dataclass
class GestureResult:
    gun_mode: bool
    gun_probability: float
    trigger: bool
    stability_count: int
    detection_method: str  # 'full' | 'fallback' | 'none'


class GestureClassifier:
    def __init__(self):
        self.stability_count = 0
        self.z_history = []
        self.prev_thumb_xy = None
        self.last_trigger_time = 0
        self.last_gun_probability = 0.0

    def _check_full_gun_pose(self, normalized: np.ndarray) -> float:
        """
        Full 5-check gun pose scoring.
        Max score: 1.0
        """
        score = 0.0

        # Check 1: Index finger extended toward camera (z-depth)
        # Relaxed range for front-facing tolerance
        index_direction_z = normalized[8][2] - normalized[5][2]
        if abs(index_direction_z) < 0.20:
            score += 0.25

        # Check 2: Thumb extended (visible and separated from palm)
        thumb_extension = np.linalg.norm(normalized[4] - normalized[2])
        if thumb_extension > 0.04:
            score += 0.2

        # Check 3: Finger curl (middle, ring, pinky)
        curl_count = 0
        for finger_tip, finger_pip, finger_mcp in [(12, 10, 9), (16, 14, 13), (20, 18, 17)]:
            tip_pip = np.linalg.norm(normalized[finger_tip] - normalized[finger_pip])
            pip_mcp = np.linalg.norm(normalized[finger_pip] - normalized[finger_mcp])
            if tip_pip < pip_mcp * 0.85:  # Relaxed from 0.7
                curl_count += 1
        score += curl_count * 0.1  # Up to 0.3

        # Check 4: Palm orientation (cross product of index MCP and middle MCP)
        v1 = normalized[5]
        v2 = normalized[9]
        normal = np.cross(v1, v2)
        if normal[2] < 0.1:  # Relaxed from strict < 0
            score += 0.1

        # Check 5: Index finger is most extended finger
        index_ext = np.linalg.norm(normalized[8] - normalized[5])
        middle_ext = np.linalg.norm(normalized[12] - normalized[9])
        ring_ext = np.linalg.norm(normalized[16] - normalized[13])
        if index_ext > middle_ext and index_ext > ring_ext:
            score += 0.15

        return min(score, 1.0)

    def _check_fallback_pose(self, normalized: np.ndarray, landmarks: np.ndarray) -> float:
        """
        Fallback: wrist + index MCP direction vector only.
        Used when full fingertip landmarks are unreliable (palm-side, curled fingers).
        Requires only: wrist (0), index_mcp (5), middle_mcp (9).
        Max score: 0.8 (never reaches full confidence alone).
        """
        score = 0.0

        # Direction vector from wrist to index MCP
        wrist_to_idx = normalized[5]
        direction_mag = np.linalg.norm(wrist_to_idx[:2])
        if direction_mag > 0.02:
            score += 0.3

        # Wrist to middle MCP — hand is open enough
        wrist_to_mid = normalized[9]
        mid_mag = np.linalg.norm(wrist_to_mid[:2])
        if mid_mag > 0.02:
            score += 0.2

        # Z-depth: index MCP should be slightly in front of wrist
        z_diff = abs(normalized[5][2] - normalized[0][2])
        if z_diff < 0.15:
            score += 0.15

        # Hand size stability (not too tiny)
        hand_size = np.linalg.norm(normalized[9][:2])
        if hand_size > 0.05:
            score += 0.15

        return min(score, 0.8)

    def classify(self, landmarks: np.ndarray) -> GestureResult:
        """
        Classify hand pose. Tries full pose scoring first,
        falls back to wrist+MCP if full scoring is too low.
        """
        # Normalize relative to WRIST
        normalized = landmarks.copy() - landmarks[0]
        scale = np.linalg.norm(normalized[9])
        if scale > 0:
            normalized /= scale

        # Try full scoring
        full_score = self._check_full_gun_pose(normalized)
        detection_method = 'full'

        # If full score is marginal, try fallback
        if full_score < GUN_PROBABILITY_THRESHOLD:
            fallback_score = self._check_fallback_pose(normalized, landmarks)
            if fallback_score > full_score:
                gun_probability = fallback_score
                detection_method = 'fallback'
            else:
                gun_probability = full_score
        else:
            gun_probability = full_score

        self.last_gun_probability = gun_probability

        if gun_probability >= GUN_PROBABILITY_THRESHOLD:
            self.stability_count += 1
        else:
            # Gradual decay instead of instant reset
            self.stability_count = max(0, self.stability_count - 1)

        gun_mode = self.stability_count >= GUN_STABILITY_FRAMES

        # Trigger logic
        trigger = False
        thumb_z = landmarks[4][2]
        thumb_xy = landmarks[4][:2]

        self.z_history.append(thumb_z)
        if len(self.z_history) > 3:
            self.z_history.pop(0)

        if len(self.z_history) == 3 and self.prev_thumb_xy is not None:
            delta_z = self.z_history[-2] - self.z_history[-1]
            thumb_vel = np.linalg.norm(thumb_xy - self.prev_thumb_xy)

            current_time = time.time() * 1000
            if (delta_z > TRIGGER_Z_THRESHOLD and
                thumb_vel < TRIGGER_THUMB_VELOCITY_MAX and
                gun_mode and
                (current_time - self.last_trigger_time > TRIGGER_COOLDOWN_MS)):
                trigger = True
                self.last_trigger_time = current_time

        self.prev_thumb_xy = thumb_xy

        return GestureResult(
            gun_mode=gun_mode,
            gun_probability=gun_probability,
            trigger=trigger,
            stability_count=self.stability_count,
            detection_method=detection_method if gun_mode else 'none'
        )

    def reset(self):
        self.stability_count = 0
        self.z_history = []
        self.prev_thumb_xy = None
        self.last_gun_probability = 0.0

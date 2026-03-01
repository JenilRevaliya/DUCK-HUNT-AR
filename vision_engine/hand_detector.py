import cv2
import numpy as np
import math
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from typing import Dict
from config.settings import MP_MAX_HANDS, MP_DETECTION_CONFIDENCE, MP_TRACKING_CONFIDENCE

class HandDetector:
    """Single hand detector: Palm centroid tracking + fist trigger."""

    def __init__(self):
        base_options = python.BaseOptions(model_asset_path='config/hand_landmarker.task')
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=MP_MAX_HANDS,
            min_hand_detection_confidence=MP_DETECTION_CONFIDENCE,
            min_hand_presence_confidence=MP_TRACKING_CONFIDENCE,
            min_tracking_confidence=MP_TRACKING_CONFIDENCE
        )
        self.detector = vision.HandLandmarker.create_from_options(options)

    def detect(self, frame: np.ndarray) -> Dict:
        """
        Returns:
          'palm_center': (x, y) or None
          'palm_state': 'open' | 'closed' | 'unknown'
        """
        h, w = frame.shape[:2]
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        results = self.detector.detect(mp_image)

        out = {
            'palm_center': None,
            'palm_state': 'unknown'
        }

        if not results.hand_landmarks:
            return out

        # Process the single hand
        hand_lm = results.hand_landmarks[0]
        
        # Calculate palm center: average of wrist(0) and MCPs(5,9,13,17)
        wrist = hand_lm[0]
        mcps = [hand_lm[5], hand_lm[9], hand_lm[13], hand_lm[17]]
        
        cx = (wrist.x + sum(m.x for m in mcps)) / 5.0
        cy = (wrist.y + sum(m.y for m in mcps)) / 5.0
        out['palm_center'] = (cx * w, cy * h)

        # Distance from wrist(0) to middle MCP(9) gives base palm size
        palm_size = math.sqrt((wrist.x*w - mcps[1].x*w)**2 + (wrist.y*h - mcps[1].y*h)**2)
        if palm_size < 1:
            return out

        # Best approach to detect a fist: 
        # Check intra-finger bone distances. If distance from MCP to TIP is roughly less than
        # distance from MCP to PIP (basic bone length), the finger geometrically MUST be curled inward.
        # This is immune to depth collapse, camera distance, and palm rotation.
        fingers = [
            (5, 6, 8),    # Index: MCP, PIP, TIP
            (9, 10, 12),  # Middle
            (13, 14, 16), # Ring
            (17, 18, 20)  # Pinky
        ]
        
        close_count = 0
        open_count = 0
        
        for mcp_idx, pip_idx, tip_idx in fingers:
            mcp = hand_lm[mcp_idx]
            pip = hand_lm[pip_idx]
            tip = hand_lm[tip_idx]
            
            dist_mcp_pip = math.sqrt((pip.x - mcp.x)**2 + (pip.y - mcp.y)**2)
            dist_mcp_tip = math.sqrt((tip.x - mcp.x)**2 + (tip.y - mcp.y)**2)
            
            if dist_mcp_pip < 1e-6: continue
                
            ratio = dist_mcp_tip / dist_mcp_pip
            if ratio < 1.25:   # Finger is curled (Tip is basically at or below the PIP joint relative to MCP)
                close_count += 1
            elif ratio > 1.75: # Finger is extended stretching outward
                open_count += 1
                
        if close_count >= 3:
            out['palm_state'] = 'closed'
        elif open_count >= 3:
            out['palm_state'] = 'open'

        return out

    def close(self):
        self.detector.close()

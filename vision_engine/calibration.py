import cv2
import numpy as np
import time
import os
from typing import Tuple
from config.settings import CALIBRATION_HOLD_SECONDS, CALIBRATION_FILE, GAME_WIDTH, GAME_HEIGHT

class Calibrator:
    def __init__(self, screen_width: int, screen_height: int):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.matrix = None

    def run_calibration(self, hand_detector, ray_projector, camera) -> bool:
        MARGIN = 50
        corners = [
            ("Top-Left", (MARGIN, MARGIN)),
            ("Top-Right", (self.screen_width - MARGIN, MARGIN)),
            ("Bottom-Left", (MARGIN, self.screen_height - MARGIN)),
            ("Bottom-Right", (self.screen_width - MARGIN, self.screen_height - MARGIN))
        ]
        
        src_points = []
        
        cv2.namedWindow("Calibration", cv2.WND_PROP_FULLSCREEN)
        cv2.setWindowProperty("Calibration", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

        # Wait for start
        while True:
            ret, frame = camera.read()
            if not ret: return False
            frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (self.screen_width, self.screen_height))
            cv2.putText(frame, "Press SPACE to start calibration", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.imshow("Calibration", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '): break
            if key == ord('q'): 
                cv2.destroyWindow("Calibration")
                return False

        for name, target_pos in corners:
            hold_start = None
            collected_points = []
            
            while True:
                ret, frame = camera.read()
                if not ret: return False
                frame = cv2.flip(frame, 1)
                frame = cv2.resize(frame, (self.screen_width, self.screen_height))
                
                # Draw target
                cv2.circle(frame, target_pos, 20, (0, 0, 255), -1)
                cv2.putText(frame, f"Point at {name}. Hold for 2s.", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                
                result = hand_detector.detect(frame)
                if result is not None:
                    projected = ray_projector.project(result.landmarks)
                    if projected is not None:
                        raw_x, raw_y = projected
                        
                        if hold_start is None:
                            hold_start = time.time()
                        
                        elapsed = time.time() - hold_start
                        collected_points.append((raw_x, raw_y))
                        
                        # Draw progress bar
                        progress = min(elapsed / CALIBRATION_HOLD_SECONDS, 1.0)
                        cv2.rectangle(frame, (50, 80), (50 + int(300 * progress), 100), (0, 255, 0), -1)
                        
                        if elapsed >= CALIBRATION_HOLD_SECONDS:
                            avg_x = np.mean([p[0] for p in collected_points])
                            avg_y = np.mean([p[1] for p in collected_points])
                            src_points.append([avg_x, avg_y])
                            break
                    else:
                        hold_start = None
                        collected_points = []
                        cv2.putText(frame, "Cannot project ray", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                else:
                    hold_start = None
                    collected_points = []
                    cv2.putText(frame, "Hand lost", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                
                cv2.imshow("Calibration", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    cv2.destroyWindow("Calibration")
                    return False
        
        cv2.destroyWindow("Calibration")
        
        src = np.array(src_points, dtype=np.float32)
        dst = np.array([
            [MARGIN, MARGIN],
            [self.screen_width - MARGIN, MARGIN],
            [MARGIN, self.screen_height - MARGIN],
            [self.screen_width - MARGIN, self.screen_height - MARGIN]
        ], dtype=np.float32)
        
        self.matrix = cv2.getPerspectiveTransform(src, dst)
        return True

    def transform(self, x: float, y: float) -> Tuple[float, float]:
        if self.matrix is None:
            return x, y
        point = np.array([[[x, y]]], dtype=np.float32)
        result = cv2.perspectiveTransform(point, self.matrix)
        return float(result[0][0][0]), float(result[0][0][1])

    def load(self, filepath: str) -> bool:
        if os.path.exists(filepath):
            self.matrix = np.load(filepath)
            return True
        return False

    def save(self, filepath: str) -> None:
        if self.matrix is not None:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            np.save(filepath, self.matrix)

    @property
    def is_calibrated(self) -> bool:
        return self.matrix is not None

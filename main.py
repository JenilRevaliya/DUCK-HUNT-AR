#!/usr/bin/env python3
"""
Duck Hunt AR — Main
Palm Drag Mode: Relative movement, no calibration, fist to fire.
"""

import cv2
import time
import argparse
import numpy as np
import math
import os

from config.settings import *
from vision_engine.hand_detector import HandDetector
from server.websocket_server import JsonWebSocketServer

class PalmTracker:
    def __init__(self):
        self.buffer = []
        self.prev_smoothed = None
        self.crosshair = [GAME_WIDTH / 2.0, GAME_HEIGHT / 2.0]
        self.activated = False
        self.baseline_palm = None
        self.activation_start_time = None
        self.lock_box_size = 120 # Square in center of 640x480

    def update(self, raw_x, raw_y, now):
        # Stage 1: Smoothing
        self.buffer.append((raw_x, raw_y))
        if len(self.buffer) > FRAME_BUFFER_SIZE:
            self.buffer.pop(0)
            
        avg_x = sum(p[0] for p in self.buffer) / len(self.buffer)
        avg_y = sum(p[1] for p in self.buffer) / len(self.buffer)
        
        # Exponential Smoothing
        if self.prev_smoothed is None:
            sm_x, sm_y = avg_x, avg_y
        else:
            sm_x = SMOOTH_ALPHA * self.prev_smoothed[0] + (1 - SMOOTH_ALPHA) * avg_x
            sm_y = SMOOTH_ALPHA * self.prev_smoothed[1] + (1 - SMOOTH_ALPHA) * avg_y
        self.prev_smoothed = (sm_x, sm_y)

        # Activation Logic
        in_box = False
        if not self.activated:
            cx, cy = CAMERA_WIDTH / 2.0, CAMERA_HEIGHT / 2.0
            half = self.lock_box_size / 2.0
            if (cx - half <= sm_x <= cx + half) and (cy - half <= sm_y <= cy + half):
                in_box = True
                if self.activation_start_time is None:
                    self.activation_start_time = now
                elif now - self.activation_start_time >= 1.0: # 1 second confirmation
                    self.activated = True
                    self.baseline_palm = (sm_x, sm_y)
                    self.crosshair = [GAME_WIDTH / 2.0, GAME_HEIGHT / 2.0]
            else:
                self.activation_start_time = None
        else:
            # Delta-based movement
            dx = sm_x - self.baseline_palm[0]
            dy = sm_y - self.baseline_palm[1]
            
            self.crosshair[0] += dx * PALM_SENSITIVITY
            self.crosshair[1] += dy * PALM_SENSITIVITY
            
            # Screen bounds clamp
            self.crosshair[0] = max(0, min(self.crosshair[0], GAME_WIDTH))
            self.crosshair[1] = max(0, min(self.crosshair[1], GAME_HEIGHT))
            
            # Update baseline continuously after smoothing
            self.baseline_palm = (sm_x, sm_y)

        return self.crosshair, self.activated, in_box

    def reset(self):
        self.buffer = []
        self.prev_smoothed = None
        self.activated = False
        self.activation_start_time = None
        self.baseline_palm = None


class TriggerMachine:
    READY = 0
    RELOADING = 1

    def __init__(self):
        self.state = self.READY
        self.prev_palm_state = 'open'
        self.reload_start_time = 0
        self.RELOAD_DURATION = 1.5 # 1.5 seconds

    def update(self, current_palm_state, now) -> bool:
        shoot = False
        
        if self.state == self.READY:
            # Fire ONLY on transition OPEN -> CLOSED
            if self.prev_palm_state == 'open' and current_palm_state == 'closed':
                shoot = True
                self.state = self.RELOADING
                self.reload_start_time = now
        
        elif self.state == self.RELOADING:
            if now - self.reload_start_time >= self.RELOAD_DURATION:
                self.state = self.READY
        
        self.prev_palm_state = current_palm_state
        return shoot
        
    @property
    def state_name(self): return ['READY', 'RELOADING'][self.state]


def main():
    args = argparse.ArgumentParser()
    args.parse_args()

    detector = HandDetector()
    tracker = PalmTracker()
    trigger = TriggerMachine()
    ws = JsonWebSocketServer()
    ws.run_in_thread()
    print(f"[AR] ws://{WS_HOST}:{WS_PORT}")

    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, CAMERA_FPS)

    print("[AR] Open index.html | Ctrl+C to exit")
    
    last_valid_time = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret: break
            frame = cv2.flip(frame, 1)
            now = time.time()

            result = detector.detect(frame)
            palm_center = result['palm_center']
            palm_state = result['palm_state']
            
            shoot = False
            hand_detected = palm_center is not None

            if hand_detected:
                last_valid_time = now
                
                crosshair_pos, activated, in_box = tracker.update(palm_center[0], palm_center[1], now)
                
                if activated:
                    if trigger.update(palm_state, now):
                        shoot = True
                        print(f"[AR] FIRE! (Pos: {int(crosshair_pos[0])}, {int(crosshair_pos[1])})")

                # Web-Overlay Display Info
                lx, ly = palm_center[0], palm_center[1]
                
                ws.update_state(
                    x=int(crosshair_pos[0]), 
                    y=int(crosshair_pos[1]), 
                    lx=int(lx), 
                    ly=int(ly),
                    hand=True, 
                    shoot=base64_encode_if_needed(shoot), # Helper wait, Python doesn't need base64 here, but WS sends dict
                    shoot_bool=shoot,
                    trigger_state=trigger.state_name, 
                    palm_state=palm_state,
                    activated=activated,
                    in_box=in_box
                )
                
                # Render tracking on local preview
                dot_color = (0, 255, 0) if palm_state == 'open' else (0, 0, 255)
                if shoot: dot_color = (255, 255, 255)
                cv2.circle(frame, (int(lx), int(ly)), 8 if not shoot else 20, dot_color, -1)
                
                # Render Activation Box on Local Frame
                if not activated:
                    box_color = (0, 255, 0) if in_box else (0, 0, 255)
                    cx, cy = int(CAMERA_WIDTH/2), int(CAMERA_HEIGHT/2)
                    hw = int(tracker.lock_box_size/2)
                    cv2.rectangle(frame, (cx-hw, cy-hw), (cx+hw, cy+hw), box_color, 2)

            else:
                # Persistent grace
                elapsed_ms = (now - last_valid_time) * 1000
                if elapsed_ms > HAND_LOST_PERSIST_MS:
                    tracker.reset()
                    ws.update_state(
                        x=int(tracker.crosshair[0]), 
                        y=int(tracker.crosshair[1]), 
                        hand=False, shoot_bool=False, 
                        trigger_state=trigger.state_name, 
                        palm_state=palm_state,
                        activated=False,
                        in_box=False
                    )

            ws.update_frame(frame)
            time.sleep(0.001)

    except KeyboardInterrupt: pass
    finally:
        cap.release(); ws.stop(); detector.close()
        print("[AR] Shutdown")

def base64_encode_if_needed(val): return val # Placeholder

if __name__ == '__main__': main()

"""Duck Hunt AR — Configuration"""

# Camera
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30

# MediaPipe
MP_MAX_HANDS = 1 # Only one hand needed now
MP_DETECTION_CONFIDENCE = 0.6
MP_TRACKING_CONFIDENCE = 0.6

# Palm Drag Smoothing
PALM_DEADBAND = 2.0       # Ignore movements smaller than this (pixels)
PALM_SENSITIVITY = 2.5    # Increased sensitivity
SMOOTH_ALPHA = 0.85       # Exponential smoothing
FRAME_BUFFER_SIZE = 4     # Moving average window

# Trigger state machine
TRIGGER_COOLDOWN_MS = 500
PALM_CLOSE_FRAMES = 3
PALM_OPEN_FRAMES = 3

# Hand lost
HAND_LOST_PERSIST_MS = 600

# Game
GAME_WIDTH = 1280
GAME_HEIGHT = 720
MAX_BULLETS = 5
WIN_SCORE = 10
GAME_TIMER_SECONDS = 180

# WebSocket
WS_HOST = "localhost"
WS_PORT = 8765

# Stream (Lower CPU)
STREAM_FPS = 20
STREAM_QUALITY = 55
STREAM_WIDTH = 320
STREAM_HEIGHT = 240

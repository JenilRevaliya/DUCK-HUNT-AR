import asyncio
import json
import base64
import threading
import time
import cv2
import numpy as np
import websockets
from config.settings import WS_HOST, WS_PORT, STREAM_FPS, STREAM_QUALITY, STREAM_WIDTH, STREAM_HEIGHT


class JsonWebSocketServer:
    def __init__(self):
        self._state = {
            "x": 0, "y": 0, "hand": False, "shoot": False,
            "cal": "idle", "cal_progress": 0.0,
            "trigger_hand": False, "trigger_closed": False
        }
        self._frame_b64 = None
        self._lock = threading.Lock()
        self._clients = set()
        self._running = False
        self._last_frame_time = 0
        self._cal_start_requested = False
        self._swap_requested = None  # None = no change, True/False = swap state
        self._recal_requested = False

    @property
    def calibration_requested(self):
        return self._cal_start_requested

    @property
    def recalibration_requested(self):
        val = self._recal_requested
        if val:
            self._recal_requested = False
        return val

    @property
    def swap_hands_change(self):
        val = self._swap_requested
        self._swap_requested = None
        return val

    def update_state(self, **kwargs):
        with self._lock:
            self._state.update(kwargs)

    def update_frame(self, frame: np.ndarray):
        now = time.time()
        if now - self._last_frame_time < (1.0 / STREAM_FPS):
            return
        self._last_frame_time = now
        small = cv2.resize(frame, (STREAM_WIDTH, STREAM_HEIGHT), interpolation=cv2.INTER_AREA)
        _, buf = cv2.imencode('.jpg', small, [cv2.IMWRITE_JPEG_QUALITY, STREAM_QUALITY])
        with self._lock:
            self._frame_b64 = base64.b64encode(buf).decode('utf-8')

    async def _handler(self, websocket):
        self._clients.add(websocket)
        print(f"[WS] Client connected")
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    action = data.get("action")
                    if action == "start_calibration":
                        self._cal_start_requested = True
                        print("[WS] Calibration requested")
                    elif action == "recalibrate":
                        self._recal_requested = True
                        self._cal_start_requested = False
                        print("[WS] Recalibration requested")
                    elif action == "swap_hands":
                        self._swap_requested = data.get("swapped", False)
                        print(f"[WS] Swap hands: {self._swap_requested}")
                except (json.JSONDecodeError, KeyError):
                    pass
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            self._clients.discard(websocket)

    async def _broadcast(self):
        while self._running:
            data_to_send = None
            with self._lock:
                if self._clients:
                    payload = dict(self._state)
                    if self._frame_b64:
                        payload["frame"] = self._frame_b64
                    data_to_send = json.dumps(payload)
                    
                    # CLEAR PULSE FLAGS IMMEDIATELY AFTER SENDING
                    self._state["shoot"] = False
                    self._state["shoot_bool"] = False
            
            if data_to_send:
                dead = set()
                clients_snapshot = self._clients.copy()
                for c in clients_snapshot:
                    try:
                        await c.send(data_to_send)
                    except websockets.exceptions.ConnectionClosed:
                        dead.add(c)
                self._clients -= dead
            
            await asyncio.sleep(1.0 / 60)

    async def start(self):
        self._running = True
        async with websockets.serve(self._handler, WS_HOST, WS_PORT):
            await self._broadcast()

    def stop(self):
        self._running = False

    def run_in_thread(self):
        def _run():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.start())
        threading.Thread(target=_run, daemon=True).start()

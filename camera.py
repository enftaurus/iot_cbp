"""
Camera management module.
Strictly captures live video from the physical webcam (Laptop camera / USB camera).
"""

import cv2
import numpy as np
import time
import os

class Camera:
    def __init__(self, camera_id=0, width=640, height=480, allow_mock=False):
        self.camera_id = camera_id
        self.width = width
        self.height = height
        self.allow_mock = allow_mock or (os.environ.get("ALLOW_MOCK_CAMERA", "0") == "1")
        self.cap = None
        self.is_mock = False
        self._mock_frame_counter = 0

    def open(self):
        """Open the physical camera device."""
        print(f"📷 Opening physical webcam (Device ID: {self.camera_id})...")
        
        # Try default backend first
        self.cap = cv2.VideoCapture(self.camera_id)
        
        # If default fails, try V4L2 backend on Linux
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(self.camera_id, cv2.CAP_V4L2)

        if not self.cap.isOpened():
            # Try alternate index (e.g. index 1)
            alt_id = 1 if self.camera_id == 0 else 0
            print(f"⚠️ Index {self.camera_id} unavailable, trying Camera ID {alt_id}...")
            self.cap = cv2.VideoCapture(alt_id)
            if self.cap.isOpened():
                self.camera_id = alt_id

        if not self.cap.isOpened():
            if self.allow_mock:
                print("⚠️ Physical camera not detected. Switching to MOCK CAMERA mode.")
                self.is_mock = True
                return True
            else:
                raise RuntimeError(
                    f"❌ Failed to open physical camera (Index {self.camera_id}). "
                    "Please ensure the webcam is connected and not locked by another application."
                )

        # Set resolution and camera properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        # Warm up camera sensor (discard initial dark frames)
        for _ in range(5):
            self.cap.read()

        self.is_mock = False
        print(f"✅ Physical camera active: {self.width}x{self.height} (Device ID: {self.camera_id})")
        return True

    def read(self):
        """
        Capture a live frame from the physical camera.
        Returns: (success: bool, frame: numpy.ndarray)
        """
        if self.is_mock or self.cap is None:
            if self.allow_mock:
                return True, self._generate_mock_frame()
            return False, None

        for _ in range(3):
            ret, frame = self.cap.read()
            if ret and frame is not None:
                return True, frame
            time.sleep(0.01)

        if self.allow_mock:
            return True, self._generate_mock_frame()

        return False, None

    def release(self):
        """Release camera hardware resources."""
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        print("📷 Camera released.")

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()

    def _generate_mock_frame(self):
        """Only used if allow_mock is explicitly enabled."""
        self._mock_frame_counter += 1
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        cv2.rectangle(frame, (0, 0), (self.width, self.height), (30, 30, 40), -1)
        cx, cy = self.width // 2, self.height // 2
        cv2.ellipse(frame, (cx, cy - 20), (80, 110), 0, 0, 360, (200, 180, 170), -1)
        cv2.circle(frame, (cx - 30, cy - 50), 10, (255, 255, 255), -1)
        cv2.circle(frame, (cx + 30, cy - 50), 10, (255, 255, 255), -1)
        cv2.putText(frame, "SIMULATED CAMERA FEED", (15, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        time.sleep(0.03)
        return frame

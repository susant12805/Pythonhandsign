"""
Hand tracker using MediaPipe Hands.
Supports up to 2 hands — needed for Shadow Clone sign.
"""

import cv2
import numpy as np

try:
    import mediapipe as mp
    MEDIAPIPE_OK = True
except ImportError:
    MEDIAPIPE_OK = False
    print("⚠️  mediapipe not installed. Webcam hand-tracking disabled.")


class HandTracker:
    WRIST      = 0
    THUMB_TIP  = 4;  THUMB_IP   = 3
    INDEX_TIP  = 8;  INDEX_PIP  = 6;  INDEX_MCP  = 5
    MIDDLE_TIP = 12; MIDDLE_PIP = 10; MIDDLE_MCP = 9
    RING_TIP   = 16; RING_PIP   = 14; RING_MCP   = 13
    PINKY_TIP  = 20; PINKY_PIP  = 18; PINKY_MCP  = 17

    def __init__(self):
        self.landmarks     = None
        self.all_landmarks = []    # list of landmark lists, one per hand
        if MEDIAPIPE_OK:
            self.mp_hands = mp.solutions.hands
            self.mp_draw  = mp.solutions.drawing_utils
            self.hands    = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=2,               # ← 2 hands for jutsu!
                min_detection_confidence=0.7,
                min_tracking_confidence=0.6,
            )
        else:
            self.hands = None

    def process(self, frame):
        """Run detection. Returns (primary_landmarks | None, annotated_frame)."""
        if not MEDIAPIPE_OK or self.hands is None:
            self.all_landmarks = []
            return None, frame.copy()

        h, w = frame.shape[:2]
        rgb  = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        annotated = frame.copy()
        self.all_landmarks = []

        if results.multi_hand_landmarks:
            for hand_lms in results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(
                    annotated, hand_lms,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_draw.DrawingSpec(color=(0, 255, 180), thickness=2, circle_radius=3),
                    self.mp_draw.DrawingSpec(color=(0, 180, 255), thickness=2),
                )
                lm_pixels = [(int(lm.x * w), int(lm.y * h))
                             for lm in hand_lms.landmark]
                self.all_landmarks.append(lm_pixels)

        primary = self.all_landmarks[0] if self.all_landmarks else None
        return primary, annotated

    def get_index_tip(self, landmarks):
        return landmarks[self.INDEX_TIP] if landmarks else None

    def get_thumb_tip(self, landmarks):
        return landmarks[self.THUMB_TIP] if landmarks else None

    def finger_up(self, landmarks, tip_idx, pip_idx):
        if landmarks is None:
            return False
        return landmarks[tip_idx][1] < landmarks[pip_idx][1]

    def pinch_distance(self, landmarks):
        if landmarks is None:
            return float('inf')
        tx, ty = landmarks[self.THUMB_TIP]
        ix, iy = landmarks[self.INDEX_TIP]
        return ((tx-ix)**2 + (ty-iy)**2) ** 0.5

    def count_fingers_up(self, landmarks):
        if landmarks is None:
            return 0
        pairs = [(self.INDEX_TIP, self.INDEX_PIP),
                 (self.MIDDLE_TIP, self.MIDDLE_PIP),
                 (self.RING_TIP,   self.RING_PIP),
                 (self.PINKY_TIP,  self.PINKY_PIP)]
        return sum(1 for t, p in pairs if self.finger_up(landmarks, t, p))
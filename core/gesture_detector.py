"""
Gesture detector — maps hand landmarks to named gestures.

Gestures:
  pinch      - thumb & index close together  → DRAW
  open_hand  - all 4 fingers up              → MOVE
  peace      - index + middle up only        → SELECT
  fist       - all fingers curled            → ERASE
  idle       - everything else
"""

from core.hand_tracker import HandTracker

PINCH_THRESHOLD = 40   # pixels
FIST_HOLD_FRAMES = 6   # fist must be held this many frames to trigger erase
PINCH_RELEASE_FRAMES = 4  # frames to wait after pinch before allowing fist


class GestureDetector:
    def __init__(self):
        self.ht = HandTracker()
        self._prev_gesture = "idle"
        self._fist_counter = 0
        self._fist_triggered = False
        self._pinch_release_counter = 0  # cooldown after pinch ends

    @property
    def fist_progress(self):
        """0.0 to 1.0 - how close to triggering erase."""
        return min(self._fist_counter / FIST_HOLD_FRAMES, 1.0)

    def detect(self, landmarks, use_webcam, mouse_tracker=None):
        """Return gesture string."""
        if not use_webcam:
            return self._mouse_gesture(mouse_tracker)

        if landmarks is None:
            self._fist_counter = 0
            self._fist_triggered = False
            return "idle"

        # Finger states
        index_up  = self.ht.finger_up(landmarks, HandTracker.INDEX_TIP,  HandTracker.INDEX_PIP)
        middle_up = self.ht.finger_up(landmarks, HandTracker.MIDDLE_TIP, HandTracker.MIDDLE_PIP)
        ring_up   = self.ht.finger_up(landmarks, HandTracker.RING_TIP,   HandTracker.RING_PIP)
        pinky_up  = self.ht.finger_up(landmarks, HandTracker.PINKY_TIP,  HandTracker.PINKY_PIP)
        fingers_up = int(index_up) + int(middle_up) + int(ring_up) + int(pinky_up)

        pinch_dist = self.ht.pinch_distance(landmarks)

        # PINCH → draw
        if pinch_dist < PINCH_THRESHOLD:
            self._fist_counter = 0
            self._fist_triggered = False
            self._pinch_release_counter = PINCH_RELEASE_FRAMES  # start cooldown
            return "pinch"

        # Tick down pinch release cooldown
        if self._pinch_release_counter > 0:
            self._pinch_release_counter -= 1

        # FIST → erase (no fingers up) — must be held for N frames, with cooldown
        if fingers_up == 0 and self._pinch_release_counter == 0:
            self._fist_counter += 1
            if self._fist_counter >= FIST_HOLD_FRAMES and not self._fist_triggered:
                self._fist_triggered = True
                self._fist_counter = 0
                return "fist"
            return "idle"   # still building up — treat as idle, not fist
        else:
            # Reset fist state when fingers come back up
            if fingers_up > 0:
                self._fist_counter = 0
                self._fist_triggered = False

        # OPEN HAND → move (3+ fingers)
        if fingers_up >= 3:
            return "open_hand"

        # PEACE ✌️ → select (index + middle only)
        if index_up and middle_up and not ring_up and not pinky_up:
            return "peace"

        # INDEX only → pointer
        if index_up and not middle_up:
            return "point"

        return "idle"

    def _mouse_gesture(self, mouse_tracker):
        if mouse_tracker is None:
            return "idle"
        return mouse_tracker.get_gesture()
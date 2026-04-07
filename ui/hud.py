"""
HUD — heads-up display overlaid on the canvas.
Shows FPS, current mode, active gesture, input mode.
"""

import cv2
import numpy as np


# Gesture → emoji-like label
GESTURE_LABELS = {
    "pinch":      "✏  DRAWING",
    "open_hand":  "✋  MOVING",
    "peace":      "✌  SELECT",
    "fist":       "✊  ERASE",
    "point":      "☝  POINT",
    "idle":       "◦  IDLE",
}

MODE_COLORS = {
    "drawing":   (0, 220, 255),
    "moving":    (80, 255, 80),
    "selecting": (255, 200, 0),
    "idle":      (120, 120, 140),
}


class HUD:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.font = cv2.FONT_HERSHEY_SIMPLEX

    def draw(self, img, fps, mode, gesture, webcam, color, pointer, fist_progress=0.0):
        self._draw_top_bar(img, fps, webcam)
        self._draw_gesture_badge(img, gesture, mode, fist_progress)
        self._draw_keybinds(img)

    # ── Top bar ────────────────────────────────────────────────────
    def _draw_top_bar(self, img, fps, webcam):
        bar_h = 36
        overlay = img.copy()
        cv2.rectangle(overlay, (0, 0), (self.w, bar_h), (8, 8, 16), -1)
        cv2.addWeighted(overlay, 0.75, img, 0.25, 0, img)

        # FPS
        fps_txt = f"FPS {fps:.0f}"
        cv2.putText(img, fps_txt, (12, 24),
                    self.font, 0.6, (80, 255, 120), 1, cv2.LINE_AA)

        # Title
        cv2.putText(img, "GestureCanvas", (self.w // 2 - 80, 24),
                    self.font, 0.65, (200, 200, 220), 1, cv2.LINE_AA)

        # Input mode
        mode_txt = "CAM" if webcam else "MOUSE"
        mode_col = (0, 200, 255) if webcam else (200, 150, 255)
        cv2.putText(img, mode_txt, (self.w - 80, 24),
                    self.font, 0.6, mode_col, 1, cv2.LINE_AA)

    # ── Gesture badge (bottom left) ────────────────────────────────
    def _draw_gesture_badge(self, img, gesture, mode, fist_progress=0.0):
        label = GESTURE_LABELS.get(gesture, gesture.upper())
        col = MODE_COLORS.get(mode, (150, 150, 150))

        bx, by = 12, self.h - 50
        overlay = img.copy()
        cv2.rectangle(overlay, (bx - 6, by - 22), (bx + 200, by + 8),
                      (10, 10, 20), -1)
        cv2.addWeighted(overlay, 0.7, img, 0.3, 0, img)

        cv2.putText(img, label, (bx, by),
                    self.font, 0.65, col, 2, cv2.LINE_AA)

        # Erase progress bar — shows when fist is being held
        if fist_progress > 0.0:
            bar_w = 200
            filled = int(bar_w * fist_progress)
            bar_y = by + 14
            cv2.rectangle(img, (bx, bar_y), (bx + bar_w, bar_y + 6), (40, 40, 60), -1)
            r = int(255 * fist_progress)
            g = int(100 * (1 - fist_progress))
            cv2.rectangle(img, (bx, bar_y), (bx + filled, bar_y + 6), (0, g, r), -1)
            cv2.putText(img, "HOLD TO ERASE", (bx, bar_y + 20),
                        self.font, 0.38, (180, 80, 80), 1, cv2.LINE_AA)

    # ── Key binds (bottom right) ───────────────────────────────────
    def _draw_keybinds(self, img):
        hints = ["M-mode  C-clear  S-save  Z-undo  Q-quit"]
        x = self.w - 340
        y = self.h - 12
        overlay = img.copy()
        cv2.rectangle(overlay, (x - 6, y - 18), (self.w - 4, y + 4),
                      (10, 10, 20), -1)
        cv2.addWeighted(overlay, 0.65, img, 0.35, 0, img)
        for i, h in enumerate(hints):
            cv2.putText(img, h, (x, y - i * 18),
                        self.font, 0.42, (100, 100, 120), 1, cv2.LINE_AA)
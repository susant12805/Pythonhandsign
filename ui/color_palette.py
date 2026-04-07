"""
Color palette — horizontal strip at the bottom of the canvas.
Hovering with pointer changes the active color.
"""

import cv2
import numpy as np


PALETTE = [
    (0,   220, 255),   # Cyan
    (0,   255, 100),   # Green
    (255, 200,   0),   # Yellow
    (255,  80,  80),   # Red
    (200,  80, 255),   # Purple
    (255, 140,   0),   # Orange
    (255, 255, 255),   # White
    (150, 220, 255),   # Sky
    (255,  20, 147),   # Pink
    (50,  205,  50),   # Lime
]

SWATCH_W = 46
SWATCH_H = 28
PAD = 6


class ColorPalette:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        total_w = len(PALETTE) * (SWATCH_W + PAD) - PAD
        self.origin_x = (width - total_w) // 2
        self.origin_y = height - SWATCH_H - 10

    def _swatch_rect(self, idx):
        x = self.origin_x + idx * (SWATCH_W + PAD)
        y = self.origin_y
        return x, y, x + SWATCH_W, y + SWATCH_H

    def check_hover(self, pos, gesture):
        if gesture not in ("pinch", "point", "idle"):
            return None
        px, py = int(pos[0]), int(pos[1])
        for i, color in enumerate(PALETTE):
            x0, y0, x1, y1 = self._swatch_rect(i)
            if x0 <= px <= x1 and y0 <= py <= y1:
                return color
        return None

    def draw(self, img, active_color):
        for i, color in enumerate(PALETTE):
            x0, y0, x1, y1 = self._swatch_rect(i)
            # Background
            overlay = img.copy()
            cv2.rectangle(overlay, (x0, y0), (x1, y1), color, -1)
            cv2.addWeighted(overlay, 0.85, img, 0.15, 0, img)

            # Border
            border_col = (255, 255, 255) if color == active_color else (60, 60, 80)
            thickness = 3 if color == active_color else 1
            cv2.rectangle(img, (x0, y0), (x1, y1), border_col, thickness)

        # Label
        cv2.putText(img, "COLOR", (self.origin_x - 56, self.origin_y + 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (100, 100, 130), 1, cv2.LINE_AA)

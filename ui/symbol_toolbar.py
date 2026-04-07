"""
Symbol toolbar — vertical strip on the right side.
Hovering selects the active symbol type to stamp/draw.
"""

import cv2
import numpy as np


SYMBOLS = [
    ("freehand", "✏ Free"),
    ("circle",   "○ Circle"),
    ("square",   "□ Square"),
    ("triangle", "△ Triangle"),
    ("arrow",    "→ Arrow"),
    ("star",     "★ Star"),
    ("heart",    "♥ Heart"),
    ("infinity", "∞ Infinity"),
    ("sum",      "Σ Sum"),
    ("pi",       "π  Pi"),
    ("sqrt",     "√ Sqrt"),
]

BTN_W = 100
BTN_H = 38
PAD = 4
MARGIN_RIGHT = 10


class SymbolToolbar:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        total_h = len(SYMBOLS) * (BTN_H + PAD)
        self.origin_x = width - BTN_W - MARGIN_RIGHT
        self.origin_y = (height - total_h) // 2

    def _btn_rect(self, idx):
        x = self.origin_x
        y = self.origin_y + idx * (BTN_H + PAD)
        return x, y, x + BTN_W, y + BTN_H

    def check_hover(self, pos, gesture):
        if gesture not in ("pinch", "point", "idle"):
            return None
        px, py = int(pos[0]), int(pos[1])
        for i, (sym_id, _) in enumerate(SYMBOLS):
            x0, y0, x1, y1 = self._btn_rect(i)
            if x0 <= px <= x1 and y0 <= py <= y1:
                return sym_id
        return None

    def draw(self, img, active_symbol):
        for i, (sym_id, label) in enumerate(SYMBOLS):
            x0, y0, x1, y1 = self._btn_rect(i)
            is_active = (sym_id == active_symbol)

            # Background fill
            bg = (30, 30, 50) if not is_active else (40, 60, 90)
            overlay = img.copy()
            cv2.rectangle(overlay, (x0, y0), (x1, y1), bg, -1)
            cv2.addWeighted(overlay, 0.82, img, 0.18, 0, img)

            # Border
            border_col = (0, 200, 255) if is_active else (55, 55, 75)
            thickness = 2 if is_active else 1
            cv2.rectangle(img, (x0, y0), (x1, y1), border_col, thickness)

            # Label text
            txt_col = (0, 220, 255) if is_active else (160, 160, 180)
            cv2.putText(img, label, (x0 + 6, y0 + 24),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.44, txt_col, 1, cv2.LINE_AA)

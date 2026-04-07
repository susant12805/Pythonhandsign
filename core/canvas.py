"""
Canvas — stores all drawn symbols and renders them onto an image.
"""

import cv2
import numpy as np
import time
import os

from symbols.renderer import SymbolRenderer


class DrawnSymbol:
    _id_counter = 0

    def __init__(self, points, color, symbol_type):
        DrawnSymbol._id_counter += 1
        self.id = DrawnSymbol._id_counter
        self.points = points          # list of (x,y)
        self.color = color
        self.symbol_type = symbol_type
        self.created_at = time.time()
        # Bounding box centre (for moving)
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        self.cx = int(np.mean(xs))
        self.cy = int(np.mean(ys))

    def move_to(self, new_cx, new_cy):
        dx = new_cx - self.cx
        dy = new_cy - self.cy
        self.points = [(p[0] + dx, p[1] + dy) for p in self.points]
        self.cx = new_cx
        self.cy = new_cy

    def distance_to(self, pos):
        return ((self.cx - pos[0]) ** 2 + (self.cy - pos[1]) ** 2) ** 0.5


class Canvas:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.symbols: list[DrawnSymbol] = []
        self.renderer = SymbolRenderer()

    # ── Symbol management ──────────────────────────────────────────
    def add_stroke(self, points, color, symbol_type):
        """Recognise & store a symbol from a list of points."""
        if len(points) < 2:
            return
        # Snap/recognise if not freehand
        if symbol_type != "freehand":
            points = self.renderer.snap_points(points, symbol_type)
        sym = DrawnSymbol(points, color, symbol_type)
        self.symbols.append(sym)

    def undo(self):
        if self.symbols:
            self.symbols.pop()

    def clear(self):
        self.symbols.clear()

    def select_nearest(self, pos, max_dist=120):
        if not self.symbols:
            return None
        closest = min(self.symbols, key=lambda s: s.distance_to(pos))
        if closest.distance_to(pos) < max_dist:
            return closest.id
        return None

    def move_symbol(self, sym_id, pos):
        for s in self.symbols:
            if s.id == sym_id:
                s.move_to(int(pos[0]), int(pos[1]))
                break

    # ── Rendering ──────────────────────────────────────────────────
    def render(self, live_points=None, live_color=(0, 220, 255),
               live_symbol="freehand", selected_id=None):
        img = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        img[:] = (12, 12, 20)    # near-black background

        # Draw a subtle grid
        self._draw_grid(img)

        # Draw stored symbols
        for sym in self.symbols:
            is_selected = (sym.id == selected_id)
            self.renderer.draw(img, sym.points, sym.color,
                                sym.symbol_type, selected=is_selected)

        # Draw live (in-progress) stroke
        if live_points and len(live_points) > 1:
            self.renderer.draw_live(img, live_points, live_color, live_symbol)

        return img

    def _draw_grid(self, img):
        step = 60
        for x in range(0, self.width, step):
            cv2.line(img, (x, 0), (x, self.height), (25, 25, 38), 1)
        for y in range(0, self.height, step):
            cv2.line(img, (0, y), (self.width, y), (25, 25, 38), 1)

    def save_png(self):
        img = self.render()
        ts = int(time.time())
        path = os.path.join(os.path.expanduser("~"), f"gesture_canvas_{ts}.png")
        cv2.imwrite(path, img)
        return path

"""
Symbol renderer — draws each symbol type onto a CV2 image.
Also snaps raw freehand strokes into clean geometric shapes.
"""

import cv2
import numpy as np
import math


# Thickness helpers
STROKE = 3
LIVE_STROKE = 2
SELECTED_GLOW = 6


class SymbolRenderer:

    # ── Snap raw points → clean geometry ──────────────────────────
    def snap_points(self, points, symbol_type):
        """Convert raw freehand points to the idealised shape."""
        if len(points) < 2:
            return points

        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        cx = int(np.mean(xs))
        cy = int(np.mean(ys))
        w = max(xs) - min(xs)
        h = max(ys) - min(ys)
        r = max(int(max(w, h) / 2), 20)
        x0, y0 = min(xs), min(ys)
        x1, y1 = max(xs), max(ys)

        sym = symbol_type.lower()

        if sym == "circle":
            n = 64
            return [(int(cx + r * math.cos(2 * math.pi * i / n)),
                     int(cy + r * math.sin(2 * math.pi * i / n)))
                    for i in range(n + 1)]

        elif sym == "square":
            side = max(w, h)
            hx = side // 2
            return [(cx - hx, cy - hx), (cx + hx, cy - hx),
                    (cx + hx, cy + hx), (cx - hx, cy + hx),
                    (cx - hx, cy - hx)]

        elif sym == "triangle":
            return [(cx, y0),
                    (x1, y1),
                    (x0, y1),
                    (cx, y0)]

        elif sym == "arrow":
            # Horizontal arrow pointing right
            aw = max(w, 60)
            ah = max(h // 3, 20)
            shaft_y = cy
            head_x = cx + aw // 2
            tail_x = cx - aw // 2
            return [
                (tail_x, shaft_y),
                (head_x - ah, shaft_y),
                (head_x - ah, shaft_y - ah),
                (head_x, shaft_y),
                (head_x - ah, shaft_y + ah),
                (head_x - ah, shaft_y),
            ]

        elif sym == "star":
            return self._star_points(cx, cy, r, r // 2, 5)

        elif sym in ("sum", "sigma"):
            return self._sigma_points(cx, cy, r)

        elif sym == "infinity":
            return self._infinity_points(cx, cy, r)

        elif sym == "pi":
            return self._pi_points(cx, cy, r)

        elif sym == "sqrt":
            return self._sqrt_points(cx, cy, r)

        elif sym == "heart":
            return self._heart_points(cx, cy, r)

        # Default: return raw points
        return points

    # ── Draw a finalised symbol ────────────────────────────────────
    def draw(self, img, points, color, symbol_type, selected=False):
        if len(points) < 2:
            return

        if selected:
            # Glow outline
            self._draw_polyline(img, points, (255, 255, 255), SELECTED_GLOW, alpha=0.35)

        self._draw_polyline(img, points, color, STROKE)

        # Extra fill for closed shapes
        if symbol_type in ("circle", "square", "triangle", "star", "heart"):
            self._fill_poly(img, points, color, alpha=0.18)

        if selected:
            # Draw selection indicator at centre
            xs = [p[0] for p in points]
            ys = [p[1] for p in points]
            cx, cy = int(np.mean(xs)), int(np.mean(ys))
            cv2.circle(img, (cx, cy), 8, (255, 255, 255), 2)

    def draw_live(self, img, points, color, symbol_type):
        """Draw in-progress stroke with a glowing trail effect."""
        n = len(points)
        for i in range(1, n):
            alpha = i / n
            c = tuple(int(ch * alpha) for ch in color)
            thickness = max(1, int(LIVE_STROKE * alpha))
            cv2.line(img,
                     (int(points[i-1][0]), int(points[i-1][1])),
                     (int(points[i][0]),   int(points[i][1])),
                     c, thickness, cv2.LINE_AA)

    # ── Internal drawing helpers ───────────────────────────────────
    def _draw_polyline(self, img, points, color, thickness, alpha=1.0):
        pts = np.array([(int(p[0]), int(p[1])) for p in points], dtype=np.int32)
        if alpha < 1.0:
            overlay = img.copy()
            cv2.polylines(overlay, [pts], False, color, thickness, cv2.LINE_AA)
            cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0, img)
        else:
            cv2.polylines(img, [pts], False, color, thickness, cv2.LINE_AA)

    def _fill_poly(self, img, points, color, alpha=0.2):
        pts = np.array([(int(p[0]), int(p[1])) for p in points], dtype=np.int32)
        overlay = img.copy()
        cv2.fillPoly(overlay, [pts], color)
        cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0, img)

    # ── Shape generators ──────────────────────────────────────────
    def _star_points(self, cx, cy, outer, inner, n=5):
        pts = []
        for i in range(2 * n):
            angle = math.pi / n * i - math.pi / 2
            r = outer if i % 2 == 0 else inner
            pts.append((int(cx + r * math.cos(angle)),
                        int(cy + r * math.sin(angle))))
        pts.append(pts[0])
        return pts

    def _sigma_points(self, cx, cy, r):
        """Approximate Σ (sigma/sum) as line segments."""
        s = r
        return [
            (cx + s,  cy - s),
            (cx - s,  cy - s),
            (cx,      cy),
            (cx - s,  cy + s),
            (cx + s,  cy + s),
        ]

    def _infinity_points(self, cx, cy, r):
        pts = []
        steps = 120
        for i in range(steps + 1):
            t = 2 * math.pi * i / steps
            denom = 1 + math.sin(t) ** 2
            x = int(cx + r * math.cos(t) / denom)
            y = int(cy + r * math.sin(t) * math.cos(t) / denom)
            pts.append((x, y))
        return pts

    def _pi_points(self, cx, cy, r):
        """Approximate π as line segments."""
        s = r
        return [
            (cx - s,     cy - s),
            (cx + s,     cy - s),
            None,
            (cx - s//3,  cy - s),
            (cx - s//3,  cy + s),
            None,
            (cx + s//3,  cy - s),
            (cx + s//3,  cy + s),
        ]

    def _sqrt_points(self, cx, cy, r):
        s = r
        return [
            (cx - s,     cy),
            (cx - s//2,  cy + s//2),
            (cx,         cy - s),
            (cx + s,     cy - s),
        ]

    def _heart_points(self, cx, cy, r):
        pts = []
        steps = 64
        for i in range(steps + 1):
            t = 2 * math.pi * i / steps
            x = int(cx + r * 0.9 * math.sin(t) ** 3)
            y = int(cy - r * (0.85 * math.cos(t) -
                               0.35 * math.cos(2*t) -
                               0.15 * math.cos(3*t) -
                               0.07 * math.cos(4*t)))
            pts.append((x, y))
        return pts

    # ── Multi-segment draw (for pi, etc.) ─────────────────────────
    def draw(self, img, points, color, symbol_type, selected=False):
        if len(points) < 2:
            return

        # Split on None separators (multi-segment symbols)
        segments = []
        seg = []
        for p in points:
            if p is None:
                if seg:
                    segments.append(seg)
                seg = []
            else:
                seg.append(p)
        if seg:
            segments.append(seg)

        if not segments:
            return

        if selected:
            for seg in segments:
                if len(seg) >= 2:
                    self._draw_polyline(img, seg, (255, 255, 255), SELECTED_GLOW, alpha=0.35)

        for seg in segments:
            if len(seg) >= 2:
                self._draw_polyline(img, seg, color, STROKE)

        if symbol_type in ("circle", "square", "triangle", "star", "heart"):
            for seg in segments:
                if len(seg) >= 3:
                    self._fill_poly(img, seg, color, alpha=0.18)

        if selected:
            all_pts = [p for seg in segments for p in seg]
            if all_pts:
                xs = [p[0] for p in all_pts]
                ys = [p[1] for p in all_pts]
                cv2.circle(img, (int(np.mean(xs)), int(np.mean(ys))), 8, (255, 255, 255), 2)

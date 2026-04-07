"""
Core application class - orchestrates all modules.
"""

import cv2
import numpy as np
import time

from core.hand_tracker import HandTracker
from core.mouse_tracker import MouseTracker
from core.canvas import Canvas
from core.gesture_detector import GestureDetector
from core.shadow_clone import ShadowCloneSystem
from ui.hud import HUD
from ui.color_palette import ColorPalette
from ui.symbol_toolbar import SymbolToolbar


class GestureCanvasApp:
    def __init__(self):
        self.width  = 1280
        self.height = 720

        self.use_webcam = True
        self.cap = None

        self.hand_tracker     = HandTracker()
        self.mouse_tracker    = MouseTracker(self.width, self.height)
        self.gesture_detector = GestureDetector()
        self.canvas           = Canvas(self.width, self.height)
        self.shadow_clone     = ShadowCloneSystem(self.width, self.height)

        self.hud            = HUD(self.width, self.height)
        self.color_palette  = ColorPalette(self.width, self.height)
        self.symbol_toolbar = SymbolToolbar(self.width, self.height)

        self.current_color     = (0, 220, 255)
        self.current_symbol    = "freehand"
        self.mode              = "idle"
        self.fps               = 0
        self._last_time        = time.time()
        self._drawing_points   = []
        self._prev_pinch_pos   = None
        self._selected_symbol_id = None

    # ------------------------------------------------------------------
    def _init_webcam(self):
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            print("⚠️  Webcam not found — switching to mouse mode.")
            self.use_webcam = False
            self.cap = None
        else:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            print("✅ Webcam opened.")

    def _grab_frame(self):
        if self.use_webcam and self.cap:
            ret, frame = self.cap.read()
            if ret:
                return cv2.flip(frame, 1)
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        frame[:] = (18, 18, 28)
        return frame

    def _compute_fps(self):
        now = time.time()
        self.fps = 1.0 / max(now - self._last_time, 1e-6)
        self._last_time = now

    # ------------------------------------------------------------------
    def _process_frame(self, frame):

        # ── 1. Hand detection ────────────────────────────────────────
        if self.use_webcam and self.cap:
            landmarks, annotated = self.hand_tracker.process(frame)
            pointer = self.hand_tracker.get_index_tip(landmarks)
            all_lm  = self.hand_tracker.all_landmarks
        else:
            landmarks = None
            annotated = frame.copy()
            pointer   = self.mouse_tracker.get_position()
            all_lm    = []

        # ── 2. Shadow Clone sign check ───────────────────────────────
        jutsu_triggered = False
        if self.use_webcam and len(all_lm) == 2:
            if self.shadow_clone.check_sign(all_lm) and self.shadow_clone.ready:
                self.shadow_clone.trigger(frame)
                jutsu_triggered = True

        # ── 3. Gesture (primary hand) ────────────────────────────────
        gesture = self.gesture_detector.detect(landmarks, self.use_webcam,
                                               self.mouse_tracker)

        # ── 4. UI interactions ───────────────────────────────────────
        if pointer and not jutsu_triggered:
            color_hit = self.color_palette.check_hover(pointer, gesture)
            if color_hit:
                self.current_color = color_hit
            sym_hit = self.symbol_toolbar.check_hover(pointer, gesture)
            if sym_hit:
                self.current_symbol = sym_hit

        # ── 5. Gesture actions ───────────────────────────────────────
        if gesture == "pinch" and pointer:
            self.mode = "drawing"
            self._drawing_points.append(pointer)
            self._prev_pinch_pos = pointer

        elif gesture == "open_hand" and pointer:
            if self.mode == "drawing" and len(self._drawing_points) > 1:
                self.canvas.add_stroke(self._drawing_points,
                                       self.current_color,
                                       self.current_symbol)
                self._drawing_points = []
            if self._selected_symbol_id is not None:
                self.mode = "moving"
                self.canvas.move_symbol(self._selected_symbol_id, pointer)
            else:
                self.mode = "idle"

        elif gesture == "peace" and pointer:
            self._selected_symbol_id = self.canvas.select_nearest(pointer)
            self.mode = "selecting"

        elif gesture == "fist":
            self.canvas.undo()
            self._selected_symbol_id = None
            self.mode = "idle"

        elif gesture == "idle":
            if self.mode == "drawing" and len(self._drawing_points) > 1:
                self.canvas.add_stroke(self._drawing_points,
                                       self.current_color,
                                       self.current_symbol)
            self._drawing_points   = []
            self._selected_symbol_id = None
            self.mode = "idle"

        # ── 6. Compose frame ─────────────────────────────────────────
        canvas_img = self.canvas.render(
            live_points  = self._drawing_points,
            live_color   = self.current_color,
            live_symbol  = self.current_symbol,
            selected_id  = self._selected_symbol_id,
        )

        if self.use_webcam:
            blended = cv2.addWeighted(annotated, 0.45, canvas_img, 0.85, 0)
        else:
            blended = canvas_img

        # ── 7. Shadow clone overlay ──────────────────────────────────
        self.shadow_clone.update_and_draw(blended)

        # ── 8. Sign progress indicator ───────────────────────────────
        if self.use_webcam and len(all_lm) == 2:
            self._draw_jutsu_indicator(blended)

        # ── 9. UI overlays ───────────────────────────────────────────
        self.color_palette.draw(blended, self.current_color)
        self.symbol_toolbar.draw(blended, self.current_symbol)
        self.hud.draw(blended,
                      fps=self.fps,
                      mode=self.mode,
                      gesture=gesture,
                      webcam=self.use_webcam,
                      color=self.current_color,
                      pointer=pointer,
                      fist_progress=self.gesture_detector.fist_progress)

        if pointer:
            self._draw_cursor(blended, pointer, gesture)

        return blended

    # ------------------------------------------------------------------
    def _draw_jutsu_indicator(self, frame):
        """Show a charging bar when Shadow Clone sign is being held."""
        prog = self.shadow_clone.sign_progress
        if prog <= 0:
            return
        bx, by = self.width//2 - 120, 48
        bw = 240
        # Background
        cv2.rectangle(frame, (bx, by), (bx+bw, by+18), (20, 20, 40), -1)
        # Fill — orange/red like chakra
        fill = int(bw * prog)
        r = 255
        g = int(140 * (1-prog))
        cv2.rectangle(frame, (bx, by), (bx+fill, by+18), (0, g, r), -1)
        cv2.rectangle(frame, (bx, by), (bx+bw, by+18), (100, 100, 150), 1)
        # Label
        label = "KAGE BUNSHIN NO JUTSU..." if prog < 1.0 else "💨 JUTSU!"
        cv2.putText(frame, label, (bx, by-6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 180, 255), 1, cv2.LINE_AA)

    # ------------------------------------------------------------------
    def _draw_cursor(self, frame, pos, gesture):
        x, y = int(pos[0]), int(pos[1])
        if gesture == "pinch":
            cv2.circle(frame, (x, y), 10, self.current_color, -1)
            cv2.circle(frame, (x, y), 12, (255, 255, 255), 1)
        elif gesture == "open_hand":
            cv2.circle(frame, (x, y), 14, (100, 255, 100), 2)
            cv2.drawMarker(frame, (x, y), (100, 255, 100),
                           cv2.MARKER_CROSS, 16, 1)
        elif gesture == "peace":
            cv2.circle(frame, (x, y), 12, (255, 200, 0), 2)
        else:
            cv2.circle(frame, (x, y), 7, (200, 200, 200), 1)

    # ------------------------------------------------------------------
    def run(self):
        self._init_webcam()
        cv2.namedWindow("GestureCanvas", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("GestureCanvas", self.width, self.height)
        cv2.setMouseCallback("GestureCanvas", self.mouse_tracker.callback)

        print("\n▶  Running — press Q to quit, M to toggle webcam/mouse.")
        print("🥷 Shadow Clone: cross both index fingers like Naruto!\n")

        while True:
            frame = self._grab_frame()
            self._compute_fps()
            output = self._process_frame(frame)
            cv2.imshow("GestureCanvas", output)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('m'):
                self.use_webcam = not self.use_webcam
                if self.use_webcam and self.cap is None:
                    self._init_webcam()
                print(f"  Mode: {'Webcam' if self.use_webcam else 'Mouse'}")
            elif key == ord('c'):
                self.canvas.clear()
                print("  Canvas cleared.")
            elif key == ord('s'):
                path = self.canvas.save_png()
                print(f"  Saved → {path}")
            elif key == ord('z'):
                self.canvas.undo()
            elif key == ord('n'):
                # Manual jutsu trigger for testing
                self.shadow_clone.trigger(frame)
                print("  [N] Jutsu triggered manually!")

        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        print("\nGestureCanvas closed. Bye! 🎨")
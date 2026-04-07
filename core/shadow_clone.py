"""
Shadow Clone Jutsu 🥷
======================
Detects the Naruto cross-finger hand sign using both hands,
then stamps clones of the user's face all over the screen
with a smoke-puff echo/delay effect.

Sign detection:
  Both hands visible + both index fingers forming an X cross shape
  → held for ~0.5s → JUTSU ACTIVATED 💨
"""

import cv2
import numpy as np
import random
import time


# ── Clone appearance ────────────────────────────────────────────────────
CLONE_COUNT       = 8      # how many clones to spawn
CLONE_DELAY_SEC   = 0.18   # seconds between each clone popping in
CLONE_DURATION    = 4.0    # seconds clones stay visible
SIGN_HOLD_FRAMES  = 14     # frames sign must be held to trigger


class Clone:
    """A single face clone instance."""
    def __init__(self, face_img, x, y, size, appear_at):
        self.face_img  = face_img       # cropped face BGR image
        self.x         = x              # centre x
        self.y         = y              # centre y
        self.size      = size           # display size (square)
        self.appear_at = appear_at      # time.time() when it should pop in
        self.born_at   = None           # set when it actually appears
        self.alpha     = 0.0            # current opacity
        self.alive     = True
        # Random slight rotation
        self.angle     = random.uniform(-25, 25)
        # Smoke puff state
        self.smoke_r   = 0
        self.smoke_max = size // 2 + 20

    def update(self, now):
        if now < self.appear_at:
            return   # not time yet

        if self.born_at is None:
            self.born_at = now
            self.smoke_r = self.smoke_max  # start smoke big

        age = now - self.born_at

        # Smoke shrinks away
        self.smoke_r = max(0, int(self.smoke_max * (1 - age / 0.4)))

        # Face fades in quickly then stays
        if age < 0.3:
            self.alpha = age / 0.3
        elif age < CLONE_DURATION - 0.5:
            self.alpha = 1.0
        elif age < CLONE_DURATION:
            self.alpha = 1.0 - (age - (CLONE_DURATION - 0.5)) / 0.5
        else:
            self.alive = False
            self.alpha = 0.0

    def draw(self, frame):
        if self.born_at is None or self.alpha <= 0:
            return

        h, w = frame.shape[:2]
        s = self.size

        # ── Smoke puff ────────────────────────────────────────────
        if self.smoke_r > 0:
            smoke_alpha = max(0.0, 1.0 - (self.smoke_max - self.smoke_r) / self.smoke_max)
            overlay = frame.copy()
            cv2.circle(overlay, (self.x, self.y), self.smoke_r,
                       (200, 200, 200), -1)
            cv2.addWeighted(overlay, smoke_alpha * 0.55, frame,
                            1 - smoke_alpha * 0.55, 0, frame)

        # ── Face image ────────────────────────────────────────────
        if self.face_img is None:
            return

        # Resize face to target size
        face = cv2.resize(self.face_img, (s, s))

        # Rotate slightly
        if self.angle != 0:
            M = cv2.getRotationMatrix2D((s//2, s//2), self.angle, 1.0)
            face = cv2.warpAffine(face, M, (s, s))

        # Add orange Naruto-style glow border
        glow = frame.copy()
        cv2.circle(glow, (self.x, self.y), s//2 + 6, (0, 140, 255), -1)
        cv2.addWeighted(glow, self.alpha * 0.5, frame, 1 - self.alpha * 0.5, 0, frame)

        # Paste face as circle crop
        x0 = self.x - s // 2
        y0 = self.y - s // 2
        x1 = x0 + s
        y1 = y0 + s

        # Clamp to frame bounds
        fx0 = max(0, x0); fy0 = max(0, y0)
        fx1 = min(w, x1); fy1 = min(h, y1)
        if fx0 >= fx1 or fy0 >= fy1:
            return

        crop = face[fy0-y0:fy0-y0+(fy1-fy0), fx0-x0:fx0-x0+(fx1-fx0)]
        if crop.size == 0:
            return

        # Circular mask
        mask = np.zeros((fy1-fy0, fx1-fx0), dtype=np.float32)
        cx_m = (fx1-fx0) // 2
        cy_m = (fy1-fy0) // 2
        cv2.circle(mask, (cx_m, cy_m), min(cx_m, cy_m), 1.0, -1)
        mask = mask * self.alpha

        region = frame[fy0:fy1, fx0:fx1].astype(np.float32)
        crop_f = crop.astype(np.float32)
        mask3 = mask[:, :, np.newaxis]

        blended = region * (1 - mask3) + crop_f * mask3
        frame[fy0:fy1, fx0:fx1] = blended.astype(np.uint8)

        # Naruto headband-style label
        label_y = fy1 + 16
        if label_y < h:
            cv2.putText(frame, "KAGE BUNSHIN!", (fx0, label_y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38,
                        (0, 180, 255), 1, cv2.LINE_AA)


class ShadowCloneSystem:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.clones: list[Clone] = []
        self._sign_counter = 0
        self._jutsu_active = False
        self._last_face = None          # last captured face crop
        self._flash_until = 0           # white flash end time
        self._jutsu_cooldown = 0        # prevent re-trigger spam

    # ── Face capture ──────────────────────────────────────────────
    def capture_face(self, frame):
        """Detect & store the face from current frame."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        faces = cascade.detectMultiScale(gray, 1.1, 5, minSize=(60, 60))
        if len(faces) > 0:
            x, y, fw, fh = faces[0]
            # Expand crop slightly
            pad = int(fh * 0.15)
            x  = max(0, x - pad)
            y  = max(0, y - pad)
            fw = min(self.w - x, fw + 2*pad)
            fh = min(self.h - y, fh + 2*pad)
            self._last_face = frame[y:y+fh, x:x+fw].copy()
            return True
        return False

    # ── Sign detection ────────────────────────────────────────────
    def check_sign(self, all_landmarks):
        """
        Returns True if Shadow Clone sign detected.
        Requires 2 hands with index fingers forming an X.
        all_landmarks: list of landmark lists (one per hand)
        """
        if len(all_landmarks) < 2:
            self._sign_counter = 0
            return False

        # Get both index fingertips
        tips = [lm[8] for lm in all_landmarks]   # index tip = landmark 8
        mcps = [lm[5] for lm in all_landmarks]   # index MCP = landmark 5

        # Vector for each index finger
        v0 = (tips[0][0]-mcps[0][0], tips[0][1]-mcps[0][1])
        v1 = (tips[1][0]-mcps[1][0], tips[1][1]-mcps[1][1])

        # Cross product — opposite signs means they cross
        cross = v0[0]*v1[1] - v0[1]*v1[0]

        # Also check fingers are actually pointing (not curled)
        len0 = (v0[0]**2 + v0[1]**2)**0.5
        len1 = (v1[0]**2 + v1[1]**2)**0.5

        if len0 < 20 or len1 < 20:
            self._sign_counter = 0
            return False

        # Fingers cross if cross product is large and opposite-ish direction
        if abs(cross) > 800:
            self._sign_counter += 1
        else:
            self._sign_counter = max(0, self._sign_counter - 1)

        return self._sign_counter >= SIGN_HOLD_FRAMES

    # ── Spawn clones ──────────────────────────────────────────────
    def spawn_clones(self, face_img):
        """Create CLONE_COUNT clones at random positions."""
        self.clones.clear()
        now = time.time()

        # Positions spread across screen (avoid edges)
        margin = 100
        positions = []
        for _ in range(CLONE_COUNT * 4):   # over-generate, pick non-overlapping
            x = random.randint(margin, self.w - margin)
            y = random.randint(margin, self.h - margin)
            # Check no overlap with existing
            ok = all(abs(x-px) > 130 or abs(y-py) > 130 for px, py in positions)
            if ok:
                positions.append((x, y))
            if len(positions) >= CLONE_COUNT:
                break

        for i, (x, y) in enumerate(positions[:CLONE_COUNT]):
            size = random.randint(90, 140)
            appear_at = now + i * CLONE_DELAY_SEC
            self.clones.append(Clone(face_img, x, y, size, appear_at))

        self._flash_until = now + 0.12   # white flash

    # ── Update & draw ─────────────────────────────────────────────
    def update_and_draw(self, frame):
        now = time.time()

        # White flash on activation
        if now < self._flash_until:
            alpha = 1.0 - (now - (self._flash_until - 0.12)) / 0.12
            overlay = np.ones_like(frame) * 255
            cv2.addWeighted(overlay, min(alpha, 0.7), frame,
                            1 - min(alpha, 0.7), 0, frame)

        # Update & draw each clone
        self.clones = [c for c in self.clones if c.alive or c.born_at is None]
        for clone in self.clones:
            clone.update(now)
            clone.draw(frame)

        # Tick cooldown
        if self._jutsu_cooldown > 0:
            self._jutsu_cooldown -= 1

    @property
    def is_active(self):
        return any(c.alive for c in self.clones)

    @property
    def ready(self):
        return self._jutsu_cooldown == 0

    def trigger(self, frame):
        """Call when sign is confirmed."""
        if not self.ready:
            return
        face_found = self.capture_face(frame)
        face = self._last_face if face_found or self._last_face is not None else None
        if face is None:
            # Fallback: use centre crop of frame
            h, w = frame.shape[:2]
            s = min(h, w) // 3
            face = frame[h//2-s//2:h//2+s//2, w//2-s//2:w//2+s//2].copy()
        self.spawn_clones(face)
        self._sign_counter = 0
        self._jutsu_cooldown = 60   # ~2s cooldown before re-trigger
        print("💨 Kage Bunshin no Jutsu!")

    @property
    def sign_progress(self):
        return min(self._sign_counter / SIGN_HOLD_FRAMES, 1.0)
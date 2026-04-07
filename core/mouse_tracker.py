"""
Mouse tracker — simulates hand gestures via mouse buttons.

Left button held  → pinch (draw)
Right button held → open_hand (move)
Middle click      → fist (erase last)
No button         → idle
"""


class MouseTracker:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.x = width // 2
        self.y = height // 2
        self._left = False
        self._right = False
        self._middle_clicked = False

    def callback(self, event, x, y, flags, param):
        import cv2
        self.x = x
        self.y = y

        if event == cv2.EVENT_LBUTTONDOWN:
            self._left = True
        elif event == cv2.EVENT_LBUTTONUP:
            self._left = False

        elif event == cv2.EVENT_RBUTTONDOWN:
            self._right = True
        elif event == cv2.EVENT_RBUTTONUP:
            self._right = False

        elif event == cv2.EVENT_MBUTTONDOWN:
            self._middle_clicked = True

    def get_position(self):
        return (self.x, self.y)

    def get_gesture(self):
        if self._middle_clicked:
            self._middle_clicked = False
            return "fist"
        if self._left:
            return "pinch"
        if self._right:
            return "open_hand"
        return "idle"

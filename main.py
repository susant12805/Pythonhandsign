"""
GestureCanvas - Draw symbols with your hand
============================================
Controls:
  - PINCH (thumb + index finger close): Draw mode
  - OPEN HAND: Move/drag selected symbol
  - INDEX FINGER ONLY: Pointer/select mode
  - FIST: Erase last symbol
  - PEACE ✌️ : Select nearest symbol

Keyboard:
  M - Toggle between webcam / mouse mode
  C - Clear canvas
  S - Save canvas as PNG
  Q - Quit
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from core.app import GestureCanvasApp


def main():
    print("=" * 50)
    print("  🎨 GestureCanvas — Draw with your hands!")
    print("=" * 50)
    print(__doc__)
    app = GestureCanvasApp()
    app.run()


if __name__ == "__main__":
    main()

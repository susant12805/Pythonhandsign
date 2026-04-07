# 🎨 GestureCanvas

Draw symbols in the air using your webcam and hand gestures — or use the mouse if no camera is available.

---

## Features

- **Freehand drawing** with your index finger
- **Snap-to-shape**: circle, square, triangle, arrow, star, heart
- **Math symbols**: Σ (sum), π (pi), √ (sqrt), ∞ (infinity)
- **Move** any symbol by grabbing it with an open hand
- **Select & recolor** symbols
- **Undo / Clear / Save** canvas as PNG
- **Mouse mode** — no webcam required

---

## Installation

```bash
cd gesture_canvas
pip install -r requirements.txt
```

> **Note**: MediaPipe requires Python 3.8–3.11. On Apple Silicon use:
> `pip install mediapipe-silicon` instead of `mediapipe`.

---

## Run

```bash
python main.py
```

---

## Gesture Controls (Webcam mode)

| Gesture | Action |
|---|---|
| 🤏 **Pinch** — thumb + index close | Draw / stamp |
| ✋ **Open hand** — 3+ fingers up | Move selected symbol |
| ✌️ **Peace** — index + middle only | Select nearest symbol |
| ✊ **Fist** — all fingers curled | Erase last symbol |
| ☝️ **Index only** | Pointer / hover UI |

## Mouse Controls (Mouse mode)

| Mouse | Action |
|---|---|
| Left button held | Draw |
| Right button held | Move symbol |
| Middle click | Erase last |
| Move | Pointer |

---

## Keyboard Shortcuts

| Key | Action |
|---|---|
| `M` | Toggle webcam ↔ mouse mode |
| `C` | Clear canvas |
| `S` | Save canvas as PNG |
| `Z` | Undo last symbol |
| `Q` | Quit |

---

## UI Layout

```
┌─────────────────────────────────────────────┐
│  FPS    GestureCanvas                   CAM │  ← Top bar
│                                             │
│  Canvas area                   ┌──────────┐ │
│  (camera feed + drawings)      │ ✏ Free   │ │
│                                │ ○ Circle │ │  ← Symbol toolbar
│                                │ □ Square │ │    (right side)
│                                │  ...     │ │
│                                └──────────┘ │
│  ✏ DRAWING                                  │  ← Gesture badge
│  ████ ████ ████ ████ ████ ████ ████ ████   │  ← Color palette
└─────────────────────────────────────────────┘
```

---

## Project Structure

```
gesture_canvas/
├── main.py                  Entry point
├── requirements.txt
├── core/
│   ├── app.py               Main orchestrator
│   ├── hand_tracker.py      MediaPipe hand detection
│   ├── gesture_detector.py  Gesture classification
│   ├── mouse_tracker.py     Mouse simulation mode
│   └── canvas.py            Symbol storage & rendering
├── symbols/
│   └── renderer.py          All shape/symbol drawing logic
└── ui/
    ├── hud.py               FPS / mode / hints overlay
    ├── color_palette.py     Color swatches
    └── symbol_toolbar.py    Symbol selector
```

---

## Tips

- Hold your hand **30–60 cm** from the camera for best tracking.
- The color palette and symbol toolbar are interactive — hover your index finger to select.
- Pinch **in place** to stamp a shape at a specific location.
- Use **Peace ✌️** to select a symbol, then **Open Hand** to drag it.

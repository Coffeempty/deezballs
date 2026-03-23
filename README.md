# Ping-Pong Ball Detector

Real-time webcam ping-pong ball detector using pure HSV color-based blob detection in Python and OpenCV. No deep learning, no tracking algorithms — just fast, tunable color masking.

![demo](https://img.shields.io/badge/OpenCV-blob%20detection-blue) ![python](https://img.shields.io/badge/Python-3.10%2B-brightgreen)

---

## What it does

- Captures live frames from your webcam
- Converts to HSV and applies a configurable color mask to isolate the ball
- Cleans up noise with morphological operations (erode + dilate)
- Finds the largest color blob and draws a glow ring, crosshair, corner brackets, and coordinate label
- Shows a live annotated feed and a binary HSV mask window side by side for easy tuning

---

## Requirements

- Python 3.10+
- A webcam (USB or built-in)
- One dependency: `opencv-python`

---

## Installation

### 1. Clone the repo

```bash
git clone https://github.com/mehultotala/deezballs.git
cd deezballs
```

### 2. Create a virtual environment (recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install opencv-python
```

---

## Usage

```bash
# Run with defaults (orange ball, hue 0–25)
python ball_detector.py

# Custom HSV bounds — e.g. yellow ball
python ball_detector.py --hue-low 20 --hue-high 35 --sat-low 80 --val-low 80

# Smaller minimum blob area (ball is far away or small on screen)
python ball_detector.py --min-area 100

# All options
python ball_detector.py --hue-low 0 --hue-high 25 --sat-low 80 --sat-high 255 --val-low 80 --val-high 255 --min-area 200
```

Press **`q`** in either window to quit.

---

## CLI Options

| Argument | Default | Description |
|---|---|---|
| `--hue-low` | `0` | Lower hue bound (0–179 in OpenCV HSV) |
| `--hue-high` | `25` | Upper hue bound |
| `--sat-low` | `80` | Lower saturation bound (0–255) |
| `--sat-high` | `255` | Upper saturation bound |
| `--val-low` | `80` | Lower value/brightness bound (0–255) |
| `--val-high` | `255` | Upper value bound |
| `--min-area` | `200` | Minimum contour area in pixels to qualify as the ball |

---

## Tuning for your ball color

The **HSV Mask** window is your tuning tool — the ball should appear as a solid white blob with the background black.

| Ball color | Hue range (approx) |
|---|---|
| Orange | `0–25` |
| Yellow | `20–35` |
| White | use val-low only, sat-low `0–40` |
| Green | `40–80` |
| Blue | `100–130` |

If lighting is dim or your webcam has low saturation output, lower `--sat-low` and `--val-low` toward `60`.

---

## Platform notes

### Windows
The script uses `CAP_DSHOW` (DirectShow) by default, which is more reliable than the default MSMF backend for USB webcams. If you see a black screen, make sure no other app (Teams, OBS, Windows Camera) has the webcam open — Windows locks cameras exclusively.

### macOS
OpenCV uses `AVFoundation` automatically. Grant camera permission when prompted (System Settings → Privacy & Security → Camera).

### Linux
Make sure your user is in the `video` group:
```bash
sudo usermod -aG video $USER
# log out and back in, then:
python3 ball_detector.py
```

If the camera doesn't open, try installing `v4l-utils` and check available devices:
```bash
sudo apt install v4l-utils
v4l2-ctl --list-devices
```

---

## Project structure

```
deezballs/
└── ball_detector.py   # single-file detector — everything lives here
```

---

## License

MIT

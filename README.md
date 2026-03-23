# Ping-Pong Ball Detector

Real-time webcam ping-pong ball detector using pure HSV color-based blob detection in Python and OpenCV. No deep learning, no tracking algorithms. Just fast, tunable color masking.

![demo](https://img.shields.io/badge/OpenCV-blob%20detection-blue)
![python](https://img.shields.io/badge/Python-3.10%2B-brightgreen)

---

## What it does

* Captures live frames from your webcam
* Converts frames to HSV and applies a configurable color mask
* Cleans noise using morphological operations (erode + dilate)
* Detects the largest blob and overlays:

  * glow ring
  * crosshair
  * corner brackets
  * coordinate label
* Displays:

  * annotated live feed
  * HSV mask window for easy tuning

---

## Requirements

* Python 3.10+
* Webcam (USB or built-in)
* `opencv-python`

---

## Installation

### 1. Clone the repository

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
# Default (orange ball, hue 0–25)
python ball_detector.py

# Yellow ball
python ball_detector.py --hue-low 20 --hue-high 35 --sat-low 80 --val-low 80

# Smaller ball (far away)
python ball_detector.py --min-area 100

# Full control
python ball_detector.py \
  --hue-low 0 --hue-high 25 \
  --sat-low 80 --sat-high 255 \
  --val-low 80 --val-high 255 \
  --min-area 200
```

Press `q` in any window to quit.

---

## CLI Options

| Argument     | Default | Description              |
| ------------ | ------- | ------------------------ |
| `--hue-low`  | 0       | Lower hue bound (0–179)  |
| `--hue-high` | 25      | Upper hue bound          |
| `--sat-low`  | 80      | Lower saturation (0–255) |
| `--sat-high` | 255     | Upper saturation         |
| `--val-low`  | 80      | Lower brightness (0–255) |
| `--val-high` | 255     | Upper brightness         |
| `--min-area` | 200     | Minimum contour area     |

---

## Tuning for your ball

Use the **HSV Mask** window. The ball should appear as a solid white blob on a black background.

| Ball color | Hue range                               |
| ---------- | --------------------------------------- |
| Orange     | 0–25                                    |
| Yellow     | 20–35                                   |
| White      | Use low saturation (0–40), adjust value |
| Green      | 40–80                                   |
| Blue       | 100–130                                 |

If lighting is poor, reduce:

* `--sat-low`
* `--val-low`
  (try values around 60)

---

## Platform notes

### Windows

Uses `CAP_DSHOW` (DirectShow) for better webcam compatibility.
If you see a black screen:

* Close apps like Teams, OBS, or Camera
* Only one app can access the webcam at a time

### macOS

Uses AVFoundation automatically.
Grant camera access in:
System Settings → Privacy & Security → Camera

### Linux

Add your user to the video group:

```bash
sudo usermod -aG video $USER
```

Log out and back in, then run:

```bash
python3 ball_detector.py
```

If the camera still doesn’t open:

```bash
sudo apt install v4l-utils
v4l2-ctl --list-devices
```

---

## Project structure

```bash
deezballs/
└── ball_detector.py
```

Single-file project. Everything lives here.

---

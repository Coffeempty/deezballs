"""
ball_detector.py — Real-time ping-pong ball detector using webcam and HSV color masking.

Usage:
    python ball_detector.py
    python ball_detector.py --hue-low 0 --hue-high 25 --sat-low 80 --val-low 80 --min-area 200

Press 'q' to quit.

Dependencies: opencv-python
    pip install opencv-python
"""

import argparse
import sys
import time
import cv2
import numpy as np

# --- Default HSV config — widened for low-quality webcams and mixed lighting ---
DEFAULT_CONFIG = {
    "hue_low":  0,      # orange starts near hue=0 (red-orange wraps around)
    "hue_high": 25,     # covers yellow-orange too
    "sat_low":  80,     # relaxed for washed-out webcam colors
    "sat_high": 255,
    "val_low":  80,     # relaxed for dim/uneven lighting
    "val_high": 255,
    "min_area": 200,    # smaller default catches the ball further away
}

# Cosmetic constants
COLOR_RING_OUTER  = (0, 220, 255)   # cyan-yellow outer ring
COLOR_RING_INNER  = (255, 255, 255) # white inner ring
COLOR_CROSSHAIR   = (0, 200, 255)
COLOR_DOT         = (0, 200, 255)
COLOR_LABEL_BG    = (0, 0, 0)
COLOR_LABEL_TEXT  = (0, 220, 255)
COLOR_BADGE_BG    = (0, 180, 0)
COLOR_BADGE_TEXT  = (255, 255, 255)
COLOR_NO_DETECT   = (60, 60, 200)


def parse_args() -> dict:
    parser = argparse.ArgumentParser(description="Webcam ping-pong ball detector.")
    parser.add_argument("--hue-low",  type=int, default=DEFAULT_CONFIG["hue_low"],
                        help="Lower hue bound (0–179). Default: %(default)s")
    parser.add_argument("--hue-high", type=int, default=DEFAULT_CONFIG["hue_high"],
                        help="Upper hue bound (0–179). Default: %(default)s")
    parser.add_argument("--sat-low",  type=int, default=DEFAULT_CONFIG["sat_low"],
                        help="Lower saturation bound (0–255). Default: %(default)s")
    parser.add_argument("--sat-high", type=int, default=DEFAULT_CONFIG["sat_high"],
                        help="Upper saturation bound (0–255). Default: %(default)s")
    parser.add_argument("--val-low",  type=int, default=DEFAULT_CONFIG["val_low"],
                        help="Lower value bound (0–255). Default: %(default)s")
    parser.add_argument("--val-high", type=int, default=DEFAULT_CONFIG["val_high"],
                        help="Upper value bound (0–255). Default: %(default)s")
    parser.add_argument("--min-area", type=int, default=DEFAULT_CONFIG["min_area"],
                        help="Minimum blob area in pixels. Default: %(default)s")

    args = parser.parse_args()
    return {
        "hue_low":  args.hue_low,
        "hue_high": args.hue_high,
        "sat_low":  args.sat_low,
        "sat_high": args.sat_high,
        "val_low":  args.val_low,
        "val_high": args.val_high,
        "min_area": args.min_area,
    }


def create_mask(frame: np.ndarray, hsv_lower: np.ndarray, hsv_upper: np.ndarray) -> np.ndarray:
    """Convert frame to HSV, apply color range mask, then erode+dilate to reduce noise."""
    # Mild blur first — helps cheap webcams with noisy sensors
    blurred = cv2.GaussianBlur(frame, (7, 7), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, hsv_lower, hsv_upper)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.erode(mask, kernel, iterations=1)
    mask = cv2.dilate(mask, kernel, iterations=2)

    return mask


def find_largest_blob(mask: np.ndarray, min_area: int) -> tuple[tuple[int, int] | None, float | None]:
    """
    Find contours in the mask and return (center, radius) of the largest one
    that meets the minimum area threshold. Returns (None, None) if none qualify.
    """
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    best_contour = None
    best_area    = 0.0

    for contour in contours:
        area = cv2.contourArea(contour)
        if area >= min_area and area > best_area:
            best_area    = area
            best_contour = contour

    if best_contour is None:
        return None, None

    (cx, cy), radius = cv2.minEnclosingCircle(best_contour)
    return (int(cx), int(cy)), radius


def _draw_text_with_bg(
    img: np.ndarray,
    text: str,
    org: tuple[int, int],
    font_scale: float,
    text_color: tuple,
    bg_color: tuple,
    thickness: int = 1,
    padding: int = 6,
) -> None:
    """Draw text with a filled rectangle background for readability."""
    font = cv2.FONT_HERSHEY_SIMPLEX
    (tw, th), baseline = cv2.getTextSize(text, font, font_scale, thickness)
    x, y = org
    cv2.rectangle(
        img,
        (x - padding, y - th - padding),
        (x + tw + padding, y + baseline + padding),
        bg_color, -1,
    )
    cv2.putText(img, text, org, font, font_scale, text_color, thickness, cv2.LINE_AA)


def _draw_corner_brackets(
    img: np.ndarray,
    cx: int, cy: int, r: int,
    color: tuple,
    thickness: int = 2,
    arm: int = 12,
) -> None:
    """Draw four L-shaped corner brackets around a circular region."""
    x1, y1 = cx - r, cy - r
    x2, y2 = cx + r, cy + r
    corners = [
        ((x1, y1), (x1 + arm, y1), (x1, y1 + arm)),
        ((x2, y1), (x2 - arm, y1), (x2, y1 + arm)),
        ((x1, y2), (x1 + arm, y2), (x1, y2 - arm)),
        ((x2, y2), (x2 - arm, y2), (x2, y2 - arm)),
    ]
    for tip, h_end, v_end in corners:
        cv2.line(img, tip, h_end, color, thickness, cv2.LINE_AA)
        cv2.line(img, tip, v_end, color, thickness, cv2.LINE_AA)


def annotate_frame(
    frame: np.ndarray,
    center: tuple[int, int] | None,
    radius: float | None,
    fps: float = 0.0,
) -> np.ndarray:
    """Draw detection overlay and HUD onto the frame. Returns the annotated frame."""
    out = frame.copy()
    h, w = out.shape[:2]

    if center is not None and radius is not None:
        cx, cy = center
        r = max(int(radius), 6)

        # --- semi-transparent filled circle (glow effect) ---
        overlay = out.copy()
        cv2.circle(overlay, (cx, cy), r + 10, COLOR_RING_OUTER, -1)
        cv2.addWeighted(overlay, 0.18, out, 0.82, 0, out)

        # --- outer ring ---
        cv2.circle(out, (cx, cy), r + 6, COLOR_RING_OUTER, 2, cv2.LINE_AA)
        # --- inner white ring ---
        cv2.circle(out, (cx, cy), r,     COLOR_RING_INNER, 2, cv2.LINE_AA)

        # --- crosshair lines ---
        arm = r + 14
        cv2.line(out, (cx - arm, cy), (cx - r - 2, cy), COLOR_CROSSHAIR, 1, cv2.LINE_AA)
        cv2.line(out, (cx + r + 2, cy), (cx + arm, cy), COLOR_CROSSHAIR, 1, cv2.LINE_AA)
        cv2.line(out, (cx, cy - arm), (cx, cy - r - 2), COLOR_CROSSHAIR, 1, cv2.LINE_AA)
        cv2.line(out, (cx, cy + r + 2), (cx, cy + arm), COLOR_CROSSHAIR, 1, cv2.LINE_AA)

        # --- center dot ---
        cv2.circle(out, (cx, cy), 4, COLOR_DOT, -1, cv2.LINE_AA)

        # --- corner brackets around bounding box ---
        _draw_corner_brackets(out, cx, cy, r + 6, COLOR_RING_OUTER, thickness=2, arm=14)

        # --- coordinate label ---
        label = f"  x={cx}  y={cy}  r={r}px"
        lx = min(cx + r + 10, w - 200)
        ly = max(cy, 20)
        _draw_text_with_bg(out, label, (lx, ly), 0.5, COLOR_LABEL_TEXT, COLOR_LABEL_BG, thickness=1)

        # --- DETECTED badge top-left ---
        _draw_text_with_bg(out, " BALL DETECTED ", (10, 28), 0.6,
                           COLOR_BADGE_TEXT, COLOR_BADGE_BG, thickness=2)

    else:
        # --- no-detection indicator ---
        _draw_text_with_bg(out, " NO BALL ", (10, 28), 0.6,
                           COLOR_BADGE_TEXT, COLOR_NO_DETECT, thickness=2)

    # --- FPS counter bottom-right ---
    if fps > 0:
        fps_text = f"{fps:.1f} FPS"
        (fw, _), _ = cv2.getTextSize(fps_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        _draw_text_with_bg(out, fps_text, (w - fw - 16, h - 10), 0.5,
                           (180, 180, 180), (0, 0, 0), thickness=1)

    return out


def open_camera() -> cv2.VideoCapture:
    """Scan indices 0–4 with CAP_DSHOW; return first device that yields real frames."""
    for index in range(5):
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap.release()
            continue
        for _ in range(10):
            ret, frame = cap.read()
            if ret and frame is not None and frame.mean() > 1.0:
                print(f"Opened camera at index {index} (CAP_DSHOW)")
                return cap
        print(f"Device {index}: opened but returned black frames, skipping.")
        cap.release()

    print("ERROR: No working camera found on indices 0–4.", file=sys.stderr)
    print("Close any app (Teams, OBS, Camera) that may be using the webcam.", file=sys.stderr)
    sys.exit(1)


def main() -> None:
    config = parse_args()

    hsv_lower = np.array([config["hue_low"],  config["sat_low"],  config["val_low"]],  dtype=np.uint8)
    hsv_upper = np.array([config["hue_high"], config["sat_high"], config["val_high"]], dtype=np.uint8)
    min_area  = config["min_area"]

    print("HSV lower:", hsv_lower)
    print("HSV upper:", hsv_upper)
    print("Min blob area:", min_area, "px")
    print("Press 'q' to quit.\n")

    cap = open_camera()
    for _ in range(5):   # flush stale buffer frames
        cap.read()

    prev_time = time.time()

    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            continue

        # FPS
        now      = time.time()
        fps      = 1.0 / max(now - prev_time, 1e-6)
        prev_time = now

        mask             = create_mask(frame, hsv_lower, hsv_upper)
        center, radius   = find_largest_blob(mask, min_area)
        output           = annotate_frame(frame, center, radius, fps)

        cv2.imshow("Ping-Pong Detector", output)
        cv2.imshow("HSV Mask (tune here)", mask)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

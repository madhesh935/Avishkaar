"""
Stage 1: detect and track people, carried items and vehicles in a video (YOLO + ByteTrack).

Besides boxes this stage records
  * a best-quality thumbnail per tracked object (for the people cards),
  * a colour signature of each person's upper body (used to re-join broken tracks),
  * the cumulative camera motion (so a hand-held / panning camera does not look like people moving).

No face recognition is performed anywhere in this module.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np

COCO = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck", 24: "backpack", 26: "handbag", 28: "suitcase"}
PERSON = "person"
BAGS = {"backpack", "handbag", "suitcase"}
VEHICLES = {"bicycle", "car", "motorcycle", "bus", "truck"}
TWO_WHEELERS = {"bicycle", "motorcycle"}

MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "models"))


@dataclass
class Det:
    frame: int
    t: float
    tid: int
    cls: str
    conf: float
    box: Tuple[float, float, float, float]      # x1, y1, x2, y2 in original video pixels


@dataclass
class Detection:
    dets: List[Det]
    meta: dict
    cam_t: np.ndarray            # times of camera-motion samples
    cam_xy: np.ndarray           # cumulative background image motion (px) at those times
    crops: Dict[Tuple[str, int], np.ndarray]
    hists: Dict[Tuple[str, int], np.ndarray]


def sha256_file(path: str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def weights_path(name: str) -> str:
    """Local path of a YOLO weights file, downloading it once from the official Ultralytics release."""
    os.makedirs(MODELS_DIR, exist_ok=True)
    p = os.path.join(MODELS_DIR, name)
    if not os.path.exists(p):
        from ultralytics.utils.downloads import attempt_download_asset
        attempt_download_asset(p)
    return p


def _upper_body_hist(frame: np.ndarray, box) -> Optional[np.ndarray]:
    x1, y1, x2, y2 = [int(v) for v in box]
    h, w = y2 - y1, x2 - x1
    if h < 40 or w < 16:
        return None
    ya, yb = y1 + int(0.15 * h), y1 + int(0.60 * h)
    xa, xb = x1 + int(0.20 * w), x2 - int(0.20 * w)
    roi = frame[max(ya, 0):max(yb, 0), max(xa, 0):max(xb, 0)]
    if roi.size == 0:
        return None
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    # hue, saturation AND brightness: without brightness a black T-shirt and dark plaid look identical
    hist = cv2.calcHist([hsv], [0, 1, 2], None, [8, 4, 6], [0, 180, 0, 256, 0, 256]).flatten()
    s = hist.sum()
    return hist / s if s > 0 else None


def run_detection(
    video_path: str,
    weights: str = "yolov8s.pt",
    target_fps: float = 8.0,
    conf: float = 0.30,
    progress: Optional[Callable[[float], None]] = None,
    max_seconds: Optional[float] = None,
) -> Detection:
    from ultralytics import YOLO

    model = YOLO(weights_path(weights))          # fresh model per video => fresh tracker state
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError("Cannot open the video file")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if W == 0 or H == 0:
        raise ValueError("The video has no readable frames")
    step = max(1, int(round(fps / target_fps)))
    ana_scale = min(1.0, 480.0 / max(W, H))
    last_frame = int(max_seconds * fps) if max_seconds else n_frames

    dets: List[Det] = []
    crops: Dict[Tuple[str, int], Tuple[float, np.ndarray]] = {}
    hist_acc: Dict[Tuple[str, int], List[np.ndarray]] = {}
    hist_n: Dict[Tuple[str, int], int] = {}
    cam_t: List[float] = []
    cam_xy: List[Tuple[float, float]] = []
    cum = np.zeros(2)
    prev_gray = None
    prev_boxes: List[Tuple[float, float, float, float]] = []
    i = -1
    try:
        while True:
            if not cap.grab():
                break
            i += 1
            if i > last_frame:
                break
            if i % step:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                continue
            t = i / fps

            # camera motion from background features (people/vehicles masked out)
            small = cv2.resize(frame, None, fx=ana_scale, fy=ana_scale, interpolation=cv2.INTER_AREA) if ana_scale < 1 else frame
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            if prev_gray is not None:
                mask = np.full(gray.shape, 255, np.uint8)
                for (x1, y1, x2, y2) in prev_boxes:
                    pad_x, pad_y = 0.1 * (x2 - x1), 0.1 * (y2 - y1)
                    mask[max(int((y1 - pad_y) * ana_scale), 0):int((y2 + pad_y) * ana_scale) + 1,
                         max(int((x1 - pad_x) * ana_scale), 0):int((x2 + pad_x) * ana_scale) + 1] = 0
                p0 = cv2.goodFeaturesToTrack(prev_gray, 250, 0.01, 8, mask=mask)
                if p0 is not None and len(p0) >= 15:
                    p1, st, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, p0, None, winSize=(21, 21), maxLevel=3)
                    good = st.reshape(-1) == 1
                    if good.sum() >= 15:
                        f = np.median((p1 - p0).reshape(-1, 2)[good], axis=0) / ana_scale
                        if np.linalg.norm(f) > 0.15:                         # ignore sub-pixel noise on static cameras
                            cum += f
            cam_t.append(t)
            cam_xy.append((float(cum[0]), float(cum[1])))
            prev_gray = gray

            res = model.track(frame, persist=True, tracker="bytetrack.yaml", classes=list(COCO), conf=conf, verbose=False)[0]
            prev_boxes = []
            if res.boxes is not None and res.boxes.id is not None:
                for b, tid, c, cf in zip(res.boxes.xyxy.cpu().numpy(), res.boxes.id.cpu().numpy(),
                                         res.boxes.cls.cpu().numpy(), res.boxes.conf.cpu().numpy()):
                    cls = COCO.get(int(c))
                    if cls is None:
                        continue
                    box = tuple(float(v) for v in b)
                    key = (cls, int(tid))
                    dets.append(Det(i, t, int(tid), cls, float(cf), box))
                    prev_boxes.append(box)
                    # best thumbnail: confident, large, fully inside the frame
                    x1, y1, x2, y2 = box
                    inside = x1 > 2 and y1 > 2 and x2 < W - 2 and y2 < H - 2
                    score = float(cf) * (y2 - y1) * (1.0 if inside else 0.4)
                    if key not in crops or score > crops[key][0]:
                        pad = 0.06
                        xa, ya = max(int(x1 - pad * (x2 - x1)), 0), max(int(y1 - pad * (y2 - y1)), 0)
                        xb, yb = min(int(x2 + pad * (x2 - x1)), W), min(int(y2 + pad * (y2 - y1)), H)
                        crop = frame[ya:yb, xa:xb]
                        if crop.size:
                            sc = min(1.0, 220.0 / max(crop.shape[0], 1))
                            crops[key] = (score, cv2.resize(crop, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA) if sc < 1 else crop.copy())
                    if cls == PERSON:
                        hist_n[key] = hist_n.get(key, 0) + 1
                        if hist_n[key] % 3 == 1 and float(cf) > 0.5:
                            hh = _upper_body_hist(frame, box)
                            if hh is not None:
                                hist_acc.setdefault(key, []).append(hh)
            if progress and n_frames:
                progress(min(1.0, i / max(last_frame, 1)))
    finally:
        cap.release()

    hists = {k: np.mean(v, axis=0) for k, v in hist_acc.items() if v}
    meta = {"fps": float(fps), "width": W, "height": H, "frames": n_frames, "duration_s": round(n_frames / fps, 2),
            "analysed_fps": round(fps / step, 2), "detector": weights, "conf_threshold": conf}
    return Detection(dets, meta, np.array(cam_t), np.array(cam_xy), {k: v[1] for k, v in crops.items()}, hists)

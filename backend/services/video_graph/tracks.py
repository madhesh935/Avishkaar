"""
Stage 2: turn raw detections into clean tracks.

* positions are stabilised against camera motion,
* noise tracks are dropped,
* the several short tracks a tracker produces for ONE person (after occlusions) are re-joined using
  position continuity + clothing colour. Merging is deliberately conservative: a wrong merge would
  fuse two different people, which is worse than leaving one person split in two.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from .detect import BAGS, PERSON, VEHICLES, Det, Detection


@dataclass
class Config:
    # filtering
    min_person_s: float = 1.0
    min_person_dets: int = 5
    min_person_conf: float = 0.40
    min_object_s: float = 1.5
    min_object_dets: int = 6
    min_object_conf: float = 0.35
    # re-joining broken person tracks
    merge_max_gap_s: float = 4.0
    merge_max_speed_bh: float = 2.0          # body-heights per second a person may cover while unseen (running ~1.8)
    merge_margin_bh: float = 1.0
    merge_max_hist_dist: float = 0.42        # Bhattacharyya distance of upper-body colour (0 identical, 1 different)
    same_person_hist: float = 0.38           # stricter limit for "possibly the same person" links across long gaps
    merge_size_ratio: Tuple[float, float] = (0.55, 1.8)
    merge_max_overlap_s: float = 0.3
    # scene
    edge_margin: float = 0.03                # fraction of the frame that counts as "the edge"


@dataclass
class Track:
    id: str
    cls: str
    raw_keys: List[Tuple[str, int]]
    frames: np.ndarray
    t: np.ndarray
    x: np.ndarray            # stabilised foot x (px)
    y: np.ndarray            # stabilised foot y (px)
    bh: np.ndarray           # smoothed box height (px)
    conf: np.ndarray
    boxes: np.ndarray        # raw boxes (N,4) in original pixels
    thumb: Optional[np.ndarray] = None
    hist: Optional[np.ndarray] = None
    merged_from: int = 1
    edge_first: bool = False
    edge_last: bool = False
    vel: np.ndarray = field(default_factory=lambda: np.zeros((0, 2)))   # body-heights / second

    @property
    def t0(self) -> float:
        return float(self.t[0])

    @property
    def t1(self) -> float:
        return float(self.t[-1])

    @property
    def duration(self) -> float:
        return self.t1 - self.t0

    @property
    def bh_med(self) -> float:
        return float(np.median(self.bh))

    def idx_at(self, t: float) -> int:
        return int(np.argmin(np.abs(self.t - t)))

    def box_at(self, t: float, tol: float = 0.6) -> Optional[np.ndarray]:
        i = self.idx_at(t)
        return self.boxes[i] if abs(self.t[i] - t) <= tol else None


def _smooth(a: np.ndarray, k: int = 5) -> np.ndarray:
    if len(a) < k:
        return a.copy()
    pad = k // 2
    ap = np.pad(a, pad, mode="edge")
    med = np.array([np.median(ap[i:i + k]) for i in range(len(a))])
    return np.convolve(np.pad(med, 1, mode="edge"), np.ones(3) / 3, mode="valid")


def local_velocity(t: np.ndarray, x: np.ndarray, y: np.ndarray, bh: np.ndarray, win: float = 1.0) -> np.ndarray:
    """Velocity (body-heights / s) at each sample from a straight-line fit over +-win/2 seconds."""
    n = len(t)
    v = np.zeros((n, 2))
    for i in range(n):
        m = np.abs(t - t[i]) <= win / 2
        if m.sum() < 3:
            continue
        tt = t[m] - t[m].mean()
        den = float((tt ** 2).sum())
        if den <= 1e-9:
            continue
        s = float(np.median(bh[m])) or 1.0
        v[i] = [float((tt * (x[m] - x[m].mean())).sum() / den) / s, float((tt * (y[m] - y[m].mean())).sum() / den) / s]
    return v


def build_tracks(det: Detection, cfg: Config = Config()) -> Tuple[List[Track], dict]:
    W, H = det.meta["width"], det.meta["height"]
    by_key: Dict[Tuple[str, int], List[Det]] = {}
    for d in det.dets:
        by_key.setdefault((d.cls, d.tid), []).append(d)
    have_cam = len(det.cam_t) > 1
    raw: List[Track] = []
    dropped = 0
    for key, ds in by_key.items():
        ds.sort(key=lambda d: d.t)
        cls = key[0]
        t = np.array([d.t for d in ds])
        conf = np.array([d.conf for d in ds])
        dur = float(t[-1] - t[0])
        if cls == PERSON:
            ok = dur >= cfg.min_person_s and len(ds) >= cfg.min_person_dets and conf.mean() >= cfg.min_person_conf
        else:
            ok = dur >= cfg.min_object_s and len(ds) >= cfg.min_object_dets and conf.mean() >= cfg.min_object_conf
        if not ok:
            dropped += 1
            continue
        boxes = np.array([d.box for d in ds])
        cx = (boxes[:, 0] + boxes[:, 2]) / 2
        fy = boxes[:, 3]
        if have_cam:
            cx = cx - np.interp(t, det.cam_t, det.cam_xy[:, 0])
            fy = fy - np.interp(t, det.cam_t, det.cam_xy[:, 1])
        bh = _smooth(boxes[:, 3] - boxes[:, 1])
        tr = Track("", cls, [key], np.array([d.frame for d in ds]), t, cx, fy, bh, conf, boxes,
                   thumb=det.crops.get(key), hist=det.hists.get(key))
        raw.append(tr)
    return raw, {"dropped_noise_tracks": dropped, "raw_tracks": len(by_key)}


def _hist_dist(a: Optional[np.ndarray], b: Optional[np.ndarray]) -> float:
    if a is None or b is None:
        return 1.0
    return float(cv2.compareHist(a.astype(np.float32), b.astype(np.float32), cv2.HISTCMP_BHATTACHARYYA))


def _join(a: Track, b: Track) -> Track:
    t = np.concatenate([a.t, b.t])
    order = np.argsort(t, kind="stable")
    cat = lambda f: np.concatenate([getattr(a, f), getattr(b, f)])[order]   # noqa: E731
    t = t[order]
    # drop (near-)duplicate timestamps, keeping the more confident detection
    keep = np.ones(len(t), bool)
    conf = cat("conf")
    for i in range(1, len(t)):
        if t[i] - t[i - 1] < 1e-6:
            if conf[i] > conf[i - 1]:
                keep[i - 1] = False
            else:
                keep[i] = False
    ca = lambda arr: arr[keep]   # noqa: E731
    boxes = np.concatenate([a.boxes, b.boxes])[order]
    wa, wb = len(a.t), len(b.t)
    hist = None
    if a.hist is not None and b.hist is not None:
        hist = (a.hist * wa + b.hist * wb) / (wa + wb)
    else:
        hist = a.hist if a.hist is not None else b.hist
    thumb = a.thumb if (a.thumb is not None and (b.thumb is None or a.thumb.shape[0] >= b.thumb.shape[0])) else b.thumb
    return Track("", a.cls, a.raw_keys + b.raw_keys, ca(cat("frames")), ca(t), ca(cat("x")), ca(cat("y")), ca(cat("bh")),
                 ca(conf), ca(boxes), thumb, hist, a.merged_from + b.merged_from)


def merge_person_tracks(tracks: List[Track], cfg: Config = Config()) -> List[Track]:
    people = sorted([t for t in tracks if t.cls == PERSON], key=lambda t: t.t0)
    others = [t for t in tracks if t.cls != PERSON]
    changed = True
    while changed:
        changed = False
        cands = []
        for i, a in enumerate(people):
            for j, b in enumerate(people):
                if i == j:
                    continue
                gap = b.t0 - a.t1
                if gap < -cfg.merge_max_overlap_s or gap > cfg.merge_max_gap_s:
                    continue
                bh = (a.bh[-3:].mean() + b.bh[:3].mean()) / 2
                ratio = float(b.bh[:3].mean() / max(a.bh[-3:].mean(), 1e-6))
                if not (cfg.merge_size_ratio[0] <= ratio <= cfg.merge_size_ratio[1]):
                    continue
                dist = float(np.hypot(b.x[0] - a.x[-1], b.y[0] - a.y[-1])) / bh
                allowed = cfg.merge_max_speed_bh * max(gap, 0.0) + cfg.merge_margin_bh
                if dist > allowed:
                    continue
                hd = _hist_dist(a.hist, b.hist)
                if hd > cfg.merge_max_hist_dist:
                    continue
                cands.append((0.6 * hd + 0.4 * dist / allowed, i, j))
        cands.sort()
        used_a, used_b = set(), set()
        pairs = []
        for cost, i, j in cands:
            if i in used_a or j in used_b or i in used_b or j in used_a:
                continue
            used_a.add(i); used_b.add(j)
            pairs.append((i, j))
        if pairs:
            merged = []
            consumed = set()
            for i, j in pairs:
                merged.append(_join(people[i], people[j]))
                consumed |= {i, j}
            people = sorted([p for k, p in enumerate(people) if k not in consumed] + merged, key=lambda t: t.t0)
            changed = True
    return people + others


def identity_candidates(tracks: List[Track], cfg: Config = Config()) -> List[Tuple[str, str, float]]:
    """
    Pairs of person tracks that are probably the same individual seen again after a long absence (e.g. left the
    view and came back). They are reported as LINKS for an analyst to confirm, never merged automatically.
    Each person is linked to their best look-alike; people visible at the same time are never linked.
    """
    people = [t for t in tracks if t.cls == PERSON and t.hist is not None]
    best: Dict[str, Tuple[str, float]] = {}
    dist: Dict[Tuple[str, str], float] = {}
    for a in people:
        for b in people:
            if a is b or (a.t0 < b.t1 - cfg.merge_max_overlap_s and b.t0 < a.t1 - cfg.merge_max_overlap_s):
                continue                                              # they were visible at the same time => different people
            d = _hist_dist(a.hist, b.hist)
            dist[(a.id, b.id)] = d
            if a.id not in best or d < best[a.id][1]:
                best[a.id] = (b.id, d)
    out = []
    seen = set()
    for a, (b, d) in best.items():
        # each person is linked to their single best look-alike (so a person seen three times forms a chain)
        if d <= cfg.same_person_hist and (b, a) not in seen:
            seen.add((a, b))
            out.append((a, b, d))
    return out


def finalize(tracks: List[Track], meta: dict, cfg: Config = Config()) -> List[Track]:
    """Assign stable ids (P1.. by first appearance, O1.., V1..) and derived per-track quantities."""
    W, H = meta["width"], meta["height"]
    counters = {"P": 0, "O": 0, "V": 0}
    out = []
    for tr in sorted(tracks, key=lambda t: (t.cls != PERSON, t.cls not in BAGS, t.t0)):
        pre = "P" if tr.cls == PERSON else ("O" if tr.cls in BAGS else "V")
        counters[pre] += 1
        tr.id = f"{pre}{counters[pre]}"
        tr.vel = local_velocity(tr.t, tr.x, tr.y, tr.bh)
        mx, my = cfg.edge_margin * W, cfg.edge_margin * H

        def touches(b):
            return b[0] <= mx or b[1] <= my or b[2] >= W - mx or b[3] >= H - my
        tr.edge_first, tr.edge_last = touches(tr.boxes[0]), touches(tr.boxes[-1])
        out.append(tr)
    return sorted(out, key=lambda t: (t.t0, t.id))

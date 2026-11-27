"""
Stage 3: derive events and relations from tracks.

All distances are measured in "body heights" (the on-screen height of a person), which makes them
independent of how far a person is from the camera; they are converted to metres only as a rough
estimate (assuming a 1.7 m adult). Confidences are heuristic scores in 0-1 (detector confidence x how
long and how clearly the situation holds), NOT calibrated probabilities.

Event types
  person   : appears, leaves, stationary, loitering, running
  pair     : proximity, meeting, walking_together, follows
  item     : carries, handover, left_behind, unattended_object
  vehicle  : enters_vehicle, exits_vehicle, rides
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

from .detect import BAGS, PERSON, TWO_WHEELERS, VEHICLES
from .tracks import Track


@dataclass
class EventConfig:
    grid_dt: float = 0.25
    gap_tol_s: float = 1.0                 # a track counts as "present" only within this time of a real detection
    person_height_m: float = 1.7           # for rough metre estimates
    # person
    still_speed_bh: float = 0.20
    still_min_s: float = 3.0
    loiter_min_s: float = 10.0
    run_speed_bh: float = 1.8
    run_min_s: float = 1.0
    # pairs
    near_bh: float = 1.5                   # ~2.5 m
    prox_min_s: float = 1.5
    depth_ratio: Tuple[float, float] = (0.6, 1.6)   # box-height ratio: similar depth, so image distance is meaningful
    meet_speed_bh: float = 0.30
    together_cos: float = 0.80
    together_min_s: float = 3.0
    follow_lags_s: Tuple[float, ...] = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0)
    follow_dist_bh: float = 0.8
    follow_min_s: float = 3.0
    follow_cos: float = 0.70
    # items
    carry_min_s: float = 1.0
    leave_min_s: float = 3.0
    leave_far_bh: float = 2.0
    unattended_min_s: float = 6.0
    handover_gap_s: float = 3.0
    handover_near_bh: float = 1.5
    # vehicles
    veh_overlap: float = 0.5
    ride_min_s: float = 2.0


@dataclass
class Event:
    id: str
    type: str
    t_start: float
    t_end: float
    entities: List[Tuple[str, str]]          # (entity id, role)
    confidence: float
    text: str
    props: dict = field(default_factory=dict)
    frame_start: int = 0
    frame_end: int = 0


# ── helpers ────────────────────────────────────────────────────────────────

def _zone(cx: float, cy: float, W: float, H: float) -> str:
    col = "left" if cx < W / 3 else ("right" if cx > 2 * W / 3 else "center")
    row = "top" if cy < H / 3 else ("bottom" if cy > 2 * H / 3 else "middle")
    if col == "center" and row == "middle":
        return "center of the frame"
    if col == "center":
        return f"{row} of the frame"
    if row == "middle":
        return f"{col} side of the frame"
    return f"{row}-{col} of the frame"


def _edge(box, W: float, H: float, margin: float = 0.03) -> Optional[str]:
    mx, my = margin * W, margin * H
    if box[0] <= mx:
        return "left"
    if box[2] >= W - mx:
        return "right"
    if box[1] <= my:
        return "top"
    if box[3] >= H - my:
        return "bottom"
    return None


class Sampled:
    """A track resampled onto a common time grid."""

    def __init__(self, tr: Track, grid: np.ndarray, gap_tol: float):
        self.tr = tr
        self.grid = grid
        near = np.min(np.abs(grid[:, None] - tr.t[None, :]), axis=1)
        self.valid = (grid >= tr.t0 - 1e-6) & (grid <= tr.t1 + 1e-6) & (near <= gap_tol)
        self.x = np.interp(grid, tr.t, tr.x)
        self.y = np.interp(grid, tr.t, tr.y)
        self.bh = np.interp(grid, tr.t, tr.bh)
        self.vx = np.interp(grid, tr.t, tr.vel[:, 0])
        self.vy = np.interp(grid, tr.t, tr.vel[:, 1])
        self.speed = np.hypot(self.vx, self.vy)
        self.box = np.stack([np.interp(grid, tr.t, tr.boxes[:, k]) for k in range(4)], axis=1)   # raw image boxes
        self.conf = np.interp(grid, tr.t, tr.conf)


def _runs(mask: np.ndarray, grid: np.ndarray, min_len: float, dt: float):
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j + 1 < n and mask[j + 1]:
                j += 1
            if grid[j] - grid[i] + dt >= min_len:
                out.append((i, j))
            i = j + 1
        else:
            i += 1
    return out


def _conf(det_conf: float, dur: float, ref: float, margin: float = 1.0) -> float:
    return float(np.clip(det_conf * (1 - np.exp(-dur / ref)) * margin, 0.05, 0.99))


def _frame_at(tr: Track, t: float) -> int:
    return int(tr.frames[tr.idx_at(t)])


# ── main entry ─────────────────────────────────────────────────────────────

def derive_events(tracks: List[Track], meta: dict, cfg: EventConfig = EventConfig()) -> Tuple[List[Event], dict]:
    W, H, dur_video = meta["width"], meta["height"], meta["duration_s"]
    persons = [t for t in tracks if t.cls == PERSON]
    bags = [t for t in tracks if t.cls in BAGS]
    vehicles = [t for t in tracks if t.cls in VEHICLES]
    events: List[Event] = []
    counter = [0]

    def add(type_, ts, te, ents, conf, text, props=None, tr_ref: Optional[Track] = None):
        counter[0] += 1
        fa = _frame_at(tr_ref, ts) if tr_ref is not None else 0
        fb = _frame_at(tr_ref, te) if tr_ref is not None else 0
        events.append(Event(f"E{counter[0]}", type_, float(ts), float(te), ents, conf, text, props or {}, fa, fb))

    m_per_bh = cfg.person_height_m

    # ── person events ──────────────────────────────────────────────────────
    for p in persons:
        grid = np.arange(p.t0, p.t1 + 1e-9, cfg.grid_dt)
        s = Sampled(p, grid, cfg.gap_tol_s)
        mean_conf = float(p.conf.mean())
        b0, b1 = p.boxes[0], p.boxes[-1]
        # appears
        if p.t0 < 0.6:
            add("appears", p.t0, p.t0, [(p.id, "subject")], _conf(mean_conf, 2, 1),
                f"{p.id} is already in view at the start of the video, {_zone((b0[0] + b0[2]) / 2, (b0[1] + b0[3]) / 2, W, H)}", {"at_start": True}, p)
        else:
            e = _edge(b0, W, H)
            where = f"enters from the {e} edge" if e else f"appears in the {_zone((b0[0] + b0[2]) / 2, (b0[1] + b0[3]) / 2, W, H)} (came out of occlusion or a doorway)"
            add("appears", p.t0, p.t0, [(p.id, "subject")], _conf(mean_conf, 2, 1), f"{p.id} {where}", {"edge": e}, p)
        # leaves
        if p.t1 > dur_video - 0.6:
            add("leaves", p.t1, p.t1, [(p.id, "subject")], _conf(mean_conf, 2, 1), f"{p.id} is still in view at the end of the video", {"at_end": True}, p)
        else:
            e = _edge(b1, W, H)
            where = f"leaves through the {e} edge" if e else f"disappears from view in the {_zone((b1[0] + b1[2]) / 2, (b1[1] + b1[3]) / 2, W, H)} (occluded or went through a doorway)"
            add("leaves", p.t1, p.t1, [(p.id, "subject")], _conf(mean_conf, 2, 1), f"{p.id} {where}", {"edge": e}, p)
        # stationary / loitering
        for i0, i1 in _runs(s.valid & (s.speed < cfg.still_speed_bh), grid, cfg.still_min_s, cfg.grid_dt):
            d = grid[i1] - grid[i0]
            kind = "loitering" if d >= cfg.loiter_min_s else "stationary"
            zone = _zone(float((s.box[i0:i1 + 1, 0] + s.box[i0:i1 + 1, 2]).mean() / 2), float(s.box[i0:i1 + 1, 3].mean()), W, H)
            add(kind, grid[i0], grid[i1], [(p.id, "subject")], _conf(mean_conf, d, 3.0),
                f"{p.id} {'loiters' if kind == 'loitering' else 'stands/sits still'} for {d:.0f} s in the {zone}", {"duration_s": round(d, 1)}, p)
        # running
        for i0, i1 in _runs(s.valid & (s.speed > cfg.run_speed_bh), grid, cfg.run_min_s, cfg.grid_dt):
            d = grid[i1] - grid[i0]
            add("running", grid[i0], grid[i1], [(p.id, "subject")], _conf(mean_conf, d, 1.5),
                f"{p.id} moves quickly (about {float(s.speed[i0:i1 + 1].mean()) * m_per_bh:.1f} m/s, estimate)", {"speed_mps_est": round(float(s.speed[i0:i1 + 1].mean()) * m_per_bh, 1)}, p)

    # ── person pairs ───────────────────────────────────────────────────────
    for ai in range(len(persons)):
        for bi in range(ai + 1, len(persons)):
            a, b = persons[ai], persons[bi]
            t0, t1 = max(a.t0, b.t0), min(a.t1, b.t1)
            if t1 - t0 >= cfg.prox_min_s:
                grid = np.arange(t0, t1 + 1e-9, cfg.grid_dt)
                A, B = Sampled(a, grid, cfg.gap_tol_s), Sampled(b, grid, cfg.gap_tol_s)
                bhm = (A.bh + B.bh) / 2
                d = np.hypot(A.x - B.x, A.y - B.y) / np.maximum(bhm, 1e-6)
                ratio = B.bh / np.maximum(A.bh, 1e-6)
                ok = A.valid & B.valid & (ratio >= cfg.depth_ratio[0]) & (ratio <= cfg.depth_ratio[1])
                for i0, i1 in _runs(ok & (d <= cfg.near_bh), grid, cfg.prox_min_s, cfg.grid_dt):
                    sl = slice(i0, i1 + 1)
                    dur = grid[i1] - grid[i0] + cfg.grid_dt
                    dmin, dmean = float(d[sl].min()), float(d[sl].mean())
                    spA, spB = float(np.median(A.speed[sl])), float(np.median(B.speed[sl]))
                    va, vb = np.stack([A.vx[sl], A.vy[sl]], 1), np.stack([B.vx[sl], B.vy[sl]], 1)
                    na, nb = np.linalg.norm(va, axis=1), np.linalg.norm(vb, axis=1)
                    cos = float(np.median(np.sum(va * vb, axis=1) / np.maximum(na * nb, 1e-6)))
                    dc = float(min(A.conf[sl].mean(), B.conf[sl].mean()))
                    margin = 0.6 + 0.4 * (1 - dmin / cfg.near_bh)
                    props = {"min_distance_m_est": round(dmin * m_per_bh, 1), "mean_distance_m_est": round(dmean * m_per_bh, 1),
                             "duration_s": round(dur, 1), "distance_note": "rough estimate from body size; assumes similar depth"}
                    ents = [(a.id, "party"), (b.id, "party")]
                    if spA < cfg.meet_speed_bh and spB < cfg.meet_speed_bh and dur >= 2.0:
                        add("meeting", grid[i0], grid[i1], ents, _conf(dc, dur, 3.0, margin),
                            f"{a.id} and {b.id} stand close together for {dur:.0f} s (about {dmean * m_per_bh:.1f} m apart)", props, a)
                    elif spA >= cfg.meet_speed_bh and spB >= cfg.meet_speed_bh and cos >= cfg.together_cos and dur >= cfg.together_min_s:
                        add("walking_together", grid[i0], grid[i1], ents, _conf(dc, dur, 4.0, margin),
                            f"{a.id} and {b.id} move together for {dur:.0f} s", dict(props, heading_alignment=round(cos, 2)), a)
                    else:
                        add("proximity", grid[i0], grid[i1], ents, _conf(dc, dur, 2.5, margin),
                            f"{a.id} and {b.id} come within about {dmin * m_per_bh:.1f} m of each other for {dur:.0f} s", props, a)
                # following (needs a lag between the two paths)
                _follow(a, b, A, B, grid, d, cfg, m_per_bh, add)
                _follow(b, a, B, A, grid, d, cfg, m_per_bh, add)

    # ── carried items ──────────────────────────────────────────────────────
    for o in bags:
        segs = _carry_segments(o, persons, cfg)
        for (p, ts, te) in segs:
            add("carries", ts, te, [(p.id, "carrier"), (o.id, "item")], _conf(float(min(p.conf.mean(), o.conf.mean())), te - ts + cfg.grid_dt, 2.5),
                f"{p.id} carries {o.id} ({o.cls}) for {te - ts + cfg.grid_dt:.0f} s", {"item_class": o.cls, "duration_s": round(te - ts + cfg.grid_dt, 1)}, p)
        for (p1, s1, e1), (p2, s2, e2) in zip(segs, segs[1:]):
            if p1.id != p2.id and s2 - e1 <= cfg.handover_gap_s:
                tm = (e1 + s2) / 2
                g = np.array([tm])
                A, B = Sampled(p1, g, 5.0), Sampled(p2, g, 5.0)
                dd = float(np.hypot(A.x[0] - B.x[0], A.y[0] - B.y[0]) / max((A.bh[0] + B.bh[0]) / 2, 1e-6))
                if dd <= cfg.handover_near_bh:
                    add("handover", e1, s2, [(p1.id, "giver"), (p2.id, "receiver"), (o.id, "item")],
                        _conf(float(min(p1.conf.mean(), p2.conf.mean(), o.conf.mean())), 3.0, 2.0, 0.6 + 0.4 * (1 - dd / cfg.handover_near_bh)),
                        f"{p1.id} appears to pass {o.id} ({o.cls}) to {p2.id}", {"distance_m_est": round(dd * m_per_bh, 1), "item_class": o.cls}, p1)
        # left behind / unattended
        _left_behind(o, persons, segs, cfg, m_per_bh, add)

    # ── vehicles ───────────────────────────────────────────────────────────
    for v in vehicles:
        for p in persons:
            _vehicle_events(p, v, cfg, dur_video, add)

    events.sort(key=lambda e: (e.t_start, e.id))
    for i, e in enumerate(events, 1):                    # stable, time-ordered ids
        e.id = f"E{i}"

    # people-count series (1 s resolution)
    series = []
    for sec in np.arange(0, dur_video + 1e-9, 1.0):
        series.append({"t": float(sec),
                       "persons": int(sum(1 for p in persons if p.t0 - 0.5 <= sec <= p.t1 + 0.5)),
                       "objects": int(sum(1 for o in bags if o.t0 - 0.5 <= sec <= o.t1 + 0.5)),
                       "vehicles": int(sum(1 for v in vehicles if v.t0 - 0.5 <= sec <= v.t1 + 0.5))})
    return events, {"people_count": series}


def _follow(lead: Track, trail: Track, L: Sampled, T: Sampled, grid, d_same, cfg: EventConfig, m_per_bh, add):
    """`trail` retraces `lead`'s path a few seconds later."""
    best = None
    dt = cfg.grid_dt
    for lag in cfg.follow_lags_s:
        k = int(round(lag / dt))
        if k >= len(grid) - 4:
            continue
        # trail at time t vs lead at time t - lag
        tx, ty, tbh, tv, tvalid = T.x[k:], T.y[k:], T.bh[k:], np.stack([T.vx[k:], T.vy[k:]], 1), T.valid[k:]
        lx, ly, lbh, lv, lvalid = L.x[:-k], L.y[:-k], L.bh[:-k], np.stack([L.vx[:-k], L.vy[:-k]], 1), L.valid[:-k]
        dist = np.hypot(tx - lx, ty - ly) / np.maximum((tbh + lbh) / 2, 1e-6)
        moving = (np.hypot(tv[:, 0], tv[:, 1]) > cfg.meet_speed_bh) & (np.hypot(lv[:, 0], lv[:, 1]) > cfg.meet_speed_bh)
        ratio = tbh / np.maximum(lbh, 1e-6)
        ok = tvalid & lvalid & moving & (ratio > 0.6) & (ratio < 1.6) & (dist <= cfg.follow_dist_bh)
        g = grid[k:]
        for i0, i1 in _runs(ok, g, cfg.follow_min_s, dt):
            sl = slice(i0, i1 + 1)
            na, nb = np.linalg.norm(tv[sl], axis=1), np.linalg.norm(lv[sl], axis=1)
            cos = float(np.median(np.sum(tv[sl] * lv[sl], axis=1) / np.maximum(na * nb, 1e-6)))
            same = d_same[k:][sl]
            if cos < cfg.follow_cos or float(np.median(same)) < 1.0:      # side by side => walking together, not following
                continue
            score = float(dist[sl].mean())
            if best is None or (g[i1] - g[i0]) > (best[1] - best[0]) or score < best[3]:
                best = (g[i0], g[i1], lag, score, cos)
    if best:
        ts, te, lag, score, cos = best
        add("follows", ts, te, [(trail.id, "follower"), (lead.id, "leader")],
            _conf(float(min(lead.conf.mean(), trail.conf.mean())), te - ts, 4.0, 0.6 + 0.4 * (1 - score / cfg.follow_dist_bh)),
            f"{trail.id} follows {lead.id}, retracing the same path about {lag:.1f} s behind", {"lag_s": lag, "path_match_bh": round(score, 2), "heading_alignment": round(cos, 2)}, trail)


def _carry_segments(o: Track, persons: List[Track], cfg: EventConfig):
    """Who holds this item when: contiguous (person, t_start, t_end) segments."""
    grid = np.arange(o.t0, o.t1 + 1e-9, cfg.grid_dt)
    O = Sampled(o, grid, cfg.gap_tol_s)
    ocx, ocy = (O.box[:, 0] + O.box[:, 2]) / 2, (O.box[:, 1] + O.box[:, 3]) / 2
    holder = np.full(len(grid), -1)
    best_d = np.full(len(grid), np.inf)
    for pi, p in enumerate(persons):
        P = Sampled(p, grid, cfg.gap_tol_s)
        w = P.box[:, 2] - P.box[:, 0]
        h = P.box[:, 3] - P.box[:, 1]
        inside = (ocx >= P.box[:, 0] - 0.10 * w) & (ocx <= P.box[:, 2] + 0.10 * w) & (ocy >= P.box[:, 1]) & (ocy <= P.box[:, 3] + 0.05 * h)
        ok = inside & P.valid & O.valid
        # if several people's boxes contain the item, the closest box centre holds it
        d = np.hypot(ocx - (P.box[:, 0] + P.box[:, 2]) / 2, ocy - (P.box[:, 1] + P.box[:, 3]) / 2) / np.maximum(h, 1e-6)
        take = ok & (d < best_d)
        holder = np.where(take, pi, holder)
        best_d = np.where(take, d, best_d)
    # smooth: fill 1-sample flickers, then split into runs per person
    segs = []
    i, n = 0, len(grid)
    while i < n:
        if holder[i] >= 0:
            j = i
            while j + 1 < n and (holder[j + 1] == holder[i] or (j + 2 < n and holder[j + 2] == holder[i] and holder[j + 1] < 0)):
                j += 1
            if grid[j] - grid[i] + cfg.grid_dt >= cfg.carry_min_s:
                segs.append((persons[int(holder[i])], float(grid[i]), float(grid[j])))
            i = j + 1
        else:
            i += 1
    return segs


def _left_behind(o: Track, persons: List[Track], segs, cfg: EventConfig, m_per_bh, add):
    grid = np.arange(o.t0, o.t1 + 1e-9, cfg.grid_dt)
    O = Sampled(o, grid, cfg.gap_tol_s)
    ref_bh = float(np.median([p.bh_med for p in persons])) if persons else float(O.bh.mean() * 3)
    nearest = np.full(len(grid), np.inf)
    for p in persons:
        P = Sampled(p, grid, cfg.gap_tol_s)
        d = np.hypot(P.x - O.x, P.y - O.y) / max(ref_bh, 1e-6)
        nearest = np.where(P.valid, np.minimum(nearest, d), nearest)
    far = O.valid & (nearest >= cfg.leave_far_bh)
    still = O.speed < 0.25
    if segs:
        te = segs[-1][2]
        after = grid > te
        mask = far & still & after
        for i0, i1 in _runs(mask, grid, cfg.leave_min_s, cfg.grid_dt):
            holder = segs[-1][0]
            dur = grid[i1] - grid[i0] + cfg.grid_dt
            add("left_behind", grid[i0], grid[i1], [(holder.id, "owner"), (o.id, "item")],
                _conf(float(min(holder.conf.mean(), o.conf.mean())), dur, 4.0),
                f"{holder.id} leaves {o.id} ({o.cls}) behind; it stays unattended for {dur:.0f} s", {"item_class": o.cls, "unattended_s": round(dur, 1)}, o)
            break
    else:
        for i0, i1 in _runs(far & still, grid, cfg.unattended_min_s, cfg.grid_dt):
            dur = grid[i1] - grid[i0] + cfg.grid_dt
            add("unattended_object", grid[i0], grid[i1], [(o.id, "item")], 0.6 * _conf(float(o.conf.mean()), dur, 6.0),
                f"{o.id} ({o.cls}) sits unattended for {dur:.0f} s (nobody within about {cfg.leave_far_bh * m_per_bh:.0f} m); never seen carried", {"item_class": o.cls}, o)
            break


def _overlap_frac(pb: np.ndarray, vb: np.ndarray) -> float:
    ix = max(0.0, min(pb[2], vb[2]) - max(pb[0], vb[0]))
    iy = max(0.0, min(pb[3], vb[3]) - max(pb[1], vb[1]))
    area = max((pb[2] - pb[0]) * (pb[3] - pb[1]), 1e-6)
    return ix * iy / area


def _vehicle_events(p: Track, v: Track, cfg: EventConfig, dur_video: float, add):
    two = v.cls in TWO_WHEELERS
    verb_in, verb_out = ("mounts", "gets off") if two else ("gets into", "gets out of")
    mean_conf = float(min(p.conf.mean(), v.conf.mean()))
    # ends inside / next to the vehicle
    if p.t1 < dur_video - 1.0 and v.t0 <= p.t1 + 0.5 and v.t1 >= p.t1 - 0.5:
        vb = v.box_at(p.t1, 1.0)
        if vb is not None:
            ov = _overlap_frac(p.boxes[-1], vb)
            if ov >= cfg.veh_overlap:
                add("enters_vehicle", p.t1, p.t1, [(p.id, "person"), (v.id, "vehicle")], _conf(mean_conf, 2, 1, min(1.0, 0.5 + ov / 2)),
                    f"{p.id} {verb_in} {v.id} ({v.cls}); the person's track ends overlapping the vehicle", {"overlap": round(ov, 2), "vehicle_class": v.cls}, p)
    if p.t0 > 1.0 and v.t0 <= p.t0 + 0.5 and v.t1 >= p.t0 - 0.5:
        vb = v.box_at(p.t0, 1.0)
        if vb is not None:
            ov = _overlap_frac(p.boxes[0], vb)
            if ov >= cfg.veh_overlap:
                add("exits_vehicle", p.t0, p.t0, [(p.id, "person"), (v.id, "vehicle")], _conf(mean_conf, 2, 1, min(1.0, 0.5 + ov / 2)),
                    f"{p.id} {verb_out} {v.id} ({v.cls}); the person's track starts overlapping the vehicle", {"overlap": round(ov, 2), "vehicle_class": v.cls}, p)
    if two:
        t0, t1 = max(p.t0, v.t0), min(p.t1, v.t1)
        if t1 - t0 >= cfg.ride_min_s:
            grid = np.arange(t0, t1 + 1e-9, cfg.grid_dt)
            P, V = Sampled(p, grid, cfg.gap_tol_s), Sampled(v, grid, cfg.gap_tol_s)
            ov = np.array([_overlap_frac(P.box[i], V.box[i]) for i in range(len(grid))])
            for i0, i1 in _runs(P.valid & V.valid & (ov >= 0.4), grid, cfg.ride_min_s, cfg.grid_dt):
                d = grid[i1] - grid[i0] + cfg.grid_dt
                add("rides", grid[i0], grid[i1], [(p.id, "rider"), (v.id, "vehicle")], _conf(mean_conf, d, 3.0),
                    f"{p.id} rides {v.id} ({v.cls}) for {d:.0f} s", {"vehicle_class": v.cls}, p)
                break

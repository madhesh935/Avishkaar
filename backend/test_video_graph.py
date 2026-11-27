"""
Tests for the Video Knowledge Graph event logic on synthetic scenes with KNOWN answers (no video, no detector).

    python test_video_graph.py

Each scenario builds tracks (with pixel noise), runs derive_events and checks that exactly the expected
relations are found - and that negative controls produce none.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from services.video_graph import events as ev  # noqa: E402
from services.video_graph import tracks as tk  # noqa: E402

W, H, DUR, FPS = 1280, 720, 30.0, 8.0
RNG = np.random.default_rng(1)
META = {"width": W, "height": H, "duration_s": DUR}


def mk(tid, cls, t0, t1, path, bh=200.0, wfrac=0.4, noise=2.0, hist=None, conf=0.85):
    """Track following `path(t) -> (x, y)` (foot point in px) between t0 and t1 sampled at FPS."""
    t = np.arange(t0, t1 + 1e-9, 1.0 / FPS)
    xy = np.array([path(tt) for tt in t], float) + RNG.normal(0, noise, (len(t), 2))
    h = np.full(len(t), bh) if np.isscalar(bh) else np.array([bh(tt) for tt in t])
    w = wfrac * h
    boxes = np.stack([xy[:, 0] - w / 2, xy[:, 1] - h, xy[:, 0] + w / 2, xy[:, 1]], axis=1)
    tr = tk.Track(tid, cls, [(cls, hash(tid) % 1000)], (t * FPS).astype(int), t, xy[:, 0], xy[:, 1], h, np.full(len(t), conf), boxes, hist=hist)
    tr.vel = tk.local_velocity(tr.t, tr.x, tr.y, tr.bh)
    return tr


def line(x0, y0, vx, vy, t0=0.0):
    return lambda t: (x0 + vx * (t - t0), y0 + vy * (t - t0))


def types(events, *ids):
    return sorted({e.type for e in events if all(i in [x for x, _ in e.entities] for i in ids)})


def run(tracks):
    e, _ = ev.derive_events(tracks, META)
    return e


FAILS = []


def check(name, cond, detail=""):
    print(("  PASS  " if cond else "  FAIL  ") + name + (f"   [{detail}]" if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def scenario_walk_together():
    s = 200.0   # 1.0 body-heights per second
    a = mk("P1", "person", 2, 14, line(100, 600, s, 0, 2))
    b = mk("P2", "person", 2, 14, line(100 + 130, 605, s, 0, 2))        # 0.65 BH to the side
    e = run([a, b])
    check("walking together detected", "walking_together" in types(e, "P1", "P2"), str(types(e, "P1", "P2")))
    check("walking together is not 'follows'", "follows" not in types(e, "P1", "P2"))


def scenario_follow():
    s = 200.0
    lead = mk("P1", "person", 2, 16, line(100, 600, s, 0, 2))
    trail = mk("P2", "person", 4, 18, line(100, 600, s, 0, 4))           # same path, 2 s later => 2 BH behind
    e = run([lead, trail])
    fol = [x for x in e if x.type == "follows"]
    check("follow detected", len(fol) == 1, str(types(e, "P1", "P2")))
    if fol:
        check("follower / leader roles", dict(fol[0].entities).get("P2") == "follower" and dict(fol[0].entities).get("P1") == "leader")
        check("follow lag about 2 s", abs(fol[0].props["lag_s"] - 2.0) <= 0.6, str(fol[0].props))


def scenario_loiter_and_meeting():
    a = mk("P1", "person", 1, 20, lambda t: (300, 600))                  # stands 19 s
    e = run([a])
    check("loitering detected", any(x.type == "loitering" for x in e), str([x.type for x in e]))
    p = mk("P1", "person", 1, 20, lambda t: (min(400, 100 + 150 * (t - 1)) , 600))   # walks in, then stops at x=400
    q = mk("P2", "person", 1, 20, lambda t: (max(600, 900 - 150 * (t - 1)), 600))    # from the right, stops at x=600
    e = run([p, q])
    check("meeting detected (2 people stop close together)", "meeting" in types(e, "P1", "P2"), str(types(e, "P1", "P2")))


def scenario_negatives():
    a = mk("P1", "person", 2, 14, line(50, 500, 200, 0, 2))
    b = mk("P2", "person", 2, 14, line(1200, 250, -200, 0, 2))           # opposite direction, 1.75 body-heights apart => never close
    e = run([a, b])
    pair = [x.type for x in e if {i for i, _ in x.entities} == {"P1", "P2"}]
    check("crossing paths far apart => no pair relation", not pair, str(pair))
    c = mk("P3", "person", 2, 14, line(100, 300, 200, 0, 2), bh=90)       # same row but much smaller => different depth
    d = mk("P4", "person", 2, 14, line(100, 320, 200, 0, 2), bh=220)
    e = run([c, d])
    check("different depths (tiny vs large box) => no pair relation", not [x for x in e if {i for i, _ in x.entities} == {"P3", "P4"}],
          str([x.type for x in e]))
    e = run([mk("P1", "person", 2, 20, line(100, 600, 120, 0, 2))])
    check("a single walker => only appear/leave", {x.type for x in e} <= {"appears", "leaves"}, str({x.type for x in e}))


def scenario_items():
    # P1 carries a bag for 8 s then walks away; the bag stays on the ground
    p = mk("P1", "person", 1, 22, lambda t: (300 + 120 * (t - 1), 600) if t < 9 else (300 + 120 * 8 + 250 * (t - 9), 600))
    hold_x = lambda t: 300 + 120 * (t - 1) + 20                           # at hip height, inside the person's box
    bag_pos = lambda t: (hold_x(t), 520) if t < 9 else (300 + 120 * 8 + 20, 600)
    bag = mk("O1", "backpack", 1, 22, bag_pos, bh=60, wfrac=0.8, conf=0.7)
    e = run([p, bag])
    check("carries detected", "carries" in types(e, "P1", "O1"), str(types(e, "P1", "O1")))
    check("left-behind detected", "left_behind" in types(e, "P1", "O1"), str(types(e, "P1", "O1")))
    # an item nobody ever carried, alone in view
    lone = mk("O2", "suitcase", 1, 20, lambda t: (900, 650), bh=80, wfrac=0.8, conf=0.7)
    e = run([lone])
    check("unattended object detected", any(x.type == "unattended_object" for x in e), str([x.type for x in e]))
    # item stays on the person => carried, NOT left behind
    p2 = mk("P1", "person", 1, 20, line(100, 600, 150, 0, 1))
    b2 = mk("O1", "handbag", 1, 20, lambda t: (100 + 150 * (t - 1) + 20, 520), bh=60, wfrac=0.8, conf=0.7)
    e = run([p2, b2])
    check("carried item that stays with the person is not 'left behind'", "left_behind" not in types(e, "P1", "O1"), str(types(e, "P1", "O1")))


def scenario_handover():
    a = mk("P1", "person", 1, 14, lambda t: (400, 600))
    b = mk("P2", "person", 5, 14, lambda t: (400 + 150, 604))              # joins 0.75 BH away
    bag = mk("O1", "backpack", 1, 14, lambda t: (400 + 20, 520) if t < 8 else (400 + 150 + 20, 520), bh=60, wfrac=0.8, conf=0.7)
    e = run([a, b, bag])
    ho = [x for x in e if x.type == "handover"]
    check("handover detected", len(ho) == 1, str(types(e, "P1", "O1")))
    if ho:
        roles = dict(ho[0].entities)
        check("handover roles", roles.get("P1") == "giver" and roles.get("P2") == "receiver", str(roles))


def scenario_vehicle():
    car = mk("V1", "car", 0.2, 29, lambda t: (800, 500), bh=220, wfrac=2.0, conf=0.8)          # parked car box
    walker = mk("P1", "person", 1, 10, lambda t: (300 + (800 - 300) * min((t - 1) / 9, 1.0), 500), bh=200)   # walks into the car
    e = run([car, walker])
    check("enters vehicle detected", "enters_vehicle" in types(e, "P1", "V1"), str(types(e, "P1", "V1")))
    out = mk("P2", "person", 12, 24, lambda t: (800 + 5 * (t - 12) * 20, 500), bh=200)         # starts at the car
    e = run([car, out])
    check("exits vehicle detected", "exits_vehicle" in types(e, "P2", "V1"), str(types(e, "P2", "V1")))
    bystander = mk("P3", "person", 1, 29, lambda t: (200, 600), bh=200)
    e = run([car, bystander])
    check("bystander far from the car => no vehicle event", not types(e, "P3", "V1"), str(types(e, "P3", "V1")))


def scenario_merge():
    red = np.zeros(128, np.float32); red[5] = 1.0
    blue = np.zeros(128, np.float32); blue[90] = 1.0
    a = mk("a", "person", 1, 6, line(100, 600, 100, 0, 1), hist=red)
    b = mk("b", "person", 7.2, 12, line(100 + 100 * 6.2, 600, 100, 0, 7.2), hist=red)         # same colour, plausible continuation
    c = mk("c", "person", 7.2, 12, line(100 + 100 * 6.2, 600, 100, 0, 7.2), hist=blue)        # different clothing
    m1 = tk.merge_person_tracks([a, b])
    check("same person re-joined (same clothes, continuous path)", len(m1) == 1 and m1[0].merged_from == 2, f"{len(m1)} tracks")
    m2 = tk.merge_person_tracks([a, c])
    check("different clothes => NOT merged", len(m2) == 2, f"{len(m2)} tracks")
    far = mk("d", "person", 7.2, 12, line(1100, 100, 0, 0, 7.2), hist=red)
    m3 = tk.merge_person_tracks([a, far])
    check("teleport (impossible jump) => NOT merged", len(m3) == 2, f"{len(m3)} tracks")
    overl = mk("e", "person", 3, 9, line(300, 600, 100, 0, 3), hist=red)
    m4 = tk.merge_person_tracks([a, overl])
    check("two simultaneous people with same colour => NOT merged", len(m4) == 2, f"{len(m4)} tracks")


def scenario_identity_links():
    red = np.zeros(128, np.float32); red[5] = 1.0
    blue = np.zeros(128, np.float32); blue[90] = 1.0
    a = mk("P1", "person", 1, 6, line(100, 600, 50, 0, 1), hist=red)
    b = mk("P2", "person", 16, 22, line(900, 400, -50, 0, 16), hist=red)          # same clothes, 10 s later, far away
    c = mk("P3", "person", 16, 22, line(300, 400, 50, 0, 16), hist=blue)           # different clothes
    links = tk.identity_candidates([a, b, c])
    pairs = {frozenset((x, y)) for x, y, _ in links}
    check("same clothes after a long absence => 'possibly the same person' link", frozenset(("P1", "P2")) in pairs, str(pairs))
    check("different clothes => no link", frozenset(("P1", "P3")) not in pairs and frozenset(("P2", "P3")) not in pairs, str(pairs))
    d = mk("P4", "person", 2, 8, line(500, 600, 50, 0, 2), hist=red)               # visible at the same time as P1
    pairs2 = {frozenset((x, y)) for x, y, _ in tk.identity_candidates([a, d])}
    check("visible at the same time => never linked", not pairs2, str(pairs2))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("scenario_"):
            print(name)
            fn()
    print()
    print("ALL PASSED" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
    sys.exit(1 if FAILS else 0)

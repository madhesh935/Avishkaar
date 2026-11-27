"""
Clock Drift Analyzer
====================

Every evidence source (CCTV recorder, phone network, bank server, GPS log, ...)
keeps its own clock. This module estimates how far each source's clock is from
a reference source, *without* anyone marking anchor events by hand.

Anchor detection (automatic)
----------------------------
An *anchor* is a pair of records from two different sources that describe the
same real-world moment. Three detectors find them:

1. ``location``  - a timeline event and a GPS point that share place words
                   (e.g. "Landmark Hotel") and are within +/-30 min of each other.
2. ``stated``    - a device-sourced event whose own text states a clock time
                   ("... records departure at 18:10") that differs slightly from
                   the time it was logged under.
3. ``reference`` - an event whose text cites a clock time AND names another
                   source's event (>= 2 shared keywords), e.g. a witness saying
                   "corroborates phone tower ping at 20:42" for a phone event
                   that was logged at 19:42. Window is +/-90 min.

Estimation
----------
Anchors become edges in a graph of sources. Each edge offset is the median of
its samples (outliers rejected by MAD). Offsets are propagated from the
reference source by BFS. With >= 3 samples spanning >= 1 h against the
reference directly, a linear drift rate (seconds gained per hour) is fitted too.

Sign convention: ``offset = source_clock - reference_clock``. A positive offset
means the source clock runs AHEAD of the reference. ``corrected = logged - offset``.
"""

from __future__ import annotations

import re
import statistics
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from services.data_generator import generate_movement, generate_timeline

# Most trusted first. Network-synced / server-side clocks beat standalone recorders.
TRUST_ORDER = ["financial", "phone", "gps", "cctv"]
# Sources whose records are stamped by a device clock (vs. human-entered statements).
DEVICE_SOURCES = {"cctv", "phone", "financial", "gps"}
STATEMENTS = "statements"  # pseudo-node: times cited in human statements / reports

LOCATION_WINDOW_S = 30 * 60
STATED_WINDOW_S = 30 * 60
REFERENCE_WINDOW_S = 90 * 60

_TIME_RE = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")
_WORD_RE = re.compile(r"[a-z0-9]+")
_STOP = {
    "the", "a", "an", "of", "at", "in", "on", "to", "from", "and", "or", "by", "with",
    "is", "are", "was", "were", "for", "as", "that", "this", "it", "its", "his", "her",
    "no", "not", "be", "has", "have", "per", "via", "after", "before", "within",
    "victim", "suspect", "cctv", "s", "ai", "confidence", "records", "record",
}
_SYNONYMS = {"home": "residence", "house": "residence", "central": "central"}
_MIN_SHARED_FOR_REFERENCE = 2
_SENT_SPLIT = re.compile(r"(?<=[.;])\s+")


# ── Data classes ───────────────────────────────────────────────────────────

@dataclass
class Record:
    uid: str
    source: str
    title: str
    text: str
    desc: str  # the event's own description (without AI insight)
    seconds: int  # absolute seconds since start of day 0 (monotonic, may exceed 86400)
    logged: str

    @property
    def tokens(self) -> set:
        return _tokens(f"{self.title} {self.text}")

    @property
    def title_tokens(self) -> set:
        return _tokens(self.title)


@dataclass
class Anchor:
    source_a: str
    record_a: Record
    source_b: str
    record_b: Record
    diff_s: int  # time_a - time_b : how far A's clock is ahead of B's
    method: str
    weight: float
    note: str = ""


@dataclass
class _Edge:
    samples: List[Tuple[int, int, float]] = field(default_factory=list)  # (diff, t_b, weight)


# ── Helpers ────────────────────────────────────────────────────────────────

def _tokens(text: str) -> set:
    out = set()
    for w in _WORD_RE.findall(text.lower()):
        w = _SYNONYMS.get(w, w)
        if len(w) < 3 or w in _STOP or w.isdigit():
            continue
        out.add(w)
    return out


def _hhmm_to_s(hhmm: str) -> int:
    h, m = hhmm.split(":")[:2]
    return int(h) * 3600 + int(m) * 60


def _fmt(seconds: int) -> Tuple[str, int]:
    day, rem = divmod(int(round(seconds)), 86400)
    return f"{rem // 3600:02d}:{(rem % 3600) // 60:02d}", day


def _stated_times(text: str) -> List[int]:
    return [int(h) * 3600 + int(m) * 60 for h, m in _TIME_RE.findall(text)]


def _build_records() -> List[Record]:
    records: List[Record] = []
    day = 0
    prev = -1
    # Timeline logs only carry HH:MM; events are chronological by id, so unwrap midnight.
    for ev in generate_timeline("-"):
        s = _hhmm_to_s(ev["time"])
        if s < prev:
            day += 1
        prev = s
        records.append(Record(
            uid=f"T{ev['id']}",
            source="gps" if ev["eventType"] == "movement" else ev["eventType"],  # GPS-derived
            title=ev["title"],
            text=ev["description"] + " " + ev.get("aiInsight", ""),
            desc=ev["description"],
            seconds=day * 86400 + s,
            logged=ev["time"],
        ))
    for i, pt in enumerate(generate_movement("-"), start=1):
        records.append(Record(
            uid=f"G{i}",
            source="gps",
            title=pt["label"],
            text="",
            desc="",
            seconds=_hhmm_to_s(pt["time"]),
            logged=pt["time"],
        ))
    return records


# ── Anchor detection ───────────────────────────────────────────────────────

def _detect_location(records: List[Record]) -> List[Anchor]:
    """Timeline event <-> GPS point sharing place words, close in time."""
    gps = [r for r in records if r.source == "gps"]
    anchors: List[Anchor] = []
    for r in records:
        if r.source == "gps" or r.source not in DEVICE_SOURCES:
            continue
        best: Optional[Tuple[int, int, Record, set]] = None
        for g in gps:
            shared = r.tokens & g.title_tokens
            if not shared:
                continue
            gap = abs(r.seconds - g.seconds)
            if gap > LOCATION_WINDOW_S:
                continue
            key = (len(shared), -gap)
            if best is None or key > (best[0], best[1]):
                best = (len(shared), -gap, g, shared)
        if best:
            n, _, g, shared = best
            anchors.append(Anchor(
                r.source, r, "gps", g, r.seconds - g.seconds, "location",
                weight=min(1.0, 0.5 + 0.25 * n),
                note="shared: " + ", ".join(sorted(shared)),
            ))
    return anchors


def _detect_stated(records: List[Record]) -> List[Anchor]:
    """Device event whose text states its own clock time."""
    anchors: List[Anchor] = []
    for r in records:
        if r.source not in DEVICE_SOURCES or r.source == "gps":
            continue
        # Only the description part (before AI insight) is the event's own claim.
        for st in _stated_times(r.desc)[:1]:
            # day-align the stated time with the logged time
            st_abs = st + (r.seconds // 86400) * 86400
            diff = r.seconds - st_abs
            if abs(diff) > STATED_WINDOW_S:
                continue
            ghost = Record(f"{r.uid}*", "text", r.title, "", "", st_abs, _fmt(st_abs)[0])
            anchors.append(Anchor(
                r.source, r, "stated", ghost, diff, "stated", weight=0.6,
                note="event text states its own time",
            ))
    return anchors


def _detect_reference(records: List[Record]) -> List[Anchor]:
    """A sentence cites a clock time and names a device event of another source.

    Matching is per sentence and keeps only the best candidate, so one cited time
    can never create several anchors. If the citer is itself a device clock the
    anchor can calibrate clocks (must agree within 30 min). If the citer is a
    human statement/report it is only ever reported as a possible time conflict.
    """
    anchors: List[Anchor] = []
    for a in records:
        for sent in _SENT_SPLIT.split(a.text):
            times = _stated_times(sent)
            if not times:
                continue
            stoks = _tokens(sent)
            best = None
            for b in records:
                if b.uid == a.uid or b.source == a.source or b.source not in DEVICE_SOURCES:
                    continue
                tt = b.title_tokens
                hit = stoks & tt
                if len(hit) < _MIN_SHARED_FOR_REFERENCE or len(hit) / max(len(tt), 1) < 0.66:
                    continue
                day = b.seconds // 86400
                for st in times:
                    st_abs = st + day * 86400
                    gap = abs(st_abs - b.seconds)
                    if gap > REFERENCE_WINDOW_S:
                        continue
                    key = (len(hit) / len(tt), -gap)
                    if best is None or key > best[0]:
                        best = (key, b, st_abs, hit, gap)
            if not best:
                continue
            _, b, st_abs, hit, gap = best
            device_citer = a.source in DEVICE_SOURCES
            if device_citer and gap > STATED_WINDOW_S:
                continue  # too far apart to trust as the same moment
            ghost = Record(f"{a.uid}->{b.uid}", a.source, a.title, "", "", st_abs, _fmt(st_abs)[0])
            anchors.append(Anchor(
                b.source, b, a.source if device_citer else STATEMENTS, ghost,
                b.seconds - st_abs, "reference",
                weight=0.7 if device_citer else 0.4,
                note=f"{a.uid} cites {_fmt(st_abs)[0]} for '{b.title}' (shared: "
                     + ", ".join(sorted(hit)) + ")",
            ))
    return anchors


def detect_anchors(records: List[Record]) -> List[Anchor]:
    return _detect_location(records) + _detect_stated(records) + _detect_reference(records)


# ── Estimation ─────────────────────────────────────────────────────────────

def _weighted_median(pairs: List[Tuple[float, float]]) -> float:
    pairs = sorted(pairs)
    total = sum(w for _, w in pairs)
    acc = 0.0
    for i, (v, w) in enumerate(pairs):
        acc += w
        if abs(acc - total / 2) < 1e-9 and i + 1 < len(pairs):
            return (v + pairs[i + 1][0]) / 2
        if acc > total / 2:
            return v
    return pairs[-1][0]


def _robust(samples: List[Tuple[int, int, float]]) -> Tuple[float, int, float, float]:
    """Weighted median diff after MAD outlier rejection -> (value, kept_n, spread_s, mean_weight)."""
    diffs = [d for d, _, _ in samples]
    med = statistics.median(diffs)
    kept = list(samples)
    if len(diffs) >= 3:
        mad = statistics.median(abs(d - med) for d in diffs) or 60.0
        kept = [x for x in samples if abs(x[0] - med) <= 3 * 1.4826 * mad] or kept
    val = _weighted_median([(d, w) for d, _, w in kept])
    ds = [d for d, _, _ in kept]
    spread = statistics.pstdev(ds) if len(ds) > 1 else 0.0
    return val, len(kept), spread, statistics.mean(w for _, _, w in kept)


def _fit_rate(samples: List[Tuple[int, int, float]]) -> Optional[float]:
    """Least-squares drift rate (seconds gained per hour) of diff vs. reference time.

    Needs >= 4 samples over >= 2 h and a decent fit (R^2 >= 0.5), otherwise a
    constant offset is the honest answer.
    """
    if len(samples) < 4:
        return None
    ts = [t for _, t, _ in samples]
    if max(ts) - min(ts) < 2 * 3600:
        return None
    ds = [d for d, _, _ in samples]
    tm, dm = statistics.mean(ts), statistics.mean(ds)
    sxx = sum((t - tm) ** 2 for t in ts)
    syy = sum((d - dm) ** 2 for d in ds)
    if sxx == 0 or syy == 0:
        return None
    sxy = sum((t - tm) * (d - dm) for t, d in zip(ts, ds))
    if (sxy * sxy) / (sxx * syy) < 0.5:
        return None
    return (sxy / sxx) * 3600


def _confidence(n: int, spread_s: float, weight: float, hops: int) -> int:
    base = 1 - 0.55 ** max(n, 0)            # more anchors -> more certainty
    tight = 1 / (1 + spread_s / 300.0)      # wide spread -> less certainty
    c = base * tight * min(1.0, weight) * (0.9 ** max(hops - 1, 0))
    return max(5, min(99, round(c * 100)))


def _status(offset_s: float, is_ref: bool, anchored: bool) -> str:
    if is_ref:
        return "reference"
    if not anchored:
        return "unanchored"
    a = abs(offset_s)
    if a < 60:
        return "in_sync"
    if a < 300:
        return "minor_drift"
    return "significant_drift"


def analyze(case_id: str, reference: Optional[str] = None) -> dict:
    records = _build_records()
    anchors = detect_anchors(records)

    device_sources = sorted(
        {r.source for r in records if r.source in DEVICE_SOURCES},
        key=lambda s: TRUST_ORDER.index(s) if s in TRUST_ORDER else 99,
    )
    by_source: Dict[str, List[Record]] = defaultdict(list)
    for r in records:
        by_source[r.source].append(r)

    # Pairwise edges between clocks (device sources + the STATEMENTS pseudo-node).
    # diff = clock_A - clock_B for the same real moment.
    edges: Dict[Tuple[str, str], List[Tuple[int, int, float]]] = defaultdict(list)
    anchor_count: Dict[str, int] = defaultdict(int)
    for an in anchors:
        if an.method == "stated" or an.source_a == an.source_b or an.source_b == STATEMENTS:
            continue
        edges[(an.source_a, an.source_b)].append((an.diff_s, an.record_b.seconds, an.weight))
        anchor_count[an.source_a] += 1
        anchor_count[an.source_b] += 1

    # adj[x] -> (y, clock_y - clock_x, n, spread, weight, samples of (clock_y - clock_x))
    adj: Dict[str, List[tuple]] = defaultdict(list)
    for (a, b), smp in edges.items():
        val, n, sp, w = _robust(smp)                       # val = clock_a - clock_b
        adj[b].append((a, val, n, sp, w, smp))
        adj[a].append((b, -val, n, sp, w, [(-d, t, ww) for d, t, ww in smp]))

    # Connected components; each gets its own reference clock.
    seen: set = set()
    components: List[List[str]] = []
    for node in list(adj):
        if node in seen:
            continue
        comp, dq = [], deque([node])
        seen.add(node)
        while dq:
            cur = dq.popleft()
            comp.append(cur)
            for nxt, *_ in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    dq.append(nxt)
        components.append(comp)
    components.sort(key=lambda c: -sum(1 for x in c if x in DEVICE_SOURCES))

    def rank(src: str) -> int:
        return TRUST_ORDER.index(src) if src in TRUST_ORDER else 99

    offset: Dict[str, float] = {}
    hops: Dict[str, int] = {}
    stats: Dict[str, Tuple[int, float, float]] = {}
    comp_ref: Dict[str, str] = {}
    rates: Dict[str, Optional[float]] = {}
    for ci, comp in enumerate(components):
        devs = [x for x in comp if x in DEVICE_SOURCES]
        if not devs:
            continue
        ref = reference if (ci == 0 and reference in devs) else min(devs, key=rank)
        offset[ref], hops[ref], stats[ref] = 0.0, 0, (0, 0.0, 1.0)
        dq = deque([ref])
        while dq:
            cur = dq.popleft()
            for nxt, d, n, sp, w, smp in adj[cur]:
                if nxt in offset:
                    continue
                offset[nxt] = offset[cur] + d              # d = clock_nxt - clock_cur
                hops[nxt] = hops[cur] + 1
                stats[nxt] = (n, sp, w)
                if cur == ref:
                    rates[nxt] = _fit_rate(smp)
                dq.append(nxt)
        for x in comp:
            comp_ref[x] = ref

    if components and any(x in DEVICE_SOURCES for x in components[0]):
        global_ref = comp_ref[components[0][0]]
    else:
        global_ref = device_sources[0] if device_sources else ""

    src_rows = []
    for s in device_sources:
        anchored = s in offset
        is_ref = anchored and comp_ref.get(s) == s
        off = offset.get(s, 0.0)
        n, sp, w = stats.get(s, (0, 0.0, 0.0))
        rate = rates.get(s)
        src_rows.append({
            "source": s,
            "event_count": len(by_source[s]),
            "anchor_count": anchor_count.get(s, 0),
            "offset_seconds": round(off),
            "drift_rate_s_per_hour": round(rate, 1) if rate else 0.0,
            "confidence": 100 if is_ref else (_confidence(n, sp, w, hops.get(s, 1)) if anchored else 0),
            "hops_from_reference": hops.get(s) if anchored else None,
            "compared_to": comp_ref.get(s) if anchored else None,
            "status": _status(off, is_ref, anchored),
        })
    row_by_src = {r["source"]: r for r in src_rows}

    # Claim conflicts: statements / documents citing a different time than a device log.
    conflicts = []
    for an in anchors:
        if an.method == "reference" and an.source_b == STATEMENTS and abs(an.diff_s) >= 60:
            conflicts.append({
                "event": an.record_a.title,
                "source": an.source_a,
                "logged_time": an.record_a.logged,
                "cited_time": _fmt(an.record_b.seconds)[0],
                "difference_seconds": an.diff_s,
                "note": an.note,
            })

    # Corrected timeline: shift only records from clocks with a trustworthy estimate.
    corrected = []
    for r in sorted(records, key=lambda x: x.seconds):
        row = row_by_src.get(r.source)
        shift = 0.0
        if row and row["status"] in ("in_sync", "minor_drift", "significant_drift"):
            shift = row["offset_seconds"]
            if row["drift_rate_s_per_hour"]:
                tmean = statistics.mean(x.seconds for x in by_source[r.source])
                shift += row["drift_rate_s_per_hour"] / 3600.0 * (r.seconds - tmean)
        new_s = round(r.seconds - shift)
        t, day = _fmt(new_s)
        corrected.append({
            "id": r.uid, "source": r.source, "title": r.title,
            "logged_time": r.logged, "corrected_time": t, "day_offset": day,
            "shift_seconds": round(shift), "_l": r.seconds, "_c": new_s,
        })
    raw_pos = {c["id"]: i for i, c in enumerate(sorted(corrected, key=lambda c: c["_l"]))}
    order_changes = [
        {"id": c["id"], "title": c["title"], "source": c["source"],
         "logged_position": raw_pos[c["id"]] + 1, "corrected_position": i + 1}
        for i, c in enumerate(sorted(corrected, key=lambda c: c["_c"]))
        if raw_pos[c["id"]] != i and c["shift_seconds"] != 0
    ]
    for c in corrected:
        c.pop("_l")
        c.pop("_c")

    anchor_rows = [{
        "method": an.method,
        "source_a": an.source_a, "event_a": an.record_a.title, "time_a": an.record_a.logged,
        "source_b": an.source_b if an.method != "stated" else "event text",
        "event_b": an.record_b.title,
        "time_b": _fmt(an.record_b.seconds)[0],
        "offset_seconds": an.diff_s,
        "weight": round(an.weight, 2),
        "note": an.note,
    } for an in anchors]

    drifted = [r for r in src_rows if r["status"] in ("minor_drift", "significant_drift")]
    parts = [f"{len(anchors)} anchor(s) detected automatically; reference clock: '{global_ref}'."]
    if drifted:
        parts.append("Clock drift: " + ", ".join(
            f"{r['source']} {r['offset_seconds']:+d}s vs {r['compared_to']} (confidence {r['confidence']}%)"
            for r in drifted) + ".")
    else:
        parts.append("No device clock drift detected.")
    if conflicts:
        parts.append(f"{len(conflicts)} statement/log time conflict(s) need review.")
    unanchored = [r["source"] for r in src_rows if r["status"] == "unanchored"]
    if unanchored:
        parts.append("Not enough anchors for: " + ", ".join(unanchored) + ".")

    return {
        "case_id": case_id,
        "reference_source": global_ref,
        "summary": " ".join(parts),
        "sources": src_rows,
        "anchors": anchor_rows,
        "conflicts": conflicts,
        "corrected_events": corrected,
        "order_changes": order_changes,
    }

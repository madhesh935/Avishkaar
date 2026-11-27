"""
Stage 4: assemble the knowledge graph (entities, timeline, relations) from tracks and events.

Output schema `aegis.video-graph/1` (JSON):
  video, entities[], events[] (the timeline), relations[], timeline_series, key_findings[], graph{nodes,edges}, limitations[]
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Optional

import numpy as np

from .detect import BAGS, PERSON, VEHICLES
from .events import Event
from .tracks import Track

# event type -> (relation type, source role, target role, directed)
RELATION_OF = {
    "meeting": ("MET", None, None, False),
    "proximity": ("NEAR", None, None, False),
    "walking_together": ("WALKED_WITH", None, None, False),
    "follows": ("FOLLOWED", "follower", "leader", True),
    "carries": ("CARRIED", "carrier", "item", True),
    "left_behind": ("LEFT_BEHIND", "owner", "item", True),
    "handover": ("HANDED_OVER", "giver", "receiver", True),
    "enters_vehicle": ("ENTERED", "person", "vehicle", True),
    "exits_vehicle": ("EXITED", "person", "vehicle", True),
    "rides": ("RODE", "rider", "vehicle", True),
}
KEY_TYPES = ["handover", "left_behind", "unattended_object", "follows", "enters_vehicle", "exits_vehicle",
             "meeting", "walking_together", "loitering", "running", "carries"]

LIMITATIONS = [
    "Everything here is machine-generated from the video and must be reviewed by an analyst before it is relied upon.",
    "People are tracked as anonymous figures (P1, P2, ...). No face recognition is performed; two different tracks may be the same person, and in rare cases one track may mix two people.",
    "Distances are rough estimates from on-screen body size (assuming a 1.7 m adult at similar depth to each other).",
    "Confidence is a heuristic score (detector confidence x how long and how clearly the situation holds), not a calibrated probability.",
    "Relations such as 'carries', 'hand-over' or 'enters vehicle' are inferred from box overlap and timing, and can be wrong when objects are small, occluded or look alike.",
]


def _kind(tr: Track) -> str:
    return "Person" if tr.cls == PERSON else ("Item" if tr.cls in BAGS else "Vehicle")


def _abs(start: Optional[str], t: float) -> Optional[str]:
    if not start:
        return None
    try:
        return (datetime.fromisoformat(start.replace("Z", "+00:00")) + timedelta(seconds=float(t))).isoformat()
    except ValueError:
        return None


def build_graph(job_id: str, case_id: str, video: dict, tracks: List[Track], events: List[Event], extra: dict,
                start_time: Optional[str], has_thumb: Dict[str, bool], qc: dict, candidates: Optional[list] = None) -> dict:
    ents = []
    for tr in tracks:
        speed = float(np.median(np.hypot(tr.vel[:, 0], tr.vel[:, 1]))) if len(tr.vel) else 0.0
        ents.append({
            "id": tr.id, "type": _kind(tr), "class": tr.cls, "label": f"{tr.id} ({tr.cls})",
            "t_first": round(tr.t0, 2), "t_last": round(tr.t1, 2), "duration_s": round(tr.duration, 2),
            "n_detections": int(len(tr.t)), "mean_confidence": round(float(tr.conf.mean()), 3),
            "thumbnail": f"/api/vgraph/jobs/{job_id}/thumb/{tr.id}" if has_thumb.get(tr.id) else None,
            "joined_tracks": int(tr.merged_from), "median_speed_body_heights_per_s": round(speed, 2),
            "frame_first": int(tr.frames[0]), "frame_last": int(tr.frames[-1]),
        })
    ev_out = []
    for e in events:
        ev_out.append({
            "id": e.id, "type": e.type, "t_start": round(e.t_start, 2), "t_end": round(e.t_end, 2),
            "time_abs": _abs(start_time, e.t_start), "entities": [{"id": i, "role": r} for i, r in e.entities],
            "confidence": round(e.confidence, 2), "text": e.text,
            "props": {k: (float(v) if isinstance(v, (np.floating,)) else v) for k, v in e.props.items()},
            "frame_start": e.frame_start, "frame_end": e.frame_end,
            "provenance": {"video_sha256": video["sha256"], "frame_start": e.frame_start, "frame_end": e.frame_end,
                           "frame_url": f"/api/vgraph/jobs/{job_id}/frame?t={e.t_start:.2f}"},
        })

    # aggregate events into relations between entities
    rel: Dict[tuple, dict] = {}
    for e in ev_out:
        spec = RELATION_OF.get(e["type"])
        if not spec:
            continue
        rtype, rs, rt, directed = spec
        roles = {x["role"]: x["id"] for x in e["entities"]}
        if directed:
            src, dst = roles.get(rs), roles.get(rt)
        else:
            ids = sorted(x["id"] for x in e["entities"])
            src, dst = ids[0], ids[1]
        if not src or not dst:
            continue
        r = rel.setdefault((src, dst, rtype), {"source": src, "target": dst, "type": rtype, "directed": directed,
                                                "t_start": e["t_start"], "t_end": e["t_end"], "count": 0, "confidence": 0.0, "event_ids": []})
        r["t_start"], r["t_end"] = min(r["t_start"], e["t_start"]), max(r["t_end"], e["t_end"])
        r["count"] += 1
        r["confidence"] = max(r["confidence"], e["confidence"])
        r["event_ids"].append(e["id"])
        if "item" in {x["role"] for x in e["entities"]} and rtype == "HANDED_OVER":
            r["via_item"] = next(x["id"] for x in e["entities"] if x["role"] == "item")
    relations = []
    for i, r in enumerate(sorted(rel.values(), key=lambda r: (r["t_start"], r["source"])), 1):
        r["id"] = f"R{i}"
        r["label"] = r["type"].replace("_", " ").lower() + (f" ×{r['count']}" if r["count"] > 1 else "")
        relations.append(r)

    # "possibly the same person" links (appearance only; never merged automatically)
    ident = []
    for a, b, dist in (candidates or []):
        ident.append({"a": a, "b": b, "similarity": round(1 - dist, 2), "note": "Similar clothing colour and never visible at the same time. Confirm before treating them as one person."})
        relations.append({"id": f"R{len(relations) + 1}", "source": a, "target": b, "type": "POSSIBLY_SAME_AS", "directed": False,
                          "t_start": min(next(e["t_first"] for e in ents if e["id"] == a), next(e["t_first"] for e in ents if e["id"] == b)),
                          "t_end": max(next(e["t_last"] for e in ents if e["id"] == a), next(e["t_last"] for e in ents if e["id"] == b)),
                          "count": 1, "confidence": round(max(0.0, 1 - dist / 0.5), 2), "label": f"possibly same person ({int((1 - dist) * 100)}% look-alike)", "event_ids": []})

    # AEGIS knowledge-graph export (nodes + edges)
    nodes = [{"id": f"video:{job_id}", "type": "Video", "label": video["filename"], "props": {k: video[k] for k in ("sha256", "duration_s", "fps", "width", "height")}}]
    edges = []
    for e in ents:
        nodes.append({"id": e["id"], "type": e["type"], "label": e["label"], "props": {k: e[k] for k in ("class", "t_first", "t_last", "duration_s", "mean_confidence")}})
        edges.append({"source": e["id"], "target": f"video:{job_id}", "type": "APPEARS_IN", "props": {"t_first": e["t_first"], "t_last": e["t_last"]}})
    for e in ev_out:
        nodes.append({"id": f"event:{e['id']}", "type": "Event", "label": e["text"],
                      "props": {"kind": e["type"], "t_start": e["t_start"], "t_end": e["t_end"], "time_abs": e["time_abs"], "confidence": e["confidence"], **e["props"]}})
        for x in e["entities"]:
            edges.append({"source": f"event:{e['id']}", "target": x["id"], "type": "INVOLVES", "props": {"role": x["role"]}})
    for r in relations:
        edges.append({"source": r["source"], "target": r["target"], "type": r["type"],
                      "props": {"t_start": r["t_start"], "t_end": r["t_end"], "count": r["count"], "confidence": r["confidence"], "event_ids": r["event_ids"]}})

    key = [e for t in KEY_TYPES for e in ev_out if e["type"] == t]
    key.sort(key=lambda e: (KEY_TYPES.index(e["type"]), -e["confidence"]))
    n_p = sum(1 for e in ents if e["type"] == "Person")
    summary = {"people": n_p, "items": sum(1 for e in ents if e["type"] == "Item"), "vehicles": sum(1 for e in ents if e["type"] == "Vehicle"),
               "events": len(ev_out), "relations": len(relations), "duration_s": video["duration_s"],
               "peak_people_in_view": int(max((s["persons"] for s in extra["people_count"]), default=0))}
    return {"schema": "aegis.video-graph/1", "job_id": job_id, "case_id": case_id, "video": dict(video, start_time=start_time),
            "summary": summary, "entities": ents, "events": ev_out, "relations": relations, "identity_candidates": ident,
            "timeline_series": extra["people_count"], "key_findings": key[:12], "graph": {"nodes": nodes, "edges": edges},
            "quality": qc, "limitations": LIMITATIONS}

"""Run the whole video -> knowledge graph pipeline for a job."""

from __future__ import annotations

import json
import os
import time
import traceback

import cv2

from . import detect, events, graph, store, tracks


class VideoGraphError(Exception):
    pass


def run(job_id: str, progress) -> None:
    job = store.load(job_id)
    d = store.job_dir(job_id)
    params = job["params"]
    vpath = os.path.join(d, job["video"]["stored"])

    progress("detect", 0.02, "Detecting and tracking people, items and vehicles")
    det = detect.run_detection(
        vpath, weights=f"yolov8{params.get('model', 's')}.pt", target_fps=float(params.get("target_fps", 8.0)),
        conf=float(params.get("conf", 0.30)), max_seconds=params.get("max_seconds"),
        progress=lambda p: progress("detect", 0.02 + 0.78 * p, f"Detecting and tracking ({int(p * 100)}%)"))
    if not det.dets:
        raise VideoGraphError("No people, carried items or vehicles were detected in this video.")

    progress("tracks", 0.82, "Cleaning tracks and re-joining broken ones")
    cfg = tracks.Config()
    raw, info = tracks.build_tracks(det, cfg)
    n_people_before = sum(1 for t in raw if t.cls == detect.PERSON)
    merged = tracks.merge_person_tracks(raw, cfg)
    final = tracks.finalize(merged, det.meta, cfg)
    n_people = sum(1 for t in final if t.cls == detect.PERSON)
    if not final:
        raise VideoGraphError("Detections were too brief or unreliable to form tracks. Try a longer or clearer video.")

    progress("events", 0.88, "Deriving events and relations")
    evs, extra = events.derive_events(final, det.meta)
    cands = tracks.identity_candidates(final, cfg)

    progress("export", 0.94, "Building the graph")
    os.makedirs(os.path.join(d, "thumbs"), exist_ok=True)
    has_thumb = {}
    for tr in final:
        if tr.thumb is not None:
            cv2.imwrite(os.path.join(d, "thumbs", f"{tr.id}.jpg"), tr.thumb, [cv2.IMWRITE_JPEG_QUALITY, 88])
            has_thumb[tr.id] = True
    # compact detections for on-demand annotated frames
    owner = {k: tr.id for tr in final for k in tr.raw_keys}
    rows = [[x.frame, round(x.t, 3), owner[(x.cls, x.tid)], x.cls, round(x.conf, 2), *[round(v, 1) for v in x.box]]
            for x in det.dets if (x.cls, x.tid) in owner]
    with open(os.path.join(d, "detections.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f)

    v = job["video"]
    video = {"filename": v["filename"], "sha256": v["sha256"], **{k: det.meta[k] for k in ("duration_s", "fps", "width", "height", "analysed_fps", "detector")}}
    qc = {"people_tracks_before_joining": n_people_before, "people_after_joining": n_people, "noise_tracks_dropped": info["dropped_noise_tracks"],
          "raw_tracks": info["raw_tracks"], "detections": len(det.dets), "analysed_fps": det.meta["analysed_fps"],
          "camera_motion_px": round(float(abs(det.cam_xy[-1]).max()) if len(det.cam_xy) else 0.0, 1)}
    g = graph.build_graph(job_id, job["case_id"], video, final, evs, extra, params.get("start_time"), has_thumb, qc, cands)
    with open(os.path.join(d, "graph.json"), "w", encoding="utf-8") as f:
        json.dump(g, f)
    progress("done", 1.0, "Knowledge graph ready")


def run_safely(job_id: str) -> None:
    last = {"t": 0.0, "p": -1.0, "stage": ""}

    def progress(stage: str, p: float, msg: str) -> None:
        now = time.monotonic()
        if stage == last["stage"] and abs(p - last["p"]) < 0.01 and now - last["t"] < 0.5:
            return                                           # don't rewrite the job file hundreds of times a second
        last.update(t=now, p=p, stage=stage)
        store.update(job_id, status="running", stage=stage, progress=round(p, 3), message=msg)

    try:
        store.update(job_id, status="running", stage="detect", progress=0.01, message="Starting", error=None)
        run(job_id, progress)
        store.update(job_id, status="done", stage="done", progress=1.0, message="Knowledge graph ready")
    except VideoGraphError as e:
        store.update(job_id, status="failed", stage="failed", error=str(e), message=str(e))
    except Exception as e:  # noqa: BLE001 - keep the trace for debugging, show a clean message to the user
        traceback.print_exc()
        store.update(job_id, status="failed", stage="failed", error=f"Internal error: {e}", message="Internal error")

"""Video Knowledge Graph API: upload a video -> people, items, vehicles, timeline of events and relations."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from typing import Optional

import cv2
import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from services.video_graph import detect, pipeline, store

router = APIRouter()

ALLOWED_EXT = {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"}
MAX_BYTES = 2 * 1024 ** 3
_RUN_LOCK = threading.Semaphore(1)       # one analysis at a time (CPU heavy)


def _require_job(job_id: str) -> dict:
    try:
        job = store.load(job_id)
    except ValueError:
        raise HTTPException(400, "Invalid job id")
    if not job:
        raise HTTPException(404, "Video analysis not found")
    return job


def _require_done(job_id: str) -> dict:
    job = _require_job(job_id)
    if job["status"] != "done":
        raise HTTPException(409, f"This analysis is {job['status']}; results are not available yet")
    return job


@router.post("/jobs")
async def create_job(
    file: UploadFile = File(...),
    case_id: str = Form(...),
    start_time: Optional[str] = Form(None),
    model: str = Form("s"),
    max_seconds: Optional[float] = Form(None),
):
    """Upload one video and start building its knowledge graph."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXT))}")
    if model not in ("n", "s"):
        raise HTTPException(400, "model must be 'n' (faster) or 's' (more accurate)")
    if start_time:
        try:
            datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(400, "start_time must be an ISO date-time, e.g. 2026-05-01T20:14:00")
    if max_seconds is not None and not (1 <= max_seconds <= 3600):
        raise HTTPException(400, "max_seconds must be between 1 and 3600")

    job_id = store.create_job(case_id, {"model": model, "start_time": start_time or None, "max_seconds": max_seconds})
    d = store.job_dir(job_id)
    stored = f"video{ext}"
    size = 0
    try:
        with open(os.path.join(d, stored), "wb") as out:
            while chunk := await file.read(1 << 20):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(413, "Video too large (2 GB limit)")
                out.write(chunk)
    except HTTPException:
        store.delete(job_id)
        raise
    store.update(job_id, video={"filename": os.path.basename(file.filename or stored), "stored": stored,
                                "sha256": detect.sha256_file(os.path.join(d, stored)), "bytes": size})

    def worker():
        with _RUN_LOCK:
            pipeline.run_safely(job_id)

    threading.Thread(target=worker, daemon=True, name=f"vgraph-{job_id}").start()
    return {"job_id": job_id, "status": "queued"}


@router.get("/jobs")
def list_jobs(case_id: Optional[str] = None):
    return {"jobs": store.list_jobs(case_id)}


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    j = _require_job(job_id)
    return {k: j.get(k) for k in ("job_id", "case_id", "status", "stage", "progress", "message", "error", "created")} | {
        "filename": (j.get("video") or {}).get("filename")}


@router.delete("/jobs/{job_id}")
def delete_job(job_id: str):
    _require_job(job_id)
    store.delete(job_id)
    return {"deleted": job_id}


@router.get("/jobs/{job_id}/graph")
def get_graph(job_id: str):
    _require_done(job_id)
    with open(os.path.join(store.job_dir(job_id), "graph.json"), "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/jobs/{job_id}/thumb/{entity_id}")
def get_thumb(job_id: str, entity_id: str):
    _require_job(job_id)
    if not entity_id.isalnum():
        raise HTTPException(400, "Bad id")
    p = os.path.join(store.job_dir(job_id), "thumbs", f"{entity_id}.jpg")
    if not os.path.exists(p):
        raise HTTPException(404, "No thumbnail")
    return FileResponse(p, media_type="image/jpeg")


_COLORS = {"person": (106, 230, 70), "item": (84, 180, 255), "vehicle": (154, 107, 255)}


@router.get("/jobs/{job_id}/frame")
def get_frame(job_id: str, t: float = 0.0, annotate: bool = True):
    """The video frame nearest to time t (seconds), with the tracked entities drawn on it."""
    job = _require_done(job_id)
    d = store.job_dir(job_id)
    with open(os.path.join(d, "detections.json"), "r", encoding="utf-8") as f:
        rows = json.load(f)
    if not rows:
        raise HTTPException(404, "No detections")
    times = np.array([r[1] for r in rows])
    t_near = float(times[int(np.argmin(np.abs(times - t)))])           # nearest analysed frame
    sel = [r for r in rows if abs(r[1] - t_near) < 1e-6]
    cap = cv2.VideoCapture(os.path.join(d, job["video"]["stored"]))
    cap.set(cv2.CAP_PROP_POS_FRAMES, sel[0][0])
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise HTTPException(404, "Frame could not be read")
    if annotate:
        for _, _, eid, cls, conf, x1, y1, x2, y2 in sel:
            kind = "person" if cls == "person" else ("item" if cls in detect.BAGS else "vehicle")
            col = _COLORS[kind]
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), col, 2)
            label = f"{eid} {conf:.2f}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(frame, (int(x1), int(y1) - th - 8), (int(x1) + tw + 6, int(y1)), col, -1)
            cv2.putText(frame, label, (int(x1) + 3, int(y1) - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    sc = min(1.0, 960 / max(frame.shape[:2]))
    if sc < 1:
        frame = cv2.resize(frame, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return Response(content=buf.tobytes(), media_type="image/jpeg", headers={"X-Frame-Time": f"{t_near:.3f}"})

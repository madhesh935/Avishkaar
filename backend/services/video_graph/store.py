"""Disk-backed job store for video-graph jobs (no database needed)."""

from __future__ import annotations

import json
import os
import shutil
import threading
import time
import uuid
from typing import Any, Dict, List, Optional

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "vgraph"))
_LOCK = threading.RLock()


def job_dir(job_id: str) -> str:
    if not job_id.isalnum():
        raise ValueError("bad job id")
    return os.path.join(ROOT, job_id)


def create_job(case_id: str, params: dict) -> str:
    job_id = uuid.uuid4().hex[:12]
    os.makedirs(job_dir(job_id), exist_ok=True)
    save(job_id, {"job_id": job_id, "case_id": case_id, "status": "queued", "stage": "queued", "progress": 0.0,
                  "message": "Queued", "created": time.time(), "params": params, "video": None, "error": None})
    return job_id


def load(job_id: str) -> Optional[Dict[str, Any]]:
    p = os.path.join(job_dir(job_id), "job.json")
    if not os.path.exists(p):
        return None
    for attempt in range(20):
        try:
            with _LOCK, open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except (PermissionError, json.JSONDecodeError):
            if attempt == 19:
                raise
            time.sleep(0.05 * (attempt + 1))
    return None


def save(job_id: str, data: Dict[str, Any]) -> None:
    d = job_dir(job_id)
    os.makedirs(d, exist_ok=True)
    data["updated"] = time.time()
    tmp = os.path.join(d, f"job.json.{threading.get_ident()}.tmp")
    with _LOCK:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        # Windows: os.replace can raise PermissionError while the UI poller / antivirus has the file open
        for attempt in range(20):
            try:
                os.replace(tmp, os.path.join(d, "job.json"))
                break
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(0.05 * (attempt + 1))


def update(job_id: str, **kw) -> Dict[str, Any]:
    with _LOCK:
        data = load(job_id) or {}
        data.update(kw)
        save(job_id, data)
        return data


def list_jobs(case_id: Optional[str] = None) -> List[Dict[str, Any]]:
    out = []
    if os.path.isdir(ROOT):
        for name in os.listdir(ROOT):
            try:
                j = load(name)
            except Exception:  # noqa: BLE001 - skip unreadable folders
                continue
            if j and (case_id is None or j.get("case_id") == case_id):
                out.append({k: j.get(k) for k in ("job_id", "case_id", "status", "stage", "progress", "message", "created")}
                           | {"filename": (j.get("video") or {}).get("filename")})
    return sorted(out, key=lambda x: -(x["created"] or 0))


def delete(job_id: str) -> bool:
    d = job_dir(job_id)
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
        return True
    return False


def fail_stale_jobs() -> None:
    """Jobs left 'running' by a server restart can never finish: mark them failed."""
    if not os.path.isdir(ROOT):
        return
    for name in os.listdir(ROOT):
        try:
            j = load(name)
        except Exception:  # noqa: BLE001
            continue
        if j and j.get("status") in ("queued", "running"):
            update(name, status="failed", stage="failed", error="The server restarted while this job was running.", message="Interrupted by a server restart")

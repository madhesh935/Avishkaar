# AEGIS Command

**An AI forensic-intelligence workspace for criminal investigations.** AEGIS Command brings a case's evidence (autopsy data, CCTV, GPS, timelines, witness statements) into one dashboard, links it in a knowledge graph, and uses machine learning and computer vision to estimate time of death, analyse CCTV video, reconcile clocks between evidence sources, and generate court-ready PDF reports.

![React](https://img.shields.io/badge/React-19-61dafb?logo=react&logoColor=white)
![TanStack Start](https://img.shields.io/badge/TanStack-Start-ef4444)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5-5c3ee8?logo=opencv&logoColor=white)
![YOLO](https://img.shields.io/badge/YOLOv8-Ultralytics-111f68)

### 🔗 Live demo: **<https://aegis-os-fykgazra.onslate.in/>**

📜 **What was added on top of the base project:** see the [changelog](CHANGELOG.md).

> **Demo data.** The eight cases on the dashboard (C-2041 to C-2048), their suspects, hypotheses and the evidence graph are **fictional demo data** (`src/data/data.ts`). The autopsy dataset and PMI model, the CCTV analyser, the clock-drift analyser, the PDF report generator and the video-analysis pipeline are real, working code.

## Why it exists

Investigators receive evidence from many places, each with its own clock, format and level of reliability. A CCTV recorder running a few minutes fast, a witness who remembers the wrong hour, or hours of footage nobody has time to watch can quietly change the story of a case. AEGIS puts the evidence side by side, says how sure it is, and always links a result back to its source so an analyst can check it.

Design principles:

- **Explain, don't just answer.** Every automated result carries a confidence score and a pointer to its source (video frame, record, timestamp).
- **Estimates are labelled as estimates.** Distances, ages of events and identities are never presented as fact.
- **No face recognition.** People in video are tracked as anonymous figures (P1, P2, ...). See [Privacy and ethics](#privacy-and-ethics).

## Features

**Command dashboard**
- Live statistics (active cases, high-risk cases, autopsies in the dataset, AI-flagged items, contradictions, missing evidence).
- AI risk heatmap of Tamil Nadu districts, a live investigation feed, and a sortable table of active investigations.
- A district filter in the header that drives the maps and dashboards.

**Case workspace** (one page per case, with tabs)
| Tab | What it does |
|---|---|
| **Forensic Body** | 3D-style autopsy visualisation: organ damage, trauma heatmap, skeletal / circulatory / nervous layers, injury table and post-mortem interval. |
| **Timeline Replay** | Step-by-step, 18-step investigation roadmap built from CCTV, phone, GPS, forensic and witness events, with play/pause and replay speed. |
| **Movement Map** | Victim and suspect routes on a Leaflet map with time-stamped points and a GPS-log import. |
| **Video Analysis** | Upload a video: get a knowledge graph of the people, items and vehicles in it, a timeline of what happens, the relations between them, and a clock-drift check of the camera's clock. |
| **Living Evidence Canvas** | Interactive knowledge graph of evidence, suspects and witnesses with confidence-weighted relations, an AI hypothesis engine and a contradiction detector. |

**Analysis modules (backend)**
- **Post-mortem interval (PMI) prediction.** A random-forest model trained on 3,000 autopsy records predicts the time since death from body-condition findings (rigor, livor, algor mortis, vitreous potassium, putrefaction, entomology, ...) and reports a confidence and the factors that drove the estimate.
- **CCTV frame analysis.** Extracts key frames (interval sampling, motion, scene changes) and describes what is visible in each, with timestamps.
- **Evidence semantic search.** ChromaDB-backed search over evidence relationships.
- **Clock-drift analyser.** Finds matching events across evidence sources automatically and estimates how far each device clock is off, with a corrected timeline and a list of statement-versus-log conflicts.
- **Forensic PDF report.** One click produces a case report (summary, findings, timeline with logged and corrected times, movement, clock drift, hypotheses, limitations) with a SHA-256 content fingerprint and a sign-off line.
- **Video knowledge graph.** YOLO detection and ByteTrack tracking turn a video into people, carried items and vehicles, then derive events (meetings, walking together, following, carrying, hand-overs, left-behind items, vehicle entry and exit) and relations, each with a confidence score and the source frame.

## Screenshots

The interface is a dark, glass-style "command centre". All screenshots below are from the running application.

### Command dashboard

Statistics, the Tamil Nadu risk heatmap, the live investigation feed and the table of active investigations.

![Command dashboard](docs/screenshots/01-dashboard.png)

### All cases

Every investigation with district, type, severity, AI confidence and the investigating officer.

![All cases](docs/screenshots/02-cases.png)

### Case workspace: Forensic Body

Autopsy visualisation with organ damage, injury table and the post-mortem interval, after loading a report.

![Case workspace: Forensic Body](docs/screenshots/03-case-forensic-body.png)

### Case workspace: Timeline Replay

The 18-step investigation roadmap built from CCTV, phone, GPS, forensic and witness events.

![Case workspace: Timeline Replay](docs/screenshots/04-case-timeline-replay.png)

### Case workspace: Movement Map

Victim and suspect routes on a map with time-stamped points.

![Case workspace: Movement Map](docs/screenshots/05-case-movement-map.png)

### Case workspace: Video Analysis

A video turned into a knowledge graph of the people in it, a clickable timeline with the annotated evidence frame, and the camera's clock drift (here 4 min 30 s behind) with corrected clock times.

![Case workspace: Video Analysis](docs/screenshots/06-case-video-analysis.png)

### Case workspace: Living Evidence Canvas

Interactive knowledge graph of evidence, suspects and witnesses, with the AI hypothesis engine and detected contradictions.

![Case workspace: Living Evidence Canvas](docs/screenshots/07-case-evidence-canvas.png)

### Risk heatmap

District-level crime and officer figures with an AI risk heatmap.

![Risk heatmap](docs/screenshots/08-heatmap.png)

### Timeline and movement

The replay timeline and movement map together on one page.

![Timeline and movement](docs/screenshots/09-timeline.png)

### Alerts

Live alerts across cases and the list of contradictions detected between evidence sources.

![Alerts](docs/screenshots/10-alerts.png)

### AEGIS copilot

A briefing chat for a case, with one-click prompts such as strongest suspect, CCTV anomaly, movement replay and contradictions.

![AEGIS copilot](docs/screenshots/11-copilot.png)

### Reports

Operational reports, district anomaly charts and the forensic report generator.

![Reports](docs/screenshots/12-reports.png)

### Generated forensic PDF report

First page of the automatically generated report, with the content fingerprint and sign-off line on the last page.

![Generated forensic PDF report](docs/screenshots/13-pdf-report.png)

## Tech stack and architecture

| Layer | Technology |
|---|---|
| Frontend | React 19, TanStack Start / Router / Query, Vite 7, TypeScript, Tailwind CSS 4, Radix UI, Framer Motion |
| Visualisation | React Flow (knowledge graphs), Leaflet (maps), Recharts (charts) |
| Backend | FastAPI, Pydantic, Uvicorn |
| Data and ML | pandas, scikit-learn (PMI model), ChromaDB (evidence search) |
| Computer vision | OpenCV, Ultralytics YOLOv8 + ByteTrack (people / item / vehicle tracking) |
| Reports | ReportLab (PDF) |
| Deployment | Cloudflare Workers configuration (`wrangler.jsonc`) for the frontend; the API is a standard Python service |

```mermaid
flowchart LR
  B["Browser<br/>React + TanStack Start"] -->|"/api/*  (Vite proxy)"| A["FastAPI :8000"]
  A --> C["case_router<br/>stats, timeline, movement,<br/>clock-drift, report"]
  A --> P["pmi_router<br/>predict, train"]
  A --> V["cctv_router<br/>frame analysis"]
  A --> G["vgraph_router<br/>video knowledge graph"]
  C --> D1["clock_drift.py"]
  C --> D2["report_generator.py"]
  P --> M["models/pmi_model.pkl"]
  A --> S["autopsy_service<br/>dataset/forensic_autopsy_3000.csv"]
  A --> E["chroma_db<br/>evidence search"]
  G --> Y["video_graph<br/>detect, tracks, events, graph"]
```

The Vite dev server proxies `/api` to `http://127.0.0.1:8000`, so the frontend only ever talks to its own origin.

## Getting started

### Prerequisites
- Node.js 20+ (or Bun) and npm
- Python 3.11+ (developed on 3.14)
- About 2 GB of disk for Python packages (PyTorch is pulled in by Ultralytics)

### 1. Install

```bash
# frontend
npm install

# backend
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run

```bash
# terminal 1 - API on http://127.0.0.1:8000  (interactive docs at /docs)
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000

# terminal 2 - web app on http://localhost:8080
npm run dev
```

Open <http://localhost:8080>, or try the deployed demo at <https://aegis-os-fykgazra.onslate.in/>. The first video analysis downloads the YOLO weights (about 22 MB) into `backend/data/models/`; later runs reuse them.

### 3. Try the video analysis

1. Open a case (for example **C-2041**) and choose the **Video Analysis** tab.
2. Click **Add CCTV & Log Data**, drop in a video, and optionally enter the clock time the camera showed when the video started.
3. Wait for the analysis (a 30-second clip takes roughly a minute on a laptop CPU).
4. Explore the result:
   - **Graph** (right): people, items and vehicles as nodes, relations as labelled edges. Hover or click a person to highlight their links; click a relation to see the evidence frame.
   - **Timeline** (left): events in order. Click one to see the annotated video frame, its confidence and, if you gave a start time, the clock time.
   - **Clock drift** (left, top): how far the camera's clock is from the other evidence sources, with an option to show corrected clock times.
   - **Export** downloads the whole graph as JSON.

> Tip: any ordinary video with people works, but the camera should be reasonably steady and people should be visible for more than about one second to be tracked.

### Other commands

```bash
npm run build            # production build
npm run lint             # ESLint
npx tsc --noEmit         # type-check
python backend/train_model.py   # retrain the PMI model from the CSV dataset
```

## API reference

Base URL `http://127.0.0.1:8000`. Interactive documentation is served at `/docs`.

### Cases and evidence
| Method | Path | Description |
|---|---|---|
| GET | `/api/stats` | Dashboard statistics. |
| GET | `/api/autopsies?limit=&skip=` | Page through the autopsy dataset. |
| GET | `/api/autopsy/{cpr_number}` | One autopsy record. |
| GET | `/api/cases/{case_id}/timeline` | Time-ordered investigation events. |
| GET | `/api/cases/{case_id}/movement` | GPS route points. |
| GET | `/api/search?query=&n_results=` | Semantic evidence search (ChromaDB). |

### Post-mortem interval
| Method | Path | Description |
|---|---|---|
| POST | `/api/pmi/predict` | Body: `Age, Sex, Height, Weight, Putrefaction, Putre_level, Rigor Mortis, Livor Mortis, Algor Mortis, Stomach Contents, Vitreous Potassium, Entomology`. Returns `predicted_pmi_hours`, `confidence_score`, per-factor `explanation`. |
| POST | `/api/pmi/train` | Retrain the model in the background. |

### CCTV frame analysis
| Method | Path | Description |
|---|---|---|
| GET | `/api/cctv/health` | Module status and OpenCV version. |
| POST | `/api/cctv/analyze` | Multipart `file`; query `max_frames` (10-2000), `interval` (0.5-10 s). Returns timestamped frame descriptions. |
| POST | `/api/cctv/analyze/raw` | Same, but returns only the raw JSON array. |

### Clock drift and reports
| Method | Path | Description |
|---|---|---|
| GET | `/api/cases/{case_id}/clock-drift?reference=` | Detected anchors, per-source clock offset and confidence, statement/log conflicts, corrected timeline. |
| GET | `/api/cases/{case_id}/report?format=pdf\|json&title=&fir=&district=&officer=&type=&status=` | Forensic report as a downloadable PDF (default) or JSON. |

### Video knowledge graph
| Method | Path | Description |
|---|---|---|
| POST | `/api/vgraph/jobs` | Multipart `file`, `case_id`; optional `start_time` (ISO date-time), `model` (`s` accurate, `n` fast), `max_seconds`. Returns `job_id`. |
| GET | `/api/vgraph/jobs?case_id=` | List analyses. |
| GET | `/api/vgraph/jobs/{id}` | Status, stage and progress. |
| GET | `/api/vgraph/jobs/{id}/graph` | Entities, events (timeline), relations, identity links and the exportable node/edge graph. |
| GET | `/api/vgraph/jobs/{id}/frame?t=` | The video frame nearest to time `t` with tracked entities outlined (JPEG). |
| GET | `/api/vgraph/jobs/{id}/thumb/{entity_id}` | Best thumbnail of a tracked entity. |
| DELETE | `/api/vgraph/jobs/{id}` | Delete an analysis and its stored video. |

## How the analysis modules work

### Clock-drift analyser (`backend/services/clock_drift.py`)
Every device keeps its own clock. The analyser estimates how far each one is from a reference clock **without anyone marking anchor events by hand**:

1. **Detect anchors** (records from two sources describing the same moment) three ways: shared place names between a timeline event and a GPS point; an event whose own text states a time; and a sentence that cites a time for another source's event.
2. **Estimate offsets** per source as a robust weighted median of the anchor differences (outliers rejected), propagated from the most trusted reference clock. Sources with no anchors are reported as "unanchored" and left uncorrected.
3. **Separate clocks from claims.** Times cited in human statements are never used to move a clock. They are listed as possible statement/log conflicts for review.

Sign convention: `offset = source clock - reference clock`, so a negative offset means the source runs behind. The analyser currently runs on the bundled demo case data (`backend/services/data_generator.py`); plug your own sources in there.

### Forensic PDF report (`backend/services/report_generator.py`)
Builds a structured report from the timeline, findings, GPS movement and the clock-drift result, then renders it with ReportLab: executive summary, findings, event timeline (logged versus drift-corrected times), movement, clock drift, hypotheses and contradictions, and a limitations note. A SHA-256 fingerprint of the content makes later edits detectable.

### Video knowledge graph (`backend/services/video_graph/`)
| Stage | Module | What happens |
|---|---|---|
| 1. Detect and track | `detect.py` | YOLOv8 + ByteTrack find people, bags (backpack, handbag, suitcase) and vehicles. Camera motion is estimated from background features so a hand-held camera does not look like people moving. A best thumbnail and a clothing-colour signature (hue, saturation **and** brightness) are kept per person. |
| 2. Clean tracks | `tracks.py` | Drops brief noise tracks and re-joins the fragments a tracker produces for one person after occlusion, using position continuity and clothing colour. Merging is conservative: a wrong merge fuses two people, which is worse than a split. Long-gap look-alikes are reported as "possibly the same person" **links** instead of being merged. |
| 3. Derive events | `events.py` | Appears, leaves, stands still, loiters, runs; meets, walks together, follows (the same path a few seconds behind); carries, hands over, leaves an item behind, unattended item; enters, exits or rides a vehicle. Distances use on-screen body size, so they work at any camera distance and are only rough metre estimates. |
| 4. Build the graph | `graph.py` | Entities, a time-ordered event list, aggregated relations, and a node/edge export (`aegis.video-graph/1`) with provenance (video SHA-256, frame range) on every event. |

Confidence is a heuristic score (detector confidence x how long and how clearly the situation holds), **not** a calibrated probability.

## Testing, accuracy and known limitations

```bash
python backend/test_video_graph.py   # 27 checks on synthetic scenes with known answers
npx tsc --noEmit                     # frontend type-check
python backend/test_cctv.py          # CCTV endpoint smoke test (needs the API running)
```

**Event logic tests.** `test_video_graph.py` builds synthetic scenes with pixel noise and known answers and checks both detections and silences: people walking together, one following another about 2 s behind, loitering, a meeting, a bag carried then left behind, a hand-over, entering and exiting a car, re-joining a person's fragments, and negative controls that must produce nothing (crossing strangers, different depths, a lone walker, a bystander near a car).

**Real-video check.** On a public 29-second clip of an office (two people, filmed hand-held), the pipeline found both people, reported two real meetings that were confirmed frame by frame, and linked the repeat appearances of each person as "possibly the same person" without ever merging the two people. It showed one person as several separate tracks, which is the intended conservative behaviour. This is a small evaluation, not a benchmark.

**Known limitations**
- Carrying, hand-over and vehicle events are verified on synthetic scenes only; they have not been validated on real footage.
- People are anonymous tracks. The same person can appear as several entities, and rarely one track can mix two people in a crowd.
- Distances are rough estimates from body size and assume similar depth. Heights and speeds are not reported.
- Detection runs on the CPU; long videos take proportionally longer.
- The clock-drift analyser and PDF report currently read the bundled demo case data.
- Cases, hypotheses and the evidence graph on the dashboard are demo data.

## Project structure

```
aegis-command/
├── src/                          # frontend (TanStack Start + React)
│   ├── routes/                   # pages: dashboard, cases, case workspace, heatmap, timeline, alerts, copilot, reports, settings
│   ├── components/aegis/         # UI: graphs, maps, panels (VideoGraphPanel, VideoEvidenceCanvas, InvestigationGraph, ...)
│   ├── lib/api.ts                # typed API client
│   ├── data/data.ts              # fictional demo cases and graph
│   └── styles.css                # theme
├── backend/                      # FastAPI service
│   ├── main.py                   # app, CORS, router registration
│   ├── routers/                  # case_router, pmi_router, cctv_router, vgraph_router
│   ├── services/
│   │   ├── clock_drift.py        # clock-drift analyser
│   │   ├── report_generator.py   # PDF report
│   │   ├── video_graph/          # detect, tracks, events, graph, store, pipeline
│   │   ├── cctv_analyzer.py      # frame analysis
│   │   ├── autopsy_service.py    # autopsy dataset access
│   │   └── chroma_db.py          # evidence search
│   ├── train_model.py            # PMI model training
│   ├── test_video_graph.py       # event-logic tests
│   └── requirements.txt
├── dataset/                      # forensic_autopsy_3000.csv, gps_log_C2041.csv
├── models/                       # pmi_model.pkl
├── docs/screenshots/             # images used in this README
├── release-notes/                # generated release notes
└── .github/workflows/            # ReleaseIQ release-notes workflow
```

## Privacy and ethics

AEGIS is an analyst-assist tool, not a decision-maker.

- **No face recognition** is performed anywhere. People are tracked as anonymous figures from body position and clothing colour only.
- All automated outputs are estimates with confidence scores and source links, to be reviewed by a qualified analyst before being relied upon in any proceeding.
- Uploaded videos and generated results are stored locally under `backend/data/` (git-ignored) and can be deleted from the interface.

## Credits and licences

- **Base project**: an earlier version of AEGIS Command, built by the original project team with scaffolding generated by Lovable. It is included in this repository's first commit; its original history is at <https://github.com/MuthuTej/aegis-command>.
- **New work in this repository** (clock-drift analyzer, PDF reports, video analysis, README): madhesh935. See the [changelog](CHANGELOG.md).
- **Sample footage in the screenshots**: frames from the *freiburg3_walking_xyz* sequence of the [TUM RGB-D benchmark](https://cvg.cit.tum.de/data/datasets/rgbd-dataset) (J. Sturm, N. Engelhard, F. Endres, W. Burgard, D. Cremers, *A Benchmark for the Evaluation of RGB-D SLAM Systems*, IROS 2012), licensed CC BY 4.0. The video itself is not included in this repository.
- **Object detection**: [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics), licensed AGPL-3.0. Check its terms before deploying AEGIS as a network service.
- **Maps**: tiles by [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, rendered with Leaflet.
- **UI**: React Flow, Recharts, Radix UI, Lucide icons, Tailwind CSS, Framer Motion.
- **Release notes**: generated by the ReleaseIQ GitHub Action (`.github/workflows/releaseiq.yml`), which expects a `RELEASEIQ_TOKEN` repository secret.

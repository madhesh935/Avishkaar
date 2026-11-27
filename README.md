# AEGIS Command

**An AI forensic-intelligence workspace for criminal investigations.** AEGIS Command brings a case's evidence (autopsy data, CCTV, GPS, timelines, witness statements) into one dashboard, links it in a knowledge graph, and uses machine learning and computer vision to estimate time of death, analyse CCTV video, reconcile clocks between evidence sources, and generate court-ready PDF reports.

![React](https://img.shields.io/badge/React-19-61dafb?logo=react&logoColor=white)
![TanStack Start](https://img.shields.io/badge/TanStack-Start-ef4444)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5-5c3ee8?logo=opencv&logoColor=white)
![YOLO](https://img.shields.io/badge/YOLOv8-Ultralytics-111f68)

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

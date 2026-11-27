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

"""
Automated Forensic Report Generation
====================================

Builds a structured case report from the data the platform already holds
(timeline, GPS movement, clock-drift analysis) and renders it as a PDF.

Nothing here invents facts: every section is a view of existing records. AI
estimates are labelled as such, and the PDF carries a SHA-256 fingerprint of
the report content so later edits are detectable.
"""

from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timezone
from typing import Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from services import clock_drift
from services.data_generator import generate_movement, generate_timeline

# Core PDF fonts only cover Latin-1 -> map the few symbols the data uses.
_REPLACE = {"₹": "Rs ", "→": "->", "≥": ">=", "≤": "<=", "’": "'", "‘": "'", "“": '"', "”": '"'}

INK = colors.HexColor("#0f172a")
MUTED = colors.HexColor("#64748b")
ACCENT = colors.HexColor("#0e7490")
RULE = colors.HexColor("#cbd5e1")
HEAD_BG = colors.HexColor("#e2e8f0")
SEV_COLORS = {
    "critical": colors.HexColor("#b91c1c"),
    "high": colors.HexColor("#c2410c"),
    "medium": colors.HexColor("#a16207"),
    "low": colors.HexColor("#15803d"),
}


def _clean(text) -> str:
    t = str(text)
    for k, v in _REPLACE.items():
        t = t.replace(k, v)
    return t.encode("latin-1", "replace").decode("latin-1")


def _p(text, style) -> Paragraph:
    return Paragraph(escape(_clean(text)), style)


def _fmt_offset(seconds: int) -> str:
    sign = "+" if seconds >= 0 else "-"
    s = abs(int(seconds))
    return f"{sign}{s // 60}m {s % 60:02d}s" if s >= 60 else f"{sign}{s}s"


# ── Report content (structured, hashable) ──────────────────────────────────

def build_report(case_id: str, meta: Optional[dict] = None) -> dict:
    meta = {k: v for k, v in (meta or {}).items() if v}
    timeline = generate_timeline(case_id)
    movement = generate_movement(case_id)
    drift = clock_drift.analyze(case_id)

    by_type: dict = {}
    for ev in timeline:
        by_type.setdefault(ev["eventType"], []).append(ev)

    corrected_by_uid = {c["id"]: c for c in drift["corrected_events"]}
    for ev in timeline:
        c = corrected_by_uid.get(f"T{ev['id']}")
        ev["corrected_time"] = c["corrected_time"] if c else ev["time"]
        ev["shift_seconds"] = c["shift_seconds"] if c else 0

    critical = [e for e in timeline if e["severity"] == "critical"]
    avg_conf = round(sum(e["confidence"] for e in timeline) / max(len(timeline), 1))

    summary_points = [
        f"{len(timeline)} timeline events analysed across {len(by_type)} evidence categories "
        f"(mean AI confidence {avg_conf}%).",
        f"{len(critical)} event(s) rated critical: "
        + "; ".join(e["title"] for e in critical[:4]) + ("; ..." if len(critical) > 4 else "."),
        f"{len(movement)} GPS movement points reconstructed between {movement[0]['time']} and {movement[-1]['time']}.",
        drift["summary"],
    ]
    final = by_type.get("narrative", [None])[0]
    if final:
        summary_points.append(f"AI conclusion: {final['aiInsight']}")

    content = {
        "case_id": case_id,
        "meta": meta,
        "summary_points": summary_points,
        "timeline": timeline,
        "findings": sorted((e for t in ("forensic", "autopsy") for e in by_type.get(t, [])), key=lambda e: e["id"]),
        "analysis": sorted((e for t in ("ai_hypothesis", "contradiction", "suspect", "narrative", "witness")
                            for e in by_type.get(t, [])), key=lambda e: e["id"]),
        "movement": movement,
        "clock_drift": drift,
    }
    digest = hashlib.sha256(json.dumps(content, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    content["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    content["report_id"] = f"AEG-{case_id}-{digest[:8].upper()}"
    content["sha256"] = digest
    return content


# ── PDF rendering ──────────────────────────────────────────────────────────

def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=base["Title"], fontName="Helvetica-Bold", fontSize=20,
                                textColor=INK, alignment=0, spaceAfter=2),
        "sub": ParagraphStyle("s", parent=base["Normal"], fontSize=9, textColor=MUTED, leading=12),
        "h1": ParagraphStyle("h1", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=12.5,
                             textColor=ACCENT, spaceBefore=14, spaceAfter=4),
        "body": ParagraphStyle("b", parent=base["Normal"], fontSize=9.2, leading=13, textColor=INK),
        "bullet": ParagraphStyle("bl", parent=base["Normal"], fontSize=9.2, leading=13, textColor=INK,
                                 leftIndent=10, bulletIndent=0, spaceAfter=2),
        "cell": ParagraphStyle("c", parent=base["Normal"], fontSize=8, leading=10, textColor=INK),
        "cellb": ParagraphStyle("cb", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8,
                                leading=10, textColor=INK),
        "small": ParagraphStyle("sm", parent=base["Normal"], fontSize=7.5, leading=10, textColor=MUTED),
        "note": ParagraphStyle("n", parent=base["Normal"], fontSize=8.2, leading=11.5, textColor=INK,
                               backColor=colors.HexColor("#f1f5f9"), borderPadding=6),
        "center": ParagraphStyle("ce", parent=base["Normal"], fontSize=8, alignment=TA_CENTER, textColor=MUTED),
    }


def _table(rows, widths, st, header=True, zebra=True):
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), HEAD_BG))
    if zebra:
        for i in range(2 if header else 1, len(rows), 2):
            style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f8fafc")))
    t.setStyle(TableStyle(style))
    return t


def _sev(ev_sev: str, st) -> Paragraph:
    col = SEV_COLORS.get(ev_sev, INK).hexval()[2:]
    return Paragraph(f'<font color="#{col}"><b>{escape(ev_sev.upper())}</b></font>', st["cell"])


def render_pdf(report: dict) -> bytes:
    st = _styles()
    buf = io.BytesIO()
    meta = report["meta"]
    case_id = report["case_id"]

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(18 * mm, 10 * mm, _clean(f"AEGIS Command  |  {report['report_id']}  |  CONFIDENTIAL - for investigative use"))
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.setStrokeColor(RULE)
        canvas.line(18 * mm, 13.5 * mm, A4[0] - 18 * mm, 13.5 * mm)
        canvas.restoreState()

    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm,
        title=_clean(f"Forensic Report {case_id}"), author="AEGIS Command",
    )
    W = A4[0] - 36 * mm
    story = []

    # Header
    story += [
        _p("AEGIS Forensic Intelligence Report", st["title"]),
        _p(f"Case {case_id}" + (f" - {meta['title']}" if meta.get("title") else ""), st["sub"]),
        Spacer(1, 4), HRFlowable(width="100%", thickness=1.2, color=ACCENT), Spacer(1, 6),
    ]
    info = [
        [_p("Report ID", st["cellb"]), _p(report["report_id"], st["cell"]),
         _p("Generated", st["cellb"]), _p(report["generated_at"], st["cell"])],
        [_p("FIR", st["cellb"]), _p(meta.get("fir", "-"), st["cell"]),
         _p("District", st["cellb"]), _p(meta.get("district", "-"), st["cell"])],
        [_p("Investigating officer", st["cellb"]), _p(meta.get("officer", "-"), st["cell"]),
         _p("Case type / status", st["cellb"]),
         _p(" / ".join(x for x in (meta.get("type"), meta.get("status")) if x) or "-", st["cell"])],
    ]
    story.append(_table(info, [32 * mm, W / 2 - 32 * mm, 32 * mm, W / 2 - 32 * mm], st, header=False, zebra=False))

    # 1 Summary
    story.append(_p("1. Executive summary", st["h1"]))
    for pt in report["summary_points"]:
        story.append(Paragraph(escape(_clean(pt)), st["bullet"], bulletText="•"))

    # 2 Findings
    story.append(_p("2. Forensic & autopsy findings", st["h1"]))
    rows = [[_p(h, st["cellb"]) for h in ("Time", "Finding", "Severity", "Conf.", "AI interpretation")]]
    for e in report["findings"]:
        rows.append([_p(e["time"], st["cell"]),
                     Paragraph(f"<b>{escape(_clean(e['title']))}</b><br/>{escape(_clean(e['description']))}", st["cell"]),
                     _sev(e["severity"], st), _p(f"{e['confidence']}%", st["cell"]), _p(e["aiInsight"], st["cell"])])
    story.append(_table(rows, [12 * mm, 62 * mm, 17 * mm, 11 * mm, W - 102 * mm], st))

    # 3 Timeline
    story.append(_p("3. Event timeline", st["h1"]))
    story.append(_p("Times are as logged by each source. 'Corrected' applies the clock-drift estimate from section 5 "
                    "(unchanged where no reliable estimate exists).", st["small"]))
    story.append(Spacer(1, 3))
    rows = [[_p(h, st["cellb"]) for h in ("#", "Logged", "Corrected", "Event", "Type", "Severity", "Conf.")]]
    for e in report["timeline"]:
        shifted = e["shift_seconds"] != 0
        rows.append([_p(e["id"], st["cell"]), _p(e["time"], st["cell"]),
                     Paragraph(f"<b>{e['corrected_time']}</b>" if shifted else e["corrected_time"], st["cell"]),
                     _p(e["title"], st["cell"]), _p(e["eventType"], st["cell"]),
                     _sev(e["severity"], st), _p(f"{e['confidence']}%", st["cell"])])
    story.append(_table(rows, [8 * mm, 14 * mm, 17 * mm, W - 8 * mm - 14 * mm - 17 * mm - 22 * mm - 17 * mm - 11 * mm,
                               22 * mm, 17 * mm, 11 * mm], st))

    # 4 Movement
    story.append(_p("4. Movement reconstruction", st["h1"]))
    rows = [[_p(h, st["cellb"]) for h in ("Time", "Subject", "Location / event", "Latitude", "Longitude")]]
    for m in report["movement"]:
        rows.append([_p(m["time"], st["cell"]), _p(m["type"], st["cell"]), _p(m["label"], st["cell"]),
                     _p(f"{m['lat']:.4f}", st["cell"]), _p(f"{m['lng']:.4f}", st["cell"])])
    story.append(_table(rows, [14 * mm, 20 * mm, W - 14 * mm - 20 * mm - 40 * mm, 20 * mm, 20 * mm], st))

    # 5 Clock drift
    d = report["clock_drift"]
    block = [_p("5. Clock drift analysis", st["h1"]), _p(d["summary"], st["body"]), Spacer(1, 4)]
    rows = [[_p(h, st["cellb"]) for h in ("Source", "Events", "Anchors", "Offset", "Compared to", "Confidence", "Status")]]
    for s in d["sources"]:
        rows.append([_p(s["source"], st["cell"]), _p(s["event_count"], st["cell"]), _p(s["anchor_count"], st["cell"]),
                     _p(_fmt_offset(s["offset_seconds"]) if s["status"] not in ("unanchored",) else "n/a", st["cell"]),
                     _p(s["compared_to"] or "-", st["cell"]),
                     _p(f"{s['confidence']}%" if s["status"] != "unanchored" else "-", st["cell"]),
                     _p(s["status"].replace("_", " "), st["cell"])])
    block.append(_table(rows, [22 * mm, 15 * mm, 17 * mm, 22 * mm, 26 * mm, 22 * mm, W - 124 * mm], st))
    story.append(KeepTogether(block))

    cal = [a for a in d["anchors"] if a["source_b"] != "statements"]
    if cal:
        story += [Spacer(1, 6), _p("Anchors used to calibrate clocks (detected automatically)", st["cellb"]), Spacer(1, 2)]
        rows = [[_p(h, st["cellb"]) for h in ("Method", "Record A", "Record B", "Difference")]]
        for a in cal:
            rows.append([_p(a["method"], st["cell"]),
                         _p(f"{a['source_a']}: {a['event_a']} @ {a['time_a']}", st["cell"]),
                         _p(f"{a['source_b']}: {a['event_b']} @ {a['time_b']}", st["cell"]),
                         _p(_fmt_offset(a["offset_seconds"]), st["cell"])])
        story.append(_table(rows, [20 * mm, (W - 44 * mm) / 2, (W - 44 * mm) / 2, 24 * mm], st))
    if d["conflicts"]:
        story += [Spacer(1, 6), _p("Statement / log time conflicts (possible - require analyst review)", st["cellb"]), Spacer(1, 2)]
        rows = [[_p(h, st["cellb"]) for h in ("Logged event", "Logged", "Cited", "Difference", "Basis")]]
        for c in d["conflicts"]:
            rows.append([_p(f"{c['source']}: {c['event']}", st["cell"]), _p(c["logged_time"], st["cell"]),
                         _p(c["cited_time"], st["cell"]), _p(_fmt_offset(c["difference_seconds"]), st["cell"]),
                         _p(c["note"], st["cell"])])
        story.append(_table(rows, [38 * mm, 14 * mm, 14 * mm, 20 * mm, W - 86 * mm], st))

    # 6 Analysis
    story.append(_p("6. Hypotheses, contradictions & witness evidence", st["h1"]))
    for e in report["analysis"]:
        story.append(KeepTogether([
            Paragraph(f"<b>{escape(_clean(e['title']))}</b> "
                      f"<font color='#64748b'>({escape(e['eventType'])}, {e['time']}, confidence {e['confidence']}%)</font>", st["body"]),
            _p(e["description"], st["body"]),
            Paragraph(f"<i>AI insight:</i> {escape(_clean(e['aiInsight']))}", st["small"]),
            Spacer(1, 5),
        ]))

    # 7 Integrity
    story.append(_p("7. Method, limitations & integrity", st["h1"]))
    story.append(_p(
        "This report was generated automatically from records held in AEGIS. Confidence scores, PMI estimates, "
        "CCTV descriptions, hypotheses and clock-drift offsets are machine-generated estimates, not findings of fact. "
        "Clock-drift anchors are detected by text and location matching; sources with no anchors are left uncorrected. "
        "All content must be reviewed by a qualified analyst before it is relied upon in any proceeding.", st["note"]))
    story += [
        Spacer(1, 8),
        Paragraph(f"<b>Content fingerprint (SHA-256):</b><br/><font name='Courier' size='7.5'>{report['sha256']}</font>", st["small"]),
        Spacer(1, 14),
        _table([[_p("Analyst reviewed by", st["cellb"]), _p("", st["cell"]), _p("Signature / date", st["cellb"]), _p("", st["cell"])]],
               [38 * mm, W / 2 - 38 * mm, 32 * mm, W / 2 - 32 * mm], st, header=False, zebra=False),
    ]

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return buf.getvalue()

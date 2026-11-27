import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, Camera, Clock, Download, Loader2, Trash2, Upload, Video, X } from "lucide-react";
import { VideoEvidenceCanvas } from "@/components/aegis/VideoEvidenceCanvas";
import { cn } from "@/lib/utils";
import {
  createVGraphJob,
  deleteVGraphJob,
  fetchClockDrift,
  fetchVGraph,
  fetchVGraphJob,
  fetchVGraphJobs,
  vgraphFrameUrl,
  vgraphGraphUrl,
  type ClockDriftResponse,
  type DriftSource,
  type VGraph,
  type VGraphEvent,
  type VGraphJob,
} from "@/lib/api";

const EVENT_COLOR: Record<string, string> = {
  appears: "#94a3b8", leaves: "#94a3b8", stationary: "#fbbf24", loitering: "#fb923c", running: "#f87171", proximity: "#38bdf8",
  meeting: "#22d3ee", walking_together: "#4ade80", follows: "#a78bfa", carries: "#60a5fa", handover: "#e879f9", left_behind: "#f43f5e",
  unattended_object: "#f43f5e", enters_vehicle: "#818cf8", exits_vehicle: "#818cf8", rides: "#818cf8",
};
const MINOR = new Set(["appears", "leaves"]);
const STAGES: Record<string, string> = { queued: "Queued", detect: "Detecting and tracking", tracks: "Cleaning tracks", events: "Deriving events", export: "Building the graph", done: "Done" };

const fmtT = (s: number) => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, "0")}`;
const fmtDur = (sec: number) => {
  const s = Math.round(Math.abs(sec));
  return s >= 60 ? `${Math.floor(s / 60)} min${s % 60 ? ` ${s % 60} s` : ""}` : `${s} s`;
};

const STATUS: Record<DriftSource["status"], { label: string; dot: string }> = {
  reference: { label: "reference", dot: "bg-primary" },
  in_sync: { label: "in sync", dot: "bg-emerald-400" },
  minor_drift: { label: "minor drift", dot: "bg-warn" },
  significant_drift: { label: "drifting", dot: "bg-danger" },
  unanchored: { label: "no data", dot: "bg-slate-600" },
};

/** The camera's clock error, from the Clock Drift analysis ("cctv" is the video camera). */
function cameraClock(d: ClockDriftResponse | null) {
  const row = d?.sources.find((s) => s.source === "cctv");
  if (!d || !row || row.status === "unanchored") return null;
  const off = row.offset_seconds; // camera clock minus reference clock
  return { row, off, off_: row.status !== "reference" && Math.abs(off) >= 60, ref: row.compared_to ?? d.reference_source };
}

// ── upload dialog (same pattern as the Timeline Replay "Add CCTV & Log Data") ──
function UploadDialog({ onClose, onStart, busy }: { onClose: () => void; onStart: (f: File, startTime: string, fast: boolean) => void; busy: boolean }) {
  const [file, setFile] = useState<File | null>(null);
  const [drag, setDrag] = useState(false);
  const [startTime, setStartTime] = useState("");
  const [fast, setFast] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}
      className="fixed inset-0 z-[100] flex items-center justify-center" style={{ background: "rgba(2,6,20,0.92)", backdropFilter: "blur(6px)" }}>
      <motion.div initial={{ scale: 0.92, y: 16 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.92, y: 16 }} onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Add CCTV and log data"
        className="w-[420px] max-w-[92vw] rounded-2xl border border-cyan-500/30 bg-[#060e26] p-6 shadow-2xl" style={{ boxShadow: "0 0 60px rgba(34,211,238,0.1)" }}>
        <div className="mb-5 flex items-center justify-between">
          <div>
            <div className="text-[12px] font-black uppercase tracking-[0.18em] text-cyan-400">Add CCTV &amp; Log Data</div>
            <div className="mt-0.5 text-[9px] text-slate-500">Video footage · people, timeline and relations are generated on upload</div>
          </div>
          <button onClick={onClose} aria-label="Close" className="text-slate-500 hover:text-white"><X className="h-4 w-4" /></button>
        </div>
        <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) setFile(f); }}
          onClick={() => input.current?.click()} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") input.current?.click(); }}
          className={cn("flex cursor-pointer flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed p-7 transition-all", drag ? "border-cyan-400 bg-cyan-500/10" : "border-white/10 hover:border-cyan-500/40 hover:bg-cyan-500/5")}>
          <Camera className={cn("h-10 w-10 transition-colors", drag ? "text-cyan-400" : "text-slate-500")} />
          <div className="text-center">
            <div className={cn("text-[11px] font-semibold", drag ? "text-cyan-300" : "text-slate-400")}>{file ? file.name : drag ? "Release to load the video" : "Drag & drop CCTV footage"}</div>
            <div className="mt-0.5 text-[9px] text-slate-600">{file ? `${(file.size / 1048576).toFixed(1)} MB · click to change` : "or click to browse · mp4, avi, mov, mkv, webm"}</div>
          </div>
          <input ref={input} type="file" accept="video/*" className="hidden" aria-label="Select a video" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        </div>
        <div className="mt-4 space-y-3 text-[11px] text-slate-400">
          <label className="flex items-center justify-between gap-3">
            <span>Video start time <span className="text-slate-600">(optional)</span></span>
            <input type="datetime-local" value={startTime} onChange={(e) => setStartTime(e.target.value)} className="h-8 rounded border border-white/10 bg-slate-900/60 px-2 text-slate-200" title="The clock time the camera showed when the video starts" />
          </label>
          <label className="flex items-center gap-2"><input type="checkbox" checked={fast} onChange={(e) => setFast(e.target.checked)} /> Fast mode <span className="text-slate-600">(quicker, less accurate)</span></label>
        </div>
        <div className="mt-5 flex justify-end gap-2">
          <button onClick={onClose} className="rounded-lg border border-white/10 px-3 py-1.5 text-[11px] font-semibold text-slate-400 hover:text-white">Cancel</button>
          <button disabled={!file || busy} onClick={() => file && onStart(file, startTime, fast)}
            className="flex items-center gap-1.5 rounded-lg border border-cyan-500/50 bg-cyan-950/40 px-3 py-1.5 text-[11px] font-bold text-cyan-300 transition-all hover:bg-cyan-500/20 disabled:opacity-40"
            style={{ boxShadow: "0 0 16px rgba(34,211,238,0.15)" }}>
            {busy ? <Loader2 className="h-3 w-3 animate-spin" /> : <Upload className="h-3 w-3" />} Analyse video
          </button>
        </div>
      </motion.div>
    </motion.div>
  );
}

// ── clock drift (left side) ────────────────────────────────────────────────
function ClockCard({ drift, clock, hasStart, correct, setCorrect }: {
  drift: ClockDriftResponse | null; clock: ReturnType<typeof cameraClock>; hasStart: boolean; correct: boolean; setCorrect: (v: boolean) => void;
}) {
  return (
    <div className="glass shrink-0 rounded-xl p-3 text-xs">
      <div className="mb-2 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-widest text-muted-foreground"><Clock className="h-3.5 w-3.5" /> Clock drift</div>
      {!drift ? (
        <p className="text-muted-foreground">Clock analysis is not available.</p>
      ) : (
        <>
          <p className={cn("mb-2 leading-snug", clock?.off_ ? "text-warn" : "text-foreground/90")}>
            {clock ? (clock.off_ ? `The camera clock is ${fmtDur(clock.off)} ${clock.off < 0 ? "behind" : "ahead of"} ${clock.ref}.` : "The camera clock matches the other evidence.") : "Not enough matching events to check the camera clock."}
          </p>
          <div className="space-y-1.5">
            {drift.sources.map((s) => {
              const st = STATUS[s.status];
              const none = s.status === "unanchored";
              return (
                <div key={s.source} className="flex items-center gap-2">
                  <span className={cn("h-2 w-2 shrink-0 rounded-full", st.dot)} />
                  <span className="w-16 shrink-0 font-mono uppercase">{s.source}</span>
                  <span className="w-20 shrink-0 font-mono text-[11px]">{none ? "n/a" : s.status === "reference" ? "reference" : `${s.offset_seconds >= 0 ? "+" : "-"}${fmtDur(s.offset_seconds)}`}</span>
                  <span className="flex-1 truncate text-right text-[10px] text-muted-foreground">{none ? st.label : `${s.confidence}%`}</span>
                </div>
              );
            })}
          </div>
          {clock?.off_ && hasStart && (
            <label className="mt-2 flex items-center gap-1.5 border-t border-border/30 pt-2 text-[11px] text-muted-foreground">
              <input type="checkbox" checked={correct} onChange={(e) => setCorrect(e.target.checked)} /> Show corrected clock times
            </label>
          )}
          {drift.conflicts.length > 0 && <p className="mt-2 text-[10px] text-muted-foreground">{drift.conflicts.length} statement/log time conflicts are listed in the PDF report.</p>}
        </>
      )}
    </div>
  );
}

/** Video analysis: who and what is in the video, what happens when, and how the camera's clock compares. */
export function VideoGraphPanel({ caseId }: { caseId: string }) {
  const [jobs, setJobs] = useState<VGraphJob[]>([]);
  const [jobId, setJobId] = useState<string | null>(null);
  const [job, setJob] = useState<VGraphJob | null>(null);
  const [g, setG] = useState<VGraph | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dialog, setDialog] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [selEntity, setSelEntity] = useState<string | null>(null);
  const [selEvent, setSelEvent] = useState<string | null>(null);
  const [showAll, setShowAll] = useState(false);
  const [drift, setDrift] = useState<ClockDriftResponse | null>(null);
  const [correct, setCorrect] = useState(true);

  const refreshJobs = useCallback(() => fetchVGraphJobs(caseId).then((r) => setJobs(r.jobs)).catch(() => {}), [caseId]);
  useEffect(() => {
    refreshJobs();
    fetchClockDrift(caseId).then(setDrift).catch(() => setDrift(null));
  }, [caseId, refreshJobs]);
  useEffect(() => {
    if (!jobId && jobs.length) setJobId(jobs.find((j) => j.status === "done")?.job_id ?? jobs[0].job_id);
  }, [jobs, jobId]);

  useEffect(() => {
    if (!jobId) return;
    let stop = false;
    const tick = async () => {
      try {
        const j = await fetchVGraphJob(jobId);
        if (stop) return;
        setJob(j);
        if (j.status === "done") {
          setG(await fetchVGraph(jobId));
          refreshJobs();
        } else if (j.status === "failed") {
          refreshJobs();
        } else {
          setTimeout(tick, 1500);
        }
      } catch (e) {
        if (!stop) setError(e instanceof Error ? e.message : "Lost connection to the backend");
      }
    };
    setG(null);
    setJob(null);
    setSelEntity(null);
    setSelEvent(null);
    tick();
    return () => {
      stop = true;
    };
  }, [jobId, refreshJobs]);

  async function start(file: File, startTime: string, fast: boolean) {
    setUploading(true);
    setError(null);
    try {
      const r = await createVGraphJob(file, caseId, { model: fast ? "n" : "s", startTime: startTime || undefined });
      setDialog(false);
      await refreshJobs();
      setJobId(r.job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  async function remove() {
    if (!jobId) return;
    await deleteVGraphJob(jobId).catch(() => {});
    setJobId(null);
    setG(null);
    setJob(null);
    refreshJobs();
  }

  const clock = cameraClock(drift);
  const hasStart = !!g?.video.start_time;
  const corrMs = clock?.off_ && correct ? -clock.off * 1000 : 0;
  const clockTime = (e: VGraphEvent) =>
    e.time_abs ? new Date(new Date(e.time_abs).getTime() + corrMs).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : null;

  const running = job && (job.status === "queued" || job.status === "running");
  const events = useMemo(
    () => (g ? g.events.filter((e) => (showAll || !MINOR.has(e.type)) && (!selEntity || e.entities.some((x) => x.id === selEntity))) : []),
    [g, showAll, selEntity],
  );
  const summary = g
    ? [[g.summary.people, "people"], [g.summary.items, "items"], [g.summary.vehicles, "vehicles"], [g.summary.events, "events"]]
        .filter(([n]) => (n as number) > 0).map(([n, l]) => `${n} ${l}`).concat(`${g.summary.duration_s.toFixed(0)} s`).join(" · ")
    : "Who appears, what happens and when";

  return (
    <div className="space-y-3">
      {/* header, same pattern as Timeline Replay */}
      <div className="glass flex flex-wrap items-center justify-between gap-3 rounded-xl px-4 py-2.5">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[11px] font-black uppercase tracking-[0.2em] text-cyan-400">Video Analysis</span>
            <span className="text-[9px] text-slate-600">·</span>
            <span className="text-[10px] font-bold tracking-widest text-slate-400">Case {caseId}</span>
          </div>
          <div className="text-[10px] tracking-wide text-slate-500">{summary}</div>
        </div>
        <div className="flex items-center gap-2">
          {jobs.length > 0 && (
            <>
              <select value={jobId ?? ""} onChange={(e) => setJobId(e.target.value)} aria-label="Choose an analysis" className="h-8 max-w-[280px] rounded-lg border border-white/10 bg-slate-900/60 px-2 text-[11px]">
                {jobs.map((j) => <option key={j.job_id} value={j.job_id}>{j.filename ?? j.job_id} · {j.status}</option>)}
              </select>
              <button onClick={remove} aria-label="Delete this analysis" className="text-slate-500 hover:text-danger"><Trash2 className="h-4 w-4" /></button>
            </>
          )}
          {g && jobId && (
            <a href={vgraphGraphUrl(jobId)} download={`aegis-video-graph-${jobId}.json`} className="flex items-center gap-1.5 rounded-lg border border-white/10 px-2.5 py-1.5 text-[10px] font-semibold text-slate-300 hover:text-white">
              <Download className="h-3 w-3" /> Export
            </a>
          )}
          <button onClick={() => setDialog(true)} className="flex items-center gap-1.5 rounded-lg border border-cyan-500/50 bg-cyan-950/40 px-3 py-1.5 text-[10px] font-bold text-cyan-300 transition-all hover:bg-cyan-500/20" style={{ boxShadow: "0 0 16px rgba(34,211,238,0.15)" }}>
            {uploading || running ? <Loader2 className="h-3 w-3 animate-spin" /> : <Upload className="h-3 w-3" />}
            Add CCTV &amp; Log Data
          </button>
        </div>
      </div>

      {error && <div role="alert" className="glass flex items-start gap-2 rounded-xl p-3 text-sm text-danger"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /> <span className="min-w-0 break-words">{error}</span></div>}

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[340px_1fr] xl:h-[640px]">
        {/* left: clock drift + timeline */}
        <div className="flex min-h-0 flex-col gap-4">
          <ClockCard drift={drift} clock={clock} hasStart={hasStart} correct={correct} setCorrect={setCorrect} />
          <div className="glass flex max-h-[460px] min-h-0 flex-1 flex-col rounded-xl p-3 xl:max-h-none">
            <div className="mb-2 flex items-center gap-2">
              <span className="text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">Timeline</span>
              {selEntity && <button onClick={() => setSelEntity(null)} className="flex items-center gap-1 rounded-full border border-primary/50 bg-primary/10 px-2 py-0.5 text-[10px] text-primary">{selEntity} <X className="h-3 w-3" /></button>}
              <label className="ml-auto flex items-center gap-1.5 text-[10px] text-muted-foreground"><input type="checkbox" checked={showAll} onChange={(e) => setShowAll(e.target.checked)} /> arrivals &amp; departures</label>
            </div>
            <div className="min-h-0 flex-1 space-y-1 overflow-y-auto pr-1">
              {!g && <p className="py-6 text-center text-xs text-muted-foreground">Events appear here once a video is analysed.</p>}
              {g && events.length === 0 && <p className="py-6 text-center text-xs text-muted-foreground">No events{selEntity ? ` involving ${selEntity}` : ""}.</p>}
              {g && jobId && events.map((e) => {
                const open = selEvent === e.id;
                const ct = hasStart ? clockTime(e) : null;
                return (
                  <div key={e.id} className={cn("rounded-md border", open ? "border-primary/60 bg-primary/5" : "border-border/30 bg-secondary/10")}>
                    <button onClick={() => setSelEvent(open ? null : e.id)} aria-expanded={open} className="flex w-full items-start gap-2 px-2 py-1.5 text-left text-xs">
                      <span className="w-12 shrink-0 font-mono text-[11px] text-muted-foreground">{fmtT(e.t_start)}</span>
                      <span className="mt-1 h-2 w-2 shrink-0 rounded-full" style={{ background: EVENT_COLOR[e.type] ?? "#94a3b8" }} />
                      <span className="min-w-0 flex-1 text-foreground/90">{e.text}</span>
                    </button>
                    {open && (
                      <div className="space-y-1.5 border-t border-border/30 px-2 pb-2 pt-1.5">
                        <img src={vgraphFrameUrl(jobId, e.t_start)} alt={`Video frame at ${fmtT(e.t_start)} with tracked people outlined`} className="w-full rounded border border-border/50" />
                        <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[10px] text-muted-foreground">
                          <span>confidence <b className="font-mono text-foreground">{Math.round(e.confidence * 100)}%</b></span>
                          {ct && <span>clock time <b className="font-mono text-foreground">{ct}</b>{corrMs ? " (corrected)" : ""}</span>}
                          <span className="font-mono">frames {e.frame_start}–{e.frame_end}</span>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* right: graph */}
        <div className="glass relative min-h-[420px] overflow-hidden rounded-xl">
          {g && jobId ? (
            <VideoEvidenceCanvas g={g} jobId={jobId} selected={selEntity} onSelect={setSelEntity} onOpenEvent={(e) => setSelEvent(e.id)} />
          ) : running && job ? (
            <div className="grid h-full place-items-center p-8">
              <div className="w-full max-w-sm">
                <div className="mb-1 flex items-center justify-between text-xs"><span className="flex items-center gap-2"><Loader2 className="h-3.5 w-3.5 animate-spin" /> {STAGES[job.stage] ?? job.stage}</span><span className="font-mono">{Math.round(job.progress * 100)}%</span></div>
                <div className="h-1.5 overflow-hidden rounded bg-secondary"><div className="h-full bg-primary transition-all" style={{ width: `${job.progress * 100}%` }} /></div>
              </div>
            </div>
          ) : job?.status === "failed" ? (
            <div role="alert" className="grid h-full place-items-center p-8 text-center"><div><div className="mb-1 flex items-center justify-center gap-2 font-medium text-danger"><AlertTriangle className="h-4 w-4" /> Analysis failed</div><p className="max-w-sm text-sm text-muted-foreground">{job.error}</p></div></div>
          ) : (
            <div className="grid h-full place-items-center p-8 text-center">
              <div className="max-w-xs text-muted-foreground">
                <Video className="mx-auto mb-3 h-9 w-9 opacity-50" />
                <p className="text-sm">No video analysed yet.</p>
                <p className="mt-1 text-[11px]">Use <b className="text-cyan-300">Add CCTV &amp; Log Data</b> to build a graph of the people in a video and what happens.</p>
              </div>
            </div>
          )}
        </div>
      </div>

      <p className="px-1 text-[10px] text-muted-foreground">Automated estimates from the video, with no face recognition. Review each result against the source frame before relying on it.</p>

      <AnimatePresence>{dialog && <UploadDialog onClose={() => setDialog(false)} onStart={start} busy={uploading} />}</AnimatePresence>
    </div>
  );
}

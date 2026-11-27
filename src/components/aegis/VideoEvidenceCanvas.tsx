import { useCallback, useMemo, useState } from "react";
import ReactFlow, {
  Background, BackgroundVariant, Controls, EdgeLabelRenderer, getBezierPath, Handle, Position,
  type Edge, type EdgeProps, type Node, type NodeProps,
} from "reactflow";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertTriangle, ArrowRightLeft, Brain, Briefcase, Car, Clock, Eye, EyeOff, Footprints, Hourglass, ShieldCheck, TrendingUp, User, Users, X, Zap,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { vgraphFrameUrl, type VGraph, type VGraphEntity, type VGraphEvent, type VGraphRelation } from "@/lib/api";

/**
 * Video Evidence Graph, drawn in the same visual language as the Living Evidence Canvas:
 * glass nodes with zone colours and glow, glowing animated edges with travelling particles and
 * confidence pills, a header badge, legend, minimap and insight / evidence panels.
 */

// ── edge styles (same shape as the evidence canvas) ────────────────────────
type EdgeStyle = { stroke: string; dashArray?: string; animated: boolean; glow: string; labelBg: string; labelText: string; particle: string; name: string };
const VG_EDGE: Record<string, EdgeStyle> = {
  MET:              { name: "Met / stood together", stroke: "#22d3ee", animated: true, glow: "drop-shadow(0 0 8px rgba(34,211,238,0.9))", labelBg: "rgba(8,50,60,0.95)", labelText: "#67e8f9", particle: "#22d3ee" },
  NEAR:             { name: "Close contact", stroke: "#38bdf8", animated: false, glow: "drop-shadow(0 0 6px rgba(56,189,248,0.7))", labelBg: "rgba(5,40,60,0.9)", labelText: "#7dd3fc", particle: "#38bdf8" },
  WALKED_WITH:      { name: "Walked together", stroke: "#34d399", animated: true, glow: "drop-shadow(0 0 6px rgba(52,211,153,0.6))", labelBg: "rgba(5,35,20,0.9)", labelText: "#6ee7b7", particle: "#34d399" },
  FOLLOWED:         { name: "Followed", stroke: "#f97316", dashArray: "6 4", animated: true, glow: "drop-shadow(0 0 6px rgba(249,115,22,0.7))", labelBg: "rgba(40,15,0,0.9)", labelText: "#fdba74", particle: "#f97316" },
  CARRIED:          { name: "Carried", stroke: "#eab308", animated: true, glow: "drop-shadow(0 0 6px rgba(234,179,8,0.7))", labelBg: "rgba(40,35,0,0.9)", labelText: "#fde047", particle: "#eab308" },
  HANDED_OVER:      { name: "Handed over", stroke: "#e879f9", animated: true, glow: "drop-shadow(0 0 8px rgba(232,121,249,0.8))", labelBg: "rgba(45,8,55,0.95)", labelText: "#f0abfc", particle: "#e879f9" },
  LEFT_BEHIND:      { name: "Left behind", stroke: "#ef4444", dashArray: "8 5", animated: true, glow: "drop-shadow(0 0 8px rgba(239,68,68,0.8))", labelBg: "rgba(40,5,5,0.95)", labelText: "#fca5a5", particle: "#ef4444" },
  ENTERED:          { name: "Vehicle entry / exit / ride", stroke: "#a78bfa", animated: true, glow: "drop-shadow(0 0 7px rgba(167,139,250,0.7))", labelBg: "rgba(25,10,50,0.9)", labelText: "#c4b5fd", particle: "#a78bfa" },
  EXITED:           { name: "Exited vehicle", stroke: "#a78bfa", animated: true, glow: "drop-shadow(0 0 7px rgba(167,139,250,0.7))", labelBg: "rgba(25,10,50,0.9)", labelText: "#c4b5fd", particle: "#a78bfa" },
  RODE:             { name: "Rode", stroke: "#a78bfa", animated: true, glow: "drop-shadow(0 0 7px rgba(167,139,250,0.7))", labelBg: "rgba(25,10,50,0.9)", labelText: "#c4b5fd", particle: "#a78bfa" },
  POSSIBLY_SAME_AS: { name: "Possibly the same person", stroke: "#94a3b8", dashArray: "3 6", animated: false, glow: "", labelBg: "rgba(15,20,30,0.85)", labelText: "#cbd5e1", particle: "#64748b" },
  EVENT:            { name: "Event link", stroke: "#7c6cc9", dashArray: "2 5", animated: false, glow: "", labelBg: "rgba(25,10,50,0.9)", labelText: "#c4b5fd", particle: "#7c6cc9" },
};
const LEGEND_ORDER = ["MET", "NEAR", "WALKED_WITH", "FOLLOWED", "CARRIED", "HANDED_OVER", "LEFT_BEHIND", "ENTERED", "POSSIBLY_SAME_AS"];

// ── zone styles for the node kinds ─────────────────────────────────────────
const ZONE = {
  person: { ring: "border-cyan-400/80", glow: "shadow-[0_0_28px_rgba(34,211,238,0.45)]", text: "text-cyan-200", grad: "from-cyan-950/80 to-slate-950/85", bar: "bg-cyan-400", color: "#22d3ee" },
  flagged: { ring: "border-red-500/80", glow: "shadow-[0_0_28px_rgba(239,68,68,0.6)]", text: "text-red-300", grad: "from-red-950/80 to-slate-950/85", bar: "bg-red-400", color: "#ef4444" },
  item: { ring: "border-amber-400/70", glow: "shadow-[0_0_22px_rgba(251,191,36,0.35)]", text: "text-amber-300", grad: "", bar: "bg-amber-400", color: "#fbbf24" },
  vehicle: { ring: "border-violet-400/70", glow: "shadow-[0_0_22px_rgba(167,139,250,0.35)]", text: "text-violet-300", grad: "", bar: "bg-violet-400", color: "#a78bfa" },
  event: { ring: "border-violet-500/50", glow: "shadow-[0_0_16px_rgba(139,92,246,0.25)]", text: "text-violet-300", grad: "", bar: "bg-violet-400", color: "#8b5cf6" },
} as const;

const EVENT_ICON: Record<string, LucideIcon> = {
  handover: ArrowRightLeft, left_behind: AlertTriangle, unattended_object: AlertTriangle, follows: Footprints, walking_together: Footprints,
  running: Footprints, meeting: Users, proximity: Users, loitering: Hourglass, stationary: Hourglass, enters_vehicle: Car, exits_vehicle: Car, rides: Car, carries: Briefcase,
};
const EVENT_LABEL: Record<string, string> = {
  handover: "Hand-over", left_behind: "Left behind", unattended_object: "Unattended item", follows: "Follows", walking_together: "Walk together", running: "Running",
  meeting: "Meeting", proximity: "Close contact", loitering: "Loitering", stationary: "Stands still", enters_vehicle: "Enters vehicle", exits_vehicle: "Exits vehicle", rides: "Rides",
};
const NODE_EVENT_TYPES = new Set(["handover", "left_behind", "unattended_object", "follows", "enters_vehicle", "exits_vehicle", "meeting", "walking_together", "loitering", "running"]);
const FLAG_TEXT: Record<string, string> = { left_behind: "Left an item behind", handover: "Item hand-over", follows: "Follows someone", loitering: "Loitering", running: "Running" };
const DANGER = new Set(["left_behind", "handover", "follows", "loitering"]);

const fmtT = (s: number) => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, "0")}`;

// ── nodes ──────────────────────────────────────────────────────────────────
function Handles({ color }: { color: string }) {
  const cls = `!h-1.5 !w-1.5 !border-0 ${color}`;
  const sides = [["top", Position.Top], ["bottom", Position.Bottom], ["left", Position.Left], ["right", Position.Right]] as const;
  return (
    <>
      {sides.map(([k, p]) => <Handle key={`s-${k}`} id={`s-${k}`} type="source" position={p} className={cls} />)}
      {sides.map(([k, p]) => <Handle key={`t-${k}`} id={`t-${k}`} type="target" position={p} className={cls} />)}
    </>
  );
}

function CountBadge({ n }: { n: number }) {
  if (!n) return null;
  return (
    <div className="absolute -top-1.5 -right-1.5 z-10 flex h-4 w-4 items-center justify-center rounded-full border border-slate-600 bg-slate-700">
      <span className="text-[8px] font-bold text-slate-300">{n}</span>
    </div>
  );
}

function ConfBar({ pct, color, label }: { pct: number; color: string; label: string }) {
  return (
    <div className="min-w-0 flex-1">
      <div className="mb-0.5 flex justify-between">
        <span className="text-[8px] uppercase tracking-wider text-slate-500">{label}</span>
        <span className="font-mono text-[8px] text-slate-400">{pct}%</span>
      </div>
      <div className="h-1 w-full overflow-hidden rounded-full bg-slate-800"><div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} /></div>
    </div>
  );
}

type NData = { kind: "person" | "item" | "vehicle" | "event"; entity?: VGraphEntity; event?: VGraphEvent; flags: string[]; danger: boolean; relationCount: number; dim: boolean };

function Avatar({ e, ring, size }: { e: VGraphEntity; ring: string; size: string }) {
  const Icon = e.type === "Person" ? User : e.type === "Vehicle" ? Car : Briefcase;
  return (
    <div className={`flex ${size} shrink-0 items-center justify-center overflow-hidden rounded-lg border ${ring} bg-slate-900/70`}>
      {e.thumbnail ? <img src={e.thumbnail} alt={e.label} className="h-full w-full object-cover object-top" /> : <Icon className="h-4 w-4 text-slate-400" />}
    </div>
  );
}

function EntityNode({ data, selected }: NodeProps<NData>) {
  const e = data.entity!;
  const z = data.kind === "person" ? (data.danger ? ZONE.flagged : ZONE.person) : data.kind === "vehicle" ? ZONE.vehicle : ZONE.item;
  const person = data.kind === "person";
  return (
    <div className={[
      "relative rounded-xl border-2 backdrop-blur-xl transition-all duration-300", person ? "min-w-[200px] px-3 py-2.5" : "min-w-[160px] px-3 py-2",
      person ? `bg-gradient-to-b ${z.grad}` : "bg-slate-950/80", z.ring, selected ? "ring-2 ring-white/30" : z.glow,
      person && data.danger ? "animate-suspect-pulse" : "", data.dim ? "opacity-25" : "",
    ].join(" ")}>
      <CountBadge n={data.relationCount} />
      <div className="mb-1.5 flex items-center gap-2">
        <Avatar e={e} ring={z.ring} size={person ? "h-11 w-11" : "h-8 w-8"} />
        <div className="min-w-0 flex-1">
          <div className={`text-[9px] font-semibold uppercase tracking-widest ${z.text} opacity-80`}>{person ? "Person" : `${data.kind === "vehicle" ? "Vehicle" : "Item"} · ${e.class}`}</div>
          <div className="truncate text-sm font-bold leading-tight text-white">{e.id}</div>
        </div>
      </div>
      <div className={`font-mono text-[10px] ${z.text} opacity-70`}>{fmtT(e.t_first)} – {fmtT(e.t_last)}{e.joined_tracks > 1 ? ` · ${e.joined_tracks} tracks joined` : ""}</div>
      {data.flags.slice(0, 1).map((f) => (
        <div key={f} className="mt-1.5 mr-1 inline-flex items-center gap-1 rounded border border-orange-500/40 bg-orange-900/30 px-1.5 py-0.5">
          <AlertTriangle className="h-2.5 w-2.5 text-orange-400" />
          <span className="text-[9px] font-medium text-orange-300">{f}</span>
        </div>
      ))}
      <Handles color={person && data.danger ? "!bg-red-400" : "!bg-slate-400"} />
    </div>
  );
}

function EventNode({ data, selected }: NodeProps<NData>) {
  const ev = data.event!;
  const Icon = EVENT_ICON[ev.type] ?? Clock;
  const z = ZONE.event;
  return (
    <div className={["relative min-w-[200px] max-w-[230px] rounded-xl border bg-slate-950/80 px-3 py-2 backdrop-blur-xl transition-all duration-300 hover:scale-[1.02]", z.ring, selected ? "ring-1 ring-white/20" : z.glow, data.dim ? "opacity-25" : ""].join(" ")}>
      <div className="mb-1 flex items-center gap-2">
        <div className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border ${z.ring} bg-slate-900/70`}><Icon className={`h-3.5 w-3.5 ${z.text}`} /></div>
        <div className="min-w-0 flex-1">
          <div className={`text-[9px] font-semibold uppercase tracking-widest ${z.text} opacity-70`}>Event · {fmtT(ev.t_start)}</div>
          <div className="truncate text-[12px] font-semibold leading-tight text-white">{EVENT_LABEL[ev.type] ?? ev.type}</div>
        </div>
      </div>
      <div className={`line-clamp-2 text-[10px] leading-snug ${z.text} opacity-75`}>{ev.text}</div>
      <div className="mt-1.5"><ConfBar pct={Math.round(ev.confidence * 100)} color={z.bar} label="Confidence" /></div>
      <Handles color="!bg-slate-400" />
    </div>
  );
}
const nodeTypes = { entity: EntityNode, event: EventNode };

// ── edge ───────────────────────────────────────────────────────────────────
function VideoEdge({ id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, data, selected, markerEnd }: EdgeProps) {
  const style = VG_EDGE[data?.relationType] ?? VG_EDGE.NEAR;
  const [path, lx, ly] = getBezierPath({ sourceX, sourceY, sourcePosition, targetX, targetY, targetPosition });
  const active = data?.highlighted || selected;
  const op = data?.dimmed ? 0.06 : active ? 1 : 0.6;
  const w = active ? 2.4 : 1.5;
  return (
    <>
      {style.glow && !data?.dimmed && <path d={path} fill="none" stroke={style.stroke} strokeWidth={w + 5} strokeOpacity={active ? 0.28 : 0.1} strokeDasharray={style.dashArray} style={{ filter: style.glow }} />}
      <path id={id} d={path} fill="none" stroke={style.stroke} strokeWidth={w} strokeOpacity={op} strokeDasharray={style.dashArray}
        className={style.animated && !data?.dimmed ? "forensic-edge-animated" : ""} markerEnd={markerEnd} style={{ transition: "stroke-opacity 0.3s, stroke-width 0.2s" }} />
      {style.animated && !data?.dimmed && (
        <circle r="3.5" fill={style.particle} opacity={0.9} className="forensic-particle">
          <animateMotion dur={data?.relationType === "LEFT_BEHIND" ? "1.4s" : "2.2s"} repeatCount="indefinite"><mpath href={`#${id}`} /></animateMotion>
        </circle>
      )}
      {!data?.dimmed && data?.label && (
        <EdgeLabelRenderer>
          <div className="nodrag nopan forensic-edge-label" style={{ position: "absolute", transform: `translate(-50%,-50%) translate(${lx}px,${ly}px)`, pointerEvents: "all", cursor: "pointer" }} onClick={data?.onClick}>
            <div className="flex items-center gap-1 whitespace-nowrap rounded-full border px-2 py-0.5 text-[9px] font-semibold tracking-wide select-none"
              style={{ background: style.labelBg, color: style.labelText, borderColor: style.stroke + "55", boxShadow: active ? `0 0 12px ${style.stroke}44` : "none", opacity: op > 0.2 ? 1 : 0 }}>
              {data.label}
              {data.confidence != null && <span className="ml-1 opacity-70">{data.confidence}%</span>}
            </div>
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
const edgeTypes = { video: VideoEdge };

// ── layout ─────────────────────────────────────────────────────────────────
type Pos = { x: number; y: number };

function computeLayout(g: VGraph, eventNodes: VGraphEvent[]): Record<string, Pos> {
  const pos: Record<string, Pos> = {};
  const people = g.entities.filter((e) => e.type === "Person");
  const others = g.entities.filter((e) => e.type !== "Person");
  const n = Math.max(people.length, 1);
  const R = Math.max(210, n * 62);
  people.forEach((p, i) => {
    const a = (2 * Math.PI * i) / n - Math.PI / 2;
    pos[p.id] = { x: R * Math.cos(a) * 1.35, y: R * Math.sin(a) };
  });
  others.forEach((o, i) => {
    const rel = g.relations.find((r) => (r.source === o.id || r.target === o.id) && pos[r.source === o.id ? r.target : r.source]);
    const partner = rel ? pos[rel.source === o.id ? rel.target : rel.source] : undefined;
    if (partner) {
      const ang = Math.atan2(partner.y, partner.x) + ((i % 3) - 1) * 0.5;
      pos[o.id] = { x: partner.x + 270 * Math.cos(ang), y: partner.y + 190 * Math.sin(ang) };
    } else {
      const a = (2 * Math.PI * i) / Math.max(others.length, 1) + 0.4;
      pos[o.id] = { x: (R + 330) * Math.cos(a) * 1.3, y: (R + 260) * Math.sin(a) };
    }
  });
  const maxX = Math.max(...Object.values(pos).map((p) => p.x), 0);
  eventNodes.forEach((e, i) => {
    pos[`event:${e.id}`] = { x: maxX + 470, y: (i - (eventNodes.length - 1) / 2) * 138 };
  });
  return pos;
}

function pickHandles(a: Pos, b: Pos) {
  const dx = b.x - a.x, dy = b.y - a.y;
  if (Math.abs(dx) > Math.abs(dy) * 1.15) return dx > 0 ? { s: "s-right", t: "t-left" } : { s: "s-left", t: "t-right" };
  return dy > 0 ? { s: "s-bottom", t: "t-top" } : { s: "s-top", t: "t-bottom" };
}

// ── panels ─────────────────────────────────────────────────────────────────
function Panel({ side, children }: { side: "left" | "right"; children: React.ReactNode }) {
  return (
    <motion.div initial={{ opacity: 0, x: side === "left" ? -32 : 32, scale: 0.96 }} animate={{ opacity: 1, x: 0, scale: 1 }} exit={{ opacity: 0, x: side === "left" ? -24 : 24, scale: 0.96 }} transition={{ duration: 0.22, ease: "easeOut" }}
      className={`pointer-events-auto absolute bottom-4 ${side === "left" ? "left-4" : "right-16"} z-50 max-h-[85%] w-72 overflow-y-auto rounded-xl border border-white/10 bg-slate-950/95 shadow-2xl backdrop-blur-xl`}>
      {children}
    </motion.div>
  );
}

function InfoRow({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="flex items-start gap-2">
      <span className="mt-0.5 shrink-0">{icon}</span>
      <span className="mt-0.5 w-16 shrink-0 text-[9px] uppercase text-slate-500">{label}</span>
      <span className="text-[11px] font-medium text-slate-200">{value}</span>
    </div>
  );
}

function InsightPanel({ g, e, flags, onClose, onPickRelation }: { g: VGraph; e: VGraphEntity; flags: string[]; onClose: () => void; onPickRelation: (r: VGraphRelation) => void }) {
  const rels = g.relations.filter((r) => r.source === e.id || r.target === e.id);
  const evs = g.events.filter((x) => x.entities.some((y) => y.id === e.id) && x.type !== "appears" && x.type !== "leaves");
  const danger = flags.length > 0;
  return (
    <Panel side="left">
      <div className={`flex items-center justify-between rounded-t-xl px-3 py-2 ${danger ? "bg-red-900/40" : "bg-cyan-900/40"}`}>
        <div className="flex items-center gap-2"><Brain className="h-3.5 w-3.5 text-violet-400" /><span className="text-[10px] font-bold uppercase tracking-widest text-violet-300">AI Insight</span></div>
        <button onClick={onClose} aria-label="Close insight panel" className="rounded p-0.5 transition-colors hover:bg-white/10"><X className="h-3.5 w-3.5 text-slate-400" /></button>
      </div>
      <div className="flex gap-3 border-b border-white/10 px-3 pb-2 pt-2.5">
        {e.thumbnail && <img src={e.thumbnail} alt={e.label} className="h-20 w-14 shrink-0 rounded-md border border-white/10 object-cover object-top" />}
        <div className="min-w-0">
          <div className="text-sm font-bold text-white">{e.id} <span className="text-[11px] font-normal text-slate-400">{e.class}</span></div>
          <div className="mt-0.5 font-mono text-[10px] text-slate-400">in view {fmtT(e.t_first)} – {fmtT(e.t_last)} ({e.duration_s.toFixed(0)} s)</div>
          {flags.map((f) => <span key={f} className="mr-1 mt-1 inline-block rounded bg-orange-500/70 px-1.5 py-0.5 text-[9px] font-bold uppercase text-white">{f}</span>)}
        </div>
      </div>
      <div className="space-y-1.5 px-3 py-2.5">
        <div className="flex gap-2">
          <Zap className="mt-0.5 h-3.5 w-3.5 shrink-0 text-yellow-400" />
          <p className="text-[11px] leading-relaxed text-slate-200">
            {rels.length === 0 && evs.length === 0 ? `${e.id} is only seen passing through; no relations were detected.` :
              `${e.id} takes part in ${evs.length} event${evs.length === 1 ? "" : "s"} and ${rels.length} relation${rels.length === 1 ? "" : "s"}.`}
          </p>
        </div>
        {rels.slice(0, 6).map((r) => (
          <button key={r.id} onClick={() => onPickRelation(r)} className="flex w-full items-center gap-2 rounded-md border border-white/10 bg-slate-900/60 px-2 py-1 text-left text-[10px] hover:border-white/30">
            <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: VG_EDGE[r.type]?.stroke }} />
            <span className="min-w-0 flex-1 truncate text-slate-200">{r.source === e.id ? r.target : r.source} · {r.label}</span>
            <span className="font-mono text-slate-500">{Math.round(r.confidence * 100)}%</span>
          </button>
        ))}
      </div>
      <div className="flex items-center gap-3 border-t border-white/10 px-3 py-2">
        <TrendingUp className="h-3 w-3 text-emerald-400" />
        <span className="text-[9px] uppercase tracking-wider text-slate-400">Detection</span>
        <div className="h-1 flex-1 overflow-hidden rounded-full bg-slate-800"><div className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-cyan-400" style={{ width: `${e.mean_confidence * 100}%` }} /></div>
        <span className="font-mono text-[10px] text-emerald-300">{Math.round(e.mean_confidence * 100)}%</span>
      </div>
    </Panel>
  );
}

function EvidencePanel({ g, jobId, item, onClose, onOpenEvent }: { g: VGraph; jobId: string; item: { rel?: VGraphRelation; event?: VGraphEvent }; onClose: () => void; onOpenEvent: (e: VGraphEvent) => void }) {
  const evs = item.event ? [item.event] : g.events.filter((e) => item.rel?.event_ids.includes(e.id));
  const style = item.rel ? VG_EDGE[item.rel.type] : VG_EDGE.EVENT;
  const first = evs[0];
  const title = item.rel ? item.rel.label : EVENT_LABEL[item.event!.type] ?? item.event!.type;
  const conf = Math.round((item.rel ? item.rel.confidence : item.event!.confidence) * 100);
  return (
    <Panel side="right">
      <div className="flex items-center justify-between rounded-t-xl bg-slate-800/60 px-3 py-2">
        <div className="flex items-center gap-2"><div className="h-2 w-2 rounded-full" style={{ background: style.stroke, boxShadow: `0 0 6px ${style.stroke}` }} /><span className="text-[10px] font-bold uppercase tracking-widest" style={{ color: style.labelText }}>{title}</span></div>
        <button onClick={onClose} aria-label="Close evidence panel" className="rounded p-0.5 transition-colors hover:bg-white/10"><X className="h-3.5 w-3.5 text-slate-400" /></button>
      </div>
      {first && (
        <button onClick={() => onOpenEvent(first)} className="block w-full border-b border-white/10" title="Open the evidence frame below">
          <img src={vgraphFrameUrl(jobId, first.t_start)} alt={`Evidence frame at ${fmtT(first.t_start)}`} className="w-full" />
        </button>
      )}
      <div className="space-y-2 px-3 py-2.5">
        <InfoRow icon={<ShieldCheck className="h-3 w-3 text-emerald-400" />} label="Confidence" value={`${conf}%`} />
        {first && <InfoRow icon={<Clock className="h-3 w-3 text-violet-400" />} label="Time" value={`${fmtT(first.t_start)}${first.t_end - first.t_start > 0.5 ? ` – ${fmtT(first.t_end)}` : ""}${first.time_abs ? ` (${new Date(first.time_abs).toLocaleTimeString()})` : ""}`} />}
        {first && <InfoRow icon={<AlertTriangle className="h-3 w-3 text-yellow-400" />} label="Source" value={`frames ${first.frame_start}–${first.frame_end} · SHA ${first.provenance.video_sha256.slice(0, 10)}…`} />}
        <div className="border-t border-white/10 pt-2">
          <div className="mb-1 text-[9px] uppercase tracking-widest text-slate-500">What was observed</div>
          {evs.slice(0, 4).map((e) => <p key={e.id} className="mb-1 text-[11px] leading-relaxed text-slate-200">{e.text}</p>)}
        </div>
        <p className="text-[9px] leading-snug text-slate-500">Machine-generated estimate. Review the frame before relying on it.</p>
      </div>
    </Panel>
  );
}

// ── legend ─────────────────────────────────────────────────────────────────
function Legend() {
  const [open, setOpen] = useState(false);
  return (
    <div className="pointer-events-auto absolute right-3 top-3 z-40">
      <button onClick={() => setOpen((v) => !v)} aria-expanded={open} className="flex items-center gap-1.5 rounded-lg border border-white/15 bg-slate-950/80 px-2.5 py-1.5 text-[10px] font-semibold text-slate-300 backdrop-blur transition-colors hover:bg-slate-900/90">
        <div className="h-2 w-2 rounded-full bg-cyan-400" /> LEGEND
      </button>
      {open && (
        <div className="mt-1.5 w-52 rounded-xl border border-white/10 bg-slate-950/95 p-3 shadow-2xl backdrop-blur-xl">
          <div className="mb-2 text-[9px] font-semibold uppercase tracking-widest text-slate-500">Relations</div>
          <div className="space-y-1.5">
            {LEGEND_ORDER.map((k) => {
              const s = VG_EDGE[k];
              return (
                <div key={k} className="flex items-center gap-2">
                  <div className="flex h-2 w-8 items-center"><div className="h-px flex-1" style={{ background: s.stroke, opacity: 0.85, backgroundImage: s.dashArray ? `repeating-linear-gradient(to right, ${s.stroke} 0, ${s.stroke} 4px, transparent 4px, transparent 8px)` : undefined }} /></div>
                  <span className="text-[9px] text-slate-300">{s.name}</span>
                </div>
              );
            })}
          </div>
          <div className="mt-2.5 border-t border-white/10 pt-2">
            <div className="mb-1.5 text-[9px] font-semibold uppercase tracking-widest text-slate-500">Nodes</div>
            {([["Person", ZONE.person.color], ["Person with flagged behaviour", ZONE.flagged.color], ["Carried item", ZONE.item.color], ["Vehicle", ZONE.vehicle.color], ["Event", ZONE.event.color]] as const).map(([l, c]) => (
              <div key={l} className="mb-1 flex items-center gap-2"><div className="h-2 w-2 rounded-full" style={{ background: c }} /><span className="text-[9px] text-slate-300">{l}</span></div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ── canvas ─────────────────────────────────────────────────────────────────
export function VideoEvidenceCanvas({ g, jobId, selected, onSelect, onOpenEvent }: {
  g: VGraph; jobId: string; selected: string | null; onSelect: (id: string | null) => void; onOpenEvent: (e: VGraphEvent) => void;
}) {
  const [showEvents, setShowEvents] = useState(false);
  const [showSame, setShowSame] = useState(false);
  const [hover, setHover] = useState<string | null>(null);
  const [selNode, setSelNode] = useState<string | null>(null);
  const [selEdge, setSelEdge] = useState<string | null>(null);

  const eventNodes = useMemo(() => g.events.filter((e) => NODE_EVENT_TYPES.has(e.type)).slice(0, 14), [g]);
  const flagsOf = useMemo(() => {
    const m: Record<string, { flags: string[]; danger: boolean }> = {};
    for (const e of g.events) {
      const f = FLAG_TEXT[e.type];
      if (!f) continue;
      for (const x of e.entities) {
        if (!x.id.startsWith("P")) continue;
        const cur = (m[x.id] ??= { flags: [], danger: false });
        if (!cur.flags.includes(f)) cur.flags.push(f);
        if (DANGER.has(e.type)) cur.danger = true;
      }
    }
    return m;
  }, [g]);
  const relCount = useMemo(() => {
    const m: Record<string, number> = {};
    for (const r of g.relations) { m[r.source] = (m[r.source] ?? 0) + 1; m[r.target] = (m[r.target] ?? 0) + 1; }
    return m;
  }, [g]);
  const pos = useMemo(() => computeLayout(g, eventNodes), [g, eventNodes]);

  const focus = hover ?? selNode;
  const neighbours = useMemo(() => {
    const s = new Set<string>();
    if (!focus) return s;
    s.add(focus);
    g.relations.forEach((r) => { if (r.source === focus) s.add(r.target); if (r.target === focus) s.add(r.source); });
    eventNodes.forEach((e) => { if (e.entities.some((x) => x.id === focus)) { s.add(`event:${e.id}`); e.entities.forEach((x) => s.add(x.id)); } });
    if (focus.startsWith("event:")) { const ev = eventNodes.find((e) => `event:${e.id}` === focus); ev?.entities.forEach((x) => s.add(x.id)); }
    return s;
  }, [focus, g, eventNodes]);

  const nodes: Node<NData>[] = useMemo(() => {
    const out: Node<NData>[] = g.entities.map((e) => ({
      id: e.id, type: "entity", position: pos[e.id] ?? { x: 0, y: 0 }, selected: selNode === e.id,
      data: { kind: e.type === "Person" ? "person" : e.type === "Vehicle" ? "vehicle" : "item", entity: e, flags: flagsOf[e.id]?.flags ?? [], danger: flagsOf[e.id]?.danger ?? false, relationCount: relCount[e.id] ?? 0, dim: !!focus && !neighbours.has(e.id) },
    }));
    if (showEvents) {
      eventNodes.forEach((ev) => out.push({
        id: `event:${ev.id}`, type: "event", position: pos[`event:${ev.id}`], selected: selNode === `event:${ev.id}`,
        data: { kind: "event", event: ev, flags: [], danger: false, relationCount: 0, dim: !!focus && !neighbours.has(`event:${ev.id}`) },
      }));
    }
    return out;
  }, [g, pos, flagsOf, relCount, selNode, focus, neighbours, showEvents, eventNodes]);

  const edges: Edge[] = useMemo(() => {
    const out: Edge[] = [];
    const add = (id: string, s: string, t: string, type: string, label: string | undefined, conf: number | undefined, directed: boolean, onClick?: () => void, forceDim = false) => {
      const hs = pickHandles(pos[s] ?? { x: 0, y: 0 }, pos[t] ?? { x: 0, y: 0 });
      const hl = !!focus && (s === focus || t === focus);
      const style = VG_EDGE[type] ?? VG_EDGE.NEAR;
      out.push({
        id, source: s, target: t, sourceHandle: hs.s, targetHandle: hs.t, type: "video", selected: selEdge === id,
        markerEnd: directed ? { type: "arrowclosed" as never, color: style.stroke, width: 16, height: 16 } : undefined,
        data: { relationType: type, label, confidence: conf, highlighted: hl, dimmed: forceDim || (!!focus && !hl), onClick },
      });
    };
    g.relations.forEach((r) => {
      if (r.type === "POSSIBLY_SAME_AS" && !showSame && !(focus && (r.source === focus || r.target === focus))) return;
      add(r.id, r.source, r.target, r.type, r.type === "POSSIBLY_SAME_AS" ? "same person?" : r.label, Math.round(r.confidence * 100), r.directed, () => { setSelEdge(r.id); setSelNode(null); });
    });
    if (showEvents) {
      eventNodes.forEach((ev) => ev.entities.forEach((x) => {
        if (pos[x.id]) add(`ev-${ev.id}-${x.id}`, x.id, `event:${ev.id}`, "EVENT", undefined, undefined, false);
      }));
    }
    return out;
  }, [g, pos, focus, selEdge, showSame, showEvents, eventNodes]);

  const selEntity = selNode ? g.entities.find((e) => e.id === selNode) : undefined;
  const selEv = selNode?.startsWith("event:") ? eventNodes.find((e) => `event:${e.id}` === selNode) : undefined;
  const selRel = selEdge ? g.relations.find((r) => r.id === selEdge) : undefined;
  const clear = useCallback(() => { setSelNode(null); setSelEdge(null); onSelect(null); }, [onSelect]);

  return (
    <div className="relative h-full w-full">
      <ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} edgeTypes={edgeTypes} fitView fitViewOptions={{ padding: 0.22 }} minZoom={0.2} maxZoom={2.5}
        proOptions={{ hideAttribution: true }} nodesDraggable
        onNodeClick={(_, n) => { setSelNode(n.id); setSelEdge(null); onSelect(n.id.startsWith("event:") ? null : n.id); }}
        onPaneClick={clear}
        onNodeMouseEnter={(_, n) => setHover(n.id)} onNodeMouseLeave={() => setHover(null)}
        onEdgeClick={(_, e) => { if (e.id.startsWith("ev-")) return; setSelEdge(e.id); setSelNode(null); }}>
        <Background variant={BackgroundVariant.Dots} gap={32} size={1} color="rgba(100,180,255,0.10)" />
        <Controls position="bottom-right" showInteractive={false} />
      </ReactFlow>

      <div className="pointer-events-none absolute left-3 top-3 z-40">
        <div className="flex items-center gap-2 rounded-lg border border-cyan-500/20 bg-slate-950/80 px-3 py-1.5 backdrop-blur">
          <div className="h-1.5 w-1.5 animate-pulse rounded-full bg-cyan-400" />
          <span className="text-[10px] font-semibold uppercase tracking-widest text-cyan-400">Video Evidence Graph</span>
          <span className="max-w-[160px] truncate text-[10px] text-slate-500">· {g.video.filename}</span>
          <span className="ml-1 text-[10px] text-slate-600">{g.entities.length} entities · {g.relations.length} relations</span>
        </div>
      </div>
      <Legend />

      <div className="pointer-events-auto absolute bottom-3 left-1/2 z-40 flex -translate-x-1/2 items-center gap-1.5 rounded-2xl border border-white/10 bg-slate-950/90 px-2 py-1.5 shadow-2xl backdrop-blur-xl">
        {([["Events", showEvents, setShowEvents], ["Look-alikes", showSame, setShowSame]] as const).map(([l, on, set]) => (
          <button key={l} onClick={() => set(!on)} aria-pressed={on}
            className={`flex items-center gap-1.5 rounded-lg border px-2 py-1 text-[10px] font-semibold ${on ? "border-violet-500/40 bg-violet-900/30 text-violet-300" : "border-white/10 text-slate-500"}`}>
            {on ? <Eye className="h-3 w-3" /> : <EyeOff className="h-3 w-3" />} {l}
          </button>
        ))}
      </div>

      <div className="pointer-events-none absolute inset-0 z-50">
        <AnimatePresence>
          {selEntity && <InsightPanel key="ins" g={g} e={selEntity} flags={flagsOf[selEntity.id]?.flags ?? []} onClose={clear} onPickRelation={(r) => { setSelEdge(r.id); setSelNode(null); }} />}
        </AnimatePresence>
        <AnimatePresence>
          {(selRel || selEv) && <EvidencePanel key="evd" g={g} jobId={jobId} item={{ rel: selRel, event: selEv }} onClose={clear} onOpenEvent={onOpenEvent} />}
        </AnimatePresence>
      </div>
    </div>
  );
}

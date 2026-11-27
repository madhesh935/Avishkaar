// Typed API client — all requests go through Vite proxy (/api, /pmi → :8000)

// ── Types ──────────────────────────────────────────────────────────────────

export interface AutopsyRecord {
  "CPR Number": string;
  Age: number;
  Sex: string;
  Height: number;
  Weight: number;
  Putrefaction: number;
  Putre_level: string | null;
  "Algor Mortis": number;
  "Rigor Mortis": string;
  "Livor Mortis": string;
  "Stomach Contents": string;
  "Vitreous Potassium": number;
  Entomology: string;
}

export interface AutopsiesResponse {
  data: AutopsyRecord[];
  count: number;
}

export interface TimelineEvent {
  id: string | number;
  time: string;
  title: string;
  eventType: string;
  description: string;
  confidence: number;
  severity: "critical" | "high" | "medium" | "low";
  aiInsight: string;
}

export interface TimelineResponse {
  case_id: string;
  timeline: TimelineEvent[];
}

export interface MovementPoint {
  lat: number;
  lng: number;
  label: string;
  time: string;
  type?: string;
}

export interface MovementResponse {
  case_id: string;
  movement: MovementPoint[];
}

export interface SearchResult {
  document: string;
  metadata: Record<string, unknown>;
  distance: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
}

export interface PMIRequest {
  Age: number;
  Sex: string;
  Height: number;
  Weight: number;
  Putrefaction: number;
  Putre_level: string;
  "Rigor Mortis": string;
  "Livor Mortis": string;
  "Algor Mortis": number;
  "Stomach Contents": string;
  "Vitreous Potassium": number;
  Entomology: string;
}

export interface PMIResponse {
  predicted_pmi_hours: number;
  confidence_score: number;
  explanation: Record<string, number>;
  message: string;
}

export interface StatsResponse {
  total_autopsies: number;
  active_cases: number;
  high_risk: number;
  ai_flagged: number;
  contradictions: number;
  missing_evidence: number;
  backend_online: boolean;
}

// ── Core fetch helper ──────────────────────────────────────────────────────

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`API ${path} → ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

// ── Autopsy endpoints ──────────────────────────────────────────────────────

export function fetchAutopsies(limit = 50, skip = 0): Promise<AutopsiesResponse> {
  return apiFetch<AutopsiesResponse>(`/api/autopsies?limit=${limit}&skip=${skip}`);
}

export function fetchAutopsyByCPR(cpr: string): Promise<AutopsyRecord> {
  return apiFetch<AutopsyRecord>(`/api/autopsy/${encodeURIComponent(cpr)}`);
}

// ── Case endpoints ─────────────────────────────────────────────────────────

export function fetchTimeline(caseId: string): Promise<TimelineResponse> {
  return apiFetch<TimelineResponse>(`/api/cases/${encodeURIComponent(caseId)}/timeline`);
}

export function fetchMovement(caseId: string): Promise<MovementResponse> {
  return apiFetch<MovementResponse>(`/api/cases/${encodeURIComponent(caseId)}/movement`);
}

export function fetchStats(): Promise<StatsResponse> {
  return apiFetch<StatsResponse>("/api/stats");
}

// ── Evidence search ────────────────────────────────────────────────────────

export function searchEvidence(query: string, nResults = 5): Promise<SearchResponse> {
  return apiFetch<SearchResponse>(
    `/api/search?query=${encodeURIComponent(query)}&n_results=${nResults}`
  );
}

// ── PMI prediction ─────────────────────────────────────────────────────────

export function predictPMI(data: PMIRequest): Promise<PMIResponse> {
  return apiFetch<PMIResponse>("/pmi/predict", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

// ── Clock drift analyzer ───────────────────────────────────────────────────

export interface DriftSource {
  source: string;
  event_count: number;
  anchor_count: number;
  offset_seconds: number;
  drift_rate_s_per_hour: number;
  confidence: number;
  hops_from_reference: number | null;
  compared_to: string | null;
  status: "reference" | "in_sync" | "minor_drift" | "significant_drift" | "unanchored";
}

export interface DriftAnchor {
  method: "location" | "stated" | "reference";
  source_a: string;
  event_a: string;
  time_a: string;
  source_b: string;
  event_b: string;
  time_b: string;
  offset_seconds: number;
  weight: number;
  note: string;
}

export interface DriftConflict {
  event: string;
  source: string;
  logged_time: string;
  cited_time: string;
  difference_seconds: number;
  note: string;
}

export interface DriftCorrectedEvent {
  id: string;
  source: string;
  title: string;
  logged_time: string;
  corrected_time: string;
  day_offset: number;
  shift_seconds: number;
}

export interface ClockDriftResponse {
  case_id: string;
  reference_source: string;
  summary: string;
  sources: DriftSource[];
  anchors: DriftAnchor[];
  conflicts: DriftConflict[];
  corrected_events: DriftCorrectedEvent[];
  order_changes: { id: string; title: string; source: string; logged_position: number; corrected_position: number }[];
}

export function fetchClockDrift(caseId: string): Promise<ClockDriftResponse> {
  return apiFetch<ClockDriftResponse>(`/api/cases/${encodeURIComponent(caseId)}/clock-drift`);
}

// ── Forensic report (PDF) ──────────────────────────────────────────────────

export interface ReportMeta {
  title?: string;
  fir?: string;
  district?: string;
  officer?: string;
  type?: string;
  status?: string;
}

/** Fetches the generated PDF and returns it as a Blob (caller triggers the download). */
export async function fetchCaseReportPdf(caseId: string, meta: ReportMeta = {}): Promise<Blob> {
  const qs = new URLSearchParams({ format: "pdf" });
  for (const [k, v] of Object.entries(meta)) if (v) qs.set(k, v);
  const path = `/api/cases/${encodeURIComponent(caseId)}/report?${qs}`;
  const res = await fetch(path);
  if (!res.ok) throw new Error(`API ${path} → ${res.status}: ${await res.text().catch(() => res.statusText)}`);
  return res.blob();
}

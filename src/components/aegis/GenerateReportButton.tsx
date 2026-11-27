import { useState } from "react";
import { FileDown, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cases } from "@/data/data";
import { fetchCaseReportPdf } from "@/lib/api";

type Props = {
  caseId: string;
  variant?: "default" | "secondary" | "outline";
  className?: string;
};

/** Generates the automated forensic report for a case on the backend and downloads it as a PDF. */
export function GenerateReportButton({ caseId, variant = "secondary", className }: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function generate() {
    setBusy(true);
    setError(null);
    try {
      const c = cases.find((x) => x.id === caseId);
      const blob = await fetchCaseReportPdf(caseId, {
        title: c?.title,
        fir: c?.fir,
        district: c?.district,
        officer: c?.officer,
        type: c?.type,
        status: c?.status,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `AEGIS-${caseId}-forensic-report.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      console.error("Report generation failed:", e);
      setError("Report generation failed. Check that the backend is running.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className={className}>
      <Button variant={variant} onClick={generate} disabled={busy}>
        {busy ? <Loader2 className="animate-spin" /> : <FileDown />}
        {busy ? "Generating…" : "Generate PDF report"}
      </Button>
      {error && (
        <div role="alert" className="mt-1 max-w-[220px] break-words text-[11px] text-danger">
          {error}
        </div>
      )}
    </div>
  );
}

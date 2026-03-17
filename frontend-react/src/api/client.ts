const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

export interface GenerateResult {
  status: "valid" | "invalid";
  campaign: string;
  output_key: string;
  image_paths: Record<string, string>;
  insights: {
    campaign_summary: Record<string, string>;
    executive_summary: string[];
    supporting_insights: {
      takeaway: string;
      insight_and_brand_implication: string;
    }[];
  };
}

export interface UploadResult {
  status: string;
  campaign: string;
  warnings: string[];
}

export interface ApiError {
  detail: string | { message: string; errors?: string[]; filenames?: string[]; missing?: string[] };
}

function formatError(detail: ApiError["detail"]): string {
  if (typeof detail === "string") return detail;
  const parts = [detail.message];
  if (detail.errors) parts.push(detail.errors.join("; "));
  if (detail.filenames) parts.push(detail.filenames.join(", "));
  if (detail.missing) parts.push(detail.missing.join(", "));
  return parts.join(": ");
}

export async function uploadFiles(campaignName: string, files: File[]): Promise<UploadResult> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));

  const res = await fetch(`${API_BASE}/api/campaigns/${encodeURIComponent(campaignName)}/files`, {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    const body: ApiError = await res.json();
    throw new Error(formatError(body.detail));
  }
  return res.json();
}

export async function generateDraft(
  campaignName: string,
  useSampleData: boolean
): Promise<GenerateResult> {
  const params = new URLSearchParams({ use_sample_data: String(useSampleData) });
  const res = await fetch(
    `${API_BASE}/api/campaigns/${encodeURIComponent(campaignName)}/generate?${params}`,
    { method: "POST" }
  );

  if (!res.ok) {
    const body: ApiError = await res.json();
    throw new Error(formatError(body.detail));
  }
  return res.json();
}

export function draftDownloadUrl(campaignName: string): string {
  return `${API_BASE}/api/campaigns/${encodeURIComponent(campaignName)}/draft`;
}

export async function listCampaigns(): Promise<string[]> {
  const res = await fetch(`${API_BASE}/api/campaigns`);
  const body = await res.json();
  return body.campaigns ?? [];
}

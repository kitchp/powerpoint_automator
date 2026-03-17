import { useState } from "react";
import { draftDownloadUrl, generateDraft, type GenerateResult, uploadFiles } from "./api/client";
import FileDropZone from "./components/FileDropZone";
import InsightsPanel from "./components/InsightsPanel";
import "./App.css";

type Status = "idle" | "uploading" | "generating" | "done" | "error";

export default function App() {
  const [campaignName, setCampaignName] = useState("Q3_Brand_Awareness_Campaign");
  const [templateFiles, setTemplateFiles] = useState<File[]>([]);
  const [dataFiles, setDataFiles] = useState<File[]>([]);
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState("");
  const [warnings, setWarnings] = useState<string[]>([]);
  const [result, setResult] = useState<GenerateResult | null>(null);

  const busy = status === "uploading" || status === "generating";

  async function handleGenerate() {
    const name = campaignName.trim();
    if (!name) {
      setError("Campaign name is required.");
      return;
    }

    setError("");
    setWarnings([]);
    setResult(null);

    let useSampleData = true;

    if (dataFiles.length > 0) {
      try {
        setStatus("uploading");
        const uploadResult = await uploadFiles(name, dataFiles);
        if (uploadResult.warnings?.length) setWarnings(uploadResult.warnings);
        useSampleData = false;
      } catch (e: any) {
        setError(e.message);
        setStatus("error");
        return;
      }
    }

    try {
      setStatus("generating");
      const res = await generateDraft(name, useSampleData);
      setResult(res);
      setStatus("done");
      if (res.status === "invalid") {
        setWarnings((w) => [...w, "Draft generated but validation failed. Check template placeholders and data schema."]);
      }
    } catch (e: any) {
      setError(e.message);
      setStatus("error");
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header__logo">META</div>
        <h1 className="header__title">PCA Draft Generator</h1>
        <p className="header__subtitle">Automated Post-Campaign Analysis</p>
      </header>

      <main className="main">
        <section className="panel">
          <label className="field">
            <span className="field__label">Campaign Name</span>
            <input
              className="field__input"
              type="text"
              value={campaignName}
              onChange={(e) => setCampaignName(e.target.value)}
              placeholder="e.g. Q3_Brand_Awareness_Campaign"
              disabled={busy}
            />
          </label>

          <div className="upload-grid">
            <div className="upload-col">
              <h2 className="upload-col__title">Template</h2>
              <p className="upload-col__hint">PowerPoint template (.pptx). Optional -- sample used if omitted.</p>
              <FileDropZone
                label="Drop .pptx template here"
                accept=".pptx"
                files={templateFiles}
                onChange={setTemplateFiles}
              />
            </div>

            <div className="upload-col">
              <h2 className="upload-col__title">Campaign Data</h2>
              <p className="upload-col__hint">
                Upload media metrics, brand lift, and campaign brief (.xlsx, .csv, .txt).
                Files must follow Spark naming taxonomy. Sample data used if none uploaded.
              </p>
              <FileDropZone
                label="Drop data files here"
                accept=".xlsx,.csv,.txt"
                multiple
                files={dataFiles}
                onChange={setDataFiles}
              />
            </div>
          </div>

          <button className="btn btn--primary" onClick={handleGenerate} disabled={busy}>
            {status === "uploading"
              ? "Uploading files..."
              : status === "generating"
                ? "Generating draft..."
                : "Generate PCA Draft"}
          </button>

          {error && <div className="alert alert--error">{error}</div>}
          {warnings.map((w, i) => (
            <div key={i} className="alert alert--warning">{w}</div>
          ))}
        </section>

        {result && (
          <section className="panel panel--result">
            <div className="result-header">
              <h2>Draft Ready</h2>
              <a
                className="btn btn--download"
                href={draftDownloadUrl(campaignName.trim())}
                download
              >
                Download PPTX
              </a>
            </div>
            <InsightsPanel result={result} />
          </section>
        )}
      </main>

      <footer className="footer">
        <span>Meta PCA Draft Generator</span>
      </footer>
    </div>
  );
}

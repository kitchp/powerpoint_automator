# Meta PCA Draft Generator

Automated Post-Campaign Analysis (PCA) draft PowerPoint generator. Takes campaign data -- media metrics, brand lift results, and a campaign brief -- runs them through a Gemini-powered RAG prompt for structured marketing insights, generates performance charts, and injects everything into a branded PowerPoint template.

Built as a clean backend/frontend split so the UI, storage layer, and LLM provider can each be swapped independently.

## Table of Contents

- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Running the App](#running-the-app)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Configuration](#configuration)
- [Storage Backends](#storage-backends)
- [Testing](#testing)
- [Naming Conventions (Spark Taxonomy)](#naming-conventions-spark-taxonomy)
- [Portability](#portability)
- [Legacy Code](#legacy-code)

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        Frontends                             │
│  ┌─────────────────┐  ┌───────────────┐  ┌───────────────┐  │
│  │  React + Vite   │  │   Streamlit   │  │     CLI       │  │
│  │  (TypeScript)   │  │   (Python)    │  │   (Python)    │  │
│  └────────┬────────┘  └───────┬───────┘  └───────┬───────┘  │
│           │ HTTP              │ HTTP             │ direct    │
└───────────┼───────────────────┼──────────────────┼───────────┘
            │                   │                  │
┌───────────▼───────────────────▼──────────────────▼───────────┐
│                    FastAPI Backend                            │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  Routers: /health, /api/campaigns/*, /api/*/generate   │  │
│  └────────────────────┬───────────────────────────────────┘  │
│                       │                                      │
│  ┌────────────────────▼───────────────────────────────────┐  │
│  │  Services: data, rag, chart, pptx, taxonomy, generation│  │
│  └────────────────────┬───────────────────────────────────┘  │
│                       │                                      │
│  ┌────────────────────▼───────────────────────────────────┐  │
│  │  Storage Interface: LocalStorage | GoogleDriveStorage   │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

**Key design decisions:**

- Services are plain Python -- no framework dependency, fully testable, portable
- Storage is an abstract interface -- swap local filesystem for Google Drive (or S3, SharePoint) by implementing one class
- Frontend is a dumb client -- all business logic lives server-side
- LLM is isolated in `rag_service.py` -- swap Gemini for any other model in one place

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+ (for the React frontend only)

### Install

```bash
# Clone the repo
git clone <repo-url>
cd meta-pca-draft-generator

# Python dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

# React frontend
cd frontend-react
npm install
cd ..
```

### Run

```bash
# Terminal 1: Start the backend API
python -m backend.app

# Terminal 2: Start the React frontend
cd frontend-react && npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

Click **Generate PCA Draft** -- the app will create sample campaign data, generate mock insights, build charts, and produce a downloadable PowerPoint.

## Running the App

### Backend API

```bash
python -m backend.app
```

Starts at `http://127.0.0.1:8000`. Interactive API docs available at [`/docs`](http://127.0.0.1:8000/docs).

### React Frontend (recommended)

```bash
cd frontend-react && npm run dev
```

Opens at `http://localhost:5173`. Requires the backend API to be running.

Features:
- Drag-and-drop file uploads for template and campaign data
- Real-time status indicators during generation
- Inline display of campaign summary, executive summary, and supporting insights
- One-click PPTX download

### Streamlit Frontend (alternative)

```bash
pip install -r frontend/requirements.txt
streamlit run frontend/streamlit_app.py
```

Requires the backend API to be running.

### CLI (no server required)

```bash
# Interactive mode
python -m cli.app

# Non-interactive
python -m cli.app --campaign-name "Q3_Brand_Awareness_Campaign"
```

The CLI calls services directly (no HTTP), so it works without starting the backend server.

## API Reference

All endpoints return JSON unless otherwise noted.

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check (`{"status": "ok"}`) |
| `GET` | `/api/campaigns` | List all campaign names |
| `GET` | `/api/campaigns/{name}/files` | List files for a campaign |
| `POST` | `/api/campaigns/{name}/files` | Upload and classify campaign data files |
| `POST` | `/api/campaigns/{name}/sample-data` | Generate sample campaign data |
| `POST` | `/api/campaigns/{name}/generate` | Run the full PCA generation pipeline |
| `GET` | `/api/campaigns/{name}/draft` | Download the generated PPTX (binary) |

### Generate endpoint

```bash
curl -X POST "http://127.0.0.1:8000/api/campaigns/MyCampaign/generate?use_sample_data=true"
```

**Query parameters:**
- `use_sample_data` (bool, default `false`) -- seed sample files before generation
- `template_path` (string, optional) -- absolute path to a custom .pptx template

**Response:**
```json
{
  "status": "valid",
  "campaign": "MyCampaign",
  "output_key": "/path/to/outputs/MyCampaign/MyCampaign_PCA_DRAFT.pptx",
  "image_paths": {
    "[[CHART_CHANNEL_PERFORMANCE]]": "/tmp/pca_charts_.../ctr_line.png",
    "[[CHART_AUDIENCE_PERFORMANCE]]": "/tmp/pca_charts_.../awareness_lift_pct_bar.png"
  },
  "insights": {
    "campaign_summary": { "budget": "$95,000", "..." : "..." },
    "executive_summary": ["Point 1", "Point 2", "Point 3"],
    "supporting_insights": [{ "takeaway": "...", "insight_and_brand_implication": "..." }]
  }
}
```

### Upload endpoint

```bash
curl -X POST "http://127.0.0.1:8000/api/campaigns/MyCampaign/files" \
  -F "files=@media_metrics.xlsx" \
  -F "files=@brand_lift.csv" \
  -F "files=@campaign_brief.txt"
```

Files are validated against Spark naming taxonomy, then classified by role (media_metrics, brand_lift, campaign_brief).

## Project Structure

```
.
├── backend/
│   ├── app.py                      # FastAPI application + CORS
│   ├── config.py                   # Centralised settings (paths, env vars)
│   ├── dependencies.py             # Dependency injection (storage provider)
│   ├── requirements.txt            # Pinned Python dependencies
│   ├── routers/
│   │   ├── health.py               # GET /health
│   │   ├── campaigns.py            # Campaign CRUD + file upload
│   │   └── generation.py           # Generate + download draft
│   ├── services/
│   │   ├── data_service.py         # Load/save campaign data via storage
│   │   ├── rag_service.py          # RAG prompt + Gemini/mock LLM
│   │   ├── chart_service.py        # Chart generation (isolated temp dirs)
│   │   ├── pptx_service.py         # Template injection + validation
│   │   ├── taxonomy_service.py     # Spark filename validation + classification
│   │   └── generation_service.py   # Unified pipeline orchestrator
│   ├── storage/
│   │   ├── base.py                 # CampaignStorage abstract interface
│   │   └── local.py                # Local filesystem implementation
│   └── tests/
│       ├── test_data_service.py
│       ├── test_rag_service.py
│       ├── test_chart_service.py
│       ├── test_pptx_service.py
│       ├── test_taxonomy_service.py
│       └── test_generation_service.py
│
├── frontend-react/                 # React + TypeScript (Vite)
│   ├── src/
│   │   ├── api/client.ts           # Type-safe API client
│   │   ├── components/
│   │   │   ├── FileDropZone.tsx     # Drag-and-drop upload component
│   │   │   └── InsightsPanel.tsx    # Results display component
│   │   ├── App.tsx                  # Main application
│   │   ├── App.css                  # Styles
│   │   └── main.tsx                 # Entry point
│   ├── package.json
│   └── tsconfig.json
│
├── frontend/                       # Streamlit (alternative frontend)
│   ├── streamlit_app.py
│   └── requirements.txt
│
├── cli/
│   └── app.py                      # CLI entry point (calls services directly)
│
├── .gitignore
└── README.md
```

### What's NOT committed (via .gitignore)

| Path | Reason |
|------|--------|
| `.venv/` | Python virtual environment (~485 MB) |
| `node_modules/` | npm packages (~118 MB) |
| `.cache/` | Matplotlib font cache |
| `drive_sim/` | Campaign data -- may contain real client data |
| `outputs/` | Generated PPTX drafts |
| `charts/` | Generated chart PNGs |
| `templates/` | Auto-generated sample templates |
| `*.pptx` | Binary PowerPoint files |
| `.env`, `credentials.json`, etc. | API keys and secrets |
| `__pycache__/` | Python bytecode |

## Configuration

All configuration is via environment variables. No config files needed.

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | *(empty)* | Google Gemini API key. Without it, mock insights are used. |
| `PCA_STORAGE_BACKEND` | `local` | Storage backend: `local` or `gdrive` (future) |
| `PCA_API_HOST` | `127.0.0.1` | Backend API bind address |
| `PCA_API_PORT` | `8000` | Backend API port |
| `VITE_API_BASE` | `http://127.0.0.1:8000` | React frontend: backend API URL |

### Using a `.env` file

Create a `.env` in the project root (it's gitignored):

```bash
GEMINI_API_KEY=your_api_key_here
PCA_STORAGE_BACKEND=local
```

## Storage Backends

The app uses a `CampaignStorage` abstract interface. Every service reads and writes through this abstraction, so the underlying storage can be swapped without touching business logic.

### Local (default)

Reads/writes to `drive_sim/` (inputs) and `outputs/` (generated drafts) on the local filesystem. No setup required.

### Google Drive (future)

Implement `GoogleDriveStorage(CampaignStorage)` in `backend/storage/gdrive.py` with the same 8 methods. Set `PCA_STORAGE_BACKEND=gdrive`. The interface is:

```
list_campaigns()          campaign_exists()       create_campaign()
save_file()               read_file()             list_files()
file_exists()             save_output()            read_output()
```

### Other backends

The same pattern works for S3, Azure Blob, SharePoint, or any other storage. Implement the interface, register it in `backend/dependencies.py`.

## Testing

22 unit tests covering all services, with full isolation (temp directories, no global state mutation).

```bash
# Run all tests
python -m unittest discover -s backend/tests -p "test_*.py" -v

# Or with pytest
pip install pytest
pytest backend/tests/ -v
```

Test coverage:

| Module | Tests |
|--------|-------|
| `taxonomy_service` | Spark validation (valid campaign, valid enterprise, invalid, missing descriptor) + file type inference |
| `data_service` | Sample creation, loading, CSV support, missing file errors |
| `rag_service` | Mock response shape, fallback behaviour, prompt construction |
| `chart_service` | Line chart (time-series), bar chart (categorical), empty dataframe |
| `pptx_service` | Injection + validation pass, raw template fails validation |
| `generation_service` | Full end-to-end pipeline with sample data |

## Naming Conventions (Spark Taxonomy)

Uploaded campaign data files must follow Spark naming taxonomy:

**Campaign-related:**
```
[INT|EXT]_Year_BU_Brand_Campaign_PlanningPhase_Market_Descriptor.ext
```
Example: `[EXT]_2025_MR_BrandX_CampaignA_Phase2_Germany_media_metrics.csv`

**Enterprise/non-campaign:**
```
[INT|EXT]_Year_ENT_Non-campaign Work_Descriptor.ext
```
Example: `[INT]_2025_ENT_Non-campaign Work_Project Everest_Q2 Analysis.xlsx`

After taxonomy validation, the file's role is inferred from keywords in the filename:

| Role | Keywords | Extensions |
|------|----------|------------|
| `media_metrics` | `media` + `metric`/`performance`, or starts with `media_` | `.xlsx`, `.csv` |
| `brand_lift` | `brand` + `lift`, or `brandlift` | `.xlsx`, `.csv` |
| `campaign_brief` | `brief`, `campaign_brief`, `learning_agenda` | `.txt` |

If no files are uploaded, sample data is generated automatically.

## Portability

The architecture is designed for easy migration:

| What to swap | Where to change | Effort |
|--------------|-----------------|--------|
| **Storage** (local -> Google Drive, S3) | Add one class in `backend/storage/`, set env var | 1 file |
| **LLM** (Gemini -> GPT-4, Claude, Llama) | Edit `backend/services/rag_service.py` | 1 file |
| **Frontend** (React -> Vue, internal tool) | Build any HTTP client against the API | 0 backend changes |
| **Deployment** (local -> Docker, Cloud Run) | Backend is stateless, containerisable as-is | Config only |
| **Template** (sample -> branded) | Upload a custom .pptx with `[[PLACEHOLDER]]` tokens | 0 code changes |

## Legacy Code

The original monolithic files are preserved for reference but are no longer used:

- `src/pca_generator/core.py` -- original single-module with all logic
- `app.py` -- original CLI entry point
- `streamlit_app.py` -- original Streamlit app with embedded business logic

All functionality has been restructured into `backend/`, `frontend-react/`, `frontend/`, and `cli/`.

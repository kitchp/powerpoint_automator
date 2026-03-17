import os

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

LOCAL_CACHE_ROOT = os.path.join(PROJECT_ROOT, ".cache")
os.makedirs(LOCAL_CACHE_ROOT, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", os.path.join(LOCAL_CACHE_ROOT, "matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", LOCAL_CACHE_ROOT)

DRIVE_SIM_ROOT = os.path.join(PROJECT_ROOT, "drive_sim")
OUTPUT_ROOT = os.path.join(PROJECT_ROOT, "outputs")
CHART_ROOT = os.path.join(PROJECT_ROOT, "charts")
TEMPLATE_ROOT = os.path.join(PROJECT_ROOT, "templates")

GEMINI_MODEL = "gemini-1.5-flash"
STORAGE_BACKEND = os.getenv("PCA_STORAGE_BACKEND", "local")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

API_HOST = os.getenv("PCA_API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("PCA_API_PORT", "8000"))

"""FastAPI application entrypoint for the user profiling multi-agent system."""

import json
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KEY_PATH = os.path.abspath(os.path.join(BASE_DIR, "key.json"))
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = KEY_PATH

TRACKING_FILE = Path(BASE_DIR) / "split_csvs" / "llm_parsed_tracking_script.txt"
KEY_FILE = Path(KEY_PATH)
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-pro-preview")
LOCATION = os.getenv("VERTEX_LOCATION", "global")
TRACKING_CSV_DIR = Path(BASE_DIR).parent / "埋点数据"


def get_project_id_from_key():
    """自动从 key.json 中解析 project_id"""
    if KEY_FILE.exists():
        try:
            with open(KEY_PATH, "r", encoding="utf-8") as f:
                key_data = json.load(f)
                return key_data.get("project_id")
        except Exception as e:
            print(f"读取 key.json 失败: {e}")
    return None


PROJECT_ID = os.getenv("VERTEX_PROJECT_ID") or get_project_id_from_key()
if PROJECT_ID:
    os.environ["VERTEX_PROJECT_ID"] = str(PROJECT_ID)

from app.api.analyze import router as analyze_router
from app.core.config import settings
from app.ui.live_frontend import LIVE_FRONTEND_HTML


# Create the FastAPI application with basic project metadata.
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Minimal backend skeleton for a multi-agent user profiling system.",
)


@app.get("/", response_class=HTMLResponse, summary="Mock homepage")
def homepage() -> str:
    """Serve the homepage and dashboard mock UI preview."""
    return LIVE_FRONTEND_HTML


@app.get("/health", summary="Health check")
def health_check() -> dict[str, str]:
    """Return a simple status payload so the service can be monitored easily."""
    return {"status": "ok"}


# Register business APIs under the /api prefix.
app.include_router(analyze_router, prefix="/api", tags=["analyze"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5173")),
        reload=True,
    )

"""Application configuration module."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel
from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class Settings(BaseModel):
    """Centralize project settings with simple env-based overrides."""

    app_name: str = os.getenv("APP_NAME", "User Profile Multi-Agent API")
    app_version: str = os.getenv("APP_VERSION", "0.2.0")
    model_mode: str = os.getenv("MODEL_MODE", "real").lower()
    model_name: str = os.getenv("MODEL_NAME", "gemini-3.1-pro-preview")
    model_temperature: float = float(os.getenv("MODEL_TEMPERATURE", "0"))
    behavior_profile_temperature: float = float(
        os.getenv("BEHAVIOR_PROFILE_TEMPERATURE", "0")
    )
    behavior_timeline_temperature: float = float(
        os.getenv("BEHAVIOR_TIMELINE_TEMPERATURE", "0")
    )
    model_timeout_seconds: int = int(os.getenv("MODEL_TIMEOUT_SECONDS", "30"))
    require_real_llm: bool = os.getenv("REQUIRE_REAL_LLM", "true").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    data_source: str = os.getenv("DATA_SOURCE", "local").lower()
    prompt_dir: str = os.getenv("PROMPT_DIR", "app/prompts")
    data_dir: str = os.getenv("DATA_DIR", "data")
    applist_data_dir: str = os.getenv("APPLIST_DATA_DIR", "data/applist/by_uid")
    tracking_data_dir: str = os.getenv("TRACKING_DATA_DIR", "data/tracking/by_uid")
    credit_data_dir: str = os.getenv("CREDIT_DATA_DIR", "data/credit/by_uid")
    output_dir: str = os.getenv("OUTPUT_DIR", "outputs")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    vertex_project_id: str = os.getenv("VERTEX_PROJECT_ID", "").strip()
    vertex_location: str = os.getenv("VERTEX_LOCATION", "global")

    @property
    def project_root(self) -> Path:
        """Return repository root path based on this file location."""
        return Path(__file__).resolve().parents[2]

    def resolve_path(self, path_value: str) -> Path:
        """Resolve a relative path against project root."""
        path = Path(path_value)
        if path.is_absolute():
            return path
        return self.project_root / path


settings = Settings()

"""Unified model client with mock/real switch and json/text generation helpers."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.logger import get_logger

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover
    genai = None
    types = None


logger = get_logger(__name__)


class ModelClient:
    """Encapsulate model invocation so chains and skills stay provider-agnostic."""

    def __init__(self) -> None:
        self.mode = settings.model_mode
        self.model_name = settings.model_name
        self.require_real_llm = settings.require_real_llm
        self.vertex_location = settings.vertex_location
        self.vertex_project_id = settings.vertex_project_id or self._project_id_from_key_file()
        self._google_client: Any | None = None

    def generate_structured(
        self,
        skill_name: str,
        prompt: str,
        fallback_result: dict[str, Any],
    ) -> dict[str, Any]:
        """Return structured model output with graceful fallback."""
        if self.mode == "mock":
            logger.info("ModelClient mock mode for skill=%s", skill_name)
            return {
                "status": "ok",
                "structured_result": fallback_result,
                "model_name": self.model_name,
                "prompt_preview": prompt[:200],
            }

        structured = self.generate_json(skill_name, prompt, fallback_result)
        status = "ok" if structured.get("status") != "model_unavailable" else "model_unavailable"
        return {
            "status": status,
            "structured_result": structured,
            "model_name": self.model_name,
            "prompt_preview": prompt[:200],
        }

    def generate_json(
        self,
        skill_name: str,
        prompt: str,
        fallback_result: dict[str, Any],
    ) -> dict[str, Any]:
        """Generate JSON-like dict output, or fallback when unavailable."""
        if self.mode == "mock":
            logger.info("ModelClient mock json mode for skill=%s", skill_name)
            return fallback_result

        try:
            raw_text = self._generate_with_google(skill_name, prompt, expect_json=True)
            parsed = self._extract_json_dict(raw_text)
            if parsed is None:
                raise ValueError("Model response is not a valid JSON object")
            return parsed
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Model json unavailable for skill=%s: %s", skill_name, exc)
            if self.mode == "real" and self.require_real_llm:
                raise RuntimeError(
                    f"Real LLM JSON call failed for skill={skill_name}: {exc}"
                ) from exc
            degraded = dict(fallback_result)
            if degraded.get("status") != "data_missing":
                degraded["status"] = "model_unavailable"
            degraded["model_error"] = str(exc)
            return degraded

    def generate_text(
        self,
        skill_name: str,
        prompt: str,
        fallback_text: str,
    ) -> str:
        """Generate free-form text output, or fallback when unavailable."""
        if self.mode == "mock":
            logger.info("ModelClient mock text mode for skill=%s", skill_name)
            return fallback_text

        try:
            raw_text = self._generate_with_google(skill_name, prompt, expect_json=False)
            normalized = raw_text.strip()
            return normalized if normalized else fallback_text
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Model text unavailable for skill=%s: %s", skill_name, exc)
            if self.mode == "real" and self.require_real_llm:
                raise RuntimeError(
                    f"Real LLM text call failed for skill={skill_name}: {exc}"
                ) from exc
            return fallback_text

    def _generate_with_google(self, skill_name: str, prompt: str, expect_json: bool) -> str:
        """Call Google Vertex model and return raw response text."""
        if genai is None or types is None:
            raise RuntimeError("google-genai is not installed. Run: pip install google-genai")
        if self.model_name in {"mock-rule-model", "mock"}:
            raise RuntimeError(
                "MODEL_NAME is still mock value. Please set a real model (for example: gemini-3.1-pro-preview)."
            )
        if not self.vertex_project_id:
            raise RuntimeError(
                "VERTEX_PROJECT_ID is missing and could not be inferred from credentials"
            )

        client = self._get_google_client()
        config_kwargs: dict[str, Any] = {
            "temperature": self._resolve_temperature(skill_name, expect_json),
        }
        if expect_json:
            config_kwargs["response_mime_type"] = "application/json"

        logger.info(
            "ModelClient real mode call skill=%s model=%s project=%s",
            skill_name,
            self.model_name,
            self.vertex_project_id,
        )
        response = client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(**config_kwargs),
        )
        return str(getattr(response, "text", "") or "")

    def _resolve_temperature(self, skill_name: str, expect_json: bool) -> float:
        """Resolve per-skill temperature with safe defaults for stability."""
        normalized = str(skill_name or "").strip().lower()
        if normalized == "behavior_profile_page_chain":
            return settings.behavior_profile_temperature
        if normalized == "behavior_timeline_page_chain":
            return settings.behavior_timeline_temperature
        if expect_json:
            return 0.0
        return settings.model_temperature

    def _get_google_client(self) -> Any:
        """Lazily initialize google client once."""
        if self._google_client is not None:
            return self._google_client

        self._google_client = genai.Client(
            vertexai=True,
            project=self.vertex_project_id,
            location=self.vertex_location,
        )
        return self._google_client

    def _project_id_from_key_file(self) -> str | None:
        """Try reading project_id from GOOGLE_APPLICATION_CREDENTIALS json."""
        key_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
        if not key_path:
            return None

        key_file = Path(key_path)
        if not key_file.exists():
            return None

        try:
            raw = json.loads(key_file.read_text(encoding="utf-8"))
        except Exception:  # pylint: disable=broad-except
            return None

        project_id = str(raw.get("project_id", "") or "").strip()
        return project_id or None

    def _extract_json_dict(self, raw_text: str) -> dict[str, Any] | None:
        """Extract JSON object from model text output."""
        text = (raw_text or "").strip()

        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        if text.startswith("{") and text.endswith("}"):
            try:
                parsed = json.loads(text)
                return parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                pass

        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            return None

        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError:
            return None
        return parsed if isinstance(parsed, dict) else None

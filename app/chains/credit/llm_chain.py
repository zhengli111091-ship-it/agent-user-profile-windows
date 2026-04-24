"""Credit LLM prompt and invocation helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.model_client import ModelClient


class CreditLlmChain:
    """Build prompt from template and call model client."""

    def __init__(self, model_client: ModelClient) -> None:
        self.model_client = model_client
        self.prompt_path = settings.resolve_path(f"{settings.prompt_dir}/credit_profile_prompt.md")

    def run(
        self,
        uid: str,
        prompt_input: dict[str, Any],
        fallback_profile: dict[str, Any],
    ) -> dict[str, Any]:
        """Call llm and return json payload."""
        prompt = self._build_prompt(uid, prompt_input)
        return self.model_client.generate_json(
            skill_name="credit_profile",
            prompt=prompt,
            fallback_result=fallback_profile,
        )

    def _build_prompt(self, uid: str, payload: dict[str, Any]) -> str:
        template = self._load_prompt_template()
        return template.replace("{{user_id}}", uid).replace(
            "{{credit_report_summary}}",
            json.dumps(payload.get("credit_report_summary", {}), ensure_ascii=False),
        )

    def _load_prompt_template(self) -> str:
        if not Path(self.prompt_path).exists():
            return (
                "# Role\n你是一位征信分析专家。\n# Input\n- 用户ID: {{user_id}}\n"
                "- 征信摘要: {{credit_report_summary}}"
            )
        return Path(self.prompt_path).read_text(encoding="utf-8")

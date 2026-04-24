"""Behavior page chain composed by two sub chains."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.chains.behavior.csv_prompt_builder import (
    build_prompt_from_behavior_record,
    build_prompt_from_csv,
    extract_global_info_from_df,
)
from app.chains.behavior.profile_chain import BehaviorProfileChain
from app.chains.behavior.timeline_chain import BehaviorTimelineChain
from app.chains.behavior.timeline_parser import parse_ascii_timeline_to_structured
from app.core.model_client import ModelClient
from app.schemas.behavior_profile import BehaviorProfileStructuredResult
from app.scripts.chart_builder import build_behavior_charts
from app.services.report_renderer import render_agent_report


class BehaviorPageChain:
    """Behavior page chain that coordinates profile + timeline subchains."""

    def __init__(self, model_client: ModelClient) -> None:
        self.profile_chain = BehaviorProfileChain(model_client)
        self.timeline_chain = BehaviorTimelineChain(model_client)

    def run(self, uid: str, repository: Any) -> dict[str, Any]:
        """Run two behavior sub chains and merge result for UI."""
        behavior_data = repository.get_behavior_data(uid)
        raw_text, global_info = self._build_raw_text(uid, repository, behavior_data)

        llm_profile = self.profile_chain.run(raw_text)
        llm_timeline = self.timeline_chain.run(raw_text)
        structured_timeline = parse_ascii_timeline_to_structured(llm_timeline)

        metrics = {
            "avg_session_minutes": int(behavior_data.get("avg_session_minutes", 0) or 0),
            "login_days_30d": int(behavior_data.get("login_days_30d", 0) or 0),
            "engagement_score": int(behavior_data.get("engagement_score", 0) or 0),
            "repayment_willingness_level": self._normalize_level(
                llm_profile.get("repayment_willingness", {}).get("label", "medium")
            ),
            "product_sensitivity_level": self._normalize_level(
                llm_profile.get("product_intent", {}).get("upgrade_intent", "medium")
            ),
            "churn_risk_level": self._normalize_level(
                llm_profile.get("churn_risk", {}).get("level", "medium")
            ),
            "timeline_section_count": len(structured_timeline["sections"]),
            "timeline_event_count": sum(
                len(section.get("events", []))
                for section in structured_timeline["sections"]
            ),
        }

        structured = BehaviorProfileStructuredResult(
            uid=uid,
            status="ok",
            engagement_level=self._normalize_level(
                behavior_data.get("engagement_level") or llm_profile.get("confidence", "medium")
            ),
            evidence={
                "global_info": global_info,
                "llm_profile": llm_profile,
                "llm_timeline": llm_timeline,
                "timeline_sections": structured_timeline["sections"],
                "timeline_insights": structured_timeline["insights"],
                "raw_tracking_prompt": raw_text,
            },
            metrics=metrics,
            tags=[
                "behavior-page-chain",
                f"timeline-sections-{metrics['timeline_section_count']}",
                f"churn-{metrics['churn_risk_level']}",
            ],
        ).model_dump()

        summary = (
            str(llm_profile.get("behavior_summary", "") or "").strip()
            or "Behavior page was generated from profile/timeline double-chain outputs."
        )
        report_markdown = render_agent_report(
            "Behavior Profile Report",
            uid,
            summary,
            structured,
        )
        return {
            "summary": summary,
            "structured_result": structured,
            "charts": build_behavior_charts(structured),
            "report_markdown": report_markdown,
        }

    def _build_raw_text(
        self,
        uid: str,
        repository: Any,
        behavior_data: dict[str, Any],
    ) -> tuple[str, dict[str, str]]:
        tracking_csv_path = repository.get_tracking_csv_path(uid)
        if tracking_csv_path and Path(tracking_csv_path).exists():
            detected_uid, dataframe, prompt_text = build_prompt_from_csv(Path(tracking_csv_path))
            if prompt_text:
                return prompt_text, extract_global_info_from_df(detected_uid, dataframe)

        return (
            build_prompt_from_behavior_record(uid, behavior_data),
            {
                "UID": uid,
                "手机机型": "未知",
                "系统版本": "未知",
                "网络IP": "未知",
            },
        )

    def _normalize_level(self, level: Any) -> str:
        text = str(level or "medium").strip().lower()
        mapping = {
            "高": "high",
            "中": "medium",
            "低": "low",
            "较高": "medium_high",
            "较低": "medium_low",
            "high": "high",
            "medium": "medium",
            "low": "low",
            "medium_high": "medium_high",
            "medium_low": "medium_low",
        }
        return mapping.get(text, "medium")

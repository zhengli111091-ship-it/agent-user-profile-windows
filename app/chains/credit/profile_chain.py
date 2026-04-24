"""Credit profile chain implementation for credit page."""

from __future__ import annotations

from typing import Any

from app.chains.credit.data_chain import CreditDataChain
from app.chains.credit.llm_chain import CreditLlmChain
from app.core.model_client import ModelClient
from app.schemas.credit_profile import CreditProfileStructuredResult
from app.scripts.chart_builder import build_credit_charts
from app.scripts.credit_data_loader import load_credit_data
from app.services.report_renderer import render_agent_report


class CreditProfileChain:
    """Run credit profile pipeline for one uid."""

    def __init__(self, model_client: ModelClient) -> None:
        self.data_chain = CreditDataChain()
        self.llm_chain = CreditLlmChain(model_client)

    def analyze(self, uid: str, repository: Any) -> dict[str, Any]:
        """Execute credit chain: load -> clean -> llm -> structured."""
        raw_credit_data = load_credit_data(repository, uid)
        if not raw_credit_data:
            structured = CreditProfileStructuredResult(
                uid=uid,
                status="data_missing",
                tags=["credit-data-missing"],
            ).model_dump()
            summary = "未找到该 UID 的征信数据。"
            return self._build_output(uid, summary, structured)

        clean_credit = self.data_chain.clean_credit_data(uid, raw_credit_data)
        prompt_input = self.data_chain.build_prompt_input(uid, clean_credit)
        fallback_profile = self.data_chain.build_fallback_llm_profile(uid, prompt_input)
        llm_profile = self.llm_chain.run(uid, prompt_input, fallback_profile)
        normalized_profile = self.data_chain.normalize_llm_profile(uid, llm_profile)
        normalized_profile["credit_summary"] = self.data_chain.ensure_long_credit_summary(
            str(normalized_profile.get("credit_summary", "") or ""),
            normalized_profile,
            clean_credit,
        )

        structured = CreditProfileStructuredResult.model_validate(
            self._build_structured(uid, clean_credit, prompt_input, normalized_profile)
        ).model_dump()
        summary = self._build_summary(structured)
        return self._build_output(uid, summary, structured)

    def _build_structured(
        self,
        uid: str,
        credit_data: dict[str, Any],
        prompt_input: dict[str, Any],
        llm_profile: dict[str, Any],
    ) -> dict[str, Any]:
        tags = self.data_chain.build_tags(llm_profile, credit_data)

        metrics = {
            "credit_score_band": credit_data["credit_score_band"],
            "repayment_status": credit_data["repayment_status"],
            "risk_level": credit_data["risk_level"],
            "debt_pressure_level": str(credit_data["debt_pressure_level"] or "medium"),
            "credit_stability_level": str(credit_data["credit_stability_level"] or "fair"),
            "borrowing_hunger_level": str(credit_data["borrowing_hunger_level"] or "low"),
            "buro_cleaning_status": "structured_summary_ready",
            "score_model": credit_data["score_model"],
            "score_value": credit_data["score_value"],
            "radar_scores": credit_data["radar_scores"],
            "repayment_timeline": credit_data["repayment_timeline"],
            "repayment_amount_timeline": credit_data.get("repayment_amount_timeline", []),
            "repayment_amount_notes": credit_data.get("repayment_amount_notes", []),
            "total_outstanding_debt_mxn": int(credit_data["summary"].get("total_outstanding_debt_mxn", 0) or 0),
            "monthly_payment_estimate_mxn": int(credit_data["summary"].get("monthly_payment_estimate_mxn", 0) or 0),
            "oldest_account_age_months": int(credit_data["summary"].get("oldest_account_age_months", 0) or 0),
            "inquiries_last_12_months": int(credit_data["inquiries"].get("last_12_months", 0) or 0),
        }

        evidence = {
            "profile_header": credit_data["profile_header"],
            "credit_report_date": credit_data["credit_report_date"],
            "input_summary": prompt_input["credit_report_summary"],
            "llm_credit_profile": llm_profile,
            "risk_flags": llm_profile.get("risk_flags", []),
            "radar_scores": credit_data["radar_scores"],
            "repayment_timeline": credit_data["repayment_timeline"],
            "repayment_amount_timeline": credit_data.get("repayment_amount_timeline", []),
            "repayment_amount_notes": credit_data.get("repayment_amount_notes", []),
            "account_details": credit_data["account_details"],
        }

        return {
            "uid": uid,
            "status": "ok",
            "evidence": evidence,
            "metrics": metrics,
            "tags": tags,
        }

    def _build_summary(self, structured: dict[str, Any]) -> str:
        evidence = structured.get("evidence", {}) if isinstance(structured.get("evidence"), dict) else {}
        llm_profile = evidence.get("llm_credit_profile", {}) if isinstance(evidence.get("llm_credit_profile"), dict) else {}
        summary = str(llm_profile.get("credit_summary", "") or "").strip()
        if summary:
            return summary
        metrics = structured.get("metrics", {}) if isinstance(structured.get("metrics"), dict) else {}
        return (
            "征信画像完成："
            f"风险等级 {metrics.get('risk_level', '未知')}，"
            f"负债压力 {metrics.get('debt_pressure_level', '未知')}，"
            f"信用稳定性 {metrics.get('credit_stability_level', '未知')}。"
        )

    def _build_output(self, uid: str, summary: str, structured: dict[str, Any]) -> dict[str, Any]:
        charts = build_credit_charts(structured) if structured.get("status") != "data_missing" else []
        report_markdown = render_agent_report("Credit Profile Report", uid, summary, structured)
        return {
            "summary": summary,
            "structured_result": structured,
            "charts": charts,
            "report_markdown": report_markdown,
        }

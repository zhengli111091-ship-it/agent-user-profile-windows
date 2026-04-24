"""Comprehensive profile skill implementation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.model_client import ModelClient
from app.schemas.comprehensive_profile import ComprehensiveProfileStructuredResult
from app.scripts.chart_builder import build_comprehensive_charts
from app.services.report_renderer import render_agent_report


class ComprehensiveProfileSkill:
    """Merge app, behavior, and credit outputs into a final profile."""

    def __init__(self, model_client: ModelClient) -> None:
        self.model_client = model_client
        self.prompt_path = settings.resolve_path(f"{settings.prompt_dir}/comprehensive_prompt.md")

    def analyze(
        self,
        uid: str,
        app_result: dict[str, Any],
        behavior_result: dict[str, Any],
        credit_result: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute comprehensive skill using upstream module outputs only."""
        prompt_input = self._build_prompt_input(uid, app_result, behavior_result, credit_result)
        default_structured = ComprehensiveProfileStructuredResult.model_validate(
            self._build_default_structured(prompt_input)
        ).model_dump()

        if default_structured.get("status") == "data_missing":
            summary = self._build_summary(default_structured)
            report_markdown = render_agent_report(
                "Comprehensive Profile Report",
                uid,
                summary,
                default_structured,
            )
            return {
                "summary": summary,
                "structured_result": default_structured,
                "charts": [],
                "report_markdown": report_markdown,
            }

        model_succeeded = False
        structured = default_structured

        try:
            prompt = self._build_prompt(uid, prompt_input, default_structured)
            model_result = self.model_client.generate_structured(
                skill_name="comprehensive_profile",
                prompt=prompt,
                fallback_result=default_structured,
            )
            structured_candidate = self._deep_merge(
                default_structured,
                model_result.get("structured_result", {}),
            )
            structured = ComprehensiveProfileStructuredResult.model_validate(
                structured_candidate
            ).model_dump()
            model_succeeded = True
        except Exception:
            structured = default_structured

        structured = self._finalize_structured(structured, default_structured, model_succeeded)
        summary = self._build_summary(structured)
        charts = (
            build_comprehensive_charts(structured)
            if structured.get("status") != "data_missing"
            else []
        )
        report_markdown = render_agent_report("Comprehensive Profile Report", uid, summary, structured)
        return {
            "summary": summary,
            "structured_result": structured,
            "charts": charts,
            "report_markdown": report_markdown,
        }

    def _build_prompt_input(
        self,
        uid: str,
        app_result: dict[str, Any],
        behavior_result: dict[str, Any],
        credit_result: dict[str, Any],
    ) -> dict[str, Any]:
        """Build a prompt-friendly payload from upstream outputs only."""
        app_descriptor = self._extract_upstream_descriptor("app", app_result)
        behavior_descriptor = self._extract_upstream_descriptor("behavior", behavior_result)
        credit_descriptor = self._extract_upstream_descriptor("credit", credit_result)

        app_structured = app_descriptor["structured"]
        behavior_structured = behavior_descriptor["structured"]
        credit_structured = credit_descriptor["structured"]

        app_metrics = app_descriptor["metrics"]
        behavior_metrics = behavior_descriptor["metrics"]
        credit_metrics = credit_descriptor["metrics"]

        app_score = self._build_app_score(app_metrics)
        behavior_score = self._build_behavior_score(behavior_metrics)
        credit_score = self._build_credit_score(credit_metrics)
        segment = self._assign_segment(app_structured, behavior_structured, credit_structured)
        conflict_explanations = self._build_conflict_explanations(
            app_structured,
            behavior_structured,
            credit_structured,
            {
                "app": app_descriptor["status"],
                "behavior": behavior_descriptor["status"],
                "credit": credit_descriptor["status"],
            },
        )

        upstream_status = {
            "app": app_descriptor["status_payload"],
            "behavior": behavior_descriptor["status_payload"],
            "credit": credit_descriptor["status_payload"],
        }
        missing_modules = [
            module_name
            for module_name, payload in upstream_status.items()
            if str(payload.get("status", "")).lower() != "ok"
        ]

        return {
            "uid": uid,
            "upstream_results": {
                "app_profile": app_result,
                "behavior_profile": behavior_result,
                "credit_profile": credit_result,
            },
            "upstream_modules": {
                "app": app_descriptor["prompt_payload"],
                "behavior": behavior_descriptor["prompt_payload"],
                "credit": credit_descriptor["prompt_payload"],
            },
            "upstream_summaries": {
                "app_profile": app_descriptor["summary"],
                "behavior_profile": behavior_descriptor["summary"],
                "credit_profile": credit_descriptor["summary"],
            },
            "upstream_status": upstream_status,
            "available_modules": [
                module_name
                for module_name, payload in upstream_status.items()
                if str(payload.get("status", "")).lower() == "ok"
            ],
            "dimension_scores": {
                "app": app_score,
                "behavior": behavior_score,
                "credit": credit_score,
            },
            "fusion_signals": {
                "segment": segment,
                "conflict_explanations": conflict_explanations,
                "overall_risk_level": self._derive_overall_risk(
                    app_structured,
                    behavior_structured,
                    credit_structured,
                ),
                "value_signal_level": self._derive_value_signal(
                    app_structured,
                    behavior_structured,
                ),
                "confidence_level": self._derive_confidence_level(
                    app_structured,
                    behavior_structured,
                    credit_structured,
                ),
                "missing_modules": missing_modules,
            },
        }

    def _build_default_structured(self, prompt_input: dict[str, Any]) -> dict[str, Any]:
        """Create a deterministic final synthesis from upstream module outputs."""
        uid = str(prompt_input.get("uid", "") or "")
        available_modules = list(prompt_input.get("available_modules", []))
        upstream_status = dict(prompt_input.get("upstream_status", {}))
        dimension_scores = dict(prompt_input.get("dimension_scores", {}))
        fusion_signals = dict(prompt_input.get("fusion_signals", {}))
        upstream_results = dict(prompt_input.get("upstream_results", {}))
        missing_modules = list(fusion_signals.get("missing_modules", []))

        app_result = dict(upstream_results.get("app_profile", {}))
        behavior_result = dict(upstream_results.get("behavior_profile", {}))
        credit_result = dict(upstream_results.get("credit_profile", {}))

        app_structured = self._structured_from_result(app_result)
        behavior_structured = self._structured_from_result(behavior_result)
        credit_structured = self._structured_from_result(credit_result)

        if not available_modules:
            return {
                "uid": uid,
                "status": "data_missing",
                "persona": "unknown",
                "headline": "综合画像暂不可用，当前三个上游模块都没有可消费结果。",
                "upstream_summaries": prompt_input.get("upstream_summaries", {}),
                "overview": {
                    "segment": "S6",
                    "risk_label": "待补充评估",
                    "value_label": "基础价值",
                    "confidence_label": "低",
                    "current_state_label": "等待上游结果",
                    "missing_modules": sorted(list(upstream_status.keys())),
                },
                "foundation": {
                    "persona": "unknown",
                    "segment": "S6",
                    "value_tier": "基础价值",
                    "current_state": "等待上游结果",
                    "demographic_hint": "待补充",
                    "occupation_hint": "待补充",
                    "region_hint": "待补充",
                    "banked_label": "待补充",
                },
                "behavior_insight": {
                    "summary": "暂无可用于综合聚合的行为或偏好结果。",
                    "signal_note": "请先确保至少一个上游模块产出有效结果。",
                    "behavior_signal": "待补充",
                    "decision_preference": "待补充",
                    "confidence": "低",
                },
                "risk_finance": {
                    "overall_risk": "待补充评估",
                    "credit_stability": "待补充",
                    "debt_pressure": "待补充",
                    "core_tags": [],
                    "missing_modules": sorted(list(upstream_status.keys())),
                    "note": "综合模块未拿到任何可用上游结果，因此无法生成有效结论。",
                },
                "conflict_resolution": {
                    "title": "暂无可比较信号",
                    "conflict_text": "上游模块均未提供可用于交叉验证的结果。",
                    "resolution_text": "请先恢复至少一个模块，再进行综合归因分析。",
                },
                "llm_diagnosis": {
                    "primary_text": "综合画像暂不可用，当前缺少可聚合的输入。",
                    "growth_actions": [
                        "先补齐至少一个上游模块结果，再重新进入综合页。",
                    ],
                    "risk_actions": [
                        "优先排查 credit / behavior 模块的模型与数据可用性。",
                    ],
                },
                "upstream_status": upstream_status,
                "metrics": {
                    "risk_level": "unknown",
                    "value_signal_level": "low",
                    "confidence_level": "low",
                    "segment": "S6",
                    "conflict_count": 0,
                    "conflict_explanations": [],
                    "dimension_scores": {"app": 0, "behavior": 0, "credit": 0},
                    "model_status": "fallback",
                },
                "tags": ["upstream-data-missing"],
            }

        segment = str(fusion_signals.get("segment", "S6") or "S6")
        risk_level = str(fusion_signals.get("overall_risk_level", "unknown") or "unknown")
        value_signal = str(fusion_signals.get("value_signal_level", "low") or "low")
        confidence_level = str(fusion_signals.get("confidence_level", "low") or "low")
        conflicts = list(fusion_signals.get("conflict_explanations", []))
        status = "ok" if not missing_modules else "degraded"

        value_label = self._to_value_label(value_signal)
        risk_label = self._to_risk_label(risk_level, missing_modules)
        confidence_label = self._to_confidence_label(confidence_level)
        current_state_label = (
            "LLM推断完成" if status == "ok" else "部分模块缺失，降级聚合"
        )
        persona = self._build_persona(segment, app_structured, behavior_structured, credit_structured)
        merged_tags = self._build_tags(
            segment,
            value_signal,
            risk_level,
            confidence_level,
            conflicts,
            app_structured,
            behavior_structured,
            credit_structured,
        )
        foundation = self._build_foundation(
            persona,
            segment,
            value_label,
            current_state_label,
            app_result,
            behavior_result,
            credit_result,
        )
        behavior_insight = self._build_behavior_insight(
            behavior_result,
            app_result,
            confidence_label,
        )
        risk_finance = self._build_risk_finance(
            risk_label,
            credit_result,
            app_result,
            merged_tags,
            missing_modules,
        )
        conflict_resolution = self._build_conflict_resolution(
            conflicts,
            segment,
            missing_modules,
        )
        headline = self._build_headline(
            segment,
            risk_label,
            value_label,
            missing_modules,
            behavior_insight,
        )
        llm_diagnosis = self._build_default_diagnosis(
            headline,
            segment,
            risk_level,
            value_signal,
            missing_modules,
            conflicts,
        )

        return {
            "uid": uid,
            "status": status,
            "persona": persona,
            "headline": headline,
            "upstream_summaries": prompt_input.get("upstream_summaries", {}),
            "overview": {
                "segment": segment,
                "risk_label": risk_label,
                "value_label": value_label,
                "confidence_label": confidence_label,
                "current_state_label": current_state_label,
                "missing_modules": missing_modules,
            },
            "foundation": foundation,
            "behavior_insight": behavior_insight,
            "risk_finance": risk_finance,
            "conflict_resolution": conflict_resolution,
            "llm_diagnosis": llm_diagnosis,
            "upstream_status": upstream_status,
            "metrics": {
                "risk_level": risk_level,
                "value_signal_level": value_signal,
                "confidence_level": confidence_level,
                "segment": segment,
                "conflict_count": len(conflicts),
                "conflict_explanations": conflicts,
                "dimension_scores": {
                    "app": int(dimension_scores.get("app", 0) or 0),
                    "behavior": int(dimension_scores.get("behavior", 0) or 0),
                    "credit": int(dimension_scores.get("credit", 0) or 0),
                },
                "model_status": "fallback",
            },
            "tags": merged_tags,
        }

    def _build_prompt(
        self,
        uid: str,
        prompt_input: dict[str, Any],
        default_structured: dict[str, Any],
    ) -> str:
        template = self._load_prompt_template()
        return (
            template.replace("{{uid}}", uid)
            .replace(
                "{{app_result}}",
                json.dumps(prompt_input.get("upstream_modules", {}).get("app", {}), ensure_ascii=False),
            )
            .replace(
                "{{behavior_result}}",
                json.dumps(
                    prompt_input.get("upstream_modules", {}).get("behavior", {}),
                    ensure_ascii=False,
                ),
            )
            .replace(
                "{{credit_result}}",
                json.dumps(prompt_input.get("upstream_modules", {}).get("credit", {}), ensure_ascii=False),
            )
            .replace(
                "{{fusion_hints}}",
                json.dumps(
                    {
                        **prompt_input.get("fusion_signals", {}),
                        "upstream_status": prompt_input.get("upstream_status", {}),
                    },
                    ensure_ascii=False,
                ),
            )
            .replace(
                "{{default_result}}",
                json.dumps(default_structured, ensure_ascii=False),
            )
        )

    def _load_prompt_template(self) -> str:
        if not Path(self.prompt_path).exists():
            return (
                "Comprehensive prompt missing. uid={{uid}} app={{app_result}} "
                "behavior={{behavior_result}} credit={{credit_result}} hints={{fusion_hints}} "
                "default={{default_result}}"
            )
        return Path(self.prompt_path).read_text(encoding="utf-8")

    def _finalize_structured(
        self,
        structured: dict[str, Any],
        default_structured: dict[str, Any],
        model_succeeded: bool,
    ) -> dict[str, Any]:
        """Backfill safe defaults after an optional LLM generation step."""
        merged = self._deep_merge(default_structured, structured)
        overview = dict(merged.get("overview", {}))
        foundation = dict(merged.get("foundation", {}))
        metrics = dict(merged.get("metrics", {}))
        missing_modules = list(overview.get("missing_modules", []))
        status = str(merged.get("status", "ok") or "ok")

        if status == "data_missing":
            current_state_label = "等待上游结果"
        elif model_succeeded and not missing_modules:
            current_state_label = "LLM推断完成"
        elif model_succeeded:
            current_state_label = "LLM推断完成（部分降级）"
        else:
            current_state_label = "规则聚合回退"

        overview["current_state_label"] = current_state_label
        foundation["current_state"] = current_state_label
        metrics["model_status"] = "llm_generated" if model_succeeded else "fallback"
        merged["overview"] = overview
        merged["foundation"] = foundation
        merged["metrics"] = metrics
        return ComprehensiveProfileStructuredResult.model_validate(merged).model_dump()

    def _build_summary(self, structured: dict[str, Any]) -> str:
        """Build a compact business-facing summary from stable comprehensive fields."""
        status = str(structured.get("status", "ok") or "ok")
        if status == "data_missing":
            return str(
                structured.get("headline")
                or "综合画像暂不可用，当前缺少可聚合的输入。"
            )

        headline = str(structured.get("headline", "") or "").strip()
        if headline:
            return headline

        diagnosis = dict(structured.get("llm_diagnosis", {}))
        primary_text = str(diagnosis.get("primary_text", "") or "").strip()
        if primary_text:
            return primary_text

        overview = dict(structured.get("overview", {}))
        return (
            f"综合画像将用户归入 {overview.get('segment', 'S6')}，"
            f"综合风险为{overview.get('risk_label', '待补充评估')}，"
            f"综合价值为{overview.get('value_label', '基础价值')}。"
        )

    def _extract_upstream_descriptor(
        self,
        module_name: str,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        """Normalize one upstream module result for prompt building and fallback logic."""
        safe_result = result if isinstance(result, dict) else {}
        structured = self._structured_from_result(safe_result)
        metrics = structured.get("metrics", {}) if isinstance(structured.get("metrics"), dict) else {}
        evidence = structured.get("evidence", {}) if isinstance(structured.get("evidence"), dict) else {}
        tags = structured.get("tags", []) if isinstance(structured.get("tags"), list) else []
        explicit_status = str(safe_result.get("_module_status", "") or "").strip().lower()
        structured_status = str(structured.get("status", "") or "").strip().lower()
        summary = str(safe_result.get("summary", "") or "").strip()
        module_message = str(safe_result.get("_module_message", "") or "").strip()

        if explicit_status in {"missing", "error", "degraded"}:
            module_status = explicit_status
        elif structured_status == "ok" and structured:
            module_status = "ok"
        elif structured_status == "data_missing":
            module_status = "missing"
        elif structured:
            module_status = "degraded"
        else:
            module_status = "missing"

        message = module_message or summary or self._fallback_module_message(module_name, module_status)
        prompt_payload = {
            "status": module_status,
            "summary": summary or message,
            "tags": tags[:8],
            "metrics": self._select_prompt_metrics(module_name, structured, metrics),
            "evidence_digest": self._build_evidence_digest(module_name, evidence, metrics),
        }
        status_payload = {
            "status": module_status,
            "label": self._module_status_label(module_status),
            "message": message,
            "has_data": module_status == "ok",
        }
        return {
            "structured": structured,
            "metrics": metrics,
            "evidence": evidence,
            "summary": summary or message,
            "status": module_status,
            "prompt_payload": prompt_payload,
            "status_payload": status_payload,
        }

    def _select_prompt_metrics(
        self,
        module_name: str,
        structured: dict[str, Any],
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        """Keep prompt inputs compact and page-relevant."""
        if module_name == "app":
            return {
                "activity_level": str(structured.get("activity_level", "unknown") or "unknown"),
                "top_category": str(metrics.get("top_category", "unknown") or "unknown"),
                "active_days_30d": int(metrics.get("active_days_30d", 0) or 0),
                "installed_app_count": int(metrics.get("installed_app_count", 0) or 0),
                "multi_loan_risk_level": str(
                    metrics.get("multi_loan_risk_level", "unknown") or "unknown"
                ),
                "consumption_ability_level": str(
                    metrics.get("consumption_ability_level", "unknown") or "unknown"
                ),
                "financial_maturity_level": str(
                    metrics.get("financial_maturity_level", "unknown") or "unknown"
                ),
            }
        if module_name == "behavior":
            return {
                "engagement_level": str(structured.get("engagement_level", "unknown") or "unknown"),
                "engagement_score": int(metrics.get("engagement_score", 0) or 0),
                "login_days_30d": int(metrics.get("login_days_30d", 0) or 0),
                "repayment_willingness_level": str(
                    metrics.get("repayment_willingness_level", "unknown") or "unknown"
                ),
                "product_sensitivity_level": str(
                    metrics.get("product_sensitivity_level", "unknown") or "unknown"
                ),
                "churn_risk_level": str(metrics.get("churn_risk_level", "unknown") or "unknown"),
            }
        return {
            "risk_level": str(metrics.get("risk_level", "unknown") or "unknown"),
            "credit_stability_level": str(
                metrics.get("credit_stability_level", "unknown") or "unknown"
            ),
            "debt_pressure_level": str(
                metrics.get("debt_pressure_level", "unknown") or "unknown"
            ),
            "borrowing_hunger_level": str(
                metrics.get("borrowing_hunger_level", "unknown") or "unknown"
            ),
            "credit_score_band": str(metrics.get("credit_score_band", "unknown") or "unknown"),
            "score_value": int(metrics.get("score_value", 0) or 0),
        }

    def _build_evidence_digest(
        self,
        module_name: str,
        evidence: dict[str, Any],
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        """Produce a small evidence digest suitable for prompt usage."""
        if module_name == "app":
            timeline_view = evidence.get("timeline_view", {})
            if not isinstance(timeline_view, dict):
                timeline_view = {}
            return {
                "top_category": str(evidence.get("top_category", "unknown") or "unknown"),
                "latest_install_app": str(
                    timeline_view.get("latest_install_app", evidence.get("latest_install_app", ""))
                    or ""
                ),
                "latest_install_date": str(
                    timeline_view.get("latest_install_date", evidence.get("latest_install_date", ""))
                    or ""
                ),
                "core_tags": list(evidence.get("core_tags", []))[:6]
                if isinstance(evidence.get("core_tags"), list)
                else [],
            }
        if module_name == "behavior":
            llm_profile = evidence.get("llm_profile", {})
            if not isinstance(llm_profile, dict):
                llm_profile = {}
            contact = llm_profile.get("contact_preference", {})
            if not isinstance(contact, dict):
                contact = {}
            return {
                "best_channel": str(contact.get("best_channel", "") or ""),
                "best_time": str(contact.get("best_time", "") or ""),
                "behavior_summary": str(llm_profile.get("behavior_summary", "") or ""),
                "timeline_section_count": int(metrics.get("timeline_section_count", 0) or 0),
                "timeline_event_count": int(metrics.get("timeline_event_count", 0) or 0),
            }
        profile_header = evidence.get("profile_header", {})
        if not isinstance(profile_header, dict):
            profile_header = {}
        return {
            "name": str(profile_header.get("name", "") or ""),
            "age": int(profile_header.get("age", 0) or 0),
            "city": str(profile_header.get("city", "") or ""),
            "occupation": str(profile_header.get("occupation", "") or ""),
            "risk_flags": list(evidence.get("risk_flags", []))[:6]
            if isinstance(evidence.get("risk_flags"), list)
            else [],
        }

    def _build_app_score(self, app_metrics: dict[str, Any]) -> int:
        active_days = int(app_metrics.get("active_days_30d", 0) or 0)
        consumption_level = str(app_metrics.get("consumption_ability_level", "low") or "low")
        financial_maturity = str(app_metrics.get("financial_maturity_level", "unknown") or "unknown")
        score = min(5, max(1, active_days // 8 + 1)) if active_days else 0
        if consumption_level in {"medium", "medium_high", "high"}:
            score = min(5, score + 1)
        if financial_maturity in {"semi_banked", "banked"}:
            score = min(5, score + 1)
        return score

    def _build_behavior_score(self, behavior_metrics: dict[str, Any]) -> int:
        engagement = int(behavior_metrics.get("engagement_score", 0) or 0)
        repayment = str(behavior_metrics.get("repayment_willingness_level", "medium") or "medium")
        churn = str(behavior_metrics.get("churn_risk_level", "medium") or "medium")
        score = min(5, max(1, engagement // 20 + 1)) if engagement else 0
        if repayment in {"high", "medium_high"}:
            score = min(5, score + 1)
        if churn == "high":
            score = max(1, score - 1)
        return score

    def _build_credit_score(self, credit_metrics: dict[str, Any]) -> int:
        risk_level = str(credit_metrics.get("risk_level", "unknown") or "unknown")
        stability = str(credit_metrics.get("credit_stability_level", "unknown") or "unknown")
        score = {"low": 5, "medium": 3, "high": 1}.get(risk_level, 0)
        if stability == "low" and score > 0:
            score = max(1, score - 1)
        return score

    def _assign_segment(
        self,
        app_structured: dict[str, Any],
        behavior_structured: dict[str, Any],
        credit_structured: dict[str, Any],
    ) -> str:
        app_metrics = app_structured.get("metrics", {}) if isinstance(app_structured, dict) else {}
        behavior_metrics = (
            behavior_structured.get("metrics", {}) if isinstance(behavior_structured, dict) else {}
        )
        credit_metrics = (
            credit_structured.get("metrics", {}) if isinstance(credit_structured, dict) else {}
        )

        app_activity = str(app_structured.get("activity_level", "unknown") or "unknown")
        multi_loan = str(app_metrics.get("multi_loan_risk_level", "low") or "low")
        product_sensitivity = str(
            behavior_metrics.get("product_sensitivity_level", "medium") or "medium"
        )
        churn_risk = str(behavior_metrics.get("churn_risk_level", "medium") or "medium")
        credit_risk = str(credit_metrics.get("risk_level", "unknown") or "unknown")
        debt_pressure = str(credit_metrics.get("debt_pressure_level", "unknown") or "unknown")
        stability = str(credit_metrics.get("credit_stability_level", "unknown") or "unknown")

        if multi_loan == "high" or (
            credit_risk == "high" and debt_pressure in {"high", "medium_high"}
        ):
            return "S5"
        if churn_risk == "high":
            return "S4"
        if credit_risk == "low" and app_activity == "high" and stability in {"high", "medium_high"}:
            return "S1"
        if credit_risk in {"low", "medium"} and stability in {"high", "medium_high", "medium"}:
            return "S2"
        if product_sensitivity in {"high", "medium_high"} or multi_loan == "medium":
            return "S3"
        return "S6"

    def _build_conflict_explanations(
        self,
        app_structured: dict[str, Any],
        behavior_structured: dict[str, Any],
        credit_structured: dict[str, Any],
        upstream_status: dict[str, str],
    ) -> list[str]:
        conflicts: list[str] = []
        app_metrics = app_structured.get("metrics", {}) if isinstance(app_structured, dict) else {}
        behavior_metrics = (
            behavior_structured.get("metrics", {}) if isinstance(behavior_structured, dict) else {}
        )
        credit_metrics = (
            credit_structured.get("metrics", {}) if isinstance(credit_structured, dict) else {}
        )

        multi_loan = str(app_metrics.get("multi_loan_risk_level", "low") or "low")
        credit_risk = str(credit_metrics.get("risk_level", "unknown") or "unknown")
        product_sensitivity = str(
            behavior_metrics.get("product_sensitivity_level", "medium") or "medium"
        )
        behavior_engagement = str(
            behavior_structured.get("engagement_level", "unknown") or "unknown"
        )

        if multi_loan in {"medium", "high"} and credit_risk == "low":
            conflicts.append(
                "App侧的多头借贷压力早于征信风险恶化，更像早期预警而非已确认的硬风险。"
            )
        if str(upstream_status.get("credit", "")).lower() != "ok":
            conflicts.append(
                "征信模块缺失或降级，综合置信度会更多依赖 App 与行为信号。"
            )
        if (
            product_sensitivity in {"high", "medium_high"}
            and behavior_engagement in {"medium", "heavy"}
            and multi_loan in {"medium", "high"}
        ):
            conflicts.append(
                "高价格敏感度与风险型 App 安装并存，可能是比价行为，不一定代表立即违约压力。"
            )
        if not conflicts:
            conflicts.append("当前上游结果未发现显著跨模块冲突。")
        return conflicts

    def _derive_overall_risk(
        self,
        app_structured: dict[str, Any],
        behavior_structured: dict[str, Any],
        credit_structured: dict[str, Any],
    ) -> str:
        """Derive a stable overall risk level even when credit is missing."""
        credit_metrics = (
            credit_structured.get("metrics", {}) if isinstance(credit_structured, dict) else {}
        )
        credit_risk = str(credit_metrics.get("risk_level", "unknown") or "unknown")
        if credit_risk in {"low", "medium", "high"}:
            return credit_risk

        app_metrics = app_structured.get("metrics", {}) if isinstance(app_structured, dict) else {}
        behavior_metrics = (
            behavior_structured.get("metrics", {}) if isinstance(behavior_structured, dict) else {}
        )
        multi_loan = str(app_metrics.get("multi_loan_risk_level", "low") or "low")
        churn_risk = str(behavior_metrics.get("churn_risk_level", "medium") or "medium")

        if multi_loan == "high" or churn_risk == "high":
            return "high"
        if multi_loan == "medium" or churn_risk == "medium":
            return "medium"
        return "low"

    def _derive_value_signal(
        self,
        app_structured: dict[str, Any],
        behavior_structured: dict[str, Any],
    ) -> str:
        app_metrics = app_structured.get("metrics", {}) if isinstance(app_structured, dict) else {}
        behavior_metrics = (
            behavior_structured.get("metrics", {}) if isinstance(behavior_structured, dict) else {}
        )
        app_activity = str(app_structured.get("activity_level", "unknown") or "unknown")
        consumption = str(app_metrics.get("consumption_ability_level", "low") or "low")
        engagement = int(behavior_metrics.get("engagement_score", 0) or 0)

        if app_activity == "high" and consumption in {"medium_high", "high"} and engagement >= 70:
            return "high"
        if app_activity in {"high", "medium"} or engagement >= 45:
            return "medium"
        return "low"

    def _derive_confidence_level(
        self,
        app_structured: dict[str, Any],
        behavior_structured: dict[str, Any],
        credit_structured: dict[str, Any],
    ) -> str:
        ok_count = sum(
            1
            for result in (app_structured, behavior_structured, credit_structured)
            if isinstance(result, dict) and result.get("status") == "ok"
        )
        return "high" if ok_count == 3 else "medium" if ok_count == 2 else "low"

    def _build_persona(
        self,
        segment: str,
        app_structured: dict[str, Any],
        behavior_structured: dict[str, Any],
        credit_structured: dict[str, Any],
    ) -> str:
        app_activity = str(app_structured.get("activity_level", "unknown") or "unknown")
        behavior_engagement = str(behavior_structured.get("engagement_level", "unknown") or "unknown")
        credit_risk = str(
            credit_structured.get("metrics", {}).get("risk_level", "unknown") or "unknown"
        )
        return (
            f"{segment} / {app_activity}-activity / "
            f"{behavior_engagement}-engagement / {credit_risk}-risk"
        )

    def _build_tags(
        self,
        segment: str,
        value_signal: str,
        risk_level: str,
        confidence_level: str,
        conflicts: list[str],
        app_structured: dict[str, Any],
        behavior_structured: dict[str, Any],
        credit_structured: dict[str, Any],
    ) -> list[str]:
        merged_tags = sorted(
            set(
                list(app_structured.get("tags", []))
                + list(behavior_structured.get("tags", []))
                + list(credit_structured.get("tags", []))
            )
        )
        merged_tags.extend(
            [
                f"segment-{segment.lower()}",
                f"overall-risk-{risk_level}",
                f"value-{value_signal}",
                f"confidence-{confidence_level}",
            ]
        )
        if conflicts and not (
            len(conflicts) == 1 and conflicts[0].startswith("当前上游结果未发现显著跨模块冲突")
        ):
            merged_tags.append("cross-signal-conflict")
        return sorted(set(str(tag).strip() for tag in merged_tags if str(tag).strip()))

    def _build_foundation(
        self,
        persona: str,
        segment: str,
        value_label: str,
        current_state_label: str,
        app_result: dict[str, Any],
        behavior_result: dict[str, Any],
        credit_result: dict[str, Any],
    ) -> dict[str, Any]:
        """Build the foundation card from the best available upstream hints."""
        app_structured = self._structured_from_result(app_result)
        app_metrics = app_structured.get("metrics", {}) if isinstance(app_structured, dict) else {}
        credit_structured = self._structured_from_result(credit_result)
        credit_evidence = (
            credit_structured.get("evidence", {})
            if isinstance(credit_structured.get("evidence"), dict)
            else {}
        )
        profile_header = (
            credit_evidence.get("profile_header", {})
            if isinstance(credit_evidence.get("profile_header"), dict)
            else {}
        )

        age = int(profile_header.get("age", 0) or 0)
        demographic_hint = f"{age}岁左右" if age > 0 else "待补充"
        occupation_hint = str(profile_header.get("occupation", "") or "").strip() or "待补充"
        region_hint = str(profile_header.get("city", "") or "").strip() or "待补充"
        banked_label = self._to_financial_maturity_label(
            str(app_metrics.get("financial_maturity_level", "unknown") or "unknown")
        )

        return {
            "persona": persona,
            "segment": segment,
            "value_tier": value_label,
            "current_state": current_state_label,
            "demographic_hint": demographic_hint,
            "occupation_hint": occupation_hint,
            "region_hint": region_hint,
            "banked_label": banked_label,
        }

    def _build_behavior_insight(
        self,
        behavior_result: dict[str, Any],
        app_result: dict[str, Any],
        confidence_label: str,
    ) -> dict[str, Any]:
        """Build the behavior and preference card."""
        behavior_structured = self._structured_from_result(behavior_result)
        behavior_metrics = (
            behavior_structured.get("metrics", {})
            if isinstance(behavior_structured.get("metrics"), dict)
            else {}
        )
        behavior_evidence = (
            behavior_structured.get("evidence", {})
            if isinstance(behavior_structured.get("evidence"), dict)
            else {}
        )
        llm_profile = (
            behavior_evidence.get("llm_profile", {})
            if isinstance(behavior_evidence.get("llm_profile"), dict)
            else {}
        )
        contact = (
            llm_profile.get("contact_preference", {})
            if isinstance(llm_profile.get("contact_preference"), dict)
            else {}
        )
        app_structured = self._structured_from_result(app_result)
        app_metrics = app_structured.get("metrics", {}) if isinstance(app_structured, dict) else {}

        behavior_summary = str(llm_profile.get("behavior_summary", "") or "").strip()
        if not behavior_summary:
            behavior_summary = str(behavior_result.get("summary", "") or "").strip()
        if not behavior_summary:
            behavior_summary = "暂无明确行为偏好结论，当前使用上游摘要作为保守回退。"

        top_category = str(app_metrics.get("top_category", "unknown") or "unknown")
        engagement_score = int(behavior_metrics.get("engagement_score", 0) or 0)
        signal_note = (
            f"App 主偏好类别为 {top_category}，行为活跃分 {engagement_score}，"
            f"产品敏感度 {self._to_signal_label(behavior_metrics.get('product_sensitivity_level'))}。"
        )
        best_channel = str(contact.get("best_channel", "") or "").strip() or "待补充"
        best_time = str(contact.get("best_time", "") or "").strip() or "待补充"
        decision_preference = f"{best_channel} / {best_time}"

        return {
            "summary": behavior_summary,
            "signal_note": signal_note,
            "behavior_signal": self._to_signal_label(behavior_metrics.get("repayment_willingness_level")),
            "decision_preference": decision_preference,
            "confidence": confidence_label,
        }

    def _build_risk_finance(
        self,
        risk_label: str,
        credit_result: dict[str, Any],
        app_result: dict[str, Any],
        merged_tags: list[str],
        missing_modules: list[str],
    ) -> dict[str, Any]:
        """Build the risk and finance card."""
        credit_structured = self._structured_from_result(credit_result)
        credit_metrics = (
            credit_structured.get("metrics", {})
            if isinstance(credit_structured.get("metrics"), dict)
            else {}
        )
        app_structured = self._structured_from_result(app_result)
        app_metrics = app_structured.get("metrics", {}) if isinstance(app_structured, dict) else {}

        credit_stability = self._to_signal_label(credit_metrics.get("credit_stability_level"))
        if credit_stability == "未知":
            credit_stability = "待补充"
        debt_pressure = self._to_signal_label(credit_metrics.get("debt_pressure_level"))
        if debt_pressure == "未知":
            debt_pressure = self._to_signal_label(app_metrics.get("multi_loan_risk_level"))
        note = (
            "综合判断存在模块缺失，当前结果偏保守。"
            if missing_modules
            else "综合判断基于三个模块一致性归因生成。"
        )

        return {
            "overall_risk": risk_label,
            "credit_stability": credit_stability,
            "debt_pressure": debt_pressure,
            "core_tags": merged_tags[:6],
            "missing_modules": missing_modules,
            "note": note,
        }

    def _build_conflict_resolution(
        self,
        conflicts: list[str],
        segment: str,
        missing_modules: list[str],
    ) -> dict[str, Any]:
        """Build the conflict-resolution card."""
        primary_conflict = conflicts[0] if conflicts else "当前上游结果未发现显著跨模块冲突。"
        if missing_modules:
            title = "多智能体信息待补全"
            resolution = (
                f"当前先按可用信号将用户归入 {segment}，并显式标注缺失模块带来的置信度下降。"
            )
        elif primary_conflict.startswith("当前上游结果未发现显著跨模块冲突"):
            title = "多智能体结论一致"
            resolution = f"当前三个维度没有出现明显冲突，综合结论稳定落在 {segment}。"
        else:
            title = "多智能体信号存在冲突"
            resolution = f"综合模块已将冲突解释纳入 {segment} 归因，避免单一信号过度放大。"
        return {
            "title": title,
            "conflict_text": primary_conflict,
            "resolution_text": resolution,
        }

    def _build_default_diagnosis(
        self,
        headline: str,
        segment: str,
        risk_level: str,
        value_signal: str,
        missing_modules: list[str],
        conflicts: list[str],
    ) -> dict[str, Any]:
        """Build default diagnosis and action recommendations."""
        growth_actions = [
            f"围绕 {segment} 客群继续细分高价值特征，优先放大可转化信号。",
            "将综合页结论与 App / 行为页的关键摘要联动，方便运营快速复核。",
        ]
        risk_actions = [
            f"当前风险等级为 {self._to_risk_label(risk_level, [])}，建议继续监测高风险提示是否持续。",
            "对综合页中缺失或降级模块增加醒目标记，避免运营误读为完整结论。",
        ]
        if value_signal == "high":
            growth_actions[0] = "优先围绕高潜价值用户设计提额、复贷或定向运营策略。"
        if missing_modules:
            growth_actions[0] = "先恢复缺失模块，再对高价值标签做二次确认。"
            risk_actions.insert(0, f"缺失模块：{' / '.join(missing_modules)}，本次综合结论需保守使用。")
        if conflicts and not (
            len(conflicts) == 1 and conflicts[0].startswith("当前上游结果未发现显著跨模块冲突")
        ):
            risk_actions.append("将冲突解释作为人工复核入口，避免直接按单一标签执行强策略。")
        return {
            "primary_text": headline,
            "growth_actions": growth_actions[:3],
            "risk_actions": risk_actions[:3],
        }

    def _build_headline(
        self,
        segment: str,
        risk_label: str,
        value_label: str,
        missing_modules: list[str],
        behavior_insight: dict[str, Any],
    ) -> str:
        """Create a one-line headline for the top summary."""
        behavior_summary = str(behavior_insight.get("summary", "") or "").strip()
        if missing_modules:
            return (
                f"综合画像将用户归入 {segment}，当前评估为{risk_label}、{value_label}，"
                f"但存在模块缺失（{' / '.join(missing_modules)}），结论需保守使用。"
            )
        if behavior_summary:
            return (
                f"综合画像将用户归入 {segment}，当前评估为{risk_label}、{value_label}；"
                f"{behavior_summary[:68]}"
            )
        return f"综合画像将用户归入 {segment}，当前评估为{risk_label}、{value_label}。"

    def _structured_from_result(self, result: dict[str, Any]) -> dict[str, Any]:
        structured = result.get("structured_result", {}) if isinstance(result, dict) else {}
        return structured if isinstance(structured, dict) else {}

    def _fallback_module_message(self, module_name: str, module_status: str) -> str:
        module_cn = {"app": "App", "behavior": "行为", "credit": "征信"}.get(module_name, module_name)
        if module_status == "missing":
            return f"{module_cn} 模块缺失，当前未拿到可用结果。"
        if module_status == "error":
            return f"{module_cn} 模块执行失败，综合页将以其他信号降级聚合。"
        if module_status == "degraded":
            return f"{module_cn} 模块结果已降级，综合页将保守使用当前输出。"
        return f"{module_cn} 模块结果可用。"

    def _module_status_label(self, module_status: str) -> str:
        mapping = {
            "ok": "已就绪",
            "degraded": "降级可用",
            "missing": "缺失",
            "error": "失败",
        }
        return mapping.get(module_status, "待补充")

    def _to_value_label(self, value_signal: str) -> str:
        mapping = {
            "high": "高潜价值",
            "medium": "基础价值",
            "low": "低活跃价值",
            "unknown": "基础价值",
        }
        return mapping.get(str(value_signal or "").strip().lower(), "基础价值")

    def _to_risk_label(self, risk_level: str, missing_modules: list[str]) -> str:
        if missing_modules and str(risk_level or "").strip().lower() == "unknown":
            return "待补充评估"
        mapping = {
            "low": "低确认风险",
            "medium": "待观察风险",
            "high": "高关注风险",
            "unknown": "待补充评估",
        }
        return mapping.get(str(risk_level or "").strip().lower(), "待补充评估")

    def _to_confidence_label(self, confidence_level: str) -> str:
        mapping = {
            "high": "高",
            "medium": "中",
            "low": "低",
        }
        return mapping.get(str(confidence_level or "").strip().lower(), "低")

    def _to_signal_label(self, level: Any) -> str:
        mapping = {
            "low": "低",
            "medium_low": "中低",
            "medium": "中",
            "medium_high": "中高",
            "high": "高",
            "unknown": "未知",
            "stable": "稳定",
            "normal": "正常",
            "watchlist": "观察中",
            "fair": "一般",
            "good": "良好",
            "excellent": "优秀",
            "poor": "较差",
            "banked": "已银行化",
            "semi_banked": "半银行化",
            "thin_file_or_cash": "薄档/现金型",
        }
        value = str(level or "").strip().lower()
        return mapping.get(value, str(level or "未知") if str(level or "").strip() else "未知")

    def _to_financial_maturity_label(self, value: str) -> str:
        mapping = {
            "banked": "已银行化",
            "semi_banked": "半银行化",
            "thin_file_or_cash": "薄档/现金型",
            "unknown": "待补充",
        }
        return mapping.get(str(value or "").strip().lower(), "待补充")

    def _deep_merge(self, base: Any, override: Any) -> Any:
        """Recursively merge dict-like structured payloads."""
        if isinstance(base, dict) and isinstance(override, dict):
            merged = dict(base)
            for key, value in override.items():
                merged[key] = self._deep_merge(base.get(key), value) if key in base else value
            return merged
        return override if override not in (None, "", [], {}) else base

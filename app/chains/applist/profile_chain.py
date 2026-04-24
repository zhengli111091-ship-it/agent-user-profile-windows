"""App profile chain implementation for the applist page."""

from __future__ import annotations

from typing import Any

from app.core.model_client import ModelClient
from app.schemas.app_profile import AppProfileStructuredResult
from app.scripts.app_data_loader import load_app_data
from app.scripts.chart_builder import build_app_charts
from app.services.report_renderer import render_agent_report


FINANCE_APP_KEYWORDS = (
    "bank",
    "wallet",
    "pay",
    "credit",
    "loan",
    "cash",
    "kueski",
    "moneyman",
    "stori",
    "nu",
    "bbva",
    "banorte",
)
LENDING_APP_KEYWORDS = (
    "loan",
    "credit",
    "cash",
    "kueski",
    "moneyman",
    "creditea",
    "dineria",
    "okredito",
)
CONSUMPTION_APP_KEYWORDS = (
    "shop",
    "food",
    "ride",
    "wallet",
    "pay",
    "taobao",
    "jingdong",
    "meituan",
    "alipay",
)
CONSUMPTION_CATEGORIES = {"lifestyle", "shopping", "commerce"}


class AppProfileChain:
    """Run app profile pipeline for one uid using backend rules only."""

    def __init__(self, model_client: ModelClient) -> None:
        # Keep signature stable for orchestrator injection.
        self.model_client = model_client

    def analyze(self, uid: str, repository: Any) -> dict[str, Any]:
        """Execute app skill with deterministic backend rules (no LLM call)."""
        app_data = load_app_data(repository, uid)
        if not app_data:
            structured = AppProfileStructuredResult(
                uid=uid,
                status="data_missing",
                tags=["app-data-missing"],
            ).model_dump()
            summary = "未找到该 UID 的 App 安装数据。"
            return self._build_output(
                uid,
                summary,
                structured,
                summary_source="data-missing",
                model_status="disabled",
            )

        rule_input = self._build_rule_input(uid, app_data)
        structured = AppProfileStructuredResult(
            **self._build_structured_from_rules(uid, app_data, rule_input)
        ).model_dump()
        summary = self._build_summary(structured)
        return self._build_output(
            uid,
            summary,
            structured,
            summary_source="rule-engine",
            model_status="disabled",
        )

    def _build_rule_input(
        self,
        uid: str,
        app_data: dict[str, Any],
    ) -> dict[str, Any]:
        installed_apps = [
            str(app_name).strip()
            for app_name in app_data.get("installed_apps", [])
            if str(app_name).strip()
        ]
        installed_packages = [
            str(app_package).strip()
            for app_package in app_data.get("installed_packages", [])
            if str(app_package).strip()
        ]
        normalized_apps = [app_name.lower() for app_name in installed_apps + installed_packages]
        active_days = int(app_data.get("active_days_30d", 0) or 0)
        top_category = str(app_data.get("top_category", "unknown") or "unknown")
        category_distribution = self._normalize_category_distribution(
            app_data.get("category_distribution", {})
        )
        if top_category == "unknown" and category_distribution:
            top_category = max(category_distribution, key=category_distribution.get)

        finance_app_count = self._count_keyword_matches(normalized_apps, FINANCE_APP_KEYWORDS)
        lending_app_count = self._count_keyword_matches(normalized_apps, LENDING_APP_KEYWORDS)
        consumption_app_count = self._count_keyword_matches(
            normalized_apps, CONSUMPTION_APP_KEYWORDS
        )
        installed_app_count = len(installed_apps)
        category_concentration = self._compute_category_concentration(category_distribution)
        app_name_samples = [
            str(name).strip()
            for name in app_data.get("app_name_samples", [])[:12]
            if str(name).strip()
        ]

        activity_level = self._derive_activity_level(active_days)
        multi_loan_risk = self._derive_multi_loan_risk(lending_app_count, finance_app_count)
        consumption_ability = self._derive_consumption_ability(
            top_category, installed_app_count, consumption_app_count
        )
        financial_maturity = self._derive_financial_maturity(finance_app_count, active_days)

        install_distribution = app_data.get("install_time_distribution", {})
        if not isinstance(install_distribution, dict):
            install_distribution = {}

        return {
            "uid": uid,
            "app_overview": {
                "top_category": top_category,
                "active_days_30d": active_days,
                "installed_app_count": installed_app_count,
                "installed_apps": installed_apps,
                "installed_packages": installed_packages,
                "category_distribution": category_distribution,
                "category_concentration": category_concentration,
                "app_name_samples": app_name_samples,
                "install_time_distribution": {
                    "<=7d": int(install_distribution.get("<=7d", 0) or 0),
                    "8-30d": int(install_distribution.get("8-30d", 0) or 0),
                    "31-90d": int(install_distribution.get("31-90d", 0) or 0),
                    "91-365d": int(install_distribution.get("91-365d", 0) or 0),
                    ">365d": int(install_distribution.get(">365d", 0) or 0),
                    "unknown": int(install_distribution.get("unknown", 0) or 0),
                },
                "latest_install_app": str(app_data.get("latest_install_app", "") or ""),
                "latest_install_date": str(app_data.get("latest_install_date", "") or ""),
            },
            "derived_signals": {
                "activity_level": activity_level,
                "multi_loan_risk": {
                    "level": multi_loan_risk,
                    "lending_app_count": lending_app_count,
                    "finance_app_count": finance_app_count,
                },
                "consumption_ability": {
                    "level": consumption_ability,
                    "category_hint": top_category,
                    "consumption_app_count": consumption_app_count,
                },
                "financial_maturity": {
                    "level": financial_maturity,
                    "finance_app_count": finance_app_count,
                },
            },
        }

    def _build_structured_from_rules(
        self,
        uid: str,
        app_data: dict[str, Any],
        rule_input: dict[str, Any],
    ) -> dict[str, Any]:
        overview = rule_input.get("app_overview", {})
        signals = rule_input.get("derived_signals", {})
        activity_level = str(signals.get("activity_level", "unknown") or "unknown")
        multi_loan = dict(signals.get("multi_loan_risk", {}))
        consumption = dict(signals.get("consumption_ability", {}))
        financial = dict(signals.get("financial_maturity", {}))
        install_distribution = dict(overview.get("install_time_distribution", {}))

        core_tags = self._build_core_tags(
            activity_level=activity_level,
            multi_loan_level=str(multi_loan.get("level", "unknown") or "unknown"),
            consumption_level=str(consumption.get("level", "unknown") or "unknown"),
            financial_level=str(financial.get("level", "unknown") or "unknown"),
            top_category=str(overview.get("top_category", "unknown") or "unknown"),
        )

        evidence = {
            **app_data,
            "analysis_mode": "backend-rules-only",
            "top_category": str(overview.get("top_category", "unknown") or "unknown"),
            "category_distribution": dict(overview.get("category_distribution", {})),
            "app_name_samples": list(overview.get("app_name_samples", [])),
            "install_time_distribution": install_distribution,
            "timeline_view": {
                "latest_install_date": str(overview.get("latest_install_date", "") or ""),
                "latest_install_app": str(overview.get("latest_install_app", "") or ""),
                "top_category": str(overview.get("top_category", "unknown") or "unknown"),
                "multi_loan_risk_level": str(multi_loan.get("level", "unknown") or "unknown"),
                "activity_level": activity_level,
            },
            "core_tags": core_tags,
        }

        metrics = {
            "active_days_30d": int(overview.get("active_days_30d", 0) or 0),
            "installed_app_count": int(overview.get("installed_app_count", 0) or 0),
            "finance_app_count": int(financial.get("finance_app_count", 0) or 0),
            "lending_app_count": int(multi_loan.get("lending_app_count", 0) or 0),
            "consumption_app_count": int(consumption.get("consumption_app_count", 0) or 0),
            "multi_loan_risk_level": str(multi_loan.get("level", "unknown") or "unknown"),
            "consumption_ability_level": str(consumption.get("level", "unknown") or "unknown"),
            "top_category": str(overview.get("top_category", "unknown") or "unknown"),
            "category_diversity_count": len(dict(overview.get("category_distribution", {}))),
            "category_concentration_pct": int(overview.get("category_concentration", 0) or 0),
            "financial_maturity_level": str(financial.get("level", "unknown") or "unknown"),
            "install_time_distribution": install_distribution,
            "prediction_focus_category": str(overview.get("top_category", "unknown") or "unknown"),
            "prediction_financial_maturity": str(financial.get("level", "unknown") or "unknown"),
            "prediction_consumption_level": str(consumption.get("level", "unknown") or "unknown"),
            "prediction_app_activity": activity_level,
        }
        tags = self._build_tags(
            activity_level=activity_level,
            multi_loan=multi_loan,
            consumption=consumption,
            financial=financial,
            overview=overview,
        )

        return {
            "uid": uid,
            "status": "ok",
            "activity_level": activity_level,
            "evidence": evidence,
            "metrics": metrics,
            "tags": tags,
        }

    def _build_summary(self, structured: dict[str, Any]) -> str:
        if structured.get("status") != "ok":
            return "App 画像使用了回退结果。"

        metrics = structured.get("metrics", {})
        evidence = (
            structured.get("evidence", {}) if isinstance(structured.get("evidence"), dict) else {}
        )
        activity_level = self._to_cn_level(str(structured.get("activity_level", "unknown") or "unknown"))
        multi_loan = self._to_cn_level(str(metrics.get("multi_loan_risk_level", "unknown") or "unknown"))
        consumption = self._to_cn_level(str(metrics.get("consumption_ability_level", "unknown") or "unknown"))
        financial = self._to_cn_level(str(metrics.get("financial_maturity_level", "unknown") or "unknown"))
        top_category = str(metrics.get("top_category") or evidence.get("top_category") or "unknown")
        installed_count = int(metrics.get("installed_app_count", 0) or 0)
        latest_app = str(evidence.get("latest_install_app", "") or "未知")
        latest_date = str(evidence.get("latest_install_date", "") or "未知日期")
        return (
            f"该用户共安装 {installed_count} 个 App，主偏好类别为 {top_category}，"
            f"活跃度 {activity_level}，借贷密度风险 {multi_loan}，消费能力 {consumption}，"
            f"金融成熟度 {financial}。最近安装行为为 {latest_date} 安装 {latest_app}。"
        )

    def _to_cn_level(self, value: str) -> str:
        mapping = {
            "low": "低",
            "medium_low": "中低",
            "medium": "中",
            "medium_high": "中高",
            "high": "高",
            "unknown": "未知",
            "banked": "已银行化",
            "semi_banked": "半银行化",
            "thin_file_or_cash": "薄档/现金型",
        }
        return mapping.get(str(value or "unknown").strip().lower(), value)

    def _build_output(
        self,
        uid: str,
        summary: str,
        structured: dict[str, Any],
        summary_source: str = "rule-engine",
        model_status: str = "disabled",
    ) -> dict[str, Any]:
        charts = build_app_charts(structured) if structured.get("status") != "data_missing" else []
        report_markdown = render_agent_report("App Profile Report", uid, summary, structured)
        return {
            "summary": summary,
            "summary_source": summary_source,
            "model_status": model_status,
            "structured_result": structured,
            "charts": charts,
            "report_markdown": report_markdown,
        }

    def _build_core_tags(
        self,
        activity_level: str,
        multi_loan_level: str,
        consumption_level: str,
        financial_level: str,
        top_category: str,
    ) -> list[str]:
        tags = [
            f"类别-{top_category}",
            f"活跃-{activity_level}",
            f"借贷风险-{multi_loan_level}",
            f"消费能力-{consumption_level}",
            f"金融成熟-{financial_level}",
        ]
        return sorted(set(tags))

    def _build_tags(
        self,
        activity_level: str,
        multi_loan: dict[str, Any],
        consumption: dict[str, Any],
        financial: dict[str, Any],
        overview: dict[str, Any],
    ) -> list[str]:
        top_category = str(overview.get("top_category", "unknown") or "unknown")
        tags = [
            f"{top_category}-focused",
            f"{activity_level}-app-user",
            f"multi-loan-{str(multi_loan.get('level', 'unknown')).replace('_', '-')}",
            f"consumption-{str(consumption.get('level', 'unknown')).replace('_', '-')}",
            f"financial-maturity-{str(financial.get('level', 'unknown')).replace('_', '-')}",
        ]
        return sorted(set(tags))

    def _count_keyword_matches(
        self,
        installed_apps: list[str],
        keywords: tuple[str, ...],
    ) -> int:
        return sum(
            1 for app_name in installed_apps if any(keyword in app_name for keyword in keywords)
        )

    def _derive_activity_level(self, active_days: int) -> str:
        if active_days >= 25:
            return "high"
        if active_days >= 15:
            return "medium"
        return "low"

    def _derive_multi_loan_risk(
        self,
        lending_app_count: int,
        finance_app_count: int,
    ) -> str:
        if lending_app_count >= 2:
            return "high"
        if lending_app_count == 1 or finance_app_count >= 2:
            return "medium"
        return "low"

    def _derive_consumption_ability(
        self,
        top_category: str,
        installed_app_count: int,
        consumption_app_count: int,
    ) -> str:
        if top_category in CONSUMPTION_CATEGORIES and consumption_app_count >= 1:
            return "medium_high" if installed_app_count >= 4 else "medium"
        if consumption_app_count >= 2:
            return "medium"
        return "low"

    def _derive_financial_maturity(
        self,
        finance_app_count: int,
        active_days: int,
    ) -> str:
        if finance_app_count >= 2:
            return "banked"
        if finance_app_count == 1:
            return "semi_banked"
        if active_days >= 20:
            return "thin_file_or_cash"
        return "unknown"

    def _normalize_category_distribution(self, raw_distribution: Any) -> dict[str, int]:
        if not isinstance(raw_distribution, dict):
            return {}
        normalized: dict[str, int] = {}
        for key, value in raw_distribution.items():
            name = str(key or "").strip()
            if not name:
                continue
            try:
                count = int(value or 0)
            except Exception:  # pylint: disable=broad-except
                count = 0
            if count > 0:
                normalized[name] = count
        return normalized

    def _compute_category_concentration(self, distribution: dict[str, int]) -> int:
        if not distribution:
            return 0
        total = sum(distribution.values())
        if total <= 0:
            return 0
        top_count = max(distribution.values())
        return int(round(top_count * 100 / total))

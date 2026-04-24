"""Build structured chart payloads from skill results."""

from __future__ import annotations

from typing import Any


def build_app_charts(structured_result: dict[str, Any]) -> list[dict[str, Any]]:
    """Create app profile charts."""
    metrics = structured_result.get("metrics", {})
    evidence = structured_result.get("evidence", {})
    installed_apps = evidence.get("installed_apps", [])

    multi_loan_level = str(metrics.get("multi_loan_risk_level", "unknown"))
    consumption_level = str(metrics.get("consumption_ability_level", "unknown"))
    maturity_level = str(metrics.get("financial_maturity_level", "unknown"))

    multi_loan_score_map = {"low": 25, "medium": 60, "high": 85}
    consumption_score_map = {
        "low": 30,
        "medium": 55,
        "medium_high": 78,
        "high": 90,
    }
    maturity_score_map = {
        "unknown": 30,
        "thin_file_or_cash": 40,
        "semi_banked": 65,
        "banked": 85,
    }

    return [
        {
            "chart_type": "bar",
            "title": "App Activity And Coverage",
            "x_axis": ["active_days_30d", "installed_app_count", "finance_app_count"],
            "series": [
                {
                    "name": "value",
                    "data": [
                        int(metrics.get("active_days_30d", 0) or 0),
                        int(metrics.get("installed_app_count", 0) or 0),
                        int(metrics.get("finance_app_count", 0) or 0),
                    ],
                }
            ],
            "meta": {},
        },
        {
            "chart_type": "radar",
            "title": "App Proxy Signals",
            "indicators": [
                "multi_loan_risk",
                "consumption_ability",
                "financial_maturity",
            ],
            "series": [
                {
                    "name": "app_proxy",
                    "data": [
                        multi_loan_score_map.get(multi_loan_level, 35),
                        consumption_score_map.get(consumption_level, 40),
                        maturity_score_map.get(maturity_level, 30),
                    ],
                }
            ],
            "meta": {
                "levels": {
                    "multi_loan_risk": multi_loan_level,
                    "consumption_ability": consumption_level,
                    "financial_maturity": maturity_level,
                    "installation_time_decay_status": str(
                        metrics.get("installation_time_decay_status", "unknown")
                    ),
                }
            },
        },
        {
            "chart_type": "pie",
            "title": "Installed Apps",
            "series": [{"name": "apps", "data": installed_apps}],
            "meta": {},
        },
    ]


def build_behavior_charts(structured_result: dict[str, Any]) -> list[dict[str, Any]]:
    """Create behavior profile charts."""
    metrics = structured_result.get("metrics", {})
    repayment_score_map = {"high": 90, "medium_high": 72, "medium": 52, "low": 28}
    sensitivity_score_map = {"high": 85, "medium_high": 68, "medium": 50, "low": 30}
    churn_score_map = {"low": 25, "medium": 55, "high": 85}
    repayment_level = str(metrics.get("repayment_willingness_level", "medium"))
    sensitivity_level = str(metrics.get("product_sensitivity_level", "medium"))
    churn_level = str(metrics.get("churn_risk_level", "medium"))
    return [
        {
            "chart_type": "bar",
            "title": "Behavior Metrics",
            "x_axis": ["avg_session_minutes", "login_days_30d", "engagement_score"],
            "series": [
                {
                    "name": "value",
                    "data": [
                        int(metrics.get("avg_session_minutes", 0) or 0),
                        int(metrics.get("login_days_30d", 0) or 0),
                        int(metrics.get("engagement_score", 0) or 0),
                    ],
                }
            ],
            "meta": {},
        },
        {
            "chart_type": "radar",
            "title": "Behavior Proxy Signals",
            "indicators": [
                "repayment_willingness",
                "product_sensitivity",
                "churn_risk",
            ],
            "series": [
                {
                    "name": "behavior_proxy",
                    "data": [
                        repayment_score_map.get(repayment_level, 50),
                        sensitivity_score_map.get(sensitivity_level, 50),
                        churn_score_map.get(churn_level, 55),
                    ],
                }
            ],
            "meta": {
                "levels": {
                    "repayment_willingness": repayment_level,
                    "product_sensitivity": sensitivity_level,
                    "churn_risk": churn_level,
                }
            },
        },
    ]


def build_credit_charts(structured_result: dict[str, Any]) -> list[dict[str, Any]]:
    """Create credit profile charts."""
    metrics = structured_result.get("metrics", {})
    risk_level = str(metrics.get("risk_level", "unknown"))
    debt_pressure = str(metrics.get("debt_pressure_level", "unknown"))
    credit_stability = str(metrics.get("credit_stability_level", "unknown"))
    borrowing_hunger = str(metrics.get("borrowing_hunger_level", "unknown"))
    radar_scores = metrics.get("radar_scores", {}) if isinstance(metrics.get("radar_scores"), dict) else {}
    repayment_timeline = metrics.get("repayment_timeline", []) if isinstance(metrics.get("repayment_timeline"), list) else []

    risk_score_map = {"low": 1, "medium": 2, "high": 3}
    debt_score_map = {"low": 30, "medium_low": 45, "medium": 60, "medium_high": 75, "high": 90}
    stability_score_map = {"low": 25, "medium": 50, "medium_high": 70, "high": 85}
    hunger_score_map = {"low": 25, "medium_low": 45, "medium": 60, "high": 80}

    return [
        {
            "chart_type": "gauge",
            "title": "Credit Risk Level",
            "series": [{"name": "risk", "data": [risk_score_map.get(risk_level, 0)]}],
            "meta": {"labels": {"1": "low", "2": "medium", "3": "high"}},
        },
        {
            "chart_type": "radar",
            "title": "Credit Proxy Signals",
            "indicators": ["debt_pressure", "credit_stability", "borrowing_hunger"],
            "series": [
                {
                    "name": "credit_proxy",
                    "data": [
                        debt_score_map.get(debt_pressure, 35),
                        stability_score_map.get(credit_stability, 30),
                        hunger_score_map.get(borrowing_hunger, 35),
                    ],
                }
            ],
            "meta": {
                "levels": {
                    "debt_pressure": debt_pressure,
                    "credit_stability": credit_stability,
                    "borrowing_hunger": borrowing_hunger,
                    "buro_cleaning_status": str(metrics.get("buro_cleaning_status", "unknown")),
                }
            },
        },
        {
            "chart_type": "radar",
            "title": "Credit Persona Radar",
            "indicators": [
                "financial_maturity",
                "repayment_pressure_index",
                "credit_stability",
                "borrowing_urgency",
                "credit_history_depth",
                "cash_tightness",
            ],
            "series": [
                {
                    "name": "credit_persona",
                    "data": [
                        int(radar_scores.get("financial_maturity", 0) or 0),
                        int(radar_scores.get("repayment_pressure_index", debt_score_map.get(debt_pressure, 35)) or 0),
                        int(radar_scores.get("credit_stability", stability_score_map.get(credit_stability, 30)) or 0),
                        int(radar_scores.get("borrowing_urgency", hunger_score_map.get(borrowing_hunger, 35)) or 0),
                        int(radar_scores.get("credit_history_depth", 0) or 0),
                        int(radar_scores.get("cash_tightness", 0) or 0),
                    ],
                }
            ],
            "meta": {},
        },
        {
            "chart_type": "bar",
            "title": "Recent Repayment Track",
            "x_axis": [f"M{i}" for i in range(1, len(repayment_timeline) + 1)],
            "series": [
                {
                    "name": "repayment_track",
                    "data": [int(value or 0) for value in repayment_timeline],
                }
            ],
            "meta": {},
        },
    ]


def build_comprehensive_charts(structured_result: dict[str, Any]) -> list[dict[str, Any]]:
    """Create comprehensive charts from merged metrics."""
    metrics = structured_result.get("metrics", {})
    scores = metrics.get("dimension_scores", {})
    segment = str(metrics.get("segment", "unknown"))
    conflict_count = int(metrics.get("conflict_count", 0) or 0)
    value_signal = str(metrics.get("value_signal_level", "unknown"))
    risk_level = str(metrics.get("risk_level", "unknown"))

    value_score_map = {"low": 30, "medium": 60, "high": 85}
    risk_score_map = {"low": 80, "medium": 55, "high": 25, "unknown": 40}

    return [
        {
            "chart_type": "radar",
            "title": "Comprehensive Profile Overview",
            "indicators": ["app", "behavior", "credit"],
            "series": [
                {
                    "name": "profile_strength",
                    "data": [
                        int(scores.get("app", 0) or 0),
                        int(scores.get("behavior", 0) or 0),
                        int(scores.get("credit", 0) or 0),
                    ],
                }
            ],
            "meta": {
                "segment": segment,
                "conflict_count": conflict_count,
            },
        },
        {
            "chart_type": "bar",
            "title": "Segment Risk And Value",
            "x_axis": ["value_signal", "risk_buffer", "conflict_count"],
            "series": [
                {
                    "name": "value_and_risk",
                    "data": [
                        value_score_map.get(value_signal, 40),
                        risk_score_map.get(risk_level, 40),
                        conflict_count,
                    ],
                }
            ],
            "meta": {
                "segment": segment,
                "risk_level": risk_level,
                "value_signal_level": value_signal,
            },
        },
    ]

"""Local repository that reads uid-scoped files under `data/` with sample fallbacks."""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from typing import Any

from app.core.config import settings
from app.core.logger import get_logger
from app.repositories.base import BaseUserRepository
from app.scripts.applist_joiner import prepare_joined_applist_by_uid
from app.scripts.uid_csv_splitter import ensure_uid_csv_exists


logger = get_logger(__name__)
MEXICO_OFFSET = timezone(timedelta(hours=-6))
APP_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "loan_finance": (
        "loan",
        "credit",
        "cash",
        "prestamo",
        "prestamos",
        "dinero",
        "wallet",
        "pay",
        "bank",
        "banco",
        "kueski",
        "baubap",
        "nu",
        "stori",
        "didi finanzas",
        "finan",
        "cred",
        "mexloan",
    ),
    "social": (
        "facebook",
        "instagram",
        "whatsapp",
        "telegram",
        "messenger",
        "tiktok",
        "snapchat",
        "twitter",
        "x.com",
    ),
    "shopping": (
        "amazon",
        "mercado",
        "shop",
        "shopping",
        "walmart",
        "bodega",
        "coppel",
        "liverpool",
        "shein",
        "temu",
        "ali",
    ),
    "transport_travel": (
        "uber",
        "didi",
        "airbnb",
        "booking",
        "rappi",
        "indrive",
        "maps",
    ),
    "entertainment": (
        "netflix",
        "spotify",
        "youtube",
        "prime video",
        "capcut",
        "music",
        "player",
    ),
    "utility_tools": (
        "acrobat",
        "drive",
        "gmail",
        "maps",
        "chrome",
        "calendar",
        "weather",
        "office",
    ),
}
APP_CATEGORY_ALIASES: dict[str, str] = {
    "finance": "loan_finance",
    "financial": "loan_finance",
    "banking": "loan_finance",
    "shopping": "shopping",
    "social": "social",
    "lifestyle": "lifestyle",
    "travel": "transport_travel",
    "transport": "transport_travel",
    "entertainment": "entertainment",
    "tools": "utility_tools",
    "utility": "utility_tools",
}


class LocalUserRepository(BaseUserRepository):
    """Read local files by uid and provide normalized profile-ready records."""

    def __init__(self) -> None:
        self.data_dir = Path(settings.data_dir)
        self.applist_dir = Path(settings.resolve_path(settings.applist_data_dir))
        self.tracking_dir = Path(settings.resolve_path(settings.tracking_data_dir))
        self.credit_dir = Path(settings.resolve_path(settings.credit_data_dir))
        self.applist_source_dir = self._infer_source_dir(self.applist_dir)
        self.tracking_source_dir = self._infer_source_dir(self.tracking_dir)
        self.credit_source_dir = self._infer_source_dir(self.credit_dir)

        self._sample_app_data_by_uid = self._load_csv_by_uid(self.data_dir / "sample_app_data.csv")
        self._sample_behavior_data_by_uid = self._load_csv_by_uid(
            self.data_dir / "sample_behavior_data.csv"
        )
        self._sample_credit_data_by_uid = self._load_json_by_uid(
            self.data_dir / "sample_credit_data.json"
        )
        self._prepare_applist_joined_data()

    def get_applist_csv_path(self, uid: str) -> Path | None:
        resolved = self._resolve_uid_file(self.applist_dir, uid, [".csv"])
        if resolved:
            return resolved

        self._prepare_applist_joined_data()
        resolved = self._resolve_uid_file(self.applist_dir, uid, [".csv"])
        if resolved:
            return resolved
        return None

    def _prepare_applist_joined_data(self) -> None:
        """Prepare uid-level applist CSVs joined with applist label metadata."""
        try:
            prepare_joined_applist_by_uid(
                source_dir=self.applist_source_dir,
                output_dir=self.applist_dir,
            )
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Failed to prepare joined applist-by-uid data: %s", exc)

    def get_tracking_csv_path(self, uid: str) -> Path | None:
        resolved = self._resolve_uid_file(self.tracking_dir, uid, [".csv"])
        if resolved:
            return resolved

        auto_generated = ensure_uid_csv_exists(
            source_dir=self.tracking_source_dir,
            output_dir=self.tracking_dir,
            target_uid=uid,
        )
        if auto_generated:
            logger.info("Auto-generated tracking uid csv: %s", auto_generated)
            return auto_generated
        return None

    def get_credit_file_path(self, uid: str) -> Path | None:
        resolved = self._resolve_uid_file(self.credit_dir, uid, [".json", ".csv"])
        if resolved:
            return resolved

        uid_column = self._detect_uid_column(self.credit_source_dir, ("user_uuid", "uid", "user_id"))
        auto_generated = ensure_uid_csv_exists(
            source_dir=self.credit_source_dir,
            output_dir=self.credit_dir,
            target_uid=uid,
            uid_column=uid_column,
        )
        if auto_generated:
            logger.info(
                "Auto-generated credit uid csv by column `%s`: %s",
                uid_column,
                auto_generated,
            )
            return auto_generated
        return None

    def get_app_data(self, uid: str) -> dict[str, Any]:
        """Return app usage data for uid from applist directory or sample fallback."""
        csv_path = self.get_applist_csv_path(uid)
        if csv_path:
            parsed = self._parse_applist_csv(csv_path, uid)
            if parsed:
                return parsed
        return self._get_record_or_empty(self._sample_app_data_by_uid, uid)

    def get_behavior_data(self, uid: str) -> dict[str, Any]:
        """Return behavior data for uid from tracking directory or sample fallback."""
        csv_path = self.get_tracking_csv_path(uid)
        if csv_path:
            parsed = self._parse_tracking_csv(csv_path, uid)
            if parsed:
                return parsed
        return self._get_record_or_empty(self._sample_behavior_data_by_uid, uid)

    def get_credit_data(self, uid: str) -> dict[str, Any]:
        """Return credit data for uid from credit directory or sample fallback."""
        credit_file = self.get_credit_file_path(uid)
        if credit_file:
            parsed = self._parse_credit_file(credit_file, uid)
            if parsed:
                return parsed
        return self._get_record_or_empty(self._sample_credit_data_by_uid, uid)

    def _resolve_uid_file(self, base_dir: Path, uid: str, suffixes: list[str]) -> Path | None:
        if not base_dir.exists():
            return None
        for suffix in suffixes:
            candidate = base_dir / f"{uid}{suffix}"
            if candidate.exists():
                return candidate
        return None

    def _infer_source_dir(self, by_uid_dir: Path) -> Path:
        """Infer merged-source directory from by-uid directory path."""
        if by_uid_dir.name == "by_uid":
            return by_uid_dir.parent
        return by_uid_dir

    def _detect_uid_column(self, source_dir: Path, candidates: tuple[str, ...]) -> str:
        source_files = sorted(source_dir.glob("*.csv")) if source_dir.exists() else []
        if not source_files:
            return candidates[0]
        try:
            with source_files[0].open("r", encoding="utf-8-sig", newline="") as csv_file:
                reader = csv.DictReader(csv_file)
                headers = set(reader.fieldnames or [])
        except Exception:  # pylint: disable=broad-except
            return candidates[0]
        for candidate in candidates:
            if candidate in headers:
                return candidate
        return candidates[0]

    def _parse_applist_csv(self, file_path: Path, uid: str) -> dict[str, Any]:
        try:
            with file_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
                rows = list(csv.DictReader(csv_file))
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Failed to parse applist csv %s: %s", file_path, exc)
            return {}

        if not rows:
            return {}

        installed_apps: list[str] = []
        installed_packages: list[str] = []
        category_counter: Counter[str] = Counter()
        install_events: list[dict[str, Any]] = []
        observed_datetimes: list[datetime] = []

        for row in rows:
            app_name = str(row.get("app_name", "")).strip()
            app_package = str(row.get("app_package", "")).strip()
            if app_name:
                installed_apps.append(app_name)
            elif app_package:
                installed_apps.append(app_package.split(".")[-1])
            if app_package:
                installed_packages.append(app_package)

            explicit_category = self._extract_explicit_app_category(row)
            if explicit_category and explicit_category != "unknown":
                category_counter[explicit_category] += 1
            else:
                inferred_category = self._infer_app_category(app_name, app_package)
                if inferred_category != "other":
                    category_counter[inferred_category] += 1

            install_dt = self._event_local_datetime(row.get("first_install_time", ""))
            update_dt = self._event_local_datetime(row.get("last_update_time", ""))
            effective_dt = install_dt or update_dt
            if effective_dt:
                observed_datetimes.append(effective_dt)
            install_events.append(
                {
                    "app_name": app_name or app_package.split(".")[-1],
                    "install_dt": install_dt,
                    "update_dt": update_dt,
                    "effective_dt": effective_dt,
                }
            )

        top_category = category_counter.most_common(1)[0][0] if category_counter else "unknown"
        category_distribution = dict(category_counter.most_common(6))
        app_name_samples = [
            app_name for app_name, _ in Counter(installed_apps).most_common(12) if app_name
        ]

        active_days_30d = self._estimate_active_days(rows)
        install_distribution = self._build_install_time_distribution(install_events, observed_datetimes)
        latest_install = self._find_latest_install_event(install_events)
        return {
            "uid": uid,
            "installed_apps": installed_apps,
            "installed_packages": installed_packages,
            "app_name_samples": app_name_samples,
            "top_category": top_category,
            "category_distribution": category_distribution,
            "active_days_30d": active_days_30d,
            "installed_app_count": len(installed_apps),
            "install_time_distribution": install_distribution,
            "latest_install_app": latest_install.get("app_name", ""),
            "latest_install_date": latest_install.get("date", ""),
        }

    def _extract_explicit_app_category(self, row: dict[str, Any]) -> str:
        """Read category fields when available and normalize into stable labels."""
        for key in (
            "ai_category_level_2_CN",
            "ai_category_level_1_CN",
            "gp_category",
            "category",
            "category_name",
        ):
            raw = str(row.get(key, "")).strip()
            if not raw:
                continue
            normalized = self._normalize_category_text(raw)
            if normalized:
                return normalized
        return ""

    def _normalize_category_text(self, raw: str) -> str:
        text = str(raw or "").strip().lower()
        if not text:
            return ""
        for alias, normalized in APP_CATEGORY_ALIASES.items():
            if alias in text:
                return normalized
        return text.replace(" ", "_")

    def _infer_app_category(self, app_name: str, app_package: str) -> str:
        """Infer category from app name/package keywords when explicit category is absent."""
        text = f"{app_name} {app_package}".lower()
        if not text.strip():
            return "other"
        for category, keywords in APP_CATEGORY_KEYWORDS.items():
            if any(keyword in text for keyword in keywords):
                return category
        return "other"

    def _parse_tracking_csv(self, file_path: Path, uid: str) -> dict[str, Any]:
        try:
            with file_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
                rows = list(csv.DictReader(csv_file))
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Failed to parse tracking csv %s: %s", file_path, exc)
            return {}

        if not rows:
            return {}

        local_dates: set[str] = set()
        event_names: list[str] = []
        for row in rows:
            event_name = str(row.get("eventname", "")).strip().lower()
            if event_name:
                event_names.append(event_name)
            local_date = self._event_local_date(row.get("timestamp_", ""))
            if local_date:
                local_dates.add(local_date)

        event_count = len(rows)
        login_days_30d = max(1, min(30, len(local_dates)))
        avg_session_minutes = max(5, min(120, int(event_count / max(1, login_days_30d))))
        engagement_score = max(1, min(100, login_days_30d * 3 + avg_session_minutes))
        engagement_level = "high" if engagement_score >= 70 else "medium" if engagement_score >= 40 else "low"

        repay_hits = sum(1 for name in event_names if "repay" in name)
        apply_hits = sum(1 for name in event_names if any(key in name for key in ("apply", "loan", "submit")))
        error_hits = sum(1 for name in event_names if any(key in name for key in ("fail", "error", "reject")))

        repayment_willingness = "high" if repay_hits >= 3 else "medium" if repay_hits >= 1 else "low"
        product_sensitivity = "high" if apply_hits >= 5 else "medium" if apply_hits >= 2 else "low"
        churn_risk = "high" if error_hits >= 5 else "medium" if error_hits >= 2 else "low"
        value_signal = "high" if engagement_score >= 70 and product_sensitivity == "high" else "medium"

        risk_signals: list[str] = []
        if error_hits >= 2:
            risk_signals.append("flow-error-heavy")
        if churn_risk == "high":
            risk_signals.append("churn-warning")
        if not risk_signals:
            risk_signals.append("risk-stable")

        return {
            "uid": uid,
            "avg_session_minutes": avg_session_minutes,
            "login_days_30d": login_days_30d,
            "engagement_score": engagement_score,
            "engagement_level": engagement_level,
            "repayment_willingness": repayment_willingness,
            "product_sensitivity": product_sensitivity,
            "churn_risk": churn_risk,
            "value_signal": value_signal,
            "purchase_preference": "premium_quality" if product_sensitivity == "high" else "value_oriented",
            "analysis_mode": "derived_from_tracking_csv",
            "behavior_risk_signals": risk_signals,
            "contact_preference": {
                "best_channel": "WhatsApp",
                "best_time": "10:00-11:00",
                "push_open_rate": "N/A",
            },
        }

    def _parse_credit_file(self, file_path: Path, uid: str) -> dict[str, Any]:
        if file_path.suffix.lower() == ".json":
            return self._parse_credit_json(file_path, uid)
        return self._parse_credit_csv(file_path, uid)

    def _parse_credit_json(self, file_path: Path, uid: str) -> dict[str, Any]:
        try:
            payload = json.loads(file_path.read_text(encoding="utf-8"))
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Failed to parse credit json %s: %s", file_path, exc)
            return {}

        if isinstance(payload, list):
            record = payload[0] if payload else {}
        else:
            record = payload
        if not isinstance(record, dict):
            return {}

        return {
            "uid": uid,
            "credit_score_band": str(record.get("credit_score_band", "B") or "B"),
            "repayment_status": str(record.get("repayment_status", "normal") or "normal"),
            "risk_level": str(record.get("risk_level", "medium") or "medium"),
        }

    def _parse_credit_csv(self, file_path: Path, uid: str) -> dict[str, Any]:
        try:
            with file_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
                rows = list(csv.DictReader(csv_file))
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Failed to parse credit csv %s: %s", file_path, exc)
            return {}

        if not rows:
            return {}

        scoped_rows = self._filter_credit_rows_by_uid(rows, uid)
        latest_row = max(
            scoped_rows,
            key=lambda row: self._to_float(row.get("timestamp_", 0)),
        )
        consultas_records = self._parse_credit_json_list(latest_row.get("consultas_detail_json", ""))
        credit_records = self._parse_credit_json_list(latest_row.get("creditos_detail_json", ""))

        account_details = [self._normalize_credit_account(record) for record in credit_records]
        account_details = [item for item in account_details if item]
        inquiries = [self._normalize_credit_inquiry(record) for record in consultas_records]
        inquiries = [item for item in inquiries if item]

        summary = self._build_credit_summary(account_details)
        delinquency = self._build_credit_delinquency(account_details)
        inquiry_summary = self._build_credit_inquiry_summary(inquiries)

        score_value = self._to_int(latest_row.get("valor"))
        credit_score_band = self._score_to_band(score_value)
        repayment_status = self._derive_repayment_status(
            delinquency.get("max_delinquency_days", 0),
            delinquency.get("total_delinquent_accounts", 0),
        )
        debt_pressure_level = self._derive_debt_pressure_level(
            total_debt=summary["total_outstanding_debt_mxn"],
            monthly_payment=summary["monthly_payment_estimate_mxn"],
            avg_utilization=summary["avg_credit_utilization_pct"],
        )
        credit_stability_level = self._derive_credit_stability_level(
            max_dpd=delinquency["max_delinquency_days"],
            total_delinquent=delinquency["total_delinquent_accounts"],
        )
        borrowing_hunger_level = self._derive_borrowing_hunger_level(
            inquiries_3m=inquiry_summary["last_3_months"],
            inquiries_6m=inquiry_summary["last_6_months"],
        )
        risk_level = self._derive_credit_risk_level(
            debt_pressure_level=debt_pressure_level,
            credit_stability_level=credit_stability_level,
            borrowing_hunger_level=borrowing_hunger_level,
        )
        radar_scores = self._build_credit_radar_scores(
            summary=summary,
            debt_pressure_level=debt_pressure_level,
            credit_stability_level=credit_stability_level,
            borrowing_hunger_level=borrowing_hunger_level,
        )
        repayment_timeline = self._build_repayment_timeline(account_details, delinquency)
        repayment_amount = self._build_repayment_amount_timeline(credit_records, account_details)
        profile_header = {
            "uid": uid,
            "name": self._build_credit_name(latest_row),
            "age": self._estimate_age(latest_row.get("fechanacimiento", "")),
            "city": str(latest_row.get("ciudad", "") or latest_row.get("residencia", "") or "未知").strip(),
            "occupation": str(latest_row.get("ocupacion", "") or "未知").strip(),
        }

        return {
            "uid": uid,
            "credit_report_date": self._normalize_credit_date(latest_row.get("dt", "")),
            "profile_header": profile_header,
            "score_model": str(latest_row.get("nombrescore", "") or "FICO").strip(),
            "score_value": score_value,
            "score_reasons": self._split_score_reasons(latest_row.get("razones", "")),
            "credit_score_band": credit_score_band,
            "repayment_status": repayment_status,
            "risk_level": risk_level,
            "debt_pressure_level": debt_pressure_level,
            "credit_stability_level": credit_stability_level,
            "borrowing_hunger_level": borrowing_hunger_level,
            "summary": summary,
            "delinquency": delinquency,
            "inquiries": inquiry_summary,
            "account_details": account_details,
            "radar_scores": radar_scores,
            "repayment_timeline": repayment_timeline,
            "repayment_amount_timeline": repayment_amount["amounts"],
            "repayment_amount_notes": repayment_amount["notes"],
        }

    def _filter_credit_rows_by_uid(self, rows: list[dict[str, Any]], uid: str) -> list[dict[str, Any]]:
        matched: list[dict[str, Any]] = []
        for row in rows:
            row_uid = (
                str(row.get("uid", "") or row.get("user_uuid", "") or row.get("user_id", "")).strip()
            )
            if not row_uid or row_uid == uid:
                matched.append(row)
        return matched or rows

    def _parse_credit_json_list(self, raw: Any) -> list[dict[str, Any]]:
        text = str(raw or "").strip()
        if not text:
            return []
        parsed = self._safe_parse_json(text)
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        if isinstance(parsed, dict):
            for key in ("data", "records", "items", "list", "result"):
                nested = parsed.get(key)
                if isinstance(nested, list):
                    return [item for item in nested if isinstance(item, dict)]
            return [parsed]
        recovered_list = self._recover_json_object_list(text)
        if recovered_list:
            return recovered_list
        repaired_list = self._repair_truncated_json_list(text)
        if repaired_list:
            return repaired_list
        return []

    def _recover_json_object_list(self, text: str) -> list[dict[str, Any]]:
        """Recover complete JSON objects from malformed list text."""
        objects: list[dict[str, Any]] = []
        in_str = False
        escaped = False
        depth = 0
        start: int | None = None
        for idx, ch in enumerate(text):
            if in_str:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_str = False
                continue

            if ch == '"':
                in_str = True
                continue
            if ch == "{":
                if depth == 0:
                    start = idx
                depth += 1
                continue
            if ch == "}":
                if depth > 0:
                    depth -= 1
                    if depth == 0 and start is not None:
                        snippet = text[start : idx + 1]
                        try:
                            parsed = json.loads(snippet)
                        except Exception:  # pylint: disable=broad-except
                            parsed = None
                        if isinstance(parsed, dict):
                            objects.append(parsed)
                        start = None
        return objects

    def _repair_truncated_json_list(self, text: str) -> list[dict[str, Any]]:
        """Repair one truncated list item such as ending with '\"some_key\"]'."""
        candidate = text.strip()
        if not candidate:
            return []
        if not candidate.startswith("["):
            candidate = f"[{candidate}"
        if not candidate.endswith("]"):
            candidate = f"{candidate}]"
        candidate = re.sub(r'"([^"]+)"\s*\]$', r'"\1":"" ]', candidate)
        candidate = re.sub(r'"([^"]+)"\s*\}$', r'"\1":""}', candidate)
        open_count = candidate.count("{")
        close_count = candidate.count("}")
        if close_count < open_count and candidate.endswith("]"):
            candidate = candidate[:-1] + ("}" * (open_count - close_count)) + "]"
        parsed = self._safe_parse_json(candidate)
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        return []

    def _safe_parse_json(self, text: str) -> Any:
        candidate = text.strip()
        if not candidate:
            return None
        try:
            return json.loads(candidate)
        except Exception:  # pylint: disable=broad-except
            pass
        normalized = candidate.replace("None", "null").replace("True", "true").replace("False", "false")
        normalized = normalized.replace("'", '"')
        # Some upstream payloads contain broken separators like "},,{", "[,{".
        normalized = re.sub(r"\},\s*,\s*\{", "},{", normalized)
        normalized = re.sub(r"\[\s*,\s*\{", "[{", normalized)
        normalized = re.sub(r"\}\s*,\s*\]", "}]", normalized)
        normalized = re.sub(r",\s*,+", ",", normalized)
        try:
            return json.loads(normalized)
        except Exception:  # pylint: disable=broad-except
            return None

    def _normalize_credit_account(self, raw: dict[str, Any]) -> dict[str, Any]:
        institution = self._pick_first(
            raw,
            "institution",
            "institucion",
            "grantor",
            "otorgante",
            "nombreotorgante",
            "credito_nombreotorgante",
        )
        account_type = self._pick_first(
            raw,
            "type",
            "tipo",
            "product_type",
            "tipocredito",
            "credito_tipocredito",
            "tipocuenta",
        )
        if not institution and not account_type:
            return {}
        limit_primary = self._to_float(
            self._pick_first(
                raw,
                "credit_limit_mxn",
                "credit_limit",
                "linea_credito",
                "limite",
                "limitecredito",
                "original_amount_mxn",
            )
        )
        limit_max = self._to_float(
            self._pick_first(raw, "creditomaximo", "max_credit", "maximo")
        )
        credit_limit = limit_primary if limit_primary > 0 else limit_max
        current_balance = self._to_float(
            self._pick_first(
                raw,
                "current_balance_mxn",
                "saldo_actual",
                "balance",
                "saldo",
                "saldoactual",
            )
        )
        monthly_payment = self._to_float(
            self._pick_first(
                raw,
                "monthly_payment_mxn",
                "pago_mensual",
                "payment",
                "pago",
                "montopagar",
            )
        )
        dpd = self._to_int(
            self._pick_first(
                raw,
                "days_past_due",
                "dpd",
                "atraso_dias",
                "dias_atraso",
                "peoratraso",
                "numeropagosvencidos",
            )
        )
        payment_status = self._pick_first(raw, "payment_status", "estatus_pago", "status", "estado")
        open_date = self._normalize_credit_date(
            self._pick_first(
                raw,
                "open_date",
                "fecha_apertura",
                "apertura",
                "fechaaperturacuenta",
            )
        )
        if not payment_status:
            pagoactual = self._pick_first(raw, "pagoactual", "historicopagos")
            cleaned_pago = str(pagoactual or "").strip().upper()
            if cleaned_pago.startswith("V"):
                payment_status = "正常"
            elif cleaned_pago:
                payment_status = f"状态{cleaned_pago}"
        account_age_months = self._months_since(open_date)
        utilization = 0.0
        if credit_limit > 0:
            utilization = max(0.0, min(100.0, (current_balance / credit_limit) * 100))
        elif current_balance > 0 and account_type.upper() in {"CC", "TC", "TDC", "CREDIT_CARD"}:
            # Credit accounts with missing line limit are treated as fully utilized for display.
            utilization = 100.0
        return {
            "institution": institution or "未知机构",
            "type": account_type or "未知类型",
            "credit_limit_mxn": int(round(credit_limit)),
            "current_balance_mxn": int(round(current_balance)),
            "monthly_payment_mxn": int(round(monthly_payment)),
            "utilization_rate": f"{int(round(utilization))}%" if credit_limit > 0 else "N/A",
            "payment_status": payment_status or ("正常" if dpd <= 0 else "逾期"),
            "account_age_months": account_age_months,
            "days_past_due": max(0, dpd),
            "open_date": open_date,
        }

    def _normalize_credit_inquiry(self, raw: dict[str, Any]) -> dict[str, Any]:
        source = self._pick_first(
            raw,
            "institution",
            "institucion",
            "grantor",
            "otorgante",
            "nombreotorgante",
            "consultas_nombreotorgante",
        )
        date_value = self._normalize_credit_date(
            self._pick_first(
                raw,
                "query_date",
                "fecha_consulta",
                "date",
                "fecha",
                "fechaconsulta",
            )
        )
        if not source and not date_value:
            return {}
        return {
            "source": source or "未知机构",
            "date": date_value,
        }

    def _build_credit_summary(self, account_details: list[dict[str, Any]]) -> dict[str, Any]:
        if not account_details:
            return {
                "total_accounts": 0,
                "active_accounts": 0,
                "closed_accounts": 0,
                "oldest_account_age_months": 0,
                "total_outstanding_debt_mxn": 0,
                "monthly_payment_estimate_mxn": 0,
                "avg_credit_utilization_pct": 0,
                "max_credit_utilization_pct": 0,
            }
        total_accounts = len(account_details)
        active_accounts = sum(1 for item in account_details if item.get("current_balance_mxn", 0) > 0)
        closed_accounts = max(0, total_accounts - active_accounts)
        oldest_age = max(int(item.get("account_age_months", 0) or 0) for item in account_details)
        total_debt = sum(int(item.get("current_balance_mxn", 0) or 0) for item in account_details)
        monthly_payment = sum(int(item.get("monthly_payment_mxn", 0) or 0) for item in account_details)
        utilization_values = [
            self._to_float(str(item.get("utilization_rate", "0")).replace("%", ""))
            for item in account_details
            if str(item.get("utilization_rate", "")).endswith("%")
        ]
        avg_util = int(round(sum(utilization_values) / len(utilization_values))) if utilization_values else 0
        max_util = int(round(max(utilization_values))) if utilization_values else 0
        return {
            "total_accounts": total_accounts,
            "active_accounts": active_accounts,
            "closed_accounts": closed_accounts,
            "oldest_account_age_months": oldest_age,
            "total_outstanding_debt_mxn": total_debt,
            "monthly_payment_estimate_mxn": monthly_payment,
            "avg_credit_utilization_pct": avg_util,
            "max_credit_utilization_pct": max_util,
        }

    def _build_credit_delinquency(self, account_details: list[dict[str, Any]]) -> dict[str, Any]:
        delinquent = [item for item in account_details if int(item.get("days_past_due", 0) or 0) > 0]
        max_dpd = max((int(item.get("days_past_due", 0) or 0) for item in delinquent), default=0)
        return {
            "total_delinquent_accounts": len(delinquent),
            "max_delinquency_days": max_dpd,
            "most_recent_delinquency": "",
            "delinquency_history": [
                {
                    "account": item.get("institution", "未知机构"),
                    "days_past_due": int(item.get("days_past_due", 0) or 0),
                    "date": item.get("open_date", ""),
                    "status": item.get("payment_status", "未知"),
                }
                for item in delinquent[:8]
            ],
        }

    def _build_credit_inquiry_summary(self, inquiries: list[dict[str, Any]]) -> dict[str, Any]:
        if not inquiries:
            return {
                "last_3_months": 0,
                "last_6_months": 0,
                "last_12_months": 0,
                "inquiry_sources": [],
            }
        today = datetime.now(tz=MEXICO_OFFSET).date()
        count_3m = 0
        count_6m = 0
        count_12m = 0
        sources: Counter[str] = Counter()
        for record in inquiries:
            source = str(record.get("source", "未知机构") or "未知机构").strip()
            if source:
                sources[source] += 1
            record_date = self._to_date(record.get("date", ""))
            if not record_date:
                continue
            months_delta = (today.year - record_date.year) * 12 + (today.month - record_date.month)
            if months_delta <= 3:
                count_3m += 1
            if months_delta <= 6:
                count_6m += 1
            if months_delta <= 12:
                count_12m += 1
        return {
            "last_3_months": count_3m,
            "last_6_months": count_6m,
            "last_12_months": count_12m,
            "inquiry_sources": [name for name, _ in sources.most_common(8)],
        }

    def _build_credit_radar_scores(
        self,
        summary: dict[str, Any],
        debt_pressure_level: str,
        credit_stability_level: str,
        borrowing_hunger_level: str,
    ) -> dict[str, int]:
        maturity = min(100, 20 + summary["oldest_account_age_months"])
        pressure_map = {"low": 25, "medium": 55, "medium_high": 75, "high": 90}
        stability_map = {"excellent": 90, "good": 75, "fair": 55, "poor": 35, "bad": 20}
        hunger_map = {"low": 25, "medium": 55, "high": 82}
        history_depth = min(100, 18 + summary["oldest_account_age_months"])
        cash_tightness = min(95, int(summary["avg_credit_utilization_pct"] * 0.9) + 12)
        return {
            "financial_maturity": maturity,
            "repayment_pressure_index": pressure_map.get(debt_pressure_level, 50),
            "credit_stability": stability_map.get(credit_stability_level, 50),
            "borrowing_urgency": hunger_map.get(borrowing_hunger_level, 50),
            "credit_history_depth": history_depth,
            "cash_tightness": max(15, cash_tightness),
        }

    def _build_repayment_timeline(
        self,
        account_details: list[dict[str, Any]],
        delinquency: dict[str, Any],
    ) -> list[int]:
        base = 78
        if delinquency.get("max_delinquency_days", 0) >= 30:
            base -= 15
        if delinquency.get("total_delinquent_accounts", 0) >= 2:
            base -= 8
        avg_util = 0
        util_values = [
            self._to_float(str(item.get("utilization_rate", "0")).replace("%", ""))
            for item in account_details
            if str(item.get("utilization_rate", "")).endswith("%")
        ]
        if util_values:
            avg_util = sum(util_values) / len(util_values)
        if avg_util >= 75:
            base -= 12
        elif avg_util >= 55:
            base -= 6
        values = []
        for idx in range(12):
            wave = ((idx % 5) - 2) * 3
            values.append(max(35, min(96, int(base + wave))))
        return values

    def _build_repayment_amount_timeline(
        self,
        credit_records: list[dict[str, Any]],
        account_details: list[dict[str, Any]],
    ) -> dict[str, list[Any]]:
        """Build last-12-month repayment amount timeline (MXN) with notes."""
        today = datetime.now(tz=MEXICO_OFFSET).date()
        months: list[tuple[int, int]] = []
        anchor = today.replace(day=1)
        for offset in range(11, -1, -1):
            month_date = self._shift_month(anchor, -offset)
            months.append((month_date.year, month_date.month))

        amount_map: dict[tuple[int, int], int] = {item: 0 for item in months}
        note_map: dict[tuple[int, int], str] = {item: "该月未识别到明确还款记录" for item in months}

        for record in credit_records:
            pay_amount = self._to_int(
                self._pick_first(record, "montoultimopago", "montopagar", "payment", "pago")
            )
            date_text = self._pick_first(
                record,
                "fechaultimopago",
                "fechaactualizacion",
                "fechareporte",
                "fechaaperturacuenta",
            )
            pay_date = self._to_date(date_text)
            if not pay_date:
                continue
            key = (pay_date.year, pay_date.month)
            if key not in amount_map:
                continue
            amount_map[key] += max(0, pay_amount)
            institution = self._pick_first(record, "credito_nombreotorgante", "nombreotorgante", "institution")
            note_map[key] = (
                f"{pay_date.strftime('%Y-%m-%d')} 识别到 {institution or '账户'} 还款/应还金额约 {max(0, pay_amount)} MXN。"
            )

        if sum(amount_map.values()) == 0:
            fallback_monthly = sum(
                int(item.get("monthly_payment_mxn", 0) or 0) for item in account_details
            )
            if fallback_monthly > 0:
                latest_key = months[-1]
                amount_map[latest_key] = fallback_monthly
                note_map[latest_key] = (
                    f"未识别到明确月度还款流水，使用账户月还款估算值 {fallback_monthly} MXN 作为最新月参考。"
                )

        amounts = [amount_map[item] for item in months]
        notes = [note_map[item] for item in months]
        return {"amounts": amounts, "notes": notes}

    def _shift_month(self, date_value, delta_months: int):
        """Shift date by month count and return first day of target month."""
        month_index = (date_value.month - 1) + delta_months
        year = date_value.year + month_index // 12
        month = month_index % 12 + 1
        return date_value.replace(year=year, month=month, day=1)

    def _derive_repayment_status(self, max_dpd: int, total_delinquent: int) -> str:
        if max_dpd >= 60 or total_delinquent >= 2:
            return "watchlist"
        if max_dpd >= 30 or total_delinquent == 1:
            return "normal"
        return "stable"

    def _derive_debt_pressure_level(self, total_debt: int, monthly_payment: int, avg_utilization: int) -> str:
        score = 0
        if total_debt >= 50000:
            score += 2
        elif total_debt >= 25000:
            score += 1
        if monthly_payment >= 6000:
            score += 2
        elif monthly_payment >= 3000:
            score += 1
        if avg_utilization >= 80:
            score += 2
        elif avg_utilization >= 60:
            score += 1
        if score >= 5:
            return "high"
        if score >= 3:
            return "medium_high"
        if score >= 1:
            return "medium"
        return "low"

    def _derive_credit_stability_level(self, max_dpd: int, total_delinquent: int) -> str:
        if max_dpd >= 90:
            return "bad"
        if max_dpd >= 60:
            return "poor"
        if max_dpd >= 30:
            return "fair"
        if total_delinquent >= 1:
            return "good"
        return "excellent"

    def _derive_borrowing_hunger_level(self, inquiries_3m: int, inquiries_6m: int) -> str:
        if inquiries_3m >= 3 or inquiries_6m >= 5:
            return "high"
        if inquiries_3m >= 1 or inquiries_6m >= 3:
            return "medium"
        return "low"

    def _derive_credit_risk_level(
        self,
        debt_pressure_level: str,
        credit_stability_level: str,
        borrowing_hunger_level: str,
    ) -> str:
        if debt_pressure_level in {"high", "medium_high"} and credit_stability_level in {"bad", "poor"}:
            return "high"
        if borrowing_hunger_level == "high" and credit_stability_level in {"fair", "poor", "bad"}:
            return "high"
        if debt_pressure_level in {"medium_high", "medium"} or borrowing_hunger_level == "high":
            return "medium"
        return "low"

    def _build_credit_name(self, row: dict[str, Any]) -> str:
        full_name = " ".join(
            [
                str(row.get("nombres", "") or "").strip(),
                str(row.get("apellidopaterno", "") or "").strip(),
                str(row.get("apellidomaterno", "") or "").strip(),
            ]
        ).strip()
        return full_name or "未知用户"

    def _estimate_age(self, birth_raw: Any) -> int:
        birth = self._to_date(birth_raw)
        if not birth:
            return 0
        today = datetime.now(tz=MEXICO_OFFSET).date()
        years = today.year - birth.year
        if (today.month, today.day) < (birth.month, birth.day):
            years -= 1
        return max(0, years)

    def _split_score_reasons(self, reasons_raw: Any) -> list[str]:
        text = str(reasons_raw or "").strip()
        if not text:
            return []
        normalized = text.replace("|", ",").replace(";", ",")
        return [item.strip() for item in normalized.split(",") if item.strip()]

    def _score_to_band(self, score_value: int) -> str:
        if score_value <= 0:
            return "unknown"
        if score_value >= 700:
            return "A"
        if score_value >= 580:
            return "B"
        if score_value >= 460:
            return "C"
        return "D"

    def _normalize_credit_date(self, raw: Any) -> str:
        text = str(raw or "").strip()
        if not text:
            return ""
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%Y%m%d", "%d-%m-%Y"):
            try:
                return datetime.strptime(text[:10], fmt).strftime("%Y-%m-%d")
            except Exception:  # pylint: disable=broad-except
                continue
        timestamp_value = self._to_float(text)
        if timestamp_value > 1_000_000_000:
            if timestamp_value > 10_000_000_000:
                timestamp_value = timestamp_value / 1000
            try:
                return datetime.fromtimestamp(timestamp_value, tz=timezone.utc).strftime("%Y-%m-%d")
            except Exception:  # pylint: disable=broad-except
                return ""
        return text[:10]

    def _to_date(self, raw: Any):
        normalized = self._normalize_credit_date(raw)
        if not normalized:
            return None
        try:
            return datetime.strptime(normalized, "%Y-%m-%d").date()
        except Exception:  # pylint: disable=broad-except
            return None

    def _months_since(self, normalized_date: str) -> int:
        date_value = self._to_date(normalized_date)
        if not date_value:
            return 0
        today = datetime.now(tz=MEXICO_OFFSET).date()
        return max(0, (today.year - date_value.year) * 12 + (today.month - date_value.month))

    def _pick_first(self, source: dict[str, Any], *keys: str) -> str:
        for key in keys:
            value = str(source.get(key, "") or "").strip()
            if value:
                return value
        return ""

    def _to_int(self, value: Any) -> int:
        try:
            return int(float(str(value or 0).replace(",", "").strip()))
        except Exception:  # pylint: disable=broad-except
            return 0

    def _to_float(self, value: Any) -> float:
        try:
            return float(str(value or 0).replace(",", "").strip())
        except Exception:  # pylint: disable=broad-except
            return 0.0

    def _estimate_active_days(self, rows: list[dict[str, Any]]) -> int:
        days: set[str] = set()
        for row in rows:
            for key in ("last_update_time", "first_install_time"):
                date_value = self._event_local_date(row.get(key, ""))
                if date_value:
                    days.add(date_value)
        if days:
            return max(1, min(30, len(days)))
        return max(1, min(30, len(rows)))

    def _event_local_date(self, raw_timestamp: Any) -> str:
        try:
            raw = str(raw_timestamp or "").strip()
            if not raw:
                return ""
            milliseconds = int(float(raw))
            event_time = datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc).astimezone(
                MEXICO_OFFSET
            )
            return event_time.strftime("%Y-%m-%d")
        except Exception:  # pylint: disable=broad-except
            return ""

    def _event_local_datetime(self, raw_timestamp: Any) -> datetime | None:
        try:
            raw = str(raw_timestamp or "").strip()
            if not raw:
                return None
            milliseconds = int(float(raw))
            return datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc).astimezone(
                MEXICO_OFFSET
            )
        except Exception:  # pylint: disable=broad-except
            return None

    def _build_install_time_distribution(
        self,
        install_events: list[dict[str, Any]],
        observed_datetimes: list[datetime],
    ) -> dict[str, int]:
        distribution = {
            "<=7d": 0,
            "8-30d": 0,
            "31-90d": 0,
            "91-365d": 0,
            ">365d": 0,
            "unknown": 0,
        }
        if not install_events:
            return distribution

        reference_time = max(observed_datetimes) if observed_datetimes else datetime.now(tz=MEXICO_OFFSET)
        for event in install_events:
            install_dt = event.get("install_dt")
            effective_dt = event.get("effective_dt")
            target_dt = install_dt or effective_dt
            if not isinstance(target_dt, datetime):
                distribution["unknown"] += 1
                continue
            age_days = max(0, int((reference_time - target_dt).total_seconds() // 86400))
            if age_days <= 7:
                distribution["<=7d"] += 1
            elif age_days <= 30:
                distribution["8-30d"] += 1
            elif age_days <= 90:
                distribution["31-90d"] += 1
            elif age_days <= 365:
                distribution["91-365d"] += 1
            else:
                distribution[">365d"] += 1
        return distribution

    def _find_latest_install_event(self, install_events: list[dict[str, Any]]) -> dict[str, str]:
        latest_event: dict[str, Any] | None = None
        for event in install_events:
            target_dt = event.get("install_dt") or event.get("effective_dt")
            if not isinstance(target_dt, datetime):
                continue
            if latest_event is None:
                latest_event = {**event, "target_dt": target_dt}
                continue
            if target_dt > latest_event.get("target_dt"):
                latest_event = {**event, "target_dt": target_dt}
        if not latest_event:
            return {"app_name": "", "date": ""}
        return {
            "app_name": str(latest_event.get("app_name", "") or ""),
            "date": latest_event["target_dt"].strftime("%Y-%m-%d"),
        }

    def _load_csv_by_uid(self, file_path: Path) -> dict[str, dict[str, Any]]:
        records: dict[str, dict[str, Any]] = {}
        if not file_path.exists():
            logger.warning("CSV file not found: %s", file_path)
            return records

        try:
            with file_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
                reader = csv.DictReader(csv_file)
                for row in reader:
                    normalized_row = self._normalize_csv_row(row)
                    uid = str(normalized_row.get("uid", "")).strip()
                    if uid:
                        records[uid] = normalized_row
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Failed to load CSV %s: %s", file_path, exc)
        return records

    def _load_json_by_uid(self, file_path: Path) -> dict[str, dict[str, Any]]:
        if not file_path.exists():
            logger.warning("JSON file not found: %s", file_path)
            return {}

        records: dict[str, dict[str, Any]] = {}
        try:
            with file_path.open("r", encoding="utf-8") as json_file:
                raw_records = json.load(json_file)
            for record in raw_records:
                uid = str(record.get("uid", "")).strip()
                if uid:
                    records[uid] = record
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Failed to load JSON %s: %s", file_path, exc)

        return records

    def _normalize_csv_row(self, row: dict[str, str]) -> dict[str, Any]:
        normalized_row: dict[str, Any] = {}
        for key, value in row.items():
            if value is None:
                normalized_row[key] = None
                continue
            stripped_value = value.strip()
            if key == "installed_apps":
                normalized_row[key] = [
                    app_name.strip() for app_name in stripped_value.split("|") if app_name.strip()
                ]
            elif stripped_value.isdigit():
                normalized_row[key] = int(stripped_value)
            else:
                normalized_row[key] = stripped_value
        return normalized_row

    def _get_record_or_empty(
        self,
        records_by_uid: dict[str, dict[str, Any]],
        uid: str,
    ) -> dict[str, Any]:
        return records_by_uid.get(uid, {})

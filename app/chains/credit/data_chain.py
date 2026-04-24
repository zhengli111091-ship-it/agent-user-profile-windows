"""Credit data normalization and fallback profile helpers."""

from __future__ import annotations

from typing import Any


class CreditDataChain:
    """Prepare cleaned credit data and deterministic fallback outputs."""

    def clean_credit_data(self, uid: str, credit_data: dict[str, Any]) -> dict[str, Any]:
        """Normalize repository output into a stable structure for downstream chains."""
        summary = self._obj(credit_data.get("summary"))
        delinquency = self._obj(credit_data.get("delinquency"))
        inquiries = self._obj(credit_data.get("inquiries"))
        radar_scores = self._obj(credit_data.get("radar_scores"))
        profile_header = self._obj(credit_data.get("profile_header"))
        account_details = self._arr(credit_data.get("account_details"))
        repayment_timeline = self._arr(credit_data.get("repayment_timeline"))
        repayment_amount_timeline = self._arr(credit_data.get("repayment_amount_timeline"))
        repayment_amount_notes = self._arr(credit_data.get("repayment_amount_notes"))

        return {
            "uid": uid,
            "credit_report_date": self._str(credit_data.get("credit_report_date"), "未知"),
            "profile_header": {
                "uid": uid,
                "name": self._str(profile_header.get("name"), "未知用户"),
                "age": self._num(profile_header.get("age"), 0),
                "city": self._str(profile_header.get("city"), "未知"),
                "occupation": self._str(profile_header.get("occupation"), "未知"),
            },
            "summary": {
                "total_accounts": self._num(summary.get("total_accounts"), 0),
                "active_accounts": self._num(summary.get("active_accounts"), 0),
                "closed_accounts": self._num(summary.get("closed_accounts"), 0),
                "oldest_account_age_months": self._num(summary.get("oldest_account_age_months"), 0),
                "total_outstanding_debt_mxn": self._num(summary.get("total_outstanding_debt_mxn"), 0),
                "monthly_payment_estimate_mxn": self._num(summary.get("monthly_payment_estimate_mxn"), 0),
                "avg_credit_utilization_pct": self._num(summary.get("avg_credit_utilization_pct"), 0),
                "max_credit_utilization_pct": self._num(summary.get("max_credit_utilization_pct"), 0),
            },
            "delinquency": {
                "total_delinquent_accounts": self._num(delinquency.get("total_delinquent_accounts"), 0),
                "max_delinquency_days": self._num(delinquency.get("max_delinquency_days"), 0),
                "most_recent_delinquency": self._str(delinquency.get("most_recent_delinquency"), ""),
                "delinquency_history": self._arr(delinquency.get("delinquency_history")),
            },
            "inquiries": {
                "last_3_months": self._num(inquiries.get("last_3_months"), 0),
                "last_6_months": self._num(inquiries.get("last_6_months"), 0),
                "last_12_months": self._num(inquiries.get("last_12_months"), 0),
                "inquiry_sources": self._arr(inquiries.get("inquiry_sources")),
            },
            "account_details": account_details[:12],
            "repayment_timeline": [self._num(value, 0) for value in repayment_timeline][:12],
            "repayment_amount_timeline": [self._num(value, 0) for value in repayment_amount_timeline][:12],
            "repayment_amount_notes": [self._str(value, "") for value in repayment_amount_notes][:12],
            "radar_scores": {
                "financial_maturity": self._num(radar_scores.get("financial_maturity"), 0),
                "repayment_pressure_index": self._num(radar_scores.get("repayment_pressure_index"), 0),
                "credit_stability": self._num(radar_scores.get("credit_stability"), 0),
                "borrowing_urgency": self._num(radar_scores.get("borrowing_urgency"), 0),
                "credit_history_depth": self._num(radar_scores.get("credit_history_depth"), 0),
                "cash_tightness": self._num(radar_scores.get("cash_tightness"), 0),
            },
            "credit_score_band": self._str(credit_data.get("credit_score_band"), "unknown"),
            "score_model": self._str(credit_data.get("score_model"), "FICO"),
            "score_value": self._num(credit_data.get("score_value"), 0),
            "score_reasons": self._arr(credit_data.get("score_reasons")),
            "risk_level": self._str(credit_data.get("risk_level"), "unknown"),
            "debt_pressure_level": self._str(credit_data.get("debt_pressure_level"), "medium"),
            "credit_stability_level": self._str(credit_data.get("credit_stability_level"), "fair"),
            "borrowing_hunger_level": self._str(credit_data.get("borrowing_hunger_level"), "low"),
            "repayment_status": self._str(credit_data.get("repayment_status"), "normal"),
        }

    def build_prompt_input(self, uid: str, credit_data: dict[str, Any]) -> dict[str, Any]:
        """Build payload passed into the credit prompt template."""
        return {
            "user_id": uid,
            "credit_report_summary": {
                "user_id": uid,
                "credit_report_date": credit_data["credit_report_date"],
                "summary": credit_data["summary"],
                "delinquency": credit_data["delinquency"],
                "inquiries": credit_data["inquiries"],
                "account_details": credit_data["account_details"],
                "score_model": credit_data["score_model"],
                "score_value": credit_data["score_value"],
                "score_reasons": credit_data["score_reasons"],
            },
        }

    def build_fallback_llm_profile(self, uid: str, prompt_input: dict[str, Any]) -> dict[str, Any]:
        """Generate deterministic fallback output when LLM is unavailable."""
        data = self._obj(prompt_input.get("credit_report_summary"))
        summary = self._obj(data.get("summary"))
        delinquency = self._obj(data.get("delinquency"))
        inquiries = self._obj(data.get("inquiries"))

        has_bank_credit_card = any(
            "bank" in str(item.get("institution", "")).lower() or "bbva" in str(item.get("institution", "")).lower()
            for item in self._arr(data.get("account_details"))
            if isinstance(item, dict)
        )
        years = round(self._num(summary.get("oldest_account_age_months"), 0) / 12, 1)
        maturity = "成熟" if years >= 3 and has_bank_credit_card else "成长中" if years >= 1 else "薄信用"
        debt_level = self._to_cn_level(self._str(data.get("debt_pressure_level"), "medium"))
        stability_level = self._to_cn_stability(self._str(data.get("credit_stability_level"), "fair"))
        urgency_level = self._to_cn_level(self._str(data.get("borrowing_hunger_level"), "low"))

        risk_flags = []
        if self._num(inquiries.get("last_3_months"), 0) >= 3:
            risk_flags.append(f"近3个月查询次数偏高({self._num(inquiries.get('last_3_months'), 0)}次)")
        if self._num(summary.get("max_credit_utilization_pct"), 0) >= 80:
            risk_flags.append(f"信用卡使用率偏高({self._num(summary.get('max_credit_utilization_pct'), 0)}%)")
        if self._num(delinquency.get("max_delinquency_days"), 0) >= 30:
            risk_flags.append(f"出现逾期记录(最大{self._num(delinquency.get('max_delinquency_days'), 0)}天)")
        if not risk_flags:
            risk_flags.append("当前未发现显著高危征信信号")

        return {
            "user_id": uid,
            "financial_maturity": {
                "level": maturity,
                "credit_history_years": years,
                "has_bank_credit_card": has_bank_credit_card,
                "reasoning": f"最老账户约{years}年，银行信用卡覆盖={has_bank_credit_card}",
            },
            "debt_pressure": {
                "level": debt_level,
                "total_debt_mxn": self._num(summary.get("total_outstanding_debt_mxn"), 0),
                "monthly_payment_mxn": self._num(summary.get("monthly_payment_estimate_mxn"), 0),
                "avg_credit_utilization": f"{self._num(summary.get('avg_credit_utilization_pct'), 0)}%",
                "reasoning": "基于总负债、月还款估算和信用卡利用率进行规则推断。",
            },
            "credit_stability": {
                "level": stability_level,
                "total_delinquencies": self._num(delinquency.get("total_delinquent_accounts"), 0),
                "max_dpd": self._num(delinquency.get("max_delinquency_days"), 0),
                "months_since_last_delinquency": 0,
                "reasoning": "基于逾期账户数量与最大逾期天数进行稳定性评估。",
            },
            "borrowing_urgency": {
                "level": urgency_level,
                "inquiries_3m": self._num(inquiries.get("last_3_months"), 0),
                "inquiries_6m": self._num(inquiries.get("last_6_months"), 0),
                "inquiry_sources_type": "来源混合",
                "reasoning": "基于近3/6个月查询次数评估借贷饥渴度。",
            },
            "credit_summary": "征信画像已按结构化数据完成回退分析，可用于前端实时渲染。",
            "confidence": "中",
            "risk_flags": risk_flags,
        }

    def normalize_llm_profile(self, uid: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Normalize raw LLM JSON into stable schema."""
        profile = dict(payload or {})
        profile["user_id"] = self._str(profile.get("user_id"), uid)
        profile["financial_maturity"] = self._obj(profile.get("financial_maturity"))
        profile["debt_pressure"] = self._obj(profile.get("debt_pressure"))
        profile["credit_stability"] = self._obj(profile.get("credit_stability"))
        profile["borrowing_urgency"] = self._obj(profile.get("borrowing_urgency"))
        profile["credit_summary"] = self._str(profile.get("credit_summary"), "暂无征信总结。")
        profile["confidence"] = self._str(profile.get("confidence"), "低")
        profile["risk_flags"] = [str(item).strip() for item in self._arr(profile.get("risk_flags")) if str(item).strip()]
        if not profile["risk_flags"]:
            profile["risk_flags"] = ["暂无可识别风险信号"]
        return profile

    def build_tags(self, llm_profile: dict[str, Any], credit_data: dict[str, Any]) -> list[str]:
        """Build frontend tags from llm output and credit metrics."""
        maturity = self._str(self._obj(llm_profile.get("financial_maturity")).get("level"), "未知")
        pressure = self._str(self._obj(llm_profile.get("debt_pressure")).get("level"), "未知")
        stability = self._str(self._obj(llm_profile.get("credit_stability")).get("level"), "未知")
        urgency = self._str(self._obj(llm_profile.get("borrowing_urgency")).get("level"), "未知")
        tags = [
            f"金融成熟度-{maturity}",
            f"负债压力-{pressure}",
            f"信用稳定性-{stability}",
            f"借贷饥渴度-{urgency}",
            f"评分段-{self._str(credit_data.get('credit_score_band'), '未知')}",
        ]
        tags.extend(self._arr(llm_profile.get("risk_flags"))[:4])
        return sorted(set(str(tag).strip() for tag in tags if str(tag).strip()))

    def ensure_long_credit_summary(
        self,
        summary: str,
        llm_profile: dict[str, Any],
        credit_data: dict[str, Any],
    ) -> str:
        """Guarantee the LLM summary block has enough detail for the report card."""
        base = self._str(summary, "")
        if len(base) >= 200:
            return base

        debt = self._num(credit_data.get("summary", {}).get("total_outstanding_debt_mxn"), 0)
        pay = self._num(credit_data.get("summary", {}).get("monthly_payment_estimate_mxn"), 0)
        inquiries_3m = self._num(credit_data.get("inquiries", {}).get("last_3_months"), 0)
        inquiries_6m = self._num(credit_data.get("inquiries", {}).get("last_6_months"), 0)
        maturity = self._str(self._obj(llm_profile.get("financial_maturity")).get("level"), "未知")
        pressure = self._str(self._obj(llm_profile.get("debt_pressure")).get("level"), "未知")
        stability = self._str(self._obj(llm_profile.get("credit_stability")).get("level"), "未知")
        urgency = self._str(self._obj(llm_profile.get("borrowing_urgency")).get("level"), "未知")
        risk_flags = self._arr(llm_profile.get("risk_flags"))
        flags_text = "；".join([self._str(flag, "") for flag in risk_flags[:4] if self._str(flag, "")]) or "暂无显著风险旗标。"

        filler = (
            "该用户征信画像基于结构化清洗后的 Buró 数据生成。综合账户结构、历史逾期、近3/6/12个月查询热度、"
            "负债规模与月还款估算后，可以判断用户当前信用并非空白，但存在阶段性资金压力信号。"
            f"当前评估显示金融成熟度为{maturity}，负债压力为{pressure}，信用稳定性为{stability}，借贷饥渴度为{urgency}。"
            f"其中总负债约 {debt} MXN，月还款估算约 {pay} MXN，近3个月查询 {inquiries_3m} 次、近6个月查询 {inquiries_6m} 次。"
            "这意味着用户既有一定履约基础，也可能在短期资金周转上依赖外部信贷。经营层建议在控制额度与期限风险的前提下，"
            "采用分层授信和动态监控策略，对高频查询、利用率过高、近期逾期相关信号设置预警阈值，避免多头借贷进一步放大。"
            f"重点风险提示包括：{flags_text}"
        )
        merged = base.strip()
        if merged:
            merged = f"{merged}\n\n{filler}"
        else:
            merged = filler
        return merged

    def _to_cn_level(self, level: str) -> str:
        mapping = {
            "low": "低",
            "medium_low": "中低",
            "medium": "中",
            "medium_high": "中高",
            "high": "高",
        }
        return mapping.get(str(level or "").strip().lower(), level or "未知")

    def _to_cn_stability(self, level: str) -> str:
        mapping = {
            "excellent": "优秀",
            "good": "良好",
            "fair": "一般",
            "poor": "较差",
            "bad": "差",
            "low": "较差",
            "medium": "一般",
            "high": "良好",
        }
        return mapping.get(str(level or "").strip().lower(), level or "一般")

    def _obj(self, value: Any) -> dict[str, Any]:
        return value if isinstance(value, dict) else {}

    def _arr(self, value: Any) -> list[Any]:
        return value if isinstance(value, list) else []

    def _str(self, value: Any, default: str = "") -> str:
        text = str(value or "").strip()
        return text if text else default

    def _num(self, value: Any, default: int = 0) -> int:
        try:
            return int(float(value))
        except Exception:  # pylint: disable=broad-except
            return default

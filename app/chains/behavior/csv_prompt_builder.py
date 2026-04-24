"""Build behavior-chain prompt inputs from raw tracking CSV."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


def _clean_extend(row: pd.Series) -> str:
    try:
        raw_extend = row.get("extend", "")
        if pd.isna(raw_extend):
            return ""
        data = json.loads(raw_extend)
        if isinstance(data, dict) and "resourceList" in data:
            del data["resourceList"]
        return json.dumps(data, ensure_ascii=False)
    except Exception:
        return str(row.get("extend", ""))


def detect_uid(csv_file_path: Path, df: pd.DataFrame) -> str:
    """Resolve uid from file content first, filename second."""
    if "uid" in df.columns:
        uid_series = df["uid"].dropna().astype(str).map(str.strip)
        uid_series = uid_series[uid_series != ""]
        if not uid_series.empty:
            return uid_series.iloc[0]
    return csv_file_path.stem


def build_prompt_inputs(uid: str, df: pd.DataFrame) -> str | None:
    """Normalize tracking dataframe into line-based behavior timeline text."""
    required_columns = ["timestamp_", "scenetype", "eventname", "ip", "extend"]
    working_df = df.copy()
    for column in required_columns:
        if column not in working_df.columns:
            working_df[column] = ""

    working_df["timestamp_"] = pd.to_numeric(working_df["timestamp_"], errors="coerce")
    #working_df = working_df.dropna(subset=["timestamp_"]).sort_values("timestamp_")
    # 加入 eventname 作为第二排序键，保证时间戳相同时，前后顺序永远一致
    working_df = working_df.dropna(subset=["timestamp_"]).sort_values(["timestamp_", "eventname"])
    if working_df.empty:
        return None

    working_df["extend"] = working_df.apply(_clean_extend, axis=1)
    working_df["delta_ms"] = working_df["timestamp_"].diff().fillna(0).astype(int)
    working_df["mexico_time"] = (
        pd.to_datetime(working_df["timestamp_"], unit="ms", utc=True)
        .dt.tz_convert("America/Mexico_City")
        .dt.strftime("%m-%d %H:%M:%S")
    )

    lines = working_df.apply(
        lambda row: (
            f"[{row['mexico_time']}] [+{row['delta_ms']}ms] [{row['scenetype']}] "
            f"{row['eventname']} | IP:{row['ip']} | {row['extend']}"
        ),
        axis=1,
    )
    return f"========== 用户 UID: {uid} 行为日志 ==========\n" + "\n".join(lines)


def build_prompt_from_csv(csv_file_path: Path) -> tuple[str, pd.DataFrame, str | None]:
    """Load csv and return uid + dataframe + prompt text."""
    df = pd.read_csv(csv_file_path, low_memory=False)
    uid = detect_uid(csv_file_path, df)
    prompt_text = build_prompt_inputs(uid, df)
    return uid, df, prompt_text


def extract_global_info_from_df(uid: str, df: pd.DataFrame) -> dict[str, str]:
    """Extract key profile fields for the behavior dashboard header."""

    def first_non_empty(column: str, default: str = "未知") -> str:
        if column not in df.columns:
            return default
        series = df[column].dropna().astype(str).map(str.strip)
        series = series[series != ""]
        return series.iloc[0] if not series.empty else default

    return {
        "UID": str(uid or "未知"),
        "手机机型": first_non_empty("clientmodel"),
        "系统版本": first_non_empty("clientosversion"),
        "网络IP": first_non_empty("ip"),
    }


def build_prompt_from_behavior_record(uid: str, behavior_data: dict[str, Any]) -> str:
    """Fallback prompt text when raw tracking csv is missing."""
    return (
        f"========== 用户 UID: {uid} 行为摘要 =========="
        f"\nlogin_days_30d={behavior_data.get('login_days_30d', 0)}"
        f"\navg_session_minutes={behavior_data.get('avg_session_minutes', 0)}"
        f"\nengagement_score={behavior_data.get('engagement_score', 0)}"
        f"\nengagement_level={behavior_data.get('engagement_level', 'unknown')}"
    )

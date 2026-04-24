"""Parse ascii timeline text into structured sections for frontend rendering."""

from __future__ import annotations

import re
from typing import Any


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def _infer_stage_title(action_text: str, fallback_title: str) -> str:
    action = _normalize_text(action_text)
    if not action:
        return fallback_title

    plain = re.sub(r"[^\w\u4e00-\u9fff:/#\-\.\s>]+", "", action).strip()
    if ":" in plain:
        plain = plain.split(":", 1)[0].strip()
    if "->" in plain:
        plain = plain.split("->", 1)[0].strip()
    if not plain:
        plain = fallback_title
    if len(plain) > 42:
        plain = f"{plain[:39]}..."
    return plain


def _is_warning_event(time_text: str, action_text: str, note_text: str) -> bool:
    text = f"{time_text} {action_text} {note_text}".lower()
    warning_keywords = [
        "error",
        "fail",
        "reject",
        "refuse",
        "risk",
        "异常",
        "失败",
        "拒绝",
        "阻断",
        "卡点",
        "预警",
    ]
    return any(keyword in text for keyword in warning_keywords)


def parse_ascii_timeline_to_structured(ascii_text: str) -> dict[str, Any]:
    """Convert timeline text into sections + insights payload."""
    text = (ascii_text or "").strip()
    lines = text.splitlines()

    rows: list[dict[str, str]] = []
    insights: list[str] = []
    in_insights = False

    for raw_line in lines:
        line = raw_line.rstrip("\n")
        stripped = line.strip()
        if not stripped:
            continue

        if "user journey insights" in stripped.lower():
            in_insights = True
            continue

        if in_insights:
            bullet_match = re.match(r"^(\d+[\.)]|[-*•])\s*(.*)$", stripped)
            if bullet_match:
                insight = bullet_match.group(2).strip()
                if insight:
                    insights.append(insight)
            elif insights and not re.match(r"^[\|\+\-=:_]+$", stripped):
                insights[-1] = f"{insights[-1]} {stripped}".strip()
            continue

        row_match = re.match(r"^\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|$", line)
        if not row_match:
            continue

        time_cell, action_cell, note_cell = [_normalize_text(cell) for cell in row_match.groups()]
        if not any([time_cell, action_cell, note_cell]):
            continue
        if "时间节点" in time_cell and "用户动作" in action_cell:
            continue

        if re.fullmatch(r"[Vv]", time_cell) and not action_cell and not note_cell:
            rows.append({"kind": "connector", "time": time_cell, "action": "", "note": ""})
            continue

        is_duration = ("耗时" in time_cell) or ("长达" in time_cell)
        rows.append(
            {
                "kind": "duration" if is_duration else "event",
                "time": time_cell,
                "action": action_cell,
                "note": note_cell,
            }
        )

    sections: list[dict[str, Any]] = []
    section_index = 1
    current_section: dict[str, Any] = {
        "id": f"section-{section_index}",
        "title": "初始化阶段",
        "duration_hint": "",
        "events": [],
    }

    def commit_section() -> None:
        if current_section["events"]:
            sections.append(dict(current_section))

    for row in rows:
        kind = row.get("kind", "event")
        if kind == "connector":
            continue

        if kind == "duration":
            commit_section()
            section_index += 1
            current_section = {
                "id": f"section-{section_index}",
                "title": _infer_stage_title(row.get("action", ""), row.get("time", f"阶段 {section_index}")),
                "duration_hint": row.get("time", ""),
                "events": [],
            }
            continue

        event = {
            "time": row.get("time") or "未标注时间",
            "action": row.get("action") or "未标注动作",
            "note": row.get("note", ""),
            "kind": kind,
            "is_warning": _is_warning_event(
                row.get("time", ""),
                row.get("action", ""),
                row.get("note", ""),
            ),
        }
        current_section["events"].append(event)

    commit_section()

    if not sections:
        sections = [
            {
                "id": "section-1",
                "title": "全链路轨迹",
                "duration_hint": "",
                "events": [
                    {
                        "time": "原始输出",
                        "action": "未能解析为结构化时间轴",
                        "note": text[:500],
                        "kind": "event",
                        "is_warning": True,
                    }
                ],
            }
        ]

    return {
        "sections": sections,
        "insights": insights,
    }

"""Render markdown reports from structured results."""

from __future__ import annotations

from typing import Any


def render_agent_report(
    agent_title: str,
    uid: str,
    summary: str,
    structured_result: dict[str, Any],
) -> str:
    """Render a compact markdown report for one skill output."""
    status = structured_result.get("status", "ok")
    tags = structured_result.get("tags", [])
    tags_text = ", ".join(str(tag) for tag in tags) if tags else "-"

    return (
        f"## {agent_title}\n\n"
        f"- UID: `{uid}`\n"
        f"- Status: `{status}`\n"
        f"- Summary: {summary}\n"
        f"- Tags: {tags_text}\n"
    )


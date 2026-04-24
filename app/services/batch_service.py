"""Batch analysis service shared by analyze and analyze-file APIs."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from app.schemas.final_response import AnalyzeResponse
from app.schemas.request import AnalyzeRequest
from app.services.orchestrator import AnalysisOrchestrator


class BatchAnalysisService:
    """Provide one place for single/batch uid orchestration."""

    def __init__(self, orchestrator: AnalysisOrchestrator) -> None:
        self.orchestrator = orchestrator

    def analyze_request(self, request: AnalyzeRequest) -> AnalyzeResponse:
        """Analyze request object with uid/uids."""
        return self.orchestrator.analyze(request.get_uid_list())

    def analyze_uids(self, uids: list[str]) -> AnalyzeResponse:
        """Analyze a normalized uid list."""
        return self.orchestrator.analyze(uids)

    def analyze_uid_stream(self, uid: str) -> Generator[dict[str, Any], None, None]:
        """Analyze a single uid in streaming mode."""
        return self.orchestrator.analyze_stream(uid)

    def analyze_uid_module(self, uid: str, module: str) -> dict[str, Any]:
        """Analyze one module for one uid and always return status payload."""
        return self.orchestrator.analyze_module(uid=uid, module=module)

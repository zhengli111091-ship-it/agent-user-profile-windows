"""API routes for user profile analysis."""

from __future__ import annotations

import json

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.schemas.request import AnalyzeRequest
from app.schemas.response import AnalyzeResponse
from app.services.batch_service import BatchAnalysisService
from app.services.orchestrator import AnalysisOrchestrator
from app.scripts.file_parser import parse_uid_file


router = APIRouter()
orchestrator = AnalysisOrchestrator()
batch_service = BatchAnalysisService(orchestrator)


@router.post("/analyze", response_model=AnalyzeResponse, summary="Analyze one or more users")
def analyze_users(request: AnalyzeRequest) -> AnalyzeResponse:
    """Run the orchestrator and return analysis based on local sample data."""
    return batch_service.analyze_request(request)


@router.post(
    "/analyze-file",
    response_model=AnalyzeResponse,
    summary="Analyze users from an uploaded txt or csv file",
)
async def analyze_users_from_file(file: UploadFile = File(...)) -> AnalyzeResponse:
    """Parse uid values from an uploaded file and reuse the existing orchestrator."""
    raw_bytes = await file.read()
    try:
        normalized_uids = parse_uid_file(file.filename or "", raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return batch_service.analyze_uids(normalized_uids)


@router.get("/analyze-stream", summary="Stream analysis events for one uid")
def analyze_stream(uid: str = Query(..., description="Single uid for streaming analysis")) -> StreamingResponse:
    """Emit SSE events by stage so frontend can render progressively."""

    def event_stream():
        for event in batch_service.analyze_uid_stream(uid.strip()):
            payload = json.dumps(event, ensure_ascii=False)
            yield f"data: {payload}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.get("/analyze-module", summary="Analyze one module for one uid")
def analyze_module(
    uid: str = Query(..., description="Single uid"),
    module: str = Query(..., description="One of: app, behavior, credit, comprehensive"),
) -> dict:
    """Run one page module only, return status=ok/error instead of raising module-wide 500."""
    payload = batch_service.analyze_uid_module(uid.strip(), module.strip().lower())
    if payload.get("status") == "error":
        error = payload.get("error", {}) if isinstance(payload.get("error"), dict) else {}
        if str(error.get("code", "")).strip().lower() == "rate_limited_429":
            raise HTTPException(status_code=429, detail=error)
    return payload

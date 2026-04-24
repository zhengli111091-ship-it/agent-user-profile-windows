"""Orchestrator service that coordinates repository access and page chains."""

from __future__ import annotations

from collections.abc import Callable, Generator
from typing import Any

from app.chains import (
    AppListPageChain,
    BehaviorPageChain,
    ComprehensivePageChain,
    CreditPageChain,
)
from app.core.config import settings
from app.core.logger import get_logger
from app.core.model_client import ModelClient
from app.repositories.local_repository import LocalUserRepository
from app.repositories.warehouse_repository import WarehouseUserRepository
from app.schemas.final_response import AnalyzeResponse, UserAnalysisResult


logger = get_logger(__name__)
StageCallback = Callable[[str, dict[str, Any]], None]
SUPPORTED_MODULES = {"app", "behavior", "credit", "comprehensive"}


class AnalysisOrchestrator:
    """Execute the multi-chain pipeline in a fixed sequence."""

    def __init__(self) -> None:
        self.repository = self._init_repository()
        self.model_client = ModelClient()
        self.applist_chain = AppListPageChain(self.model_client)
        self.behavior_chain = BehaviorPageChain(self.model_client)
        self.credit_chain = CreditPageChain(self.model_client)
        self.comprehensive_chain = ComprehensivePageChain(self.model_client)

    def analyze(self, uids: list[str]) -> AnalyzeResponse:
        """Analyze every uid and collect profile outputs."""
        results = [self._analyze_single_user(uid) for uid in uids]
        return AnalyzeResponse(results=results)

    def analyze_stream(self, uid: str) -> Generator[dict[str, Any], None, None]:
        """Yield incremental stage events for one uid (SSE friendly)."""
        logger.info("Start stream analyze uid=%s", uid)
        yield {"stage": "started", "uid": uid}

        events: list[dict[str, Any]] = []

        def callback(stage: str, payload: dict[str, Any]) -> None:
            events.append({"stage": stage, "uid": uid, "data": payload})

        result = self._analyze_single_user(uid, callback)

        for event in events:
            yield event

        yield {
            "stage": "final",
            "uid": uid,
            "data": AnalyzeResponse(results=[result]).model_dump(),
        }

    def analyze_module(self, uid: str, module: str) -> dict[str, Any]:
        """Analyze one page module only and always return a structured status payload."""
        normalized_uid = str(uid or "").strip()
        normalized_module = str(module or "").strip().lower()

        if not normalized_uid:
            return self._module_error_payload(
                uid=normalized_uid,
                module=normalized_module or "unknown",
                code="invalid_uid",
                message="UID is required.",
            )
        if normalized_module not in SUPPORTED_MODULES:
            return self._module_error_payload(
                uid=normalized_uid,
                module=normalized_module or "unknown",
                code="invalid_module",
                message=f"Unsupported module: {normalized_module}",
            )

        if normalized_module == "comprehensive":
            return self._analyze_comprehensive_module(normalized_uid)

        module_file_status = self._check_module_file_status(normalized_uid, normalized_module)
        if not module_file_status["ready"]:
            return self._module_error_payload(
                uid=normalized_uid,
                module=normalized_module,
                code="data_file_missing",
                message=module_file_status["message"],
                details=module_file_status,
            )

        return self._run_single_module(normalized_uid, normalized_module)

    def _analyze_single_user(
        self,
        uid: str,
        stage_callback: StageCallback | None = None,
    ) -> UserAnalysisResult:
        logger.info("Start analyze uid=%s", uid)

        app_result = self.applist_chain.run(uid, self.repository)
        self._emit_stage(stage_callback, "applist_done", {"app_profile": app_result})

        behavior_result = self.behavior_chain.run(uid, self.repository)
        self._emit_stage(stage_callback, "behavior_done", {"behavior_profile": behavior_result})

        credit_result = self.credit_chain.run(uid, self.repository)
        self._emit_stage(stage_callback, "credit_done", {"credit_profile": credit_result})

        comprehensive_result = self.comprehensive_chain.run(
            uid=uid,
            app_result=app_result,
            behavior_result=behavior_result,
            credit_result=credit_result,
        )
        self._emit_stage(
            stage_callback,
            "comprehensive_done",
            {"comprehensive_profile": comprehensive_result},
        )

        return UserAnalysisResult(
            uid=uid,
            app_profile=app_result,
            behavior_profile=behavior_result,
            credit_profile=credit_result,
            comprehensive_profile=comprehensive_result,
        )

    def _analyze_comprehensive_module(self, uid: str) -> dict[str, Any]:
        """Analyze the comprehensive module with partial dependency fallback."""
        dependencies: dict[str, dict[str, Any]] = {}
        dependency_results: dict[str, dict[str, Any]] = {}

        for module_name in ("app", "behavior", "credit"):
            module_file_status = self._check_module_file_status(uid, module_name)
            if not module_file_status["ready"]:
                dependencies[module_name] = {
                    "status": "missing",
                    "error": {
                        "code": "dependency_data_missing",
                        "message": module_file_status["message"],
                        "details": module_file_status,
                    },
                }
                dependency_results[module_name] = self._build_comprehensive_dependency_placeholder(
                    uid=uid,
                    module=module_name,
                    module_status="missing",
                    message=module_file_status["message"],
                )
                continue

            dep_payload = self._run_single_module(uid, module_name)
            dep_status = str(dep_payload.get("status", "") or "").lower()
            if dep_status == "ok":
                dependencies[module_name] = {"status": "ok", "error": None}
                dependency_results[module_name] = dep_payload["data"]
                continue

            dependencies[module_name] = {
                "status": "error",
                "error": dep_payload.get("error"),
            }
            dependency_results[module_name] = self._build_comprehensive_dependency_placeholder(
                uid=uid,
                module=module_name,
                module_status="error",
                message=str(
                    (
                        dep_payload.get("error", {})
                        if isinstance(dep_payload.get("error"), dict)
                        else {}
                    ).get("message", "")
                    or f"Dependency module failed: {module_name}"
                )
                ,
            )

        try:
            comprehensive_result = self.comprehensive_chain.run(
                uid=uid,
                app_result=dependency_results["app"],
                behavior_result=dependency_results["behavior"],
                credit_result=dependency_results["credit"],
            )
            return {
                "uid": uid,
                "module": "comprehensive",
                "status": "ok",
                "data": comprehensive_result,
                "dependencies": dependencies,
            }
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Comprehensive module failed uid=%s: %s", uid, exc)
            return self._module_error_payload(
                uid=uid,
                module="comprehensive",
                code="module_runtime_error",
                message=str(exc),
                details={"dependencies": dependencies},
            )

    def _build_comprehensive_dependency_placeholder(
        self,
        uid: str,
        module: str,
        module_status: str,
        message: str,
    ) -> dict[str, Any]:
        """Build a lightweight placeholder so comprehensive synthesis can degrade gracefully."""
        normalized_module = str(module or "").strip().lower() or "unknown"
        normalized_status = str(module_status or "").strip().lower() or "missing"
        structured_status = "data_missing" if normalized_status == "missing" else "module_error"
        return {
            "summary": message,
            "structured_result": {
                "uid": uid,
                "status": structured_status,
                "metrics": {},
                "evidence": {},
                "tags": [f"{normalized_module}-{normalized_status}"],
            },
            "charts": [],
            "report_markdown": "",
            "_module_status": normalized_status,
            "_module_message": message,
        }

    def _run_single_module(self, uid: str, module: str) -> dict[str, Any]:
        """Run one module chain and convert exceptions into module status payload."""
        try:
            if module == "app":
                result = self.applist_chain.run(uid, self.repository)
            elif module == "behavior":
                result = self.behavior_chain.run(uid, self.repository)
            elif module == "credit":
                result = self.credit_chain.run(uid, self.repository)
            else:
                return self._module_error_payload(
                    uid=uid,
                    module=module,
                    code="invalid_module",
                    message=f"Unsupported module: {module}",
                )

            return {
                "uid": uid,
                "module": module,
                "status": "ok",
                "data": result,
            }
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Module failed uid=%s module=%s: %s", uid, module, exc)
            code = "module_runtime_error"
            if self._is_rate_limited_error(exc):
                code = "rate_limited_429"
            return self._module_error_payload(
                uid=uid,
                module=module,
                code=code,
                message=str(exc),
            )

    def _check_module_file_status(self, uid: str, module: str) -> dict[str, Any]:
        """Check whether required local file exists for this uid/module."""
        if not isinstance(self.repository, LocalUserRepository):
            return {"ready": True, "module": module, "path": ""}

        path = None
        expected = ""
        if module == "app":
            path = self.repository.get_applist_csv_path(uid)
            expected = str(self.repository.applist_dir / f"{uid}.csv")
        elif module == "behavior":
            path = self.repository.get_tracking_csv_path(uid)
            expected = str(self.repository.tracking_dir / f"{uid}.csv")
        elif module == "credit":
            path = self.repository.get_credit_file_path(uid)
            expected = (
                f"{self.repository.credit_dir}/{uid}.json "
                f"or {self.repository.credit_dir}/{uid}.csv"
            )
        else:
            return {"ready": False, "module": module, "message": f"Unsupported module: {module}"}

        if path:
            return {"ready": True, "module": module, "path": str(path)}
        return {
            "ready": False,
            "module": module,
            "path": "",
            "expected_path": expected,
            "message": f"Missing {module} data file for uid={uid}. expected={expected}",
        }

    def _module_error_payload(
        self,
        uid: str,
        module: str,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Standard error payload for one module."""
        return {
            "uid": uid,
            "module": module,
            "status": "error",
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
            },
        }

    def _emit_stage(
        self,
        stage_callback: StageCallback | None,
        stage: str,
        payload: dict[str, Any],
    ) -> None:
        if stage_callback is not None:
            stage_callback(stage, payload)

    def _init_repository(self) -> LocalUserRepository | WarehouseUserRepository:
        if settings.data_source == "warehouse":
            logger.info("Using warehouse repository.")
            return WarehouseUserRepository()
        logger.info("Using local repository.")
        return LocalUserRepository()

    def _is_rate_limited_error(self, error: Exception) -> bool:
        message = str(error or "").upper()
        return "429" in message or "RESOURCE_EXHAUSTED" in message or "TOO MANY REQUESTS" in message

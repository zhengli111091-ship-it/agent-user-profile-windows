"""Comprehensive page chain wrapper."""

from __future__ import annotations

from typing import Any

from app.core.model_client import ModelClient
from app.chains.comprehensive.profile_chain import ComprehensiveProfileSkill


class ComprehensivePageChain:
    """Keep cross-module synthesis isolated under the comprehensive page domain."""

    def __init__(self, model_client: ModelClient) -> None:
        self._skill = ComprehensiveProfileSkill(model_client)

    def run(
        self,
        uid: str,
        app_result: dict[str, Any],
        behavior_result: dict[str, Any],
        credit_result: dict[str, Any],
    ) -> dict[str, Any]:
        """Run comprehensive synthesis for a single uid."""
        return self._skill.analyze(
            uid=uid,
            app_result=app_result,
            behavior_result=behavior_result,
            credit_result=credit_result,
        )

"""App list page chain wrapper."""

from __future__ import annotations

from typing import Any

from app.core.model_client import ModelClient
from app.chains.applist.profile_chain import AppProfileChain


class AppListPageChain:
    """Keep app list analysis isolated under the app list page domain."""

    def __init__(self, model_client: ModelClient) -> None:
        self._chain = AppProfileChain(model_client)

    def run(self, uid: str, repository: Any) -> dict[str, Any]:
        """Run app list analysis for a single uid."""
        return self._chain.analyze(uid, repository)

"""Credit page chain wrapper."""

from __future__ import annotations

from typing import Any

from app.chains.credit.profile_chain import CreditProfileChain
from app.core.model_client import ModelClient


class CreditPageChain:
    """Keep credit analysis isolated under the credit page domain."""

    def __init__(self, model_client: ModelClient) -> None:
        self._chain = CreditProfileChain(model_client)

    def run(self, uid: str, repository: Any) -> dict[str, Any]:
        """Run credit analysis for a single uid."""
        return self._chain.analyze(uid, repository)

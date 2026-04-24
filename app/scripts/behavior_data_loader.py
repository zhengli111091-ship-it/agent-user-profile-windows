"""Load behavior data for one uid from repository."""

from __future__ import annotations

from typing import Any

from app.repositories.base import BaseUserRepository


def load_behavior_data(repository: BaseUserRepository, uid: str) -> dict[str, Any]:
    """Read behavior data and always return a dictionary."""
    return repository.get_behavior_data(uid) or {}


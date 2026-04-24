"""Load credit data for one uid from repository."""

from __future__ import annotations

from typing import Any

from app.repositories.base import BaseUserRepository


def load_credit_data(repository: BaseUserRepository, uid: str) -> dict[str, Any]:
    """Read credit data and always return a dictionary."""
    return repository.get_credit_data(uid) or {}


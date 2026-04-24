"""Base repository abstractions."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class BaseUserRepository(ABC):
    """Define the data access contract used by the orchestrator and agents."""

    @abstractmethod
    def get_app_data(self, uid: str) -> dict[str, Any]:
        """Load app-related data for the specified user."""

    @abstractmethod
    def get_behavior_data(self, uid: str) -> dict[str, Any]:
        """Load behavior-related data for the specified user."""

    @abstractmethod
    def get_credit_data(self, uid: str) -> dict[str, Any]:
        """Load credit-related data for the specified user."""

    def get_applist_csv_path(self, uid: str) -> Path | None:
        """Optionally return applist csv path for uid."""
        return None

    def get_tracking_csv_path(self, uid: str) -> Path | None:
        """Optionally return tracking csv path for uid."""
        return None

    def get_credit_file_path(self, uid: str) -> Path | None:
        """Optionally return credit file path for uid."""
        return None

"""Request schemas for the analysis API."""

from typing import List, Optional

from pydantic import BaseModel, model_validator


class AnalyzeRequest(BaseModel):
    """Accept either a single uid or a list of uids in one request."""

    uid: Optional[str] = None
    uids: Optional[List[str]] = None

    @model_validator(mode="after")
    def validate_uid_input(self) -> "AnalyzeRequest":
        """Ensure at least one valid uid is provided by the client."""
        normalized_uids = self.get_uid_list()
        if not normalized_uids:
            raise ValueError("At least one uid must be provided in `uid` or `uids`.")
        return self

    def get_uid_list(self) -> list[str]:
        """Convert the request into a normalized uid list."""
        uid_list: list[str] = []

        if self.uid:
            uid_list.append(self.uid.strip())

        if self.uids:
            uid_list.extend([uid.strip() for uid in self.uids if uid and uid.strip()])

        # Remove duplicates while keeping the original order.
        return [uid for uid in dict.fromkeys(uid_list) if uid]

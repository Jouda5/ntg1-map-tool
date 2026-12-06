"""Errors the app reports with a stable code (docs/APP.md section 8)."""
from __future__ import annotations

from typing import Optional


class ApiError(Exception):
    """An error the UI shows by its ``code``; ``vars`` fill the message (file names, sizes),
    ``detail`` is technical text for the Advanced view."""

    def __init__(self, code: str, status: int = 400, message: str = "", detail: str = "",
                 vars: Optional[dict] = None):
        super().__init__(message or code)
        self.code, self.status, self.message, self.detail = code, status, message or code, detail
        self.vars = dict(vars or {})

    def to_json(self) -> dict:
        return {"code": self.code, "message": self.message, "detail": self.detail, "vars": self.vars}

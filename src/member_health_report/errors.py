"""Domain errors with stable, machine-readable codes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    code: str
    message: str
    field: str | None = None
    row: int | None = None

    def as_dict(self) -> dict[str, str | int | None]:
        return {
            "code": self.code,
            "message": self.message,
            "field": self.field,
            "row": self.row,
        }


class SourceValidationError(ValueError):
    """Raised when source data violates the approved contract."""

    def __init__(self, issues: list[ValidationIssue]) -> None:
        if not issues:
            raise ValueError("SourceValidationError requires at least one issue")
        self.issues = tuple(issues)
        super().__init__("; ".join(issue.message for issue in issues))

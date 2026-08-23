"""Typed records shared by ingestion, metrics, rendering, and QA."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from member_health_report.errors import ValidationIssue


@dataclass(frozen=True, order=True, slots=True)
class MonthKey:
    year: int
    month: int

    def __post_init__(self) -> None:
        if self.year < 1900 or self.year > 9999 or self.month < 1 or self.month > 12:
            raise ValueError("invalid reporting month")

    @classmethod
    def from_date(cls, value: date) -> MonthKey:
        return cls(value.year, value.month)

    @classmethod
    def parse(cls, value: str) -> MonthKey:
        try:
            year_text, month_text = value.strip().split("-", maxsplit=1)
            if len(year_text) != 4 or len(month_text) != 2:
                raise ValueError
            return cls(int(year_text), int(month_text))
        except (TypeError, ValueError) as error:
            raise ValueError("reporting month must use valid YYYY-MM format") from error

    def __str__(self) -> str:
        return f"{self.year:04d}-{self.month:02d}"


@dataclass(frozen=True, slots=True)
class MonthlySegmentRecord:
    segment: str
    period: MonthKey
    period_date: date
    member_count: int
    buyers: int | None
    online_buyers: int | None
    revenue: Decimal
    online_revenue: Decimal
    offline_revenue: Decimal
    source_row: int
    display_values: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class PageReadiness:
    page: str
    as_of_month: MonthKey
    latest_available_month: MonthKey | None
    ready: bool
    errors: tuple[ValidationIssue, ...] = ()
    warnings: tuple[ValidationIssue, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "page": self.page,
            "as_of_month": str(self.as_of_month),
            "latest_available_month": (
                str(self.latest_available_month) if self.latest_available_month else None
            ),
            "ready": self.ready,
            "errors": [error.as_dict() for error in self.errors],
            "warnings": [warning.as_dict() for warning in self.warnings],
        }


@dataclass(frozen=True, slots=True)
class P4Point:
    period: MonthKey
    member_count: int
    revenue: Decimal
    online_revenue: Decimal
    offline_revenue: Decimal

    def as_dict(self) -> dict[str, str | int]:
        return {
            "period": str(self.period),
            "member_count": self.member_count,
            "revenue": str(self.revenue),
            "online_revenue": str(self.online_revenue),
            "offline_revenue": str(self.offline_revenue),
        }


@dataclass(frozen=True, slots=True)
class P4Metrics:
    as_of_month: MonthKey
    points: tuple[P4Point, ...]
    source_sheet: str
    source_policy: str
    mapping_version: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "page": "P4",
            "as_of_month": str(self.as_of_month),
            "source_sheet": self.source_sheet,
            "source_policy": self.source_policy,
            "mapping_version": self.mapping_version,
            "points": [point.as_dict() for point in self.points],
        }

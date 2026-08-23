"""Single-period readiness gate for managed report pages."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from member_health_report.errors import SourceValidationError, ValidationIssue
from member_health_report.models import MonthKey, MonthlySegmentRecord, PageReadiness

MANAGED_PAGES = ("P4", "P5", "P6", "P7", "P9", "P10", "P16", "P20", "P21")


def select_as_of_month(
    records: Sequence[MonthlySegmentRecord], requested: MonthKey | None, segment: str = "全會員"
) -> MonthKey:
    periods = {record.period for record in records if record.segment == segment}
    if not periods:
        raise SourceValidationError(
            [ValidationIssue("missing_segment", f"required segment {segment!r} is missing")]
        )
    selected = requested or max(periods)
    if selected not in periods:
        raise SourceValidationError(
            [
                ValidationIssue(
                    "missing_period",
                    f"required segment {segment!r} does not support {selected}",
                )
            ]
        )
    return selected


def build_readiness_matrix(
    *,
    as_of_month: MonthKey,
    page_periods: Mapping[str, Iterable[MonthKey]],
    required_pages: Sequence[str],
    page_warnings: Mapping[str, Sequence[ValidationIssue]] | None = None,
) -> list[PageReadiness]:
    unknown = set(required_pages) - set(MANAGED_PAGES)
    if unknown:
        raise ValueError(f"unknown managed pages: {', '.join(sorted(unknown))}")
    warnings = page_warnings or {}
    matrix = []
    for page in MANAGED_PAGES:
        periods = set(page_periods.get(page, ()))
        is_required = page in required_pages
        errors: tuple[ValidationIssue, ...] = ()
        entry_warnings = tuple(warnings.get(page, ()))
        if is_required and not periods:
            errors = (
                ValidationIssue("missing_page_source", f"{page} has no validated source periods"),
            )
        elif is_required and as_of_month not in periods:
            errors = (
                ValidationIssue("stale_page_source", f"{page} does not support {as_of_month}"),
            )
        elif not is_required and not periods:
            entry_warnings += (
                ValidationIssue(
                    "not_evaluated",
                    f"{page} is outside the current P4 scope and was not evaluated",
                ),
            )
        matrix.append(
            PageReadiness(
                page=page,
                as_of_month=as_of_month,
                latest_available_month=max(periods) if periods else None,
                ready=not errors if is_required else True,
                errors=errors,
                warnings=entry_warnings,
            )
        )
    return matrix


def require_ready(matrix: Sequence[PageReadiness], required_pages: Sequence[str]) -> None:
    failures = [entry for entry in matrix if entry.page in required_pages and not entry.ready]
    if failures:
        raise SourceValidationError([issue for entry in failures for issue in entry.errors])

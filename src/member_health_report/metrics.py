"""Checked P4 metric construction."""

from __future__ import annotations

from collections.abc import Sequence

from member_health_report.errors import SourceValidationError, ValidationIssue
from member_health_report.models import MonthKey, MonthlySegmentRecord, P4Metrics, P4Point
from member_health_report.sheets import CANONICAL_SHEET, MAPPING_VERSION


def build_p4_metrics(
    records: Sequence[MonthlySegmentRecord], as_of_month: MonthKey, segment: str = "全會員"
) -> P4Metrics:
    selected = sorted(
        (
            record
            for record in records
            if record.segment == segment and record.period <= as_of_month
        ),
        key=lambda record: record.period,
    )
    if not selected or selected[-1].period != as_of_month:
        raise SourceValidationError(
            [ValidationIssue("missing_period", f"P4 does not support {as_of_month}")]
        )
    points = tuple(
        P4Point(
            period=record.period,
            member_count=record.member_count,
            revenue=record.revenue,
            online_revenue=record.online_revenue,
            offline_revenue=record.offline_revenue,
        )
        for record in selected
    )
    return P4Metrics(
        as_of_month=as_of_month,
        points=points,
        source_sheet=CANONICAL_SHEET,
        source_policy="tier-1 canonical monthly fact table; total metrics by default",
        mapping_version=MAPPING_VERSION,
    )

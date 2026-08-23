"""Preparation stage that must complete before any rendering begins."""

from __future__ import annotations

from dataclasses import dataclass

from member_health_report.metrics import build_p4_metrics
from member_health_report.models import MonthKey, P4Metrics, PageReadiness
from member_health_report.readiness import (
    build_readiness_matrix,
    require_ready,
    select_as_of_month,
)
from member_health_report.sheets import GoogleSheetsReader


@dataclass(frozen=True, slots=True)
class PreparedP4:
    metrics: P4Metrics
    readiness: tuple[PageReadiness, ...]


def prepare_p4(
    reader: GoogleSheetsReader,
    spreadsheet_id: str,
    requested_month: MonthKey | None = None,
) -> PreparedP4:
    records = reader.read_canonical_records(spreadsheet_id)
    as_of_month = select_as_of_month(records, requested_month)
    p4_periods = {record.period for record in records if record.segment == "全會員"}
    readiness = tuple(
        build_readiness_matrix(
            as_of_month=as_of_month,
            page_periods={"P4": p4_periods},
            required_pages=("P4",),
        )
    )
    require_ready(readiness, ("P4",))
    return PreparedP4(
        metrics=build_p4_metrics(records, as_of_month),
        readiness=readiness,
    )

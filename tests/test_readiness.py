from datetime import date
from decimal import Decimal

import pytest

from member_health_report.errors import SourceValidationError
from member_health_report.models import MonthKey, MonthlySegmentRecord
from member_health_report.readiness import (
    MANAGED_PAGES,
    build_readiness_matrix,
    require_ready,
    select_as_of_month,
)


def _record(period: MonthKey, segment: str = "全會員") -> MonthlySegmentRecord:
    return MonthlySegmentRecord(
        segment=segment,
        period=period,
        period_date=date(period.year, period.month, 1),
        member_count=100,
        buyers=None,
        online_buyers=None,
        revenue=Decimal("1000"),
        online_revenue=Decimal("400"),
        offline_revenue=Decimal("600"),
        source_row=2,
    )


def test_latest_period_is_selected_when_request_is_absent() -> None:
    records = [_record(MonthKey(2026, 4)), _record(MonthKey(2026, 5))]
    assert select_as_of_month(records, None) == MonthKey(2026, 5)


def test_requested_missing_period_is_blocking() -> None:
    with pytest.raises(SourceValidationError) as captured:
        select_as_of_month([_record(MonthKey(2026, 5))], MonthKey(2026, 4))
    assert captured.value.issues[0].code == "missing_period"


def test_matrix_contains_every_managed_page_but_gates_required_pages_only() -> None:
    selected = MonthKey(2026, 5)
    matrix = build_readiness_matrix(
        as_of_month=selected,
        page_periods={"P4": [selected]},
        required_pages=("P4",),
    )
    assert tuple(item.page for item in matrix) == MANAGED_PAGES
    assert all(item.ready for item in matrix)
    assert matrix[0].as_dict()["as_of_month"] == "2026-05"
    assert matrix[1].warnings[0].code == "not_evaluated"


def test_readiness_gate_reports_stale_required_page() -> None:
    matrix = build_readiness_matrix(
        as_of_month=MonthKey(2026, 5),
        page_periods={"P4": [MonthKey(2026, 4)]},
        required_pages=("P4",),
    )
    with pytest.raises(SourceValidationError) as captured:
        require_ready(matrix, ("P4",))
    assert captured.value.issues[0].code == "stale_page_source"

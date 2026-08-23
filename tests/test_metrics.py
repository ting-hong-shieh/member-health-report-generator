from datetime import date
from decimal import Decimal

import pytest

from member_health_report.errors import SourceValidationError
from member_health_report.metrics import build_p4_metrics
from member_health_report.models import MonthKey, MonthlySegmentRecord


def _record(month: int, revenue: str, online: str) -> MonthlySegmentRecord:
    return MonthlySegmentRecord(
        segment="全會員",
        period=MonthKey(2026, month),
        period_date=date(2026, month, 1),
        member_count=100 + month,
        buyers=20,
        online_buyers=10,
        revenue=Decimal(revenue),
        online_revenue=Decimal(online),
        offline_revenue=Decimal(revenue) - Decimal(online),
        source_row=month,
    )


def test_p4_metrics_are_sorted_and_use_total_revenue() -> None:
    metrics = build_p4_metrics(
        [_record(5, "1500", "600"), _record(4, "1000", "400")], MonthKey(2026, 5)
    )
    assert [str(point.period) for point in metrics.points] == ["2026-04", "2026-05"]
    assert metrics.points[-1].revenue == Decimal("1500")
    assert metrics.points[-1].online_revenue == Decimal("600")
    assert metrics.points[-1].offline_revenue == Decimal("900")


def test_p4_metrics_require_selected_period() -> None:
    with pytest.raises(SourceValidationError):
        build_p4_metrics([_record(4, "1000", "400")], MonthKey(2026, 5))

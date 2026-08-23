from datetime import date
from decimal import Decimal

from member_health_report.metrics import build_p4_metrics
from member_health_report.models import MonthKey, MonthlySegmentRecord
from member_health_report.narrative import build_revenue_narrative


def _record(month: int, total: str, online: str) -> MonthlySegmentRecord:
    revenue = Decimal(total)
    online_revenue = Decimal(online)
    return MonthlySegmentRecord(
        segment="全會員",
        period=MonthKey(2026, month),
        period_date=date(2026, month, 1),
        member_count=100,
        buyers=None,
        online_buyers=None,
        revenue=revenue,
        online_revenue=online_revenue,
        offline_revenue=revenue - online_revenue,
        source_row=month,
    )


def test_narrative_uses_checked_revenue_metrics_only() -> None:
    metrics = build_p4_metrics(
        [
            _record(3, "800", "320"),
            _record(4, "1000", "400"),
            _record(5, "1500", "600"),
        ],
        MonthKey(2026, 5),
    )
    narrative = build_revenue_narrative(metrics)
    assert narrative.splitlines() == [
        "2026年5月總營收為 NT$1,500，較前月成長50.0%。",
        "線上營收占40.0%，線下營收占60.0%。",
        "近三個月總營收連續上升。",
    ]
    assert "會員" not in narrative


def test_narrative_describes_unchanged_revenue_as_flat() -> None:
    metrics = build_p4_metrics(
        [_record(4, "1000", "400"), _record(5, "1000", "400")], MonthKey(2026, 5)
    )
    assert "與前月持平" in build_revenue_narrative(metrics)

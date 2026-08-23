from datetime import date
from decimal import Decimal
from pathlib import Path

from PIL import Image

from member_health_report.chart import render_p4_chart
from member_health_report.fonts import FontSelection
from member_health_report.layout import Bounds, P4Layout
from member_health_report.metrics import build_p4_metrics
from member_health_report.models import MonthKey, MonthlySegmentRecord


def _layout() -> P4Layout:
    return P4Layout(
        slide_number=4,
        expected_title="營收趨勢總覽",
        chart_shape_name="P4_CHART_MANAGED",
        analysis_shape_name="P4_ANALYSIS_MANAGED",
        chart_bounds=Bounds(0.5, 1.5, 8, 5),
        analysis_bounds=Bounds(9, 2, 3.8, 2),
        revenue_colors=("#D74B4B", "#E7A33E", "#2F7F78"),
        member_bar_color="#D9D9D9",
    )


def _record(month: int) -> MonthlySegmentRecord:
    return MonthlySegmentRecord(
        segment="全會員",
        period=MonthKey(2026, month),
        period_date=date(2026, month, 1),
        member_count=100 + month,
        buyers=None,
        online_buyers=None,
        revenue=Decimal(1000 + month * 100),
        online_revenue=Decimal(400 + month * 40),
        offline_revenue=Decimal(600 + month * 60),
        source_row=month,
    )


def test_chart_is_high_resolution_png(tmp_path: Path) -> None:
    metrics = build_p4_metrics([_record(4), _record(5)], MonthKey(2026, 5))
    output = tmp_path / "chart.png"
    render_p4_chart(metrics, output, _layout(), FontSelection("Arial Unicode MS", None))
    with Image.open(output) as image:
        assert image.format == "PNG"
        assert image.width >= 2000
        assert image.height >= 1000

import json
from pathlib import Path

import pytest

from member_health_report.config import ConfigurationError
from member_health_report.layout import P4Layout


def _layout_data() -> dict[str, object]:
    return {
        "slide_number": 4,
        "expected_title": "營收趨勢總覽",
        "chart_shape_name": "P4_CHART_MANAGED",
        "analysis_shape_name": "P4_ANALYSIS_MANAGED",
        "chart_bounds_inches": {"left": 0.5, "top": 1.5, "width": 8, "height": 5},
        "analysis_bounds_inches": {"left": 9, "top": 2, "width": 3.8, "height": 2},
        "revenue_colors": ["#D74B4B", "#E7A33E", "#2F7F78"],
        "member_bar_color": "#D9D9D9",
    }


def _write_layout(tmp_path: Path, data: dict[str, object] | None = None) -> Path:
    path = tmp_path / "layout.json"
    path.write_text(json.dumps(data or _layout_data()), encoding="utf-8")
    return path


def test_loads_approved_layout_configuration(tmp_path: Path) -> None:
    layout = P4Layout.load(_write_layout(tmp_path))
    assert layout.slide_number == 4
    assert layout.revenue_colors[0] == "#D74B4B"
    layout.validate_slide_size(13.333, 7.5)


def test_rejects_bounds_outside_slide(tmp_path: Path) -> None:
    layout = P4Layout.load(_write_layout(tmp_path))
    with pytest.raises(ConfigurationError, match="outside"):
        layout.validate_slide_size(10, 7.5)


def test_rejects_more_than_three_revenue_colors(tmp_path: Path) -> None:
    data = _layout_data()
    data["revenue_colors"] = ["#111111", "#222222", "#333333", "#444444"]
    with pytest.raises(ConfigurationError, match="exactly three"):
        P4Layout.load(_write_layout(tmp_path, data))

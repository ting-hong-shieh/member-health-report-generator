import json
from pathlib import Path
from typing import Any

from member_health_report.models import MonthKey
from member_health_report.narrative import build_revenue_narrative
from member_health_report.pipeline import prepare_p4
from member_health_report.sheets import GoogleSheetsReader
from tests.test_sheets import _header, _Service

FIXTURES = Path(__file__).parent / "fixtures"


def _canonical_row(values: dict[str, Any]) -> list[Any]:
    row: list[Any] = [""] * 21
    columns = {
        "segment": 1,
        "year": 2,
        "month": 3,
        "period_date": 4,
        "member_count": 6,
        "online_buyers": 15,
        "buyers": 16,
        "online_revenue": 19,
        "revenue": 20,
    }
    for field, column in columns.items():
        row[column] = values[field]
    return row


def test_anonymized_p4_golden_metrics_and_narrative() -> None:
    source = json.loads((FIXTURES / "canonical_rows.json").read_text(encoding="utf-8"))
    expected = json.loads((FIXTURES / "p4_golden.json").read_text(encoding="utf-8"))
    rows = [_header(), *(_canonical_row(row) for row in source["rows"])]
    prepared = prepare_p4(
        GoogleSheetsReader(service=_Service(rows)),
        "anonymized-spreadsheet",
        MonthKey.parse(expected["as_of_month"]),
    )
    latest = prepared.metrics.points[-1].as_dict()
    assert latest["member_count"] == expected["latest"]["member_count"]
    for field in ("revenue", "online_revenue", "offline_revenue"):
        assert latest[field] == expected["latest"][field]
    assert build_revenue_narrative(prepared.metrics).splitlines() == expected["narrative_lines"]
    assert prepared.readiness[0].ready

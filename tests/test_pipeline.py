from typing import cast

from member_health_report.models import MonthKey
from member_health_report.pipeline import prepare_p4
from member_health_report.sheets import GoogleSheetsReader
from tests.test_sheets import _data_row, _header, _Service


def test_prepare_p4_completes_readiness_before_returning_metrics() -> None:
    reader = GoogleSheetsReader(service=cast(object, _Service([_header(), _data_row()])))
    prepared = prepare_p4(reader, "spreadsheet", MonthKey(2026, 5))
    assert prepared.metrics.as_of_month == MonthKey(2026, 5)
    assert prepared.readiness[0].page == "P4"
    assert prepared.readiness[0].ready

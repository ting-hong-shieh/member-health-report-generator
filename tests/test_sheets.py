from collections.abc import Mapping
from typing import Any

import pytest
from googleapiclient.errors import HttpError
from httplib2 import Response

from member_health_report.errors import SourceValidationError
from member_health_report.sheets import GoogleSheetsReader


def _header() -> list[Any]:
    row: list[Any] = [""] * 21
    values = {
        1: "segment",
        2: "year",
        3: "month",
        4: "period_date",
        6: "member_count",
        15: "online_buyers",
        16: "buyers",
        19: "online_revenue",
        20: "revenue",
    }
    for index, value in values.items():
        row[index] = value
    return row


def _data_row(
    *,
    year: int = 2026,
    month: int = 5,
    period_date: str = "2026-05-01",
    online_revenue: int = 400,
    revenue: int = 1000,
) -> list[Any]:
    row: list[Any] = [""] * 21
    values = {
        1: "全會員",
        2: year,
        3: month,
        4: period_date,
        6: 120,
        15: 30,
        16: 50,
        19: online_revenue,
        20: revenue,
    }
    for index, value in values.items():
        row[index] = value
    return row


class _Request:
    def __init__(self, response: Mapping[str, Any]) -> None:
        self._response = response

    def execute(self) -> Mapping[str, Any]:
        return self._response


class _ErrorRequest:
    def execute(self) -> Mapping[str, Any]:
        raise HttpError(Response({"status": "400"}), b'{"error": {"message": "private"}}')


class _Values:
    def __init__(self, rows: list[list[Any]]) -> None:
        self.rows = rows
        self.options: list[str] = []

    def get(self, **kwargs: Any) -> _Request:
        self.options.append(kwargs["valueRenderOption"])
        return _Request({"values": self.rows})


class _ErrorValues(_Values):
    def get(self, **kwargs: Any) -> _ErrorRequest:
        return _ErrorRequest()


class _Spreadsheets:
    def __init__(self, values: _Values) -> None:
        self._values = values

    def values(self) -> _Values:
        return self._values


class _Service:
    def __init__(self, rows: list[list[Any]]) -> None:
        self.values_resource = _Values(rows)

    def spreadsheets(self) -> _Spreadsheets:
        return _Spreadsheets(self.values_resource)


class _ErrorService(_Service):
    def __init__(self) -> None:
        self.values_resource = _ErrorValues([])


def test_reads_both_value_modes_and_calculates_offline_revenue() -> None:
    service = _Service([_header(), _data_row()])
    records = GoogleSheetsReader(service=service).read_canonical_records("spreadsheet")
    assert service.values_resource.options == ["UNFORMATTED_VALUE", "FORMATTED_VALUE"]
    assert len(records) == 1
    assert str(records[0].period) == "2026-05"
    assert str(records[0].offline_revenue) == "600"
    assert records[0].display_values["revenue"] == "1000"


def test_rejects_duplicate_segment_period() -> None:
    reader = GoogleSheetsReader(service=_Service([_header(), _data_row(), _data_row()]))
    with pytest.raises(SourceValidationError) as captured:
        reader.read_canonical_records("spreadsheet")
    assert captured.value.issues[0].code == "duplicate_period"


def test_rejects_shifted_period_date() -> None:
    reader = GoogleSheetsReader(service=_Service([_header(), _data_row(period_date="2026-04-01")]))
    with pytest.raises(SourceValidationError) as captured:
        reader.read_canonical_records("spreadsheet")
    assert captured.value.issues[0].code == "period_mismatch"


def test_rejects_online_revenue_in_total_column() -> None:
    reader = GoogleSheetsReader(service=_Service([_header(), _data_row(online_revenue=1200)]))
    with pytest.raises(SourceValidationError) as captured:
        reader.read_canonical_records("spreadsheet")
    assert captured.value.issues[0].code == "online_exceeds_total"


def test_rejects_missing_contracted_header() -> None:
    header = _header()
    header[20] = "online_revenue"
    reader = GoogleSheetsReader(service=_Service([header, _data_row()]))
    with pytest.raises(SourceValidationError) as captured:
        reader.read_canonical_records("spreadsheet")
    assert any(
        issue.code in {"missing_header", "unexpected_header"} for issue in captured.value.issues
    )


def test_api_failure_becomes_safe_domain_error() -> None:
    reader = GoogleSheetsReader(service=_ErrorService())
    with pytest.raises(SourceValidationError) as captured:
        reader.read_canonical_records("private-spreadsheet-id")
    assert captured.value.issues[0].code == "missing_sheet_or_access"
    assert "private" not in str(captured.value)


def test_rejects_invalid_api_payload() -> None:
    values = _Values([])
    values.get = lambda **kwargs: _Request({"values": ["not-a-row"]})  # type: ignore[method-assign]
    service = _Service([])
    service.values_resource = values
    with pytest.raises(SourceValidationError) as captured:
        GoogleSheetsReader(service=service).read_canonical_records("spreadsheet")
    assert captured.value.issues[0].code == "invalid_api_response"

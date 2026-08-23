"""Google Sheets ingestion for the canonical monthly fact table."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, Protocol, cast

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build  # type: ignore[import-untyped]
from googleapiclient.errors import HttpError  # type: ignore[import-untyped]

from member_health_report.errors import SourceValidationError, ValidationIssue
from member_health_report.models import MonthKey, MonthlySegmentRecord

CANONICAL_SHEET = "【執行】原始自動化報表"
CANONICAL_RANGE = f"'{CANONICAL_SHEET}'!A:U"
MAPPING_VERSION = "canonical-monthly-v0.1"


class _Executable(Protocol):
    def execute(self) -> Mapping[str, Any]: ...


class _ValuesResource(Protocol):
    def get(self, **kwargs: Any) -> _Executable: ...


class _SpreadsheetsResource(Protocol):
    def values(self) -> _ValuesResource: ...


class SheetsService(Protocol):
    def spreadsheets(self) -> _SpreadsheetsResource: ...


_FIELD_COLUMNS = {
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
_REQUIRED_FIELDS = (
    "segment",
    "year",
    "month",
    "period_date",
    "member_count",
    "online_revenue",
    "revenue",
)
_HEADER_ALIASES = {
    "segment": {"segment", "mapping", "分群", "客群", "區隔", "會員類型"},
    "year": {"year", "年", "年份"},
    "month": {"month", "月", "月份"},
    "period_date": {"date", "period", "perioddate", "日期", "年月", "月份日期"},
    "member_count": {"membercount", "members", "會員數", "會員人數", "總會員數"},
    "online_buyers": {"onlinebuyers", "線上購買人數", "官網購買人數"},
    "buyers": {"buyers", "購買人數", "總購買人數"},
    "online_revenue": {"onlinerevenue", "線上營收", "官網營收"},
    "revenue": {"revenue", "totalrevenue", "營收", "總營收"},
}
_NORMALIZE_HEADER = re.compile(r"[\s_\-()（）/]+")


class GoogleSheetsReader:
    """Read calculation and display values without mutating the workbook."""

    def __init__(
        self, credentials: Credentials | None = None, service: SheetsService | None = None
    ):
        if service is None and credentials is None:
            raise ValueError("credentials or an injected Sheets service is required")
        self._service = service or cast(
            SheetsService,
            build("sheets", "v4", credentials=credentials, cache_discovery=False),
        )

    def read_canonical_records(self, spreadsheet_id: str) -> list[MonthlySegmentRecord]:
        calculation_rows = self._get_values(spreadsheet_id, "UNFORMATTED_VALUE")
        display_rows = self._get_values(spreadsheet_id, "FORMATTED_VALUE")
        if not calculation_rows:
            raise SourceValidationError(
                [
                    ValidationIssue(
                        "missing_sheet_or_data", "canonical worksheet is missing or empty"
                    )
                ]
            )
        header_index = _find_header(calculation_rows)
        _validate_headers(calculation_rows[header_index], header_index + 1)
        records: list[MonthlySegmentRecord] = []
        issues: list[ValidationIssue] = []
        seen: dict[tuple[str, MonthKey], int] = {}
        for index, row in enumerate(calculation_rows[header_index + 1 :], start=header_index + 2):
            if not _row_has_contract_values(row):
                continue
            display_row = display_rows[index - 1] if index <= len(display_rows) else []
            try:
                record = _parse_record(row, display_row, index)
            except SourceValidationError as error:
                issues.extend(error.issues)
                continue
            key = (record.segment, record.period)
            if key in seen:
                issues.append(
                    ValidationIssue(
                        "duplicate_period",
                        f"duplicate segment and period; first seen at row {seen[key]}",
                        row=index,
                    )
                )
                continue
            seen[key] = index
            records.append(record)
        if issues:
            raise SourceValidationError(issues)
        if not records:
            raise SourceValidationError(
                [ValidationIssue("missing_records", "canonical worksheet has no valid data rows")]
            )
        return records

    def _get_values(self, spreadsheet_id: str, value_render_option: str) -> list[list[Any]]:
        try:
            response = (
                self._service.spreadsheets()
                .values()
                .get(
                    spreadsheetId=spreadsheet_id,
                    range=CANONICAL_RANGE,
                    majorDimension="ROWS",
                    valueRenderOption=value_render_option,
                    dateTimeRenderOption="SERIAL_NUMBER",
                )
                .execute()
            )
        except HttpError as error:
            status = getattr(error.resp, "status", None)
            code = "missing_sheet_or_access" if status in {400, 403, 404} else "sheets_api_error"
            raise SourceValidationError(
                [
                    ValidationIssue(
                        code,
                        "canonical worksheet could not be read; check its name and access",
                    )
                ]
            ) from None
        values = response.get("values", [])
        if not isinstance(values, list) or not all(isinstance(row, list) for row in values):
            raise SourceValidationError(
                [
                    ValidationIssue(
                        "invalid_api_response", "Sheets API returned an invalid values payload"
                    )
                ]
            )
        return cast(list[list[Any]], values)


def _normalized_header(value: Any) -> str:
    return _NORMALIZE_HEADER.sub("", str(value).strip().casefold())


def _cell(row: Sequence[Any], index: int) -> Any:
    return row[index] if index < len(row) else None


def _find_header(rows: Sequence[Sequence[Any]]) -> int:
    best_index = -1
    best_score = 0
    for index, row in enumerate(rows[:20]):
        score = sum(
            _normalized_header(_cell(row, column)) in _HEADER_ALIASES[field]
            for field, column in _FIELD_COLUMNS.items()
        )
        if score > best_score:
            best_score = score
            best_index = index
    if best_index < 0 or best_score < len(_REQUIRED_FIELDS) - 1:
        raise SourceValidationError(
            [ValidationIssue("missing_header", "canonical field header was not found in rows 1-20")]
        )
    return best_index


def _validate_headers(row: Sequence[Any], row_number: int) -> None:
    issues = []
    for field in _REQUIRED_FIELDS:
        header = _normalized_header(_cell(row, _FIELD_COLUMNS[field]))
        if header not in _HEADER_ALIASES[field]:
            issues.append(
                ValidationIssue(
                    "unexpected_header",
                    f"expected the {field} header in its contracted column",
                    field=field,
                    row=row_number,
                )
            )
    if issues:
        raise SourceValidationError(issues)


def _row_has_contract_values(row: Sequence[Any]) -> bool:
    return any(_cell(row, _FIELD_COLUMNS[field]) not in (None, "") for field in _REQUIRED_FIELDS)


def _parse_record(
    row: Sequence[Any], display_row: Sequence[Any], row_number: int
) -> MonthlySegmentRecord:
    issues: list[ValidationIssue] = []
    segment = str(_cell(row, _FIELD_COLUMNS["segment"]) or "").strip()
    if not segment:
        issues.append(
            ValidationIssue("missing_value", "segment is required", "segment", row_number)
        )
    year = _integer(_cell(row, _FIELD_COLUMNS["year"]), "year", row_number, issues)
    month = _integer(_cell(row, _FIELD_COLUMNS["month"]), "month", row_number, issues)
    period_date = _date_value(
        _cell(row, _FIELD_COLUMNS["period_date"]), "period_date", row_number, issues
    )
    member_count = _integer(
        _cell(row, _FIELD_COLUMNS["member_count"]), "member_count", row_number, issues
    )
    buyers = _optional_integer(_cell(row, _FIELD_COLUMNS["buyers"]), "buyers", row_number, issues)
    online_buyers = _optional_integer(
        _cell(row, _FIELD_COLUMNS["online_buyers"]), "online_buyers", row_number, issues
    )
    revenue = _decimal(_cell(row, _FIELD_COLUMNS["revenue"]), "revenue", row_number, issues)
    online_revenue = _decimal(
        _cell(row, _FIELD_COLUMNS["online_revenue"]), "online_revenue", row_number, issues
    )
    if issues:
        raise SourceValidationError(issues)
    if (
        year is None
        or month is None
        or period_date is None
        or member_count is None
        or revenue is None
        or online_revenue is None
    ):
        raise RuntimeError("validated source row contains an unresolved value")
    try:
        period = MonthKey(year, month)
    except ValueError:
        raise SourceValidationError(
            [ValidationIssue("invalid_period", "year and month are invalid", row=row_number)]
        ) from None
    if MonthKey.from_date(period_date) != period:
        raise SourceValidationError(
            [
                ValidationIssue(
                    "period_mismatch",
                    "year/month fields do not match period_date",
                    "period_date",
                    row_number,
                )
            ]
        )
    if member_count < 0 or revenue < 0 or online_revenue < 0:
        raise SourceValidationError(
            [
                ValidationIssue(
                    "negative_value", "counts and revenue must not be negative", row=row_number
                )
            ]
        )
    if online_revenue > revenue:
        raise SourceValidationError(
            [
                ValidationIssue(
                    "online_exceeds_total",
                    "online_revenue exceeds total revenue; check the field mapping",
                    row=row_number,
                )
            ]
        )
    displays = {
        field: str(_cell(display_row, column))
        for field, column in _FIELD_COLUMNS.items()
        if _cell(display_row, column) not in (None, "")
    }
    return MonthlySegmentRecord(
        segment=segment,
        period=period,
        period_date=period_date,
        member_count=member_count,
        buyers=buyers,
        online_buyers=online_buyers,
        revenue=revenue,
        online_revenue=online_revenue,
        offline_revenue=revenue - online_revenue,
        source_row=row_number,
        display_values=displays,
    )


def _integer(
    value: Any,
    field: str,
    row: int,
    issues: list[ValidationIssue],
) -> int | None:
    if isinstance(value, bool) or value in (None, ""):
        issues.append(
            ValidationIssue("missing_or_invalid_number", f"{field} must be numeric", field, row)
        )
        return None
    try:
        number = Decimal(str(value).replace(",", ""))
    except InvalidOperation:
        issues.append(
            ValidationIssue("missing_or_invalid_number", f"{field} must be numeric", field, row)
        )
        return None
    if not number.is_finite() or number != number.to_integral_value():
        issues.append(
            ValidationIssue("invalid_integer", f"{field} must be a whole number", field, row)
        )
        return None
    return int(number)


def _optional_integer(
    value: Any, field: str, row: int, issues: list[ValidationIssue]
) -> int | None:
    if value in (None, ""):
        return None
    return _integer(value, field, row, issues)


def _decimal(
    value: Any,
    field: str,
    row: int,
    issues: list[ValidationIssue],
) -> Decimal | None:
    if isinstance(value, bool) or value in (None, ""):
        issues.append(
            ValidationIssue("missing_or_invalid_number", f"{field} must be numeric", field, row)
        )
        return None
    try:
        number = Decimal(str(value).replace(",", ""))
    except InvalidOperation:
        issues.append(
            ValidationIssue("missing_or_invalid_number", f"{field} must be numeric", field, row)
        )
        return None
    if not number.is_finite():
        issues.append(ValidationIssue("invalid_number", f"{field} must be finite", field, row))
        return None
    return number


def _date_value(
    value: Any,
    field: str,
    row: int,
    issues: list[ValidationIssue],
) -> date | None:
    if isinstance(value, bool) or value in (None, ""):
        issues.append(ValidationIssue("missing_date", f"{field} must contain a date", field, row))
        return None
    if isinstance(value, (int, float)):
        if not math.isfinite(value) or value < 1:
            issues.append(ValidationIssue("invalid_date", f"{field} is invalid", field, row))
            return None
        return date(1899, 12, 30) + timedelta(days=int(value))
    text = str(value).strip()
    for pattern in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m", "%Y/%m"):
        try:
            return datetime.strptime(text, pattern).date().replace(day=1)
        except ValueError:
            continue
    issues.append(ValidationIssue("invalid_date", f"{field} is invalid", field, row))
    return None

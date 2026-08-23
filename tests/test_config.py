from datetime import date
from pathlib import Path

import pytest

from member_health_report.config import (
    ConfigurationError,
    Settings,
    extract_spreadsheet_id,
    parse_as_of_month,
)


def test_extract_spreadsheet_id_from_google_url() -> None:
    spreadsheet_id = "1abcdefghijklmnopqrstuvwxyzABCDE"
    assert (
        extract_spreadsheet_id(f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit")
        == spreadsheet_id
    )


@pytest.mark.parametrize(
    "value",
    [
        "http://docs.google.com/spreadsheets/d/1abcdefghijklmnopqrstuvwxyzABCDE/edit",
        "https://example.com/spreadsheets/d/1abcdefghijklmnopqrstuvwxyzABCDE/edit",
        "short",
    ],
)
def test_rejects_untrusted_or_invalid_spreadsheet(value: str) -> None:
    with pytest.raises(ConfigurationError):
        extract_spreadsheet_id(value)


def test_parse_as_of_month() -> None:
    assert parse_as_of_month("2026-05") == date(2026, 5, 1)
    assert parse_as_of_month("") is None


@pytest.mark.parametrize("value", ["2026-5", "2026-13", "May 2026"])
def test_rejects_invalid_month(value: str) -> None:
    with pytest.raises(ConfigurationError):
        parse_as_of_month(value)


def test_settings_safe_summary_does_not_expose_private_values(tmp_path: Path) -> None:
    settings = Settings.from_values(
        spreadsheet="1abcdefghijklmnopqrstuvwxyzABCDE",
        template_file_id="template-file-12345",
        client_name="Private Client",
        as_of_month="2026-05",
        output_dir=str(tmp_path),
        oauth_client_secret_path="/private/client.json",
        oauth_token_path="/private/token.json",
    )
    serialized = str(settings.safe_summary())
    assert "Private Client" not in serialized
    assert "1abcdefghijklmnopqrstuvwxyzABCDE" not in serialized
    assert "/private/" not in serialized
    assert settings.safe_summary()["as_of_month"] == "2026-05"


@pytest.mark.parametrize("client_name", ["unsafe/name", "unsafe:name", "trailing."])
def test_rejects_client_names_that_are_not_portable_filenames(
    tmp_path: Path, client_name: str
) -> None:
    with pytest.raises(ConfigurationError, match="filename"):
        Settings.from_values(
            spreadsheet="1abcdefghijklmnopqrstuvwxyzABCDE",
            template_file_id="template-file-12345",
            client_name=client_name,
            as_of_month=None,
            output_dir=str(tmp_path),
        )

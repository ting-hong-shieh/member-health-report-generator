"""Configuration parsing that avoids exposing private values in logs."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

_SPREADSHEET_ID_RE = re.compile(r"^[A-Za-z0-9_-]{20,}$")
_DRIVE_FILE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{10,}$")
_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")


class ConfigurationError(ValueError):
    """Raised when operator-supplied configuration is invalid or incomplete."""


def parse_as_of_month(value: str | None) -> date | None:
    """Parse YYYY-MM into a canonical first-of-month date."""
    if value is None or not value.strip():
        return None
    match = _MONTH_RE.fullmatch(value.strip())
    if match is None:
        raise ConfigurationError("as_of_month must use YYYY-MM format")
    year, month = (int(part) for part in match.groups())
    try:
        return date(year, month, 1)
    except ValueError as error:
        raise ConfigurationError("as_of_month is not a valid calendar month") from error


def extract_spreadsheet_id(value: str) -> str:
    """Accept a Google Sheets URL or a bare spreadsheet ID."""
    candidate = value.strip()
    if not candidate:
        raise ConfigurationError("spreadsheet is required")
    if "://" in candidate:
        parsed = urlparse(candidate)
        if parsed.scheme != "https" or parsed.hostname not in {
            "docs.google.com",
            "drive.google.com",
        }:
            raise ConfigurationError("spreadsheet URL must be an HTTPS Google URL")
        parts = [part for part in parsed.path.split("/") if part]
        try:
            candidate = parts[parts.index("d") + 1]
        except (ValueError, IndexError) as error:
            raise ConfigurationError("spreadsheet URL does not contain a file ID") from error
    if _SPREADSHEET_ID_RE.fullmatch(candidate) is None:
        raise ConfigurationError("spreadsheet ID contains unexpected characters or is too short")
    return candidate


def _required(value: str | None, name: str) -> str:
    if value is None or not value.strip():
        raise ConfigurationError(f"{name} is required")
    return value.strip()


@dataclass(frozen=True, slots=True)
class Settings:
    """Validated operator configuration."""

    spreadsheet_id: str
    template_file_id: str
    client_name: str
    as_of_month: date | None
    output_dir: Path
    p4_layout_path: Path | None = None
    oauth_client_secret_path: Path | None = None
    oauth_token_path: Path | None = None

    @classmethod
    def from_values(
        cls,
        *,
        spreadsheet: str | None,
        template_file_id: str | None,
        client_name: str | None,
        as_of_month: str | None,
        output_dir: str | None,
        oauth_client_secret_path: str | None = None,
        oauth_token_path: str | None = None,
        p4_layout_path: str | None = None,
    ) -> Settings:
        template_id = _required(template_file_id, "template_file_id")
        if _DRIVE_FILE_ID_RE.fullmatch(template_id) is None:
            raise ConfigurationError(
                "template_file_id contains unexpected characters or is too short"
            )
        client = _required(client_name, "client_name")
        if any(char in client for char in '<>:"/\\|?*\x00') or client.endswith((".", " ")):
            raise ConfigurationError(
                "client_name contains characters unsafe for an output filename"
            )
        output = Path(output_dir or "output").expanduser()
        if output.exists() and not output.is_dir():
            raise ConfigurationError("output_dir exists and is not a directory")
        return cls(
            spreadsheet_id=extract_spreadsheet_id(_required(spreadsheet, "spreadsheet")),
            template_file_id=template_id,
            client_name=client,
            as_of_month=parse_as_of_month(as_of_month),
            output_dir=output,
            p4_layout_path=_optional_path(p4_layout_path),
            oauth_client_secret_path=_optional_path(oauth_client_secret_path),
            oauth_token_path=_optional_path(oauth_token_path),
        )

    @classmethod
    def from_environment(cls) -> Settings:
        return cls.from_values(
            spreadsheet=os.getenv("MHR_SPREADSHEET"),
            template_file_id=os.getenv("MHR_TEMPLATE_FILE_ID"),
            client_name=os.getenv("MHR_CLIENT_NAME"),
            as_of_month=os.getenv("MHR_AS_OF_MONTH"),
            output_dir=os.getenv("MHR_OUTPUT_DIR"),
            oauth_client_secret_path=os.getenv("MHR_OAUTH_CLIENT_SECRET_PATH"),
            oauth_token_path=os.getenv("MHR_OAUTH_TOKEN_PATH"),
            p4_layout_path=os.getenv("MHR_P4_LAYOUT_PATH"),
        )

    def safe_summary(self) -> dict[str, str | bool | None]:
        """Return configuration metadata without identifiers, names, or file paths."""
        return {
            "spreadsheet_configured": bool(self.spreadsheet_id),
            "template_configured": bool(self.template_file_id),
            "client_name_configured": bool(self.client_name),
            "as_of_month": self.as_of_month.strftime("%Y-%m") if self.as_of_month else None,
            "oauth_client_secret_configured": self.oauth_client_secret_path is not None,
            "oauth_token_configured": self.oauth_token_path is not None,
            "p4_layout_configured": self.p4_layout_path is not None,
        }


def _optional_path(value: str | None) -> Path | None:
    return Path(value).expanduser() if value and value.strip() else None

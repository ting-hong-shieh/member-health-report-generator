"""Read-only Google OAuth credentials."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore[import-untyped]

READ_ONLY_SCOPES = (
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
)


class AuthenticationError(RuntimeError):
    """Raised when read-only Google credentials cannot be loaded."""


def load_credentials(client_secret_path: Path, token_path: Path) -> Credentials:
    """Load, refresh, or create read-only OAuth credentials."""
    credentials: Credentials | None = None
    if token_path.exists():
        credentials = Credentials.from_authorized_user_file(  # type: ignore[no-untyped-call]
            str(token_path), READ_ONLY_SCOPES
        )
    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())  # type: ignore[no-untyped-call]
    if not credentials or not credentials.valid:
        if not client_secret_path.is_file():
            raise AuthenticationError("OAuth client secret file was not found")
        flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_path), READ_ONLY_SCOPES)
        credentials = flow.run_local_server(port=0)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=token_path.parent,
            prefix=f".{token_path.name}.",
            delete=False,
        ) as temporary:
            temporary.write(credentials.to_json())
            temporary_path = Path(temporary.name)
        temporary_path.chmod(0o600)
        os.replace(temporary_path, token_path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return credentials

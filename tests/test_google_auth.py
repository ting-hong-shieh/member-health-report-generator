from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from member_health_report.google_auth import READ_ONLY_SCOPES, AuthenticationError, load_credentials


def test_missing_client_secret_raises_without_writing_token(tmp_path: Path) -> None:
    token_path = tmp_path / "token.json"
    with pytest.raises(AuthenticationError, match="not found"):
        load_credentials(tmp_path / "missing.json", token_path)
    assert not token_path.exists()


def test_new_credentials_use_only_read_only_scopes(tmp_path: Path) -> None:
    client_path = tmp_path / "client.json"
    token_path = tmp_path / "state" / "token.json"
    client_path.write_text("{}", encoding="utf-8")
    credentials = MagicMock(valid=True)
    credentials.to_json.return_value = '{"safe": true}'
    flow = MagicMock()
    flow.run_local_server.return_value = credentials

    with patch(
        "member_health_report.google_auth.InstalledAppFlow.from_client_secrets_file",
        return_value=flow,
    ) as factory:
        result = load_credentials(client_path, token_path)

    assert result is credentials
    factory.assert_called_once_with(str(client_path), READ_ONLY_SCOPES)
    assert token_path.read_text(encoding="utf-8") == '{"safe": true}'


def test_expired_credentials_are_refreshed(tmp_path: Path) -> None:
    token_path = tmp_path / "token.json"
    token_path.write_text("{}", encoding="utf-8")
    credentials = MagicMock(expired=True, refresh_token="refresh", valid=True)
    credentials.to_json.return_value = "{}"

    with patch(
        "member_health_report.google_auth.Credentials.from_authorized_user_file",
        return_value=credentials,
    ):
        load_credentials(tmp_path / "unused.json", token_path)

    credentials.refresh.assert_called_once()

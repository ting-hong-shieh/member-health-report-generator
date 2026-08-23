from unittest.mock import patch

from member_health_report.cli import main


def test_check_config_reports_only_safe_metadata(capsys: object) -> None:
    result = main(
        [
            "check-config",
            "--spreadsheet",
            "1abcdefghijklmnopqrstuvwxyzABCDE",
            "--template-file-id",
            "template-file-12345",
            "--client-name",
            "Private Client",
        ]
    )
    assert result == 0
    output = capsys.readouterr().out  # type: ignore[attr-defined]
    assert '"spreadsheet_configured": true' in output
    assert "Private Client" not in output


def test_check_config_returns_error_for_missing_values(monkeypatch: object, capsys: object) -> None:
    for name in ("MHR_SPREADSHEET", "MHR_TEMPLATE_FILE_ID", "MHR_CLIENT_NAME"):
        monkeypatch.delenv(name, raising=False)  # type: ignore[attr-defined]
    assert main(["check-config"]) == 2
    assert "error:" in capsys.readouterr().err  # type: ignore[attr-defined]


def test_auth_uses_environment_paths(monkeypatch: object, capsys: object) -> None:
    monkeypatch.setenv("MHR_OAUTH_CLIENT_SECRET_PATH", "/private/client.json")  # type: ignore[attr-defined]
    monkeypatch.setenv("MHR_OAUTH_TOKEN_PATH", "/private/token.json")  # type: ignore[attr-defined]
    with patch("member_health_report.cli.load_credentials") as loader:
        assert main(["auth"]) == 0
    loader.assert_called_once()
    assert "credentials are ready" in capsys.readouterr().out  # type: ignore[attr-defined]

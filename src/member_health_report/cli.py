"""Command-line interface for report generation."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from member_health_report.config import ConfigurationError, Settings
from member_health_report.google_auth import AuthenticationError, load_credentials


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="member-health-report")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check-config", help="validate report configuration")
    _add_report_options(check)

    auth = subparsers.add_parser("auth", help="create or refresh read-only Google credentials")
    auth.add_argument("--client-secret-path")
    auth.add_argument("--token-path")
    return parser


def _add_report_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--spreadsheet")
    parser.add_argument("--template-file-id")
    parser.add_argument("--client-name")
    parser.add_argument("--as-of-month")
    parser.add_argument("--output-dir")


def _settings_from_args(args: argparse.Namespace) -> Settings:
    return Settings.from_values(
        spreadsheet=args.spreadsheet or os.getenv("MHR_SPREADSHEET"),
        template_file_id=args.template_file_id or os.getenv("MHR_TEMPLATE_FILE_ID"),
        client_name=args.client_name or os.getenv("MHR_CLIENT_NAME"),
        as_of_month=args.as_of_month or os.getenv("MHR_AS_OF_MONTH"),
        output_dir=args.output_dir or os.getenv("MHR_OUTPUT_DIR"),
        oauth_client_secret_path=os.getenv("MHR_OAUTH_CLIENT_SECRET_PATH"),
        oauth_token_path=os.getenv("MHR_OAUTH_TOKEN_PATH"),
    )


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "check-config":
            settings = _settings_from_args(args)
            print(json.dumps(settings.safe_summary(), ensure_ascii=False, sort_keys=True))
            return 0
        if args.command == "auth":
            client_path = args.client_secret_path or os.getenv("MHR_OAUTH_CLIENT_SECRET_PATH")
            token_path = args.token_path or os.getenv("MHR_OAUTH_TOKEN_PATH")
            if not client_path or not token_path:
                raise ConfigurationError(
                    "auth requires OAuth client-secret and token paths from options or environment"
                )
            load_credentials(Path(client_path).expanduser(), Path(token_path).expanduser())
            print("Read-only Google credentials are ready.")
            return 0
    except (AuthenticationError, ConfigurationError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

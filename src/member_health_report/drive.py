"""Read-only Google Drive template download."""

from __future__ import annotations

import io
import os
import tempfile
from pathlib import Path
from typing import Any, Protocol, cast

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build  # type: ignore[import-untyped]
from googleapiclient.errors import HttpError  # type: ignore[import-untyped]
from googleapiclient.http import MediaIoBaseDownload  # type: ignore[import-untyped]


class DriveDownloadError(RuntimeError):
    """Raised when the configured private template cannot be downloaded."""


class _FilesResource(Protocol):
    def get_media(self, **kwargs: Any) -> Any: ...


class DriveService(Protocol):
    def files(self) -> _FilesResource: ...


class DriveTemplateDownloader:
    def __init__(self, credentials: Credentials | None = None, service: DriveService | None = None):
        if service is None and credentials is None:
            raise ValueError("credentials or an injected Drive service is required")
        self._service = service or cast(
            DriveService,
            build("drive", "v3", credentials=credentials, cache_discovery=False),
        )

    def download(self, file_id: str, destination: Path) -> None:
        try:
            request = self._service.files().get_media(fileId=file_id, acknowledgeAbuse=False)
            buffer = io.BytesIO()
            downloader = MediaIoBaseDownload(buffer, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        except (HttpError, OSError):
            raise DriveDownloadError(
                "PPTX template could not be downloaded; check the file ID and read access"
            ) from None
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=destination.parent,
                prefix=f".{destination.name}.",
                delete=False,
            ) as temporary:
                temporary.write(buffer.getvalue())
                temporary_path = Path(temporary.name)
            os.replace(temporary_path, destination)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

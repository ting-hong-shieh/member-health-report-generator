import json
import shutil
from pathlib import Path
from typing import cast
from unittest.mock import patch

from member_health_report.config import Settings
from member_health_report.drive import DriveTemplateDownloader
from member_health_report.fonts import FontSelection
from member_health_report.report import generate_p4_report
from member_health_report.sheets import GoogleSheetsReader
from tests.test_layout import _layout_data
from tests.test_pptx_renderer import _template
from tests.test_sheets import _data_row, _header, _Service


class _TemplateDownloader:
    def __init__(self, template: Path) -> None:
        self.template = template

    def download(self, file_id: str, destination: Path) -> None:
        shutil.copyfile(self.template, destination)


def test_end_to_end_report_creates_all_expected_assets(tmp_path: Path) -> None:
    template = tmp_path / "private-template.pptx"
    _template(template)
    layout_path = tmp_path / "layout.json"
    layout_path.write_text(json.dumps(_layout_data()), encoding="utf-8")
    settings = Settings.from_values(
        spreadsheet="1abcdefghijklmnopqrstuvwxyzABCDE",
        template_file_id="template-file-12345",
        client_name="示例客戶",
        as_of_month="2026-05",
        output_dir=str(tmp_path / "output"),
        p4_layout_path=str(layout_path),
    )
    reader = GoogleSheetsReader(service=_Service([_header(), _data_row()]))
    with patch(
        "member_health_report.report.select_report_font",
        return_value=FontSelection("Arial Unicode MS", None),
    ):
        generated = generate_p4_report(
            settings=settings,
            reader=reader,
            downloader=cast(DriveTemplateDownloader, _TemplateDownloader(template)),
        )
    for path in (
        generated.presentation,
        generated.chart,
        generated.metrics,
        generated.readiness,
        generated.run_log,
    ):
        assert path.is_file()
    metrics = json.loads(generated.metrics.read_text(encoding="utf-8"))
    assert metrics["points"][0]["revenue"] == "1000"
    readiness = json.loads(generated.readiness.read_text(encoding="utf-8"))
    assert readiness[0]["ready"] is True
    run_log = generated.run_log.read_text(encoding="utf-8")
    assert "示例客戶" not in run_log
    assert "1abcdefghijklmnopqrstuvwxyzABCDE" not in run_log

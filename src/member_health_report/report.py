"""End-to-end P4 output orchestration after the readiness gate."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from member_health_report.chart import render_p4_chart
from member_health_report.config import ConfigurationError, Settings
from member_health_report.drive import DriveTemplateDownloader
from member_health_report.fonts import select_report_font
from member_health_report.layout import P4Layout
from member_health_report.models import MonthKey
from member_health_report.narrative import build_revenue_narrative
from member_health_report.pipeline import prepare_p4
from member_health_report.pptx_renderer import render_p4_slide
from member_health_report.sheets import GoogleSheetsReader


@dataclass(frozen=True, slots=True)
class GeneratedReport:
    presentation: Path
    chart: Path
    metrics: Path
    readiness: Path
    run_log: Path


def generate_p4_report(
    *,
    settings: Settings,
    reader: GoogleSheetsReader,
    downloader: DriveTemplateDownloader,
) -> GeneratedReport:
    if settings.p4_layout_path is None:
        raise ConfigurationError("p4_layout_path is required for generation")
    layout = P4Layout.load(settings.p4_layout_path)
    requested = MonthKey.from_date(settings.as_of_month) if settings.as_of_month else None

    # Data and readiness must succeed before an output directory or chart is created.
    prepared = prepare_p4(reader, settings.spreadsheet_id, requested)
    output_dir = settings.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    readiness_path = output_dir / "page_readiness.json"
    metrics_path = output_dir / "metrics.json"
    _write_json(readiness_path, [entry.as_dict() for entry in prepared.readiness])
    _write_json(metrics_path, prepared.metrics.as_dict())

    font = select_report_font()
    chart_path = output_dir / "p4_revenue_overview.png"
    render_p4_chart(prepared.metrics, chart_path, layout, font)
    narrative = build_revenue_narrative(prepared.metrics)
    presentation_path = output_dir / f"{settings.client_name}_會員健檢簡報.pptx"
    with tempfile.TemporaryDirectory(prefix="mhr-template-") as temporary_dir:
        template_path = Path(temporary_dir) / "template.pptx"
        downloader.download(settings.template_file_id, template_path)
        render_p4_slide(
            template_path=template_path,
            output_path=presentation_path,
            chart_path=chart_path,
            narrative=narrative,
            layout=layout,
            font=font,
        )
    run_log_path = output_dir / "run_log.json"
    _write_json(
        run_log_path,
        {
            "status": "success",
            "page": "P4",
            "as_of_month": str(prepared.metrics.as_of_month),
            "source_row_count": len(prepared.metrics.points),
            "mapping_version": prepared.metrics.mapping_version,
            "font_family": font.family,
            "warnings": [font.warning] if font.warning else [],
            "assets_created": {
                "metrics": True,
                "readiness": True,
                "chart": True,
                "presentation": True,
            },
        },
    )
    return GeneratedReport(
        presentation=presentation_path,
        chart=chart_path,
        metrics=metrics_path,
        readiness=readiness_path,
        run_log=run_log_path,
    )


def _write_json(path: Path, value: Any) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as temporary:
            json.dump(value, temporary, ensure_ascii=False, indent=2, sort_keys=True)
            temporary.write("\n")
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

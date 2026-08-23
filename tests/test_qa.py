import json
import subprocess
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from pptx import Presentation
from pptx.util import Inches

from member_health_report.fonts import FontSelection
from member_health_report.pptx_renderer import render_p4_slide
from member_health_report.qa import compare_chart_to_golden, render_pptx_to_pngs, run_p4_qa
from tests.test_pptx_renderer import _layout, _template


def _qa_files(tmp_path: Path) -> tuple[Path, Path, Path, Path, Path]:
    template = tmp_path / "template.pptx"
    output = tmp_path / "output.pptx"
    chart = tmp_path / "chart.png"
    metrics = tmp_path / "metrics.json"
    readiness = tmp_path / "readiness.json"
    _template(template)
    Image.new("RGB", (2200, 1200), "white").save(chart)
    metrics.write_text(json.dumps({"as_of_month": "2026-05"}), encoding="utf-8")
    readiness.write_text(
        json.dumps([{"page": "P4", "as_of_month": "2026-05", "ready": True}]),
        encoding="utf-8",
    )
    render_p4_slide(
        template_path=template,
        output_path=output,
        chart_path=chart,
        narrative="第一行。\n第二行。\n第三行。",
        layout=_layout(),
        font=FontSelection("Microsoft JhengHei", None),
    )
    return template, output, chart, metrics, readiness


def test_qa_passes_checked_anonymized_presentation(tmp_path: Path) -> None:
    template, output, chart, metrics, readiness = _qa_files(tmp_path)
    report = run_p4_qa(
        template_path=template,
        presentation_path=output,
        chart_path=chart,
        metrics_path=metrics,
        readiness_path=readiness,
        layout=_layout(),
        font_warning=None,
        render_dir=None,
    )
    assert report.passed
    assert "P4 QA: PASS" in report.human_summary()


def test_qa_fails_when_protected_template_text_changes(tmp_path: Path) -> None:
    template, output, chart, metrics, readiness = _qa_files(tmp_path)
    presentation = Presentation(str(output))
    footer = next(
        shape for shape in presentation.slides[3].shapes if shape.name == "PROTECTED_FOOTER"
    )
    footer.text = "Changed footer"
    presentation.save(str(output))
    report = run_p4_qa(
        template_path=template,
        presentation_path=output,
        chart_path=chart,
        metrics_path=metrics,
        readiness_path=readiness,
        layout=_layout(),
        font_warning=None,
        render_dir=None,
    )
    assert not report.passed
    assert "protected_content_changed" in {finding.code for finding in report.errors}


def test_qa_fails_when_chart_covers_protected_content(tmp_path: Path) -> None:
    template = tmp_path / "template.pptx"
    _template(template)
    presentation = Presentation(str(template))
    protected = presentation.slides[3].shapes.add_textbox(
        Inches(1), Inches(2), Inches(1), Inches(0.5)
    )
    protected.name = "PROTECTED_NOTE"
    protected.text = "Keep"
    presentation.save(str(template))
    output = tmp_path / "output.pptx"
    chart = tmp_path / "chart.png"
    Image.new("RGB", (2200, 1200), "white").save(chart)
    metrics = tmp_path / "metrics.json"
    readiness = tmp_path / "readiness.json"
    metrics.write_text('{"as_of_month":"2026-05"}', encoding="utf-8")
    readiness.write_text('[{"page":"P4","as_of_month":"2026-05","ready":true}]', encoding="utf-8")
    render_p4_slide(
        template_path=template,
        output_path=output,
        chart_path=chart,
        narrative="第一行。\n第二行。\n第三行。",
        layout=_layout(),
        font=FontSelection("Microsoft JhengHei", None),
    )
    report = run_p4_qa(
        template_path=template,
        presentation_path=output,
        chart_path=chart,
        metrics_path=metrics,
        readiness_path=readiness,
        layout=_layout(),
        font_warning=None,
        render_dir=None,
    )
    assert "chart_covers_protected_content" in {finding.code for finding in report.errors}


def test_visual_difference_is_a_warning(tmp_path: Path) -> None:
    golden = tmp_path / "golden.png"
    changed = tmp_path / "changed.png"
    Image.new("RGB", (100, 100), "white").save(golden)
    Image.new("RGB", (100, 100), "black").save(changed)
    finding = compare_chart_to_golden(changed, golden)
    assert finding is not None
    assert finding.severity == "warning"
    assert finding.code == "visual_difference"


def test_qa_fails_when_metrics_and_readiness_months_differ(tmp_path: Path) -> None:
    template, output, chart, metrics, readiness = _qa_files(tmp_path)
    readiness.write_text('[{"page":"P4","as_of_month":"2026-04","ready":true}]', encoding="utf-8")
    report = run_p4_qa(
        template_path=template,
        presentation_path=output,
        chart_path=chart,
        metrics_path=metrics,
        readiness_path=readiness,
        layout=_layout(),
        font_warning="Noto Sans is unavailable",
        render_dir=None,
    )
    codes = {finding.code for finding in report.errors}
    assert "period_mismatch" in codes
    assert report.warnings[0].code == "font_fallback"


def test_qa_fails_when_managed_text_extends_outside_slide(tmp_path: Path) -> None:
    template, output, chart, metrics, readiness = _qa_files(tmp_path)
    presentation = Presentation(str(output))
    analysis = next(
        shape for shape in presentation.slides[3].shapes if shape.name == "P4_ANALYSIS_MANAGED"
    )
    analysis.left = Inches(13)
    presentation.save(str(output))
    report = run_p4_qa(
        template_path=template,
        presentation_path=output,
        chart_path=chart,
        metrics_path=metrics,
        readiness_path=readiness,
        layout=_layout(),
        font_warning=None,
        render_dir=None,
    )
    assert {"analysis_out_of_bounds", "object_outside_slide"}.issubset(
        {finding.code for finding in report.errors}
    )


def test_missing_local_render_tools_are_a_warning(tmp_path: Path) -> None:
    presentation = tmp_path / "report.pptx"
    presentation.write_bytes(b"not-used")
    with patch("member_health_report.qa.shutil.which", return_value=None):
        count, finding = render_pptx_to_pngs(presentation, tmp_path / "renders")
    assert count == 0
    assert finding is not None
    assert finding.severity == "warning"
    assert finding.code == "render_tool_unavailable"


def test_renderer_uses_isolated_libreoffice_profile(tmp_path: Path) -> None:
    presentation = tmp_path / "report.pptx"
    presentation.write_bytes(b"fixture")
    calls: list[list[str]] = []

    def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        calls.append(command)
        if "--convert-to" in command:
            output_dir = Path(command[command.index("--outdir") + 1])
            (output_dir / "report.pdf").write_bytes(b"pdf")
        else:
            Image.new("RGB", (100, 100), "white").save(f"{command[-1]}-1.png")
        return subprocess.CompletedProcess(command, 0)

    with (
        patch(
            "member_health_report.qa.shutil.which", side_effect=["/bin/soffice", "/bin/pdftoppm"]
        ),
        patch("member_health_report.qa.subprocess.run", side_effect=fake_run),
    ):
        count, finding = render_pptx_to_pngs(presentation, tmp_path / "renders")
    assert count == 1
    assert finding is None
    assert any(argument.startswith("-env:UserInstallation=file://") for argument in calls[0])

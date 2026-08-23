"""Structural, visual, and provenance QA for the generated P4 presentation."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageStat
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from member_health_report.layout import Bounds, P4Layout


@dataclass(frozen=True, slots=True)
class QaFinding:
    severity: str
    code: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"severity": self.severity, "code": self.code, "message": self.message}


@dataclass(frozen=True, slots=True)
class QaReport:
    as_of_month: str
    errors: tuple[QaFinding, ...]
    warnings: tuple[QaFinding, ...]
    checks: tuple[str, ...]
    rendered_slide_count: int

    @property
    def passed(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, Any]:
        return {
            "page": "P4",
            "as_of_month": self.as_of_month,
            "status": "pass" if self.passed else "fail",
            "errors": [finding.as_dict() for finding in self.errors],
            "warnings": [finding.as_dict() for finding in self.warnings],
            "checks": list(self.checks),
            "rendered_slide_count": self.rendered_slide_count,
        }

    def human_summary(self) -> str:
        lines = [
            f"P4 QA: {'PASS' if self.passed else 'FAIL'}",
            f"Reporting month: {self.as_of_month}",
            f"Checks completed: {len(self.checks)}",
            f"Rendered slides: {self.rendered_slide_count}",
            f"Blocking errors: {len(self.errors)}",
            f"Warnings: {len(self.warnings)}",
        ]
        if self.errors:
            lines.append("\nBlocking errors:")
            lines.extend(f"- [{finding.code}] {finding.message}" for finding in self.errors)
        if self.warnings:
            lines.append("\nWarnings:")
            lines.extend(f"- [{finding.code}] {finding.message}" for finding in self.warnings)
        if self.passed:
            lines.append("\nThe generated P4 passed the blocking structural and data checks.")
        else:
            lines.append("\nDo not deliver this presentation until the blocking errors are fixed.")
        return "\n".join(lines) + "\n"


class QaValidationError(RuntimeError):
    """Raised after a QA report records one or more blocking failures."""


def run_p4_qa(
    *,
    template_path: Path,
    presentation_path: Path,
    chart_path: Path,
    metrics_path: Path,
    readiness_path: Path,
    layout: P4Layout,
    font_warning: str | None,
    render_dir: Path | None,
    golden_chart_path: Path | None = None,
) -> QaReport:
    errors: list[QaFinding] = []
    warnings: list[QaFinding] = []
    checks: list[str] = []
    metrics = _read_json(metrics_path, "metrics", errors)
    readiness = _read_json(readiness_path, "readiness", errors)
    as_of_month = (
        str(metrics.get("as_of_month", "unknown")) if isinstance(metrics, dict) else "unknown"
    )
    _validate_data_alignment(metrics, readiness, errors)
    checks.append("metrics and readiness use one reporting month")

    rendered_count = 0
    if not template_path.is_file() or not presentation_path.is_file():
        errors.append(
            QaFinding("error", "missing_presentation", "Template or output PPTX is missing.")
        )
    else:
        _validate_presentation(template_path, presentation_path, layout, errors)
        checks.extend(
            (
                "slide count and dimensions match the template",
                "protected P4 elements are unchanged",
                "managed chart and analysis stay inside approved bounds",
                "required P4 title and analysis text are present",
            )
        )
    _validate_chart(chart_path, errors)
    checks.append("P4 chart is a high-resolution PNG")
    if golden_chart_path is not None:
        visual_finding = compare_chart_to_golden(chart_path, golden_chart_path)
        if visual_finding:
            warnings.append(visual_finding)
        else:
            checks.append("P4 chart matches the approved visual baseline")
    if font_warning:
        warnings.append(QaFinding("warning", "font_fallback", font_warning))
    if render_dir is not None and presentation_path.is_file():
        rendered_count, render_finding = render_pptx_to_pngs(presentation_path, render_dir)
        if render_finding:
            (errors if render_finding.severity == "error" else warnings).append(render_finding)
        elif rendered_count:
            try:
                expected_count = len(Presentation(str(presentation_path)).slides)
            except Exception:
                expected_count = 0
            if rendered_count != expected_count:
                errors.append(
                    QaFinding(
                        "error",
                        "rendered_slide_count_mismatch",
                        "Rendered image count does not match the presentation slide count.",
                    )
                )
            else:
                checks.append("all presentation slides rendered to PNG")
    return QaReport(
        as_of_month=as_of_month,
        errors=tuple(errors),
        warnings=tuple(warnings),
        checks=tuple(checks),
        rendered_slide_count=rendered_count,
    )


def render_pptx_to_pngs(presentation_path: Path, render_dir: Path) -> tuple[int, QaFinding | None]:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    pdftoppm = shutil.which("pdftoppm")
    if soffice is None or pdftoppm is None:
        return 0, QaFinding(
            "warning",
            "render_tool_unavailable",
            "LibreOffice or pdftoppm is unavailable; local slide rendering was skipped.",
        )
    render_dir.mkdir(parents=True, exist_ok=True)
    for stale_render in render_dir.glob("slide-*.png"):
        stale_render.unlink()
    try:
        with tempfile.TemporaryDirectory(prefix="mhr-render-") as temporary_dir:
            profile_path = Path(temporary_dir) / "libreoffice-profile"
            profile_path.mkdir()
            subprocess.run(  # noqa: S603 -- executable is resolved by shutil.which; no shell
                [
                    soffice,
                    f"-env:UserInstallation={profile_path.as_uri()}",
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    temporary_dir,
                    str(presentation_path),
                ],
                check=True,
                capture_output=True,
                timeout=120,
            )
            pdf_path = Path(temporary_dir) / f"{presentation_path.stem}.pdf"
            if not pdf_path.is_file():
                raise OSError("LibreOffice did not create a PDF")
            prefix = render_dir / "slide"
            subprocess.run(  # noqa: S603 -- executable is resolved by shutil.which; no shell
                [pdftoppm, "-png", "-r", "144", str(pdf_path), str(prefix)],
                check=True,
                capture_output=True,
                timeout=120,
            )
    except (OSError, subprocess.SubprocessError):
        return 0, QaFinding(
            "error",
            "presentation_render_failed",
            "The generated PPTX could not be rendered to images for local QA.",
        )
    rendered = sorted(render_dir.glob("slide-*.png"))
    try:
        for path in rendered:
            with Image.open(path) as image:
                image.verify()
    except OSError:
        return 0, QaFinding(
            "error",
            "invalid_slide_render",
            "One or more rendered slide images are invalid.",
        )
    return len(rendered), None


def compare_chart_to_golden(
    actual_path: Path, golden_path: Path, mean_channel_tolerance: float = 2.0
) -> QaFinding | None:
    try:
        with Image.open(actual_path).convert("RGB") as actual:
            with Image.open(golden_path).convert("RGB") as golden:
                if actual.size != golden.size:
                    return QaFinding(
                        "warning",
                        "visual_difference",
                        "P4 chart dimensions differ from the approved visual baseline.",
                    )
                difference = ImageChops.difference(actual, golden)
                mean_difference = sum(ImageStat.Stat(difference).mean) / 3
    except OSError:
        return QaFinding(
            "warning",
            "golden_comparison_unavailable",
            "P4 chart could not be compared with the approved visual baseline.",
        )
    if mean_difference > mean_channel_tolerance:
        return QaFinding(
            "warning",
            "visual_difference",
            "P4 chart differs from the approved visual baseline; inspect the rendered output.",
        )
    return None


def _validate_presentation(
    template_path: Path,
    presentation_path: Path,
    layout: P4Layout,
    errors: list[QaFinding],
) -> None:
    try:
        template = Presentation(str(template_path))
        output = Presentation(str(presentation_path))
    except Exception:
        errors.append(
            QaFinding("error", "invalid_pptx", "Template or output PPTX cannot be opened.")
        )
        return
    if len(template.slides) != len(output.slides):
        errors.append(
            QaFinding("error", "slide_count_changed", "Output slide count differs from template.")
        )
        return
    if template.slide_width != output.slide_width or template.slide_height != output.slide_height:
        errors.append(
            QaFinding(
                "error", "slide_dimensions_changed", "Output slide dimensions differ from template."
            )
        )
    if len(output.slides) < layout.slide_number:
        errors.append(QaFinding("error", "missing_p4", "Output does not contain slide P4."))
        return
    source_slide = template.slides[layout.slide_number - 1]
    output_slide = output.slides[layout.slide_number - 1]
    if _protected_fingerprints(source_slide, layout) != _protected_fingerprints(
        output_slide, layout
    ):
        errors.append(
            QaFinding(
                "error",
                "protected_content_changed",
                "One or more protected P4 template elements changed.",
            )
        )
    chart_shapes = [shape for shape in output_slide.shapes if shape.name == layout.chart_shape_name]
    analysis_shapes = [
        shape for shape in output_slide.shapes if shape.name == layout.analysis_shape_name
    ]
    if len(chart_shapes) != 1 or chart_shapes[0].shape_type != MSO_SHAPE_TYPE.PICTURE:
        errors.append(QaFinding("error", "missing_chart", "P4 managed chart image is missing."))
    elif not _matches_bounds(chart_shapes[0], layout.chart_bounds):
        errors.append(
            QaFinding("error", "chart_out_of_bounds", "P4 chart is outside approved bounds.")
        )
    if len(analysis_shapes) != 1 or not getattr(analysis_shapes[0], "has_text_frame", False):
        errors.append(
            QaFinding("error", "missing_analysis", "P4 managed analysis text is missing.")
        )
    else:
        analysis = analysis_shapes[0]
        if not _matches_bounds(analysis, layout.analysis_bounds):
            errors.append(
                QaFinding(
                    "error", "analysis_out_of_bounds", "P4 analysis is outside approved bounds."
                )
            )
        if len([line for line in analysis.text.splitlines() if line.strip()]) != 3:
            errors.append(
                QaFinding(
                    "error", "invalid_analysis", "P4 analysis must contain three non-empty lines."
                )
            )
    visible_text = "\n".join(
        shape.text for shape in output_slide.shapes if getattr(shape, "has_text_frame", False)
    )
    if layout.expected_title not in visible_text:
        errors.append(QaFinding("error", "missing_title", "Required P4 title is missing."))
    if output.slide_width is not None and output.slide_height is not None:
        for shape in output_slide.shapes:
            if (
                shape.left < 0
                or shape.top < 0
                or shape.left + shape.width > output.slide_width
                or shape.top + shape.height > output.slide_height
            ):
                errors.append(
                    QaFinding(
                        "error",
                        "object_outside_slide",
                        f"P4 object {shape.name!r} extends outside the slide.",
                    )
                )
    protected = [
        shape
        for shape in output_slide.shapes
        if shape.name not in {layout.chart_shape_name, layout.analysis_shape_name}
    ]
    for managed, name in ((chart_shapes, "chart"), (analysis_shapes, "analysis")):
        if managed and any(_overlaps(managed[0], shape) for shape in protected):
            errors.append(
                QaFinding(
                    "error",
                    f"{name}_covers_protected_content",
                    f"P4 {name} overlaps a protected template element.",
                )
            )


def _protected_fingerprints(slide: Any, layout: P4Layout) -> list[tuple[str, str]]:
    return [
        (shape.name, hashlib.sha256(shape._element.xml.encode("utf-8")).hexdigest())
        for shape in slide.shapes
        if shape.name not in {layout.chart_shape_name, layout.analysis_shape_name}
    ]


def _matches_bounds(shape: Any, bounds: Bounds, tolerance: int = 2) -> bool:
    expected = (bounds.left, bounds.top, bounds.width, bounds.height)
    actual = tuple(value / 914400 for value in (shape.left, shape.top, shape.width, shape.height))
    return all(
        abs(left - right) <= tolerance / 914400
        for left, right in zip(actual, expected, strict=True)
    )


def _overlaps(first: Any, second: Any) -> bool:
    return not (
        first.left + first.width <= second.left
        or second.left + second.width <= first.left
        or first.top + first.height <= second.top
        or second.top + second.height <= first.top
    )


def _validate_chart(path: Path, errors: list[QaFinding]) -> None:
    try:
        with Image.open(path) as image:
            if image.format != "PNG" or image.width < 2000 or image.height < 1000:
                raise ValueError
    except (OSError, ValueError):
        errors.append(
            QaFinding(
                "error", "invalid_chart_asset", "P4 chart is missing or below 2000×1000 pixels."
            )
        )


def _validate_data_alignment(metrics: Any, readiness: Any, errors: list[QaFinding]) -> None:
    if not isinstance(metrics, dict) or not isinstance(readiness, list):
        return
    p4_entries = [
        entry for entry in readiness if isinstance(entry, dict) and entry.get("page") == "P4"
    ]
    if len(p4_entries) != 1 or not p4_entries[0].get("ready"):
        errors.append(QaFinding("error", "p4_not_ready", "P4 readiness did not pass."))
        return
    if p4_entries[0].get("as_of_month") != metrics.get("as_of_month"):
        errors.append(
            QaFinding("error", "period_mismatch", "Metrics and readiness use different months.")
        )


def _read_json(path: Path, name: str, errors: list[QaFinding]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        errors.append(
            QaFinding("error", f"invalid_{name}", f"{name.title()} JSON is missing or invalid.")
        )
        return {}

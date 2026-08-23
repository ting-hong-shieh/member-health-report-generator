"""Preflight and edit only the configured managed objects on slide P4."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.enum.text import MSO_AUTO_SIZE, MSO_VERTICAL_ANCHOR
from pptx.util import Inches, Pt

from member_health_report.fonts import FontSelection
from member_health_report.layout import Bounds, P4Layout


class PresentationValidationError(RuntimeError):
    """Raised before or during editing when the template is unsafe to modify."""


def render_p4_slide(
    *,
    template_path: Path,
    output_path: Path,
    chart_path: Path,
    narrative: str,
    layout: P4Layout,
    font: FontSelection,
) -> None:
    if not template_path.is_file():
        raise PresentationValidationError("PPTX template was not found")
    if not chart_path.is_file():
        raise PresentationValidationError("P4 chart image was not found")
    source_digest = _sha256(template_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        presentation = Presentation(str(template_path))
    except Exception as error:
        raise PresentationValidationError("PPTX template could not be opened") from error
    if len(presentation.slides) < layout.slide_number:
        raise PresentationValidationError("PPTX template does not contain slide P4")
    if presentation.slide_width is None or presentation.slide_height is None:
        raise PresentationValidationError("PPTX template has no slide dimensions")
    slide_width = presentation.slide_width / Inches(1)
    slide_height = presentation.slide_height / Inches(1)
    layout.validate_slide_size(slide_width, slide_height)
    slide = presentation.slides[layout.slide_number - 1]
    visible_text = "\n".join(
        shape.text.strip()
        for shape in slide.shapes
        if getattr(shape, "has_text_frame", False) and shape.text.strip()
    )
    if layout.expected_title not in visible_text:
        raise PresentationValidationError("P4 expected title was not found")
    chart_targets = [shape for shape in slide.shapes if shape.name == layout.chart_shape_name]
    analysis_targets = [shape for shape in slide.shapes if shape.name == layout.analysis_shape_name]
    if len(chart_targets) != 1 or len(analysis_targets) != 1:
        raise PresentationValidationError(
            "P4 must contain exactly one configured chart target and analysis target"
        )
    analysis_shape = analysis_targets[0]
    if not getattr(analysis_shape, "has_text_frame", False):
        raise PresentationValidationError("configured P4 analysis target is not a text shape")
    _remove_shape(chart_targets[0])
    chart = slide.shapes.add_picture(str(chart_path), **_pptx_bounds(layout.chart_bounds))
    chart.name = layout.chart_shape_name
    _write_analysis(analysis_shape, narrative, layout.analysis_bounds, font)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=output_path.parent,
            prefix=f".{output_path.name}.",
            suffix=".pptx",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
        presentation.save(str(temporary_path))
        os.replace(temporary_path, output_path)
    except Exception as error:
        raise PresentationValidationError("generated PPTX could not be saved") from error
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    if _sha256(template_path) != source_digest:
        output_path.unlink(missing_ok=True)
        raise PresentationValidationError("source template changed during generation")


def _pptx_bounds(bounds: Bounds) -> dict[str, int]:
    return {
        "left": Inches(bounds.left),
        "top": Inches(bounds.top),
        "width": Inches(bounds.width),
        "height": Inches(bounds.height),
    }


def _remove_shape(shape: object) -> None:
    element = shape._element  # type: ignore[attr-defined]
    element.getparent().remove(element)


def _write_analysis(
    shape: object,
    narrative: str,
    bounds: Bounds,
    font: FontSelection,
) -> None:
    shape.left = Inches(bounds.left)  # type: ignore[attr-defined]
    shape.top = Inches(bounds.top)  # type: ignore[attr-defined]
    shape.width = Inches(bounds.width)  # type: ignore[attr-defined]
    shape.height = Inches(bounds.height)  # type: ignore[attr-defined]
    text_frame = shape.text_frame  # type: ignore[attr-defined]
    inherited_size = next(
        (
            run.font.size
            for paragraph in text_frame.paragraphs
            for run in paragraph.runs
            if run.font.size is not None
        ),
        Pt(14),
    )
    text_frame.clear()
    text_frame.word_wrap = True
    text_frame.auto_size = MSO_AUTO_SIZE.NONE
    text_frame.vertical_anchor = MSO_VERTICAL_ANCHOR.TOP
    for index, line in enumerate(narrative.splitlines()):
        paragraph = text_frame.paragraphs[0] if index == 0 else text_frame.add_paragraph()
        paragraph.text = line
        paragraph.font.name = font.family
        paragraph.font.size = inherited_size
        paragraph.space_after = Pt(6)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

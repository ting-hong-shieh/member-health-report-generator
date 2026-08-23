import hashlib
from pathlib import Path

import pytest
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Inches, Pt

from member_health_report.fonts import FontSelection
from member_health_report.layout import Bounds, P4Layout
from member_health_report.pptx_renderer import PresentationValidationError, render_p4_slide


def _layout() -> P4Layout:
    return P4Layout(
        slide_number=4,
        expected_title="營收趨勢總覽",
        chart_shape_name="P4_CHART_MANAGED",
        analysis_shape_name="P4_ANALYSIS_MANAGED",
        chart_bounds=Bounds(0.5, 1.5, 8, 5),
        analysis_bounds=Bounds(9, 2, 3.8, 2),
        revenue_colors=("#D74B4B", "#E7A33E", "#2F7F78"),
        member_bar_color="#D9D9D9",
    )


def _template(path: Path, title: str = "營收趨勢總覽") -> None:
    presentation = Presentation()
    presentation.slide_width = Inches(13.333)
    presentation.slide_height = Inches(7.5)
    blank = presentation.slide_layouts[6]
    for _ in range(4):
        presentation.slides.add_slide(blank)
    slide = presentation.slides[3]
    title_shape = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(6), Inches(0.6))
    title_shape.text = title
    protected = slide.shapes.add_textbox(Inches(0.5), Inches(7), Inches(3), Inches(0.3))
    protected.name = "PROTECTED_FOOTER"
    protected.text = "Protected footer"
    protected.text_frame.paragraphs[0].font.size = Pt(9)
    chart = slide.shapes.add_shape(1, Inches(0.5), Inches(1.5), Inches(8), Inches(5))
    chart.name = "P4_CHART_MANAGED"
    analysis = slide.shapes.add_textbox(Inches(9), Inches(2), Inches(3.8), Inches(2))
    analysis.name = "P4_ANALYSIS_MANAGED"
    analysis.text = "Old analysis"
    presentation.save(str(path))


def _png(path: Path) -> None:
    Image.new("RGB", (1200, 700), "white").save(path)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_replaces_only_managed_p4_content_and_preserves_source(tmp_path: Path) -> None:
    template = tmp_path / "template.pptx"
    output = tmp_path / "output.pptx"
    chart = tmp_path / "chart.png"
    _template(template)
    _png(chart)
    before = _digest(template)
    render_p4_slide(
        template_path=template,
        output_path=output,
        chart_path=chart,
        narrative="第一行。\n第二行。\n第三行。",
        layout=_layout(),
        font=FontSelection("Microsoft JhengHei", None),
    )
    assert _digest(template) == before
    slide = Presentation(str(output)).slides[3]
    by_name = {shape.name: shape for shape in slide.shapes}
    assert by_name["PROTECTED_FOOTER"].text == "Protected footer"
    assert by_name["P4_ANALYSIS_MANAGED"].text == "第一行。\n第二行。\n第三行。"
    assert by_name["P4_CHART_MANAGED"].shape_type == MSO_SHAPE_TYPE.PICTURE


def test_preflight_stops_when_expected_title_is_missing(tmp_path: Path) -> None:
    template = tmp_path / "template.pptx"
    output = tmp_path / "output.pptx"
    chart = tmp_path / "chart.png"
    _template(template, title="Changed title")
    _png(chart)
    with pytest.raises(PresentationValidationError, match="title"):
        render_p4_slide(
            template_path=template,
            output_path=output,
            chart_path=chart,
            narrative="text",
            layout=_layout(),
            font=FontSelection("Microsoft JhengHei", None),
        )
    assert not output.exists()

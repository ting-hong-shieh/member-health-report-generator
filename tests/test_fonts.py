from unittest.mock import patch

from member_health_report.fonts import select_report_font


def test_reports_approved_fallback_when_noto_is_missing() -> None:
    fake_fonts = [type("Font", (), {"name": "Microsoft JhengHei"})()]
    with patch("member_health_report.fonts.font_manager.fontManager.ttflist", fake_fonts):
        selection = select_report_font()
    assert selection.family == "Microsoft JhengHei"
    assert selection.warning is not None


def test_reports_unapproved_but_cjk_capable_emergency_fallback() -> None:
    fake_fonts = [type("Font", (), {"name": "PingFang TC"})()]
    with patch("member_health_report.fonts.font_manager.fontManager.ttflist", fake_fonts):
        selection = select_report_font()
    assert selection.family == "PingFang TC"
    assert "visual review" in str(selection.warning)

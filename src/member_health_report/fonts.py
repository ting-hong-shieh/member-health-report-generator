"""Font selection and explicit fallback reporting."""

from __future__ import annotations

from dataclasses import dataclass

from matplotlib import font_manager


@dataclass(frozen=True, slots=True)
class FontSelection:
    family: str
    warning: str | None


def select_report_font() -> FontSelection:
    installed = {font.name for font in font_manager.fontManager.ttflist}
    for preferred in ("Noto Sans CJK TC", "Noto Sans TC", "Noto Sans"):
        if preferred in installed:
            return FontSelection(preferred, None)
    if "Microsoft JhengHei" in installed:
        return FontSelection(
            "Microsoft JhengHei", "Noto Sans is unavailable; using Microsoft JhengHei"
        )
    for emergency in ("Arial Unicode MS", "PingFang TC", "Heiti TC"):
        if emergency in installed:
            return FontSelection(
                emergency,
                "Noto Sans and Microsoft JhengHei are unavailable; "
                f"using unapproved system fallback {emergency}; visual review is required",
            )
    return FontSelection(
        "DejaVu Sans",
        "Noto Sans and Microsoft JhengHei are unavailable; output requires visual font review",
    )

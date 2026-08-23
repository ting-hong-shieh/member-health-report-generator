"""Validated P4 layout configuration supplied with the private template."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from member_health_report.config import ConfigurationError

_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


@dataclass(frozen=True, slots=True)
class Bounds:
    left: float
    top: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.left + self.width

    @property
    def bottom(self) -> float:
        return self.top + self.height

    def validate(self, name: str) -> None:
        values = (self.left, self.top, self.width, self.height)
        if any(not isinstance(value, (int, float)) for value in values):
            raise ConfigurationError(f"{name} bounds must be numeric")
        if self.left < 0 or self.top < 0 or self.width <= 0 or self.height <= 0:
            raise ConfigurationError(f"{name} bounds must be positive and start on the slide")


@dataclass(frozen=True, slots=True)
class P4Layout:
    slide_number: int
    expected_title: str
    chart_shape_name: str
    analysis_shape_name: str
    chart_bounds: Bounds
    analysis_bounds: Bounds
    revenue_colors: tuple[str, str, str]
    member_bar_color: str

    @classmethod
    def load(cls, path: Path) -> P4Layout:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ConfigurationError("P4 layout file could not be read as JSON") from error
        if not isinstance(raw, dict):
            raise ConfigurationError("P4 layout must be a JSON object")
        try:
            colors = tuple(raw["revenue_colors"])
            layout = cls(
                slide_number=int(raw["slide_number"]),
                expected_title=_nonempty(raw["expected_title"], "expected_title"),
                chart_shape_name=_nonempty(raw["chart_shape_name"], "chart_shape_name"),
                analysis_shape_name=_nonempty(raw["analysis_shape_name"], "analysis_shape_name"),
                chart_bounds=_bounds(raw["chart_bounds_inches"]),
                analysis_bounds=_bounds(raw["analysis_bounds_inches"]),
                revenue_colors=cast(tuple[str, str, str], colors),
                member_bar_color=str(raw["member_bar_color"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ConfigurationError("P4 layout is missing a required value") from error
        layout.validate()
        return layout

    def validate(self) -> None:
        if self.slide_number != 4:
            raise ConfigurationError("P4 layout slide_number must be 4")
        if self.chart_shape_name == self.analysis_shape_name:
            raise ConfigurationError("managed chart and analysis shape names must be different")
        self.chart_bounds.validate("chart")
        self.analysis_bounds.validate("analysis")
        if len(self.revenue_colors) != 3 or any(
            _HEX_COLOR.fullmatch(color) is None for color in self.revenue_colors
        ):
            raise ConfigurationError("revenue_colors must contain exactly three hex colors")
        if _HEX_COLOR.fullmatch(self.member_bar_color) is None:
            raise ConfigurationError("member_bar_color must be a hex color")

    def validate_slide_size(self, width: float, height: float) -> None:
        for name, bounds in (
            ("chart", self.chart_bounds),
            ("analysis", self.analysis_bounds),
        ):
            if bounds.right > width or bounds.bottom > height:
                raise ConfigurationError(f"{name} bounds extend outside the slide")


def _nonempty(value: Any, name: str) -> str:
    result = str(value).strip()
    if not result:
        raise ConfigurationError(f"{name} must not be empty")
    return result


def _bounds(raw: Any) -> Bounds:
    if not isinstance(raw, dict):
        raise ConfigurationError("bounds must be JSON objects")
    return Bounds(
        left=float(raw["left"]),
        top=float(raw["top"]),
        width=float(raw["width"]),
        height=float(raw["height"]),
    )

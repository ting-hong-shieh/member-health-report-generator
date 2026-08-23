"""Deterministic high-resolution P4 combination chart."""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from member_health_report.fonts import FontSelection
from member_health_report.layout import P4Layout
from member_health_report.models import P4Metrics


def render_p4_chart(
    metrics: P4Metrics,
    output_path: Path,
    layout: P4Layout,
    font: FontSelection,
) -> None:
    periods = [str(point.period) for point in metrics.points]
    members = [point.member_count for point in metrics.points]
    total = [float(point.revenue) for point in metrics.points]
    online = [float(point.online_revenue) for point in metrics.points]
    offline = [float(point.offline_revenue) for point in metrics.points]
    positions = list(range(len(periods)))
    with plt.rc_context({"font.family": font.family, "axes.unicode_minus": False}):
        figure, member_axis = plt.subplots(figsize=(12, 6.4), dpi=200)
        revenue_axis = member_axis.twinx()
        member_axis.bar(
            positions,
            members,
            width=0.62,
            color=layout.member_bar_color,
            alpha=0.55,
            label="會員總數",
            zorder=1,
        )
        line_specs = (
            (total, layout.revenue_colors[0], "總營收", 2.8),
            (online, layout.revenue_colors[1], "線上營收", 2.0),
            (offline, layout.revenue_colors[2], "線下營收", 2.0),
        )
        for values, color, label, width in line_specs:
            revenue_axis.plot(
                positions,
                values,
                color=color,
                linewidth=width,
                marker="o",
                markersize=4,
                label=label,
                zorder=3,
            )
        if len(periods) <= 12:
            for position, value in zip(positions, total, strict=True):
                revenue_axis.annotate(
                    f"{value / 10000:,.1f}萬",
                    (position, value),
                    xytext=(0, 8),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8,
                    color=layout.revenue_colors[0],
                )
        tick_step = max(1, math.ceil(len(periods) / 12))
        visible_positions = positions[::tick_step]
        member_axis.set_xticks(
            visible_positions,
            [periods[position] for position in visible_positions],
            rotation=0,
        )
        member_axis.set_ylabel("會員總數")
        revenue_axis.set_ylabel("營收（NT$）")
        revenue_axis.yaxis.set_major_formatter(
            FuncFormatter(lambda value, _: f"{value / 10000:,.0f}萬")
        )
        member_axis.grid(axis="y", color="#E8E8E8", linewidth=0.8)
        member_axis.set_axisbelow(True)
        for axis in (member_axis, revenue_axis):
            axis.spines["top"].set_visible(False)
        handles1, labels1 = member_axis.get_legend_handles_labels()
        handles2, labels2 = revenue_axis.get_legend_handles_labels()
        member_axis.legend(
            handles1 + handles2,
            labels1 + labels2,
            loc="upper left",
            ncol=4,
            frameon=False,
        )
        figure.tight_layout(pad=1.2)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(
            output_path,
            dpi=200,
            bbox_inches="tight",
            facecolor="white",
            metadata={"Software": "member-health-report-generator"},
        )
        plt.close(figure)

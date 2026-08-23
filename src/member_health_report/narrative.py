"""Deterministic, metric-only revenue narrative for P4."""

from __future__ import annotations

from decimal import Decimal

from member_health_report.models import P4Metrics


def build_revenue_narrative(metrics: P4Metrics) -> str:
    current = metrics.points[-1]
    period_text = f"{current.period.year}年{current.period.month}月"
    if len(metrics.points) > 1:
        previous = metrics.points[-2]
        if previous.revenue == 0:
            comparison = "前月營收為零，因此不計算月增率"
        else:
            change = (current.revenue - previous.revenue) / previous.revenue * 100
            if change == 0:
                comparison = "與前月持平"
            else:
                direction = "成長" if change > 0 else "下降"
                comparison = f"較前月{direction}{abs(change):.1f}%"
    else:
        comparison = "目前沒有前月資料可比較"
    if current.revenue == 0:
        channel = "本月總營收為零，未計算通路占比"
    else:
        online_share = current.online_revenue / current.revenue * Decimal("100")
        offline_share = current.offline_revenue / current.revenue * Decimal("100")
        channel = f"線上營收占{online_share:.1f}%，線下營收占{offline_share:.1f}%"
    trend = _trend_sentence(metrics)
    return f"{period_text}總營收為 NT${current.revenue:,.0f}，{comparison}。\n{channel}。\n{trend}"


def _trend_sentence(metrics: P4Metrics) -> str:
    recent = metrics.points[-3:]
    if len(recent) < 3:
        return "累積月份不足三個月，暫不判定中期趨勢。"
    revenues = [point.revenue for point in recent]
    if revenues[0] < revenues[1] < revenues[2]:
        description = "連續上升"
    elif revenues[0] > revenues[1] > revenues[2]:
        description = "連續下降"
    else:
        description = "呈現波動"
    return f"近三個月總營收{description}。"

from mock_data import TIERS, CURRENCY_PAIRS, MULTI_EDGE_SOURCES

_B2B_DISCOUNT_BP  = 5   # B2B 体量承诺协议，给予额外折扣
_MIN_PROFIT_BUFFER = 8  # 在流动性成本之上至少保留的利润 BP


def get_tier(volume_usd: float) -> dict:
    for t in TIERS:
        if volume_usd >= t["min_volume"]:
            return t
    return TIERS[-1]


def calculate_quote(
    pair: str,
    volume_usd: float,
    biz_type: str = "B2C",
    competitor_bp: float | None = None,
) -> dict:
    cfg       = CURRENCY_PAIRS[pair]
    base_rate = cfg["base"]
    cost_bp   = cfg["cost_bp"]
    floor_bp  = cost_bp + _MIN_PROFIT_BUFFER

    tier      = get_tier(volume_usd)
    spread_bp = tier["spread_bp"]

    # B2B 客户：体量更可预期，给予额外 5 BP 折扣
    if biz_type == "B2B":
        spread_bp = max(spread_bp - _B2B_DISCOUNT_BP, floor_bp)

    competitor_note = ""
    adjusted = False
    if competitor_bp and competitor_bp < spread_bp:
        gap = spread_bp - competitor_bp
        if gap > 5:
            new_bp = max(competitor_bp + 3, floor_bp)
            if new_bp < spread_bp:
                spread_bp = new_bp
                competitor_note = (
                    f"竞品报价 {int(competitor_bp)} BP · "
                    f"建议调整至 {spread_bp} BP"
                    f"（成本底线 {floor_bp} BP，净利润保留 {spread_bp - cost_bp} BP）"
                )
                adjusted = True

    quote_rate = base_rate * (1 + spread_bp / 10_000)
    gross_rev  = volume_usd * spread_bp / 10_000
    profit_usd = volume_usd * (spread_bp - cost_bp) / 10_000
    margin_pct = (spread_bp - cost_bp) / spread_bp * 100

    return {
        "tier":          tier["tier"],
        "tier_label":    tier["label"],
        "tier_color":    tier["color"],
        "base_rate":     base_rate,
        "cost_bp":       cost_bp,
        "floor_bp":      floor_bp,
        "spread_bp":     spread_bp,
        "original_bp":   tier["spread_bp"],
        "quote_rate":    quote_rate,
        "gross_rev_usd": gross_rev,
        "profit_usd":    profit_usd,
        "margin_pct":    margin_pct,
        "competitor_note": competitor_note,
        "adjusted":      adjusted,
        "pair":          pair,
        "volume_usd":    volume_usd,
        "biz_type":      biz_type,
    }


def ai_quote_text(q: dict) -> str:
    lines = [
        f"**{q['tier_label']} · {q['biz_type']} 客户**  ",
        f"月均规模 **${q['volume_usd']:,.0f}**，符合 {q['tier_label']} 准入标准。",
        "",
        "| 项目 | 数值 |",
        "|------|------|",
        f"| 加点（Spread） | **{q['spread_bp']} BP** |",
        f"| 含点报价汇率 | `{q['quote_rate']:.4f}` |",
        f"| 流动性成本 | {q['cost_bp']} BP |",
        f"| 预计月毛收入 | **${q['gross_rev_usd']:,.0f}** |",
        f"| 预计月净利润 | **${q['profit_usd']:,.0f}** |",
        f"| 利润率 | {q['margin_pct']:.1f}% |",
        "",
    ]

    if q["adjusted"] and q["competitor_note"]:
        lines += [f"> ⚡ **竞品预警** — {q['competitor_note']}", ""]

    if q["biz_type"] == "B2B":
        lines += [
            "**业务建议**",
            "- 已按 B2B 协议给予额外 5 BP 折扣，建议同步签订季度体量承诺协议",
            "- 合同中注明价格回溯条款（达标率 < 85% 启动调价审核）",
            "- 建议搭配远期锁价服务，协助客户锁定大额贸易款汇率",
        ]
    else:
        lines += [
            "**业务建议**",
            "- B2C 流量型客户，重点监控月度体量达标率（预警线 85%）",
            "- 建议配置自动触发机制：低于阈值时即时推送 BD 跟进任务",
            "- 可结合营销活动提供限时优惠，提升交易活跃度",
        ]

    lines += [
        "",
        "---",
        "*基于：分层定价规则 · 货币对流动性成本 · 竞品对标 · 目标净利润率 ≥ 10%*",
    ]
    return "\n".join(lines)


def ai_deviation_alert(row) -> str:
    name    = row["name"]
    status  = row["status"]
    dev_pct = row["deviation_pct"] * 100
    loss    = row["monthly_loss"]
    curr_t  = row["tier_promised"]
    corr_t  = row["tier_correct"]

    if status == "正常":
        return (
            f"✅ **{name}** 交易量与承诺相符，维持 {curr_t} 级定价。\n\n"
            f"建议下月例行复核，如连续 3 个月超额完成可主动提供升级礼遇。"
        )

    if status in ("偏低", "严重偏低"):
        urgency = "🚨 **紧急处理**" if status == "严重偏低" else "⚠️ **建议跟进**"
        if status == "严重偏低":
            steps = (
                "1. **本周内** BD 与客户确认体量预期及业务变化\n"
                "2. 若下月仍未达标 → 启动价格回调审批流程\n"
                "3. 运营系统自动生成回调锁定单，需双方签署确认"
            )
        else:
            steps = (
                "1. BD 本月内与客户沟通，了解体量下滑原因\n"
                "2. 若连续 2 个月偏低 → 升级为紧急处理\n"
                "3. 可提供阶段性激励（如短期手续费减免）提升活跃度"
            )
        return (
            f"{urgency}：**{name}** 实际交易量较承诺偏低 **{abs(dev_pct):.1f}%**\n\n"
            f"当前享有 **{curr_t} 级**（{row['spread_current']} BP），"
            f"按实际体量应调整为 **{corr_t} 级**（{row['spread_correct']} BP）。\n\n"
            f"每月价格偏离损失约 **${loss:,.0f}**\n\n"
            f"**建议行动**\n{steps}"
        )

    if status == "超额完成":
        return (
            f"🔵 **升级机会**：**{name}** 实际交易量超承诺 **{dev_pct:.1f}%**，"
            f"已达 **{corr_t} 级**准入门槛。\n\n"
            f"**建议行动**\n"
            f"1. 主动联系客户，提供 {corr_t} 级优惠价格（{row['spread_correct']} BP）\n"
            f"2. 升级礼遇可有效提升客户 NPS，降低竞品切换风险\n"
            f"3. 建议同步升级服务权益（专属 BD、优先结算通道等）"
        )

    return "暂无建议。"


def ai_settlement_advice(pair: str, trend: float, optimal_idx: int, fut_rates: list) -> str:
    """生成结算时机建议"""
    direction = "上行" if trend > 0 else "下行"
    optimal_rate = fut_rates[optimal_idx]
    days_ahead = optimal_idx + 1
    current_rate = fut_rates[0]

    if trend > 0:
        return (
            f"📈 **{pair} 汇率呈上行趋势**\n\n"
            f"当前参考汇率 `{current_rate:.4f}`，预计 {days_ahead} 天后达到 `{optimal_rate:.4f}`\n\n"
            f"**结算建议：建议等待**\n"
            f"- 汇率处于上升通道，延迟结算可获得更优汇率\n"
            f"- 最优锁汇时机约在 {days_ahead} 天后\n"
            f"- 每百万美元延迟结算预计多收益 ¥{abs(optimal_rate - current_rate) * 1_000_000:.0f}"
        )
    else:
        return (
            f"📉 **{pair} 汇率呈下行趋势**\n\n"
            f"当前参考汇率 `{current_rate:.4f}`，预计将下行至 `{optimal_rate:.4f}`\n\n"
            f"**结算建议：立即结算 / 分批操作**\n"
            f"- 汇率处于相对高位，建议尽快完成大额结算\n"
            f"- 若无法全部结算，建议分 3 批操作降低时机风险\n"
            f"- 每百万美元延迟结算预计损失 ¥{abs(optimal_rate - current_rate) * 1_000_000:.0f}"
        )


def ai_rate_analysis(pair: str, trend: float, optimal_idx: int, fut_rates: list) -> str:
    direction    = "上行" if trend > 0 else "下行"
    optimal_rate = fut_rates[optimal_idx]
    days_ahead   = optimal_idx + 1
    strength     = "强" if abs(trend) > 0.0001 else "弱"

    if trend > 0:
        action     = "建议锁汇时机提前，当前汇率仍处上行通道"
        client_tip = "建议向大客户推送远期锁价提醒，提前锁定有利汇率"
    else:
        action     = "当前汇率处于相对高位，建议延迟换汇，等待更优点位"
        client_tip = "提醒大客户暂缓大额换汇，可分批操作以降低时机风险"

    return (
        f"**AI 汇率研判**\n\n"
        f"综合 中国银行 / 工商银行 / 市场综合 三路报价，"
        f"预测未来 30 天整体呈 **{direction}趋势**（信号强度：{strength}）。\n\n"
        f"- 最优点位出现在 **{days_ahead} 天后**，参考汇率 **{optimal_rate:.4f}**\n"
        f"- {action}\n"
        f"- {client_tip}\n\n"
        f"*置信区间基于历史波动率（±1.6σ），仅供参考，不构成投资建议。*"
    )


def ai_multi_edge_analysis(pair: str, ksher_bp: int, base_rate: float) -> str:
    """多边汇率对比 AI 分析：基于友商/黑市/物流报价，给出定价建议"""
    sources = MULTI_EDGE_SOURCES.get(pair, [])
    if not sources:
        return "暂无该货币对的多边报价数据。"

    competitors = [s for s in sources if s["type"] == "competitor"]
    comp_bps    = [s["spread_bp"] for s in competitors if s["spread_bp"]]
    avg_comp_bp = sum(comp_bps) / len(comp_bps) if comp_bps else ksher_bp

    lines = [f"**{pair} 多边汇率对比分析**\n"]

    if ksher_bp < avg_comp_bp - 5:
        lines.append(
            f"当前 Ksher 加点 **{ksher_bp} BP** 低于友商均值 **{avg_comp_bp:.0f} BP**，"
            f"存在 **{avg_comp_bp - ksher_bp:.0f} BP 的利润提升空间**。"
        )
        lines.append(
            f"建议：可将 B2C 客户加点上调至 **{min(ksher_bp + 8, avg_comp_bp - 3):.0f} BP**，"
            "仍具备价格竞争力，同时改善单笔利润。"
        )
    elif ksher_bp > avg_comp_bp + 8:
        lines.append(
            f"当前 Ksher 加点 **{ksher_bp} BP** 高于友商均值 **{avg_comp_bp:.0f} BP** 约 "
            f"**{ksher_bp - avg_comp_bp:.0f} BP**，竞争优势弱。"
        )
        lines.append(
            f"建议：对 A/S 级大客户提供 **{max(ksher_bp - 10, avg_comp_bp - 2):.0f} BP** 的专项费率，"
            "提升大客户留存。"
        )
    else:
        lines.append(
            f"当前 Ksher 加点 **{ksher_bp} BP** 与友商均值 **{avg_comp_bp:.0f} BP** 基本持平，"
            "定价处于市场中位。"
        )
        lines.append("建议维持现有定价，在 B2B 体量协议中给予额外折扣以区分客户价值。")

    lines.append(
        "\n**合规提示**：黑市现钞汇率虽高，但不可用于企业合规结算，"
        "可作为商户汇率参考锚点，强调 Ksher 合规通道的稳定性优势。"
    )
    return "\n".join(lines)

"""
Claude API 集成层。
优先使用 ANTHROPIC_API_KEY 调真实 API；
未设置时降级到高质量本地 mock（演示模式）。
"""

import os
import time
import anthropic

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic | None:
    global _client
    if _client is None:
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        if key:
            _client = anthropic.Anthropic(api_key=key)
    return _client


def has_api() -> bool:
    return _get_client() is not None


# ── 系统提示词（带 KGP 上下文，适合 prompt cache）────────────
_SYSTEM = """你是「慧客」—— KGP（Ksher Global Platform）跨境支付平台的 BD 智能运营助手，\
服务对象是 BD、商服和运营团队。

平台背景：
- 主营跨境换汇结算，覆盖东南亚（泰国、越南、马来西亚等）+ 香港 + 美元通道
- 商户价值分层（六维评分，0–100分）：S级≥80 / A级60–79 / B级40–59 / C级<40
- 核心指标：GMV贡献(25%) + 费率收入(20%) + 增长势头(20%) + 交易频次(15%) + 账户健康度(10%) + 平台覆盖广度(10%)
- 主要产品：VA收款账户、B2B汇款（Baokim方案）、预约换汇、多币种结算

你的核心任务：
每当 BD 把一个商户的信号（GMV下跌、提现失败、快速增长等）告诉你时，
你需要输出三段内容：
1. 跟进优先级（高/中/低）+ 一句原因
2. 建议话术（100字以内，第一人称，自然友好，针对具体信号，不要套话）
3. 推荐产品/动作（最多2条，具体到产品名称，不能只说"推荐新产品"）

回答风格：
- 简洁、可操作，BD 看完就能直接打电话
- 中文输出，话术部分自然口语化"""


# ── 流式输出：真实 API 路径 ──────────────────────────────────
def _stream_api(messages: list[dict]):
    client = _get_client()
    with client.messages.stream(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=[{"type": "text", "text": _SYSTEM,
                 "cache_control": {"type": "ephemeral"}}],
        messages=messages,
    ) as stream:
        for chunk in stream.text_stream:
            yield chunk


# ── 流式输出：mock 路径（模拟打字效果）──────────────────────
def _stream_mock(text: str, chars_per_chunk: int = 4, delay: float = 0.012):
    for i in range(0, len(text), chars_per_chunk):
        yield text[i : i + chars_per_chunk]
        time.sleep(delay)


# ── 公共入口 ─────────────────────────────────────────────────
def stream_chat(messages: list[dict]):
    """通用对话流（用于 Tab5 AI 助手）"""
    if has_api():
        yield from _stream_api(messages)
    else:
        yield from _stream_mock(_mock_chat(messages))


def stream_merchant_analysis(row) -> object:
    """商户深度分析流（用于 Tab3 拜访话术）"""
    if has_api():
        yield from _stream_api([{"role": "user", "content": _merchant_prompt(row)}])
    else:
        yield from _stream_mock(_mock_merchant(row))


def stream_settlement_advice(pair: str, trend: float, opt_days: int,
                             cur_rate: float, opt_rate: float,
                             amount_usd: float) -> object:
    """结算建议流（用于 Tab4）"""
    if has_api():
        prompt = _settlement_prompt(pair, trend, opt_days, cur_rate, opt_rate, amount_usd)
        yield from _stream_api([{"role": "user", "content": prompt}])
    else:
        yield from _stream_mock(
            _mock_settlement(pair, trend, opt_days, cur_rate, opt_rate, amount_usd)
        )


# ── Prompt 构建 ───────────────────────────────────────────────
def _merchant_prompt(row) -> str:
    risk_desc = "; ".join(s["label"] for s in row.get("risk_signals", []))
    opp_desc  = "; ".join(s["label"] for s in row.get("opp_signals",  []))
    growth    = (row["gmv_3m"] - row["gmv_prev_3m"]) / max(row["gmv_prev_3m"], 1) * 100
    return f"""请为以下商户生成 BD 跟进行动卡。

商户信息：
- 名称：{row['name']}  |  货币：{row['currency']}  |  入网：{row['months_on_platform']} 个月
- 价值层级：{row['value_tier']} 级  |  综合评分：{row['value_score']}/100
- 近3月 GMV：${row['gmv_3m']:,.0f}（环比 {growth:+.0f}%）
- 月均笔数：{row['tx_count_monthly']:,}  |  入账失败率：{row['fail_rate']*100:.0f}%  |  退款率：{row['refund_rate']*100:.1f}%
- 近7天提现失败：{row['withdrawal_failures_7d']} 次  |  账户余额：${row['balance_usd']:,.0f}
- 距上次交易：{row['days_since_last_tx']} 天

检测到的信号：
- 风险信号：{risk_desc or '无'}
- 机会信号：{opp_desc or '无'}

请按以下格式输出（严格遵守）：

**跟进优先级：[高/中/低]**
原因：[一句话说明为什么是这个优先级]

**建议话术：**
[100字以内，第一人称，口语化，针对上面的具体信号，不要套话]

**推荐行动（最多2条）：**
① [具体产品或操作，写清楚名称]
② [具体产品或操作，可省略]"""


def _settlement_prompt(pair, trend, opt_days, cur_rate, opt_rate, amount_usd) -> str:
    direction = "上行" if trend > 0 else "下行"
    gain = abs(opt_rate - cur_rate) * amount_usd
    return f"""请给出以下汇率场景的结算建议，要求具体可操作，控制在 150 字内。

场景：
- 货币对：{pair}，当前参考汇率 {cur_rate:.4f}
- AI 预测趋势：未来 30 天{direction}
- 最优换汇点：{opt_days} 天后，参考汇率 {opt_rate:.4f}
- 本次待结算金额：${amount_usd:,.0f} USD
- 按最优点位测算，较即时结算多收益约 ¥{gain:,.0f}"""


def _mock_chat(messages: list[dict]) -> str:
    """根据最后一条消息内容返回合适的 mock 响应"""
    last = messages[-1]["content"].lower() if messages else ""

    if any(w in last for w in ["报价", "quote", "出价", "定价"]):
        return _MOCK_QUOTE
    if any(w in last for w in ["汇率", "结算", "锁汇", "换汇"]):
        return _MOCK_RATE
    if any(w in last for w in ["商户", "客户", "跟进", "预警"]):
        return _MOCK_MERCHANT_QUERY
    if any(w in last for w in ["概况", "整体", "今天", "怎么样", "总结"]):
        return _MOCK_SUMMARY
    if any(w in last for w in ["帮助", "help", "功能", "能做什么"]):
        return _MOCK_HELP
    return _MOCK_FALLBACK


# ── 高质量 Mock 响应 ──────────────────────────────────────────
# 这些响应模拟的是 Claude 会给出的真实输出风格

_MOCK_QUOTE = """好的，我来帮你计算报价方案。

以 **THB/CNY · B2B · 月量 200 万 USD** 为例：

| 项目 | 数值 |
|------|------|
| 客户层级 | **A 级**（月量 200–500 万）|
| 加点 Spread | **43 BP**（含 B2B 折扣 5 BP）|
| 参考报价汇率 | `0.2021` |
| 流动性成本 | 8 BP |
| 预计月净利润 | **$7,000** |
| 净利润率 | 18.6% |

**竞品参考**：市场同类产品 THB/CNY 报价约 45–55 BP，当前报价具备竞争力。

**建议**：B2B 客户同步签订季度体量协议，合同注明达标率 < 85% 启动回调审核，避免利润倒挂。

如需调整参数（体量、币种、业务类型），请告诉我。"""

_MOCK_RATE = """**THB/CNY 结算研判**

综合中国银行、工商银行和市场综合三路报价分析，当前 THB/CNY 呈**短期上行趋势**，信号强度中等。

**结算建议：建议等待 7–10 天**

- 当前参考汇率：`0.2012`
- 预测最优点位：`0.2028`（约 8 天后）
- 若 100 万 USD 延迟结算，预计多收益 **¥16,000**

**风险提示**：
- 节假日前后汇率波动加剧，建议在最优点位前后 2 日分批操作
- 若体量较大（> 500 万 USD），建议预约远期锁价，锁定汇率区间

需要我对其他货币对做同样分析吗？"""

_MOCK_MERCHANT_QUERY = """**待处理预警商户（按优先级排序）**

| 优先级 | 商户 | 核心问题 | 月损失 |
|--------|------|---------|--------|
| 🔴 立即处理 | 领航供应链 | 体量偏低 83%，成功率 81.2% | $5,170 |
| 🔴 立即处理 | 新丝路跨境电商 | 退款率 4.5%，体量偏低 62% | $3,840 |
| 🟡 本月跟进 | 星辰贸易集团 | 成功率 88.3%，体量偏低 62% | $9,450 |
| 🟡 本月跟进 | 港通跨境金融 | 成功率 89.2%，体量偏低 61% | $3,888 |

**今日建议行动**：
1. 联系**领航供应链**：入网仅 4 个月但体量仅完成 17%，需确认是否业务方向变化
2. **新丝路**退款率异常需优先排查，建议开启大额订单二次确认

需要我为某个商户生成详细的拜访话术吗？"""

_MOCK_SUMMARY = """**今日运营概况**

| 指标 | 数值 | 状态 |
|------|------|------|
| 在管商户 | 12 家 | — |
| 预警商户（健康分 < 55）| 3 家 | 🔴 需处理 |
| 月度潜在损失 | $29,638 | ⚠️ 主要来自 5 家偏低商户 |
| 平均支付成功率 | 93.1% | 🟡 低于行业基准 95% |
| 本月利润率 | 6.5% | 📊 环比 +0.3pp |

**需要关注的 3 件事：**

1. **领航供应链**（健康分 38）：体量严重偏低 + 成功率 81%，建议本周内 BD 上门拜访
2. **新丝路跨境电商**：退款率 4.5% 超警戒，需排查是否有欺诈性退款
3. **THB/CNY 结算窗口**：未来 8 天预计上行，提醒大客户关注锁汇时机

如需进一步分析某个商户或货币对，请告诉我。"""

_MOCK_HELP = """你好！我是 **竞价夺天下 AI 助手**，由 Claude API 驱动。

我可以帮你：

| 场景 | 示例 |
|------|------|
| **智能报价** | "帮我出一个 THB/CNY 200万 B2B 的报价" |
| **汇率研判** | "USD/CNY 最近适合结算吗" |
| **商户查询** | "新丝路跨境电商情况怎么样" |
| **预警处理** | "哪些商户需要紧急跟进" |
| **经营分析** | "帮我分析一下领航供应链的问题" |
| **运营概况** | "今天整体情况怎么样" |

直接用自然语言提问即可，我会结合实时商户数据给你具体分析。"""

_MOCK_FALLBACK = """我理解你的问题，让我结合当前数据给你分析。

目前系统中有 **12 家在管商户**，其中 3 家健康分低于 55 分需要优先关注。

你可以问我：
- 具体商户的经营分析（如"分析一下新丝路的情况"）
- 汇率结算建议（如"THB/CNY 现在适合结算吗"）
- 智能报价（如"给我出个 200 万 B2B 的报价"）

请告诉我你想了解什么？"""


def _mock_merchant(row) -> str:
    """生成 BD 行动卡（对齐方案：优先级 + 话术 + 推荐产品）"""
    name    = row["name"]
    tier    = row.get("value_tier", "B")
    score   = row.get("value_score", 50)
    risk    = row.get("risk_signals", [])
    opp     = row.get("opp_signals", [])
    growth  = (row["gmv_3m"] - row["gmv_prev_3m"]) / max(row["gmv_prev_3m"], 1) * 100
    months  = row["months_on_platform"]
    wdraw_f = row["withdrawal_failures_7d"]
    balance = row["balance_usd"]
    fail_r  = row["fail_rate"] * 100
    ref_r   = row["refund_rate"] * 100

    # ── 确定优先级 ──
    high_risk = any(s["urgency"] == "high" for s in risk)
    if high_risk and tier in ("S", "A"):
        priority = "高"
        p_reason = f"{tier} 级客户出现高危信号，今日必须跟进"
    elif high_risk:
        priority = "高"
        p_reason = "检测到高危信号，需介入处理"
    elif risk and tier in ("S", "A"):
        priority = "中"
        p_reason = f"{tier} 级客户有风险信号，本周内跟进"
    elif opp and tier in ("S", "A", "B"):
        priority = "中"
        p_reason = "存在增购/增长机会，适时推进"
    else:
        priority = "低"
        p_reason = "暂无紧急信号，例行维护"

    # ── 生成话术（针对最高优先级信号）──
    if wdraw_f >= 2 and growth < -0.3:
        script = (
            f"{name[:3] if len(name)>2 else name}总您好，我看到您这周收款量下了不少，"
            f"同时提现这边也遇到了 {wdraw_f} 次失败，主动联系一下——"
            "看看是哪里卡住了，这边可以直接协调处理，避免影响您的资金周转。"
        )
        products = ["① 协助排查提现失败原因并重新发起", "② 核查收款通道稳定性，必要时切换备用路由"]

    elif wdraw_f >= 2:
        script = (
            f"{name[:3] if len(name)>2 else name}总，我注意到您近期提现有 {wdraw_f} 次没成功，"
            "主动联系看看是什么情况，我这边可以直接帮您协调处理，"
            "一般当天就能跟进到位。"
        )
        products = ["① 排查提现失败原因（银行/渠道/账户信息核实）", "② 协助重新发起提现申请"]

    elif growth < -0.4:
        drop = abs(growth)
        script = (
            f"{name[:3] if len(name)>2 else name}总您好，我看到您近期的收款量比上季度下了 {drop:.0f}% 左右，"
            "主动问一下，是业务节奏的调整，还是收款这边有什么不顺畅的地方？"
            "我们这边可以一起看看，有没有什么能帮上的。"
        )
        products = [
            "① 了解 GMV 下滑原因，评估是否需要调整 VA 配置",
            "② 如有旺季计划，提前规划多 VA 布局",
        ]

    elif balance > 10_000 and row["days_since_last_tx"] > 30:
        script = (
            f"{name[:3] if len(name)>2 else name}总，我看到您账户里还有 ${balance:,.0f} 的余额，"
            f"已经有 {row['days_since_last_tx']} 天没有提现操作了，"
            "想主动问一下有没有遇到什么问题，还是说有其他考量？方便的话聊一下。"
        )
        products = ["① 确认提现需求，协助完成提现操作", "② 了解是否有 FX 需求，推荐预约换汇锁定汇率"]

    elif fail_r > 15:
        script = (
            f"{name[:3] if len(name)>2 else name}总，最近我们系统监控到您这边入账失败率偏高，"
            f"大概在 {fail_r:.0f}% 左右，这可能会影响到部分客户的收款体验。"
            "我这边已经让技术团队看了一下，想和您确认几个细节，应该很快能解决。"
        )
        products = ["① 协助排查入账失败集中的渠道/时段", "② 建议开启备用收款通道分流"]

    elif opp and any(s["code"] == "FAST_GROWTH_VA" for s in opp):
        script = (
            f"{name[:3] if len(name)>2 else name}总，看到您这边最近增长很快，"
            f"收款量比上季度涨了 {abs(growth):.0f}%，势头很好！"
            "旺季马上到了，建议咱们提前聊一下多开一个 VA，"
            "避免高峰期收款压力过大，影响资金到账速度。"
        )
        products = ["① 申请增开 THB/USD VA 账户", "② 了解是否有其他国家/平台的收款需求"]

    elif opp and any(s["code"] == "COLD_START" for s in opp):
        script = (
            f"{name[:3] if len(name)>2 else name}总您好，我是 Ksher 负责您这边的 BD。"
            f"看到您注册有一段时间了，但交易量还比较少，"
            "想主动联系一下，看看是接入这边有什么障碍，还是还在测试阶段？"
            "如果需要，我可以安排商服同事帮您做一次对接辅导。"
        )
        products = ["① 安排商服 onboarding 辅导", "② 提供接入文档和测试环境支持"]

    else:
        script = (
            f"{name[:3] if len(name)>2 else name}总，我是 Ksher 的 BD，例行联系一下。"
            f"看您近期收款还比较稳定，想了解一下最近业务进展怎么样，"
            "有没有什么地方我们可以更好地配合您？"
        )
        products = ["① 了解近期业务需求，评估是否有增购机会"]

    return (
        f"**跟进优先级：{priority}**\n"
        f"原因：{p_reason}\n\n"
        f"**建议话术：**\n{script}\n\n"
        f"**推荐行动：**\n" + "\n".join(products)
    )


def _mock_settlement(pair, trend, opt_days, cur_rate, opt_rate, amount_usd) -> str:
    direction = "上行" if trend > 0 else "下行"
    gain_cny  = abs(opt_rate - cur_rate) * amount_usd
    gain_pct  = abs(opt_rate - cur_rate) / cur_rate * 100

    if trend > 0:
        action = "**建议等待至最优点位再结算**"
        reason = (
            f"当前汇率 `{cur_rate:.4f}` 处于上行通道低位，"
            f"预计 **{opt_days} 天后**达到 `{opt_rate:.4f}`。\n\n"
            f"等待收益：**¥{gain_cny:,.0f}**（汇率提升 {gain_pct:.2f}%）\n\n"
            "**操作建议**\n"
            f"- 若资金不紧张，可等待 {opt_days} 天后一次性结算\n"
            f"- 若需分批，建议前 50% 在 {opt_days//2} 天后操作，后 50% 在最优点位附近\n"
            "- 建议设置 +0.5% 的汇率预警，达到阈值自动推送通知"
        )
    else:
        action = "**建议立即结算或分批操作**"
        reason = (
            f"当前汇率 `{cur_rate:.4f}` 处于相对高位，趋势下行。\n\n"
            f"若延迟结算至低点 `{opt_rate:.4f}`，预计损失 **¥{gain_cny:,.0f}**。\n\n"
            "**操作建议**\n"
            "- 建议 **今日内**完成 70% 的结算\n"
            "- 剩余 30% 分 2 批在未来 3–5 天内完成，摊平时机风险\n"
            "- 后续大额到账可考虑预约远期锁价，规避汇率下行风险"
        )

    return f"### {pair} 结算建议\n\n{action}\n\n{reason}\n\n*分析基于历史波动率 ±1.6σ 置信区间，仅供参考。*"

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# ── 货币对配置 ──────────────────────────────────────────────
CURRENCY_PAIRS = {
    "THB/CNY": {"base": 0.2012, "vol": 0.0015, "name": "泰铢/人民币",            "cost_bp": 8},
    "USD/CNY": {"base": 7.2358, "vol": 0.0020, "name": "美元/人民币",            "cost_bp": 6},
    "SGD/CNY": {"base": 5.3421, "vol": 0.0018, "name": "新加坡元/人民币",        "cost_bp": 9},
    "MYR/CNY": {"base": 1.6234, "vol": 0.0012, "name": "马来西亚林吉特/人民币",  "cost_bp": 11},
}

# ── 分层定价规则 ─────────────────────────────────────────────
TIERS = [
    {"tier": "S", "label": "S级", "min_volume": 5_000_000, "spread_bp": 28,  "color": "#00d4aa"},
    {"tier": "A", "label": "A级", "min_volume": 2_000_000, "spread_bp": 48,  "color": "#4facfe"},
    {"tier": "B", "label": "B级", "min_volume": 500_000,   "spread_bp": 75,  "color": "#f7971e"},
    {"tier": "C", "label": "C级", "min_volume": 0,         "spread_bp": 110, "color": "#f74b4b"},
]

# ── 汇率报价源（银行基准）────────────────────────────────────
RATE_SOURCES = {
    "中国银行": 0.00030,
    "工商银行": 0.00040,
    "市场综合": 0.00010,
}

# ── 多边汇率参考来源（多边汇率对比补充）────────────────────────
# offset = 相对 Ksher 官方汇率的偏差（正值表示对方报价更高，商户收益更多）
# type:  competitor=友商跨境支付  blackmarket=黑市现钞  logistics=海运/物流平台
MULTI_EDGE_SOURCES = {
    "THB/CNY": [
        {"name": "友商A（环迅支付）", "type": "competitor",  "offset": +0.00028, "spread_bp": 55,  "note": "B2B标准价，无体量折扣"},
        {"name": "友商B（传化支付）", "type": "competitor",  "offset": +0.00015, "spread_bp": 48,  "note": "大客户报价，需最低200万月量"},
        {"name": "黑市现钞",          "type": "blackmarket", "offset": +0.00180, "spread_bp": None,"note": "无合规保障，不可用于企业结算"},
        {"name": "海运物流平台",      "type": "logistics",   "offset": +0.00060, "spread_bp": 75,  "note": "海运公司内嵌换汇，含隐性服务费"},
    ],
    "USD/CNY": [
        {"name": "友商A（环迅支付）", "type": "competitor",  "offset": +0.0120,  "spread_bp": 45,  "note": "B2B标准价"},
        {"name": "友商B（传化支付）", "type": "competitor",  "offset": +0.0080,  "spread_bp": 38,  "note": "S级专属报价"},
        {"name": "黑市现钞",          "type": "blackmarket", "offset": +0.0420,  "spread_bp": None,"note": "无合规保障"},
        {"name": "海运物流平台",      "type": "logistics",   "offset": +0.0200,  "spread_bp": 65,  "note": "含物流结算手续费"},
    ],
    "SGD/CNY": [
        {"name": "友商A（环迅支付）", "type": "competitor",  "offset": +0.0035,  "spread_bp": 58,  "note": "B2B标准价"},
        {"name": "友商B（传化支付）", "type": "competitor",  "offset": +0.0018,  "spread_bp": 52,  "note": "大客户折扣"},
        {"name": "黑市现钞",          "type": "blackmarket", "offset": +0.0180,  "spread_bp": None,"note": "无合规保障"},
        {"name": "海运物流平台",      "type": "logistics",   "offset": +0.0080,  "spread_bp": 80,  "note": "含服务费"},
    ],
    "MYR/CNY": [
        {"name": "友商A（环迅支付）", "type": "competitor",  "offset": +0.0012,  "spread_bp": 62,  "note": "B2B标准价"},
        {"name": "友商B（传化支付）", "type": "competitor",  "offset": +0.0008,  "spread_bp": 55,  "note": "大客户报价"},
        {"name": "黑市现钞",          "type": "blackmarket", "offset": +0.0080,  "spread_bp": None,"note": "无合规保障"},
        {"name": "海运物流平台",      "type": "logistics",   "offset": +0.0040,  "spread_bp": 85,  "note": "含服务费"},
    ],
}

# ── 汇率历史 + 预测生成 ──────────────────────────────────────
def generate_rate_history(pair: str, history_days: int = 90, forecast_days: int = 30):
    cfg = CURRENCY_PAIRS[pair]
    base, vol = cfg["base"], cfg["vol"]

    # 用货币对名称做种子，同一货币对历史固定不变
    rng   = np.random.default_rng(abs(hash(pair)) % 2**31)
    today = datetime.now().date()

    hist_dates = [today - timedelta(days=history_days - i) for i in range(history_days)]
    hist_rates = [base]
    for _ in range(history_days - 1):
        hist_rates.append(hist_rates[-1] * (1 + rng.normal(0, vol)))

    source_rates = {}
    for src, offset in RATE_SOURCES.items():
        source_rates[src] = [
            r * (1 + offset + rng.normal(0, vol * 0.25))
            for r in hist_rates
        ]

    trend     = rng.choice([-1, 1]) * rng.uniform(0.00005, 0.00015)
    fut_dates = [today + timedelta(days=i + 1) for i in range(forecast_days)]
    fut_rates = [hist_rates[-1]]
    for _ in range(forecast_days - 1):
        fut_rates.append(fut_rates[-1] * (1 + rng.normal(trend, vol * 0.7)))

    conf_up = [r * (1 + 1.6 * vol * (i + 1) ** 0.5) for i, r in enumerate(fut_rates)]
    conf_lo = [r * (1 - 1.6 * vol * (i + 1) ** 0.5) for i, r in enumerate(fut_rates)]

    optimal_idx = int(np.argmax(fut_rates)) if trend > 0 else int(np.argmin(fut_rates))

    return {
        "hist_dates":   hist_dates,
        "hist_rates":   hist_rates,
        "source_rates": source_rates,
        "fut_dates":    fut_dates,
        "fut_rates":    fut_rates,
        "conf_up":      conf_up,
        "conf_lo":      conf_lo,
        "optimal_idx":  optimal_idx,
        "trend":        trend,
    }


# ── 商户数据 ─────────────────────────────────────────────────
def _get_tier_by_volume(vol):
    for t in TIERS:
        if vol >= t["min_volume"]:
            return t
    return TIERS[-1]

_raw = [
    # (id, 名称, 货币对, 承诺分层, 承诺月交易量USD, 实际近3月均量USD, 入网月数)
    ("MCH001", "泰达国际贸易",   "THB/CNY", "S", 6_200_000, 5_900_000, 18),
    ("MCH002", "新丝路跨境电商", "THB/CNY", "A", 2_500_000,   960_000,  8),
    ("MCH003", "环球收款科技",   "USD/CNY", "B",   800_000, 1_650_000, 12),
    ("MCH004", "跨境汇达",       "THB/CNY", "A", 3_000_000, 2_800_000, 24),
    ("MCH005", "星辰贸易集团",   "SGD/CNY", "S", 5_500_000, 2_100_000,  6),
    ("MCH006", "亚太物流科技",   "USD/CNY", "B",   700_000,   640_000, 15),
    ("MCH007", "领航供应链",     "THB/CNY", "A", 2_200_000,   370_000,  4),
    ("MCH008", "丝路数字贸易",   "MYR/CNY", "B",   600_000,   730_000,  9),
    ("MCH009", "东南亚收款通",   "THB/CNY", "C",   300_000,   890_000, 20),
    ("MCH010", "全球付汇科技",   "USD/CNY", "S", 8_000_000, 7_200_000, 30),
    ("MCH011", "港通跨境金融",   "SGD/CNY", "A", 2_800_000, 1_080_000,  7),
    ("MCH012", "悦达国际结算",   "THB/CNY", "B",   900_000,   860_000, 16),
]

def _build_status(dev):
    if abs(dev) < 0.15:
        return "正常", "🟢"
    elif dev < -0.5:
        return "严重偏低", "🔴"
    elif dev < -0.15:
        return "偏低", "🟡"
    else:
        return "超额完成", "🔵"

rows = []
for mid, name, ccy, tier_p, promised, actual, months in _raw:
    tier_p_cfg  = next(t for t in TIERS if t["tier"] == tier_p)
    tier_c_cfg  = _get_tier_by_volume(actual)
    spread_curr = tier_p_cfg["spread_bp"]
    spread_corr = tier_c_cfg["spread_bp"]
    dev         = (actual - promised) / promised
    status, icon = _build_status(dev)
    monthly_loss = actual * max(spread_corr - spread_curr, 0) / 10000
    rows.append({
        "id": mid, "name": name, "currency": ccy,
        "tier_promised": tier_p, "tier_correct": tier_c_cfg["tier"],
        "promised_volume": promised, "actual_volume": actual,
        "join_months": months,
        "spread_current": spread_curr, "spread_correct": spread_corr,
        "deviation_pct": dev, "status": status, "icon": icon,
        "monthly_loss": monthly_loss,
    })

MERCHANTS = pd.DataFrame(rows)

# ── 公司月度财务 ─────────────────────────────────────────────
_months = pd.date_range(end=pd.Timestamp.now().normalize().replace(day=1) - pd.Timedelta(days=1), periods=12, freq="ME")
COMPANY_MONTHLY = pd.DataFrame({
    "month":       _months,
    "fx_revenue":  [420, 450, 480, 395, 510, 530, 490, 560, 580, 610, 570, 595],
    "fee_revenue": [180, 195, 210, 175, 220, 235, 215, 250, 265, 280, 260, 275],
    "cost":        [380, 395, 420, 360, 450, 470, 430, 490, 510, 540, 500, 520],
})
COMPANY_MONTHLY["revenue"] = COMPANY_MONTHLY["fx_revenue"] + COMPANY_MONTHLY["fee_revenue"]
COMPANY_MONTHLY["profit"]  = COMPANY_MONTHLY["revenue"] - COMPANY_MONTHLY["cost"]
COMPANY_MONTHLY["margin"]  = (COMPANY_MONTHLY["profit"] / COMPANY_MONTHLY["revenue"] * 100).round(1)

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime

from mock_data import (
    MERCHANTS, CURRENCY_PAIRS, TIERS,
    COMPANY_MONTHLY, generate_rate_history,
    MULTI_EDGE_SOURCES,
)
from pricing_engine import (
    calculate_quote, ai_quote_text,
    ai_deviation_alert, ai_rate_analysis,
    ai_settlement_advice, ai_multi_edge_analysis,
)
from claude_client import stream_chat, has_api
import re
import time

# ── 常量 ─────────────────────────────────────────────────────
TIER_COLORS   = {"S": "#00d4aa", "A": "#4facfe", "B": "#f7971e", "C": "#da3633"}
STATUS_COLORS = {
    "正常": "#2ea043", "偏低": "#d29922",
    "严重偏低": "#da3633", "超额完成": "#388bfd",
}

# ── 页面配置 ─────────────────────────────────────────────────
st.set_page_config(
    page_title="竞价夺天下 · KGP FX",
    page_icon="▸",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Session State ────────────────────────────────────────────
if "quote" not in st.session_state:
    st.session_state.quote = None
if "quote_id" not in st.session_state:
    st.session_state.quote_id = None
if "quote_ts" not in st.session_state:
    st.session_state.quote_ts = None

# ── 全局样式 ─────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── 全局背景 ── */
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > .main,
.block-container {
    background-color: #080c14 !important;
}
[data-testid="stHeader"] {
    background: #080c14 !important;
    border-bottom: 1px solid #0f1825 !important;
}
.block-container {
    padding: 1.5rem 2rem 2rem !important;
    max-width: 100% !important;
}

/* ── 字体 ── */
html, body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}
[data-testid="stMarkdownContainer"],
[data-testid="stText"],
[data-testid="stAlert"],
[data-testid="stForm"],
[data-baseweb="select"] *,
[data-baseweb="input"] *,
[data-baseweb="radio"] label {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* ── 顶部装饰线 ── */
[data-testid="stAppViewContainer"]::before {
    content: '';
    display: block;
    height: 2px;
    background: linear-gradient(90deg, #f0a500 0%, #f0a50055 60%, transparent 100%);
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 9999;
}

/* ── Metric 卡片 ── */
[data-testid="metric-container"] {
    background: #0d1520 !important;
    border: 1px solid #1a2535 !important;
    border-top: 2px solid #f0a500 !important;
    border-radius: 0 !important;
    padding: 14px 16px !important;
    min-height: 80px;
}
[data-testid="stMetricValue"] {
    font-family: 'Menlo', 'Monaco', 'Consolas', monospace !important;
    font-size: 1.5rem !important;
    color: #f0f6ff !important;
    letter-spacing: -0.03em;
    font-weight: 600 !important;
}
[data-testid="stMetricLabel"] p {
    color: #4b6480 !important;
    font-size: 0.65rem !important;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    margin-bottom: 4px;
    font-weight: 500 !important;
}
[data-testid="stMetricDelta"] svg { display: none; }
[data-testid="stMetricDelta"] > div {
    font-family: 'Menlo', 'Monaco', monospace !important;
    font-size: 0.7rem !important;
    opacity: 0.75;
}

/* ── Tabs ── */
[data-baseweb="tab-list"] {
    gap: 0 !important;
    background: #0d1520 !important;
    border-bottom: 1px solid #1a2535 !important;
    padding: 0 2rem !important;
}
[data-baseweb="tab"] {
    font-size: 0.72rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    padding: 12px 20px !important;
    color: #3d5166 !important;
    border-radius: 0 !important;
    background: transparent !important;
}
[data-baseweb="tab"][aria-selected="true"] {
    color: #f0a500 !important;
    border-bottom: 2px solid #f0a500 !important;
    background: transparent !important;
}
[data-baseweb="tab-highlight"] { display: none !important; }
[data-baseweb="tab-border"]    { display: none !important; }

/* ── 分割线 ── */
hr {
    border-color: #1a2535 !important;
    margin: 0 !important;
}


/* ── 主按钮 ── */
[data-testid="baseButton-primary"] {
    background: linear-gradient(135deg, #f0a500, #d48800) !important;
    color: #080c14 !important;
    border: none !important;
    border-radius: 0 !important;
    font-weight: 700 !important;
    letter-spacing: 0.1em;
    font-size: 0.75rem !important;
    text-transform: uppercase;
}
[data-testid="baseButton-primary"]:hover {
    background: linear-gradient(135deg, #ffb820, #f0a500) !important;
}

/* ── 次要按钮 ── */
[data-testid="baseButton-secondary"] {
    background: transparent !important;
    color: #4b6480 !important;
    border: 1px solid #1a2535 !important;
    border-radius: 0 !important;
    font-size: 0.72rem !important;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
[data-testid="baseButton-secondary"]:hover {
    border-color: #2a3f56 !important;
    color: #8ba3be !important;
    background: #0d1520 !important;
}

/* ── Select / Input ── */
[data-baseweb="select"] > div,
[data-baseweb="input"] input {
    background: #0d1520 !important;
    border-color: #1a2535 !important;
    border-radius: 0 !important;
    color: #c8daea !important;
    font-size: 0.85rem !important;
}
[data-baseweb="select"] svg { color: #4b6480 !important; }

/* ── Radio ── */
[data-baseweb="radio"] label {
    color: #6b8ba8 !important;
    font-size: 0.82rem !important;
}

/* ── Alert ── */
[data-testid="stAlert"] {
    border-radius: 0 !important;
    border-left-width: 3px !important;
    font-size: 0.82rem !important;
}

/* ── Dataframe ── */
[data-testid="stDataFrame"] {
    border: 1px solid #1a2535 !important;
}

/* ── Number Input ── */
[data-testid="stNumberInput"] input {
    background: #0d1520 !important;
    border-color: #1a2535 !important;
    color: #c8daea !important;
    border-radius: 0 !important;
}

/* ── Form ── */
[data-testid="stForm"] {
    border: 1px solid #1a2535 !important;
    padding: 20px !important;
    background: #0a111c !important;
    border-radius: 0 !important;
}

/* ── Popover ── */
[data-testid="stPopover"] > div {
    background: #0d1520 !important;
    border: 1px solid #1a2535 !important;
    border-radius: 0 !important;
}

/* ── Code block ── */
[data-testid="stCode"] {
    background: #080c14 !important;
    border: 1px solid #1a2535 !important;
    border-radius: 0 !important;
    font-size: 0.78rem !important;
}

/* ── Multiselect ── */
[data-baseweb="tag"] {
    background: #1a2535 !important;
    border-radius: 0 !important;
}
</style>
""", unsafe_allow_html=True)


# ── 图表公共 Layout ───────────────────────────────────────────
PLOT_BG = "#0d1520"
GRID_C  = "rgba(255,255,255,0.03)"
AXIS_C  = "#1a2535"

def chart_layout(**kw):
    return dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=PLOT_BG,
        font=dict(family="'Menlo','Consolas',monospace", color="#3d5166", size=10),
        margin=dict(l=4, r=4, t=28, b=0),
        yaxis=dict(gridcolor=GRID_C, zerolinecolor=AXIS_C,
                   tickfont=dict(color="#3d5166", size=9), showline=False),
        xaxis=dict(gridcolor=GRID_C, zerolinecolor=AXIS_C,
                   tickfont=dict(color="#3d5166", size=9), showline=False),
        legend=dict(orientation="h", y=-0.2, bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#3d5166", size=9), itemsizing="constant"),
        hoverlabel=dict(bgcolor="#1a2535", bordercolor="#2a3f56",
                        font=dict(family="'Menlo','Consolas',monospace",
                                  color="#c8daea", size=11)),
        **kw,
    )


def _label(txt):
    return (
        f"<p style='color:#3d5166;font-size:.65rem;letter-spacing:.14em;"
        f"text-transform:uppercase;margin:0 0 10px;font-weight:600'>{txt}</p>"
    )


# ══════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════
dev_n    = len(MERCHANTS[MERCHANTS["status"].isin(["偏低", "严重偏低"])])
dev_loss = MERCHANTS["monthly_loss"].sum()
now      = datetime.now().strftime("%Y-%m-%d  %H:%M")

st.markdown(
    f"""
    <div style="
        background: #0a111c;
        border: 1px solid #1a2535;
        border-left: 3px solid #f0a500;
        padding: 18px 24px 14px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 24px;
        margin-bottom: 0;
    ">
      <!-- 左：品牌 -->
      <div style="display:flex;align-items:baseline;gap:16px;flex-shrink:0">
        <span style="
            font-size: 1.7rem;
            font-weight: 700;
            color: #f0f6ff;
            letter-spacing: -0.04em;
            line-height: 1.2;
        ">竞价夺天下</span>
        <span style="
            font-size: 0.68rem;
            color: #3d5166;
            letter-spacing: .12em;
            text-transform: uppercase;
            font-weight: 500;
            padding-bottom: 2px;
        ">KGP · AI FX Pricing Engine</span>
      </div>

      <!-- 中：快速指标 -->
      <div style="display:flex;gap:32px;align-items:center">
        <div style="text-align:center">
          <div style="color:#da3633;font-family:Menlo,monospace;font-size:1.1rem;
                      font-weight:600;letter-spacing:-0.02em">{dev_n}</div>
          <div style="color:#3d5166;font-size:.6rem;letter-spacing:.1em;
                      text-transform:uppercase;margin-top:1px">价格偏离</div>
        </div>
        <div style="width:1px;height:28px;background:#1a2535"></div>
        <div style="text-align:center">
          <div style="color:#f0a500;font-family:Menlo,monospace;font-size:1.1rem;
                      font-weight:600;letter-spacing:-0.02em">${dev_loss:,.0f}</div>
          <div style="color:#3d5166;font-size:.6rem;letter-spacing:.1em;
                      text-transform:uppercase;margin-top:1px">月度敞口</div>
        </div>
        <div style="width:1px;height:28px;background:#1a2535"></div>
        <div style="text-align:center">
          <div style="color:#2ea043;font-family:Menlo,monospace;font-size:1.1rem;
                      font-weight:600;letter-spacing:-0.02em">{len(MERCHANTS)}</div>
          <div style="color:#3d5166;font-size:.6rem;letter-spacing:.1em;
                      text-transform:uppercase;margin-top:1px">在管商户</div>
        </div>
      </div>

      <!-- 右：时间戳 -->
      <div style="text-align:right;flex-shrink:0">
        <div style="color:#3d5166;font-family:Menlo,monospace;font-size:.72rem;
                    letter-spacing:.04em">{now}</div>
        <div style="color:#1a2535;font-size:.6rem;margin-top:2px;letter-spacing:.08em">
            LIVE · DEMO MODE</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4, tab5 = st.tabs(["概览", "智能报价", "价格回溯", "汇率预测", "AI 助手"])


# ══════════════════════════════════════════════════════════════
# TAB 1 — OVERVIEW
# ══════════════════════════════════════════════════════════════
with tab1:
    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    severe_n    = len(MERCHANTS[MERCHANTS["status"] == "严重偏低"])
    last_margin = COMPANY_MONTHLY["margin"].iloc[-1]
    prev_margin = COMPANY_MONTHLY["margin"].iloc[-2]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("价格偏离商户",  f"{dev_n}",
              delta=f"{severe_n} critical", delta_color="inverse")
    m2.metric("月度潜在损失",  f"${dev_loss:,.0f}",
              delta="可通过回调挽回", delta_color="inverse")
    m3.metric("商户偏离率",    f"{dev_n/len(MERCHANTS)*100:.0f}%",
              delta="缺乏自动监控", delta_color="off")
    m4.metric("本月利润率",    f"{last_margin:.1f}%",
              delta=f"{last_margin-prev_margin:+.1f}pp vs 上月")

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    cl, cr = st.columns([1.6, 1])

    with cl:
        st.markdown(_label("月度营收 / 利润"), unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=COMPANY_MONTHLY["month"], y=COMPANY_MONTHLY["fx_revenue"],
            name="外汇差价", marker_color="#1d3a6e", opacity=0.95,
        ))
        fig.add_trace(go.Bar(
            x=COMPANY_MONTHLY["month"], y=COMPANY_MONTHLY["fee_revenue"],
            name="手续费", marker_color="#162d56", opacity=0.95,
        ))
        fig.add_trace(go.Scatter(
            x=COMPANY_MONTHLY["month"], y=COMPANY_MONTHLY["profit"],
            name="净利润", mode="lines+markers",
            line=dict(color="#f0a500", width=2),
            marker=dict(size=5, color="#f0a500", line=dict(color="#080c14", width=1.5)),
        ))
        fig.update_layout(**chart_layout(barmode="stack", height=300, showlegend=True))
        st.plotly_chart(fig, width="stretch")

    with cr:
        st.markdown(_label("待处理警报"), unsafe_allow_html=True)
        urgent = (
            MERCHANTS[MERCHANTS["status"].isin(["偏低", "严重偏低"])]
            .sort_values("monthly_loss", ascending=False)
            .head(7)
        )
        rows_html = ""
        for _, r in urgent.iterrows():
            clr  = "#da3633" if r["status"] == "严重偏低" else "#d29922"
            dot  = "●"
            rows_html += (
                f"<div style='display:flex;justify-content:space-between;"
                f"align-items:center;padding:9px 0;"
                f"border-bottom:1px solid #111d2c'>"
                f"<div style='display:flex;align-items:center;gap:8px'>"
                f"<span style='color:{clr};font-size:.6rem'>{dot}</span>"
                f"<span style='color:#8ba3be;font-size:.82rem'>{r['name']}</span>"
                f"</div>"
                f"<span style='color:{clr};font-family:Menlo,monospace;font-size:.82rem;"
                f"font-weight:600'>${r['monthly_loss']:,.0f}</span></div>"
            )
        st.markdown(
            f"<div style='background:#0a111c;padding:4px 16px;border:1px solid #1a2535'>"
            f"{rows_html}</div>",
            unsafe_allow_html=True,
        )


# ══════════════════════════════════════════════════════════════
# TAB 2 — QUOTE（智能报价）
# ══════════════════════════════════════════════════════════════
with tab2:
    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    bc1, bc2 = st.columns(2)
    with bc1:
        st.error("**传统流程** — BD 发邮件 → 等待运营拉表 → 2~3 小时后回复")
    with bc2:
        st.success("**AI 辅助** — 现场填写 → 5 秒内生成报价 + 分析报告 → 当场确认")

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    fc, rc = st.columns([1, 1.7])

    # ── 输入表单 ──
    with fc:
        with st.form("quote_form"):
            st.markdown(_label("报价参数"), unsafe_allow_html=True)
            pair = st.selectbox(
                "货币对",
                list(CURRENCY_PAIRS.keys()),
                format_func=lambda k: f"{k}  ·  {CURRENCY_PAIRS[k]['name']}",
            )
            volume = st.number_input(
                "预期月交易量（USD）", min_value=10_000,
                max_value=20_000_000, value=1_500_000, step=100_000, format="%d",
            )
            biz_type = st.radio("业务类型", ["B2B", "B2C"], horizontal=True)
            comp_bp  = st.number_input(
                "竞品报价 BP（0 = 不填）",
                min_value=0, max_value=300, value=0, step=1,
            )
            st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
            submitted = st.form_submit_button(
                "生成报价  ▸", use_container_width=True, type="primary"
            )

        if submitted:
            st.session_state.quote = calculate_quote(
                pair, volume, biz_type, comp_bp if comp_bp > 0 else None
            )
            ts = datetime.now()
            st.session_state.quote_ts = ts.strftime("%Y-%m-%d %H:%M:%S")
            import hashlib
            h = hashlib.md5(f"{pair}{volume}{biz_type}{comp_bp}".encode()).hexdigest()[:6].upper()
            st.session_state.quote_id = f"QT-{ts.strftime('%Y%m%d')}-{h}"

    # ── 报价结果 ──
    with rc:
        q = st.session_state.quote

        if q is None:
            st.markdown(
                "<div style='background:#0a111c;border:1px dashed #1a2535;"
                "padding:72px 24px;text-align:center;margin-top:4px'>"
                "<div style='color:#1a2535;font-size:3rem;line-height:1'>▸</div>"
                "<div style='color:#1a2535;font-size:.68rem;letter-spacing:.16em;"
                "text-transform:uppercase;margin-top:12px'>填写参数并点击生成报价</div>"
                "</div>",
                unsafe_allow_html=True,
            )
        else:
            tc   = TIER_COLORS.get(q["tier"], "#4b6480")
            qid  = st.session_state.quote_id or ""
            qts  = st.session_state.quote_ts or ""

            # Trade Ticket — 顶部信息栏
            st.markdown(
                f"<div style='background:#0a111c;border:1px solid #1a2535;"
                f"border-top:2px solid {tc};padding:14px 20px 10px'>"
                f"<div style='display:flex;justify-content:space-between;align-items:flex-start'>"
                f"<div>"
                f"<span style='color:{tc};font-size:1.1rem;font-weight:700;"
                f"letter-spacing:-.01em'>{q['tier_label']}</span>"
                f"<span style='color:#1a2535;margin:0 10px;font-size:.8rem'>│</span>"
                f"<span style='color:#4b6480;font-size:.72rem;letter-spacing:.08em;"
                f"text-transform:uppercase'>{q['biz_type']}  ·  {q['pair']}  ·  "
                f"{CURRENCY_PAIRS[q['pair']]['name']}</span>"
                f"</div>"
                f"<div style='text-align:right'>"
                f"<div style='color:#2a3f56;font-family:Menlo,monospace;font-size:.68rem;"
                f"letter-spacing:.06em'>{qid}</div>"
                f"<div style='color:#1a2535;font-family:Menlo,monospace;font-size:.62rem;"
                f"margin-top:1px'>{qts}</div>"
                f"</div></div></div>",
                unsafe_allow_html=True,
            )

            # 五格数字面板
            q1, q2, q3, q4, q5 = st.columns(5)
            q1.metric("SPREAD",    f"{q['spread_bp']} BP")
            q2.metric("RATE",      f"{q['quote_rate']:.4f}")
            q3.metric("GROSS REV", f"${q['gross_rev_usd']:,.0f}")
            q4.metric("NET PROFIT",f"${q['profit_usd']:,.0f}")
            q5.metric("MARGIN",    f"{q['margin_pct']:.1f}%")

            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

            if q["competitor_note"]:
                st.warning(f"**竞品预警** · {q['competitor_note']}")

            if q["biz_type"] == "B2B" and q["spread_bp"] < q["original_bp"]:
                disc = q["original_bp"] - q["spread_bp"]
                st.info(
                    f"已应用 B2B 体量协议折扣 **−{disc} BP**"
                    f"（标准 {q['original_bp']} BP → {q['spread_bp']} BP）"
                )

            with st.expander("AI 分析报告", expanded=True):
                st.markdown(ai_quote_text(q))

            with st.expander("分层加点对比"):
                fig2 = go.Figure(go.Bar(
                    x=[t["label"] for t in TIERS],
                    y=[t["spread_bp"] for t in TIERS],
                    text=[f"{t['spread_bp']} BP" for t in TIERS],
                    textposition="outside",
                    textfont=dict(family="Menlo,monospace", color="#4b6480", size=10),
                    marker_color=[
                        TIER_COLORS.get(t["tier"], "#1a2535") if t["tier"] == q["tier"]
                        else "#111d2c"
                        for t in TIERS
                    ],
                    marker_line_color=[TIER_COLORS.get(t["tier"], "#1a2535") for t in TIERS],
                    marker_line_width=1.5,
                ))
                fig2.update_layout(**chart_layout(height=200, showlegend=False))
                st.plotly_chart(fig2, width="stretch")

            st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
            a1, a2, a3 = st.columns(3)
            with a1:
                copy_text = (
                    f"报价单 {qid}\n"
                    f"货币对：{q['pair']} · {CURRENCY_PAIRS[q['pair']]['name']}\n"
                    f"业务类型：{q['biz_type']} · {q['tier_label']}\n"
                    f"加点：{q['spread_bp']} BP\n"
                    f"报价汇率：{q['quote_rate']:.4f}\n"
                    f"预计月净利润：${q['profit_usd']:,.0f}\n"
                    f"生成时间：{qts}"
                )
                with st.popover("复制报价", use_container_width=True):
                    st.code(copy_text, language=None)
            with a2:
                if st.button("导出报价单", use_container_width=True):
                    st.toast("报价单已生成（演示模式）", icon="✓")
            with a3:
                if st.button("提交审批  ▸", use_container_width=True, type="primary"):
                    st.toast(f"{qid} 已提交审批", icon="✓")


# ══════════════════════════════════════════════════════════════
# TAB 3 — RETROSPECTIVE（价格回溯）
# ══════════════════════════════════════════════════════════════
with tab3:
    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    sf = st.multiselect(
        "状态筛选",
        ["正常", "偏低", "严重偏低", "超额完成"],
        default=["偏低", "严重偏低", "超额完成"],
    )
    filtered = (
        MERCHANTS[MERCHANTS["status"].isin(sf)].reset_index(drop=True)
        if sf else MERCHANTS.reset_index(drop=True)
    )

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    tc1, tc2 = st.columns([1.3, 1])

    with tc1:
        disp = filtered[[
            "icon", "name", "currency",
            "tier_promised", "tier_correct",
            "spread_current", "spread_correct",
            "deviation_pct", "monthly_loss",
        ]].copy()
        disp.columns = ["", "商户", "货币对", "承诺级", "应有级",
                        "当前BP", "应有BP", "偏离", "月损失"]
        disp["偏离"]   = (disp["偏离"] * 100).map("{:+.1f}%".format)
        disp["月损失"] = disp["月损失"].map(lambda v: f"${v:,.0f}" if v > 0 else "—")

        event = st.dataframe(
            disp,
            width="stretch",
            hide_index=True,
            height=300,
            on_select="rerun",
            selection_mode="single-row",
        )

        selected_rows = event.selection.rows
        if selected_rows:
            selected_name = filtered.iloc[selected_rows[0]]["name"]
        else:
            selected_name = (
                filtered.sort_values("monthly_loss", ascending=False).iloc[0]["name"]
            )

        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

        fig3 = go.Figure()
        fig3.add_trace(go.Bar(
            name="承诺级", x=filtered["name"],
            y=filtered["promised_volume"] / 1e6,
            marker_color="#111d2c", marker_line_color="#1a2535", marker_line_width=1,
        ))
        fig3.add_trace(go.Bar(
            name="实际量", x=filtered["name"],
            y=filtered["actual_volume"] / 1e6,
            marker_color=[
                "#da3633" if s == "严重偏低" else
                "#d29922" if s == "偏低" else
                "#2ea043" if s == "超额完成" else "#388bfd"
                for s in filtered["status"]
            ],
        ))
        fig3.update_layout(**chart_layout(barmode="group", height=240))
        fig3.update_xaxes(tickangle=-25, tickfont=dict(size=9))
        fig3.update_yaxes(title_text="交易量（百万USD）", title_font=dict(size=9))
        st.plotly_chart(fig3, width="stretch")

    with tc2:
        row = MERCHANTS[MERCHANTS["name"] == selected_name].iloc[0]
        sc  = STATUS_COLORS.get(row["status"], "#4b6480")

        st.markdown(
            f"<div style='border-left:3px solid {sc};padding:10px 16px;"
            f"background:#0a111c;border:1px solid #1a2535;"
            f"border-left:3px solid {sc};margin-bottom:16px'>"
            f"<div style='display:flex;align-items:center;gap:8px;margin-bottom:6px'>"
            f"<span style='color:{sc};font-size:.65rem;font-weight:700;"
            f"letter-spacing:.14em;text-transform:uppercase'>{row['status']}</span>"
            f"<span style='color:#1a2535'>·</span>"
            f"<span style='color:#8ba3be;font-size:.82rem;font-weight:500'>{row['name']}</span>"
            f"</div>"
            f"<div style='font-family:Menlo,monospace;font-size:.78rem;color:#4b6480'>"
            f"承诺 <span style='color:#6b8ba8'>${row['promised_volume']:,.0f}</span>"
            f"  →  实际 <span style='color:#6b8ba8'>${row['actual_volume']:,.0f}</span>"
            f"  <span style='color:{sc};font-weight:600'>"
            f"({row['deviation_pct']*100:+.1f}%)</span>"
            f"</div>"
            f"<div style='color:#2a3f56;font-size:.68rem;margin-top:4px;font-family:Menlo,monospace'>"
            f"{row['currency']}  ·  入网 {row['join_months']} 个月</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        st.markdown(ai_deviation_alert(row))

        months_h = pd.date_range(end=pd.Timestamp.now(), periods=6, freq="ME")
        rng      = np.random.default_rng(hash(selected_name) % 2**32)
        vols     = [row["actual_volume"] * rng.uniform(0.82, 1.18) for _ in range(6)]

        fig4 = go.Figure()
        r, g, b = int(sc[1:3], 16), int(sc[3:5], 16), int(sc[5:7], 16)
        fig4.add_trace(go.Scatter(
            x=months_h, y=vols, name="实际量",
            mode="lines+markers",
            line=dict(color=sc, width=2),
            marker=dict(size=5, color=sc, line=dict(color="#080c14", width=1.5)),
            fill="tozeroy",
            fillcolor=f"rgba({r},{g},{b},0.07)",
            hovertemplate="%{x|%b %Y}<br>$%{y:,.0f}<extra></extra>",
        ))
        fig4.add_trace(go.Scatter(
            x=months_h, y=[row["promised_volume"]] * 6, name="承诺级",
            mode="lines",
            line=dict(color="#1a2535", dash="dash", width=1.5),
            hovertemplate="Promised: $%{y:,.0f}<extra></extra>",
        ))
        fig4.update_layout(**chart_layout(height=200))
        st.plotly_chart(fig4, width="stretch")


# ══════════════════════════════════════════════════════════════
# TAB 4 — FX FORECAST（汇率预测）
# ══════════════════════════════════════════════════════════════
with tab4:
    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    pair_sel = st.selectbox(
        "货币对",
        list(CURRENCY_PAIRS.keys()),
        format_func=lambda k: f"{k}  ·  {CURRENCY_PAIRS[k]['name']}",
        key="rate_pair",
    )
    data = generate_rate_history(pair_sel)

    hist_x  = [d.strftime("%Y-%m-%d") for d in data["hist_dates"]]
    fut_x   = [d.strftime("%Y-%m-%d") for d in data["fut_dates"]]
    today_x = hist_x[-1]

    composite = np.mean(list(data["source_rates"].values()), axis=0)
    prev_comp = composite[-2]
    src_vals  = {src: data["source_rates"][src][-1] for src in data["source_rates"]}
    src_max   = np.max(list(data["source_rates"].values()), axis=0)
    src_min   = np.min(list(data["source_rates"].values()), axis=0)
    opt_i     = data["optimal_idx"]
    trend_dir = "上行" if data["trend"] > 0 else "下行"

    # ── Ticker 栏 ──
    delta       = composite[-1] - prev_comp
    delta_color = "#2ea043" if delta >= 0 else "#da3633"
    delta_arrow = "▲" if delta >= 0 else "▼"

    src_html = "".join(
        f"<div style='display:flex;flex-direction:column;align-items:center;"
        f"padding:0 16px;border-left:1px solid #1a2535'>"
        f"<span style='color:#2a3f56;font-size:.62rem;letter-spacing:.1em;"
        f"text-transform:uppercase;margin-bottom:2px'>{src}</span>"
        f"<span style='color:#6b8ba8;font-family:Menlo,monospace;font-size:.85rem;"
        f"font-weight:600'>{val:.4f}</span></div>"
        for src, val in src_vals.items()
    )
    signal_pct   = min(abs(data["trend"]) / 0.00015 * 100, 100)
    signal_color = "#f0a500" if signal_pct > 60 else "#d29922" if signal_pct > 30 else "#2a3f56"

    st.markdown(
        f"<div style='background:#0a111c;border:1px solid #1a2535;"
        f"padding:14px 20px;margin-bottom:1px'>"
        f"<div style='display:flex;align-items:center;gap:0;flex-wrap:wrap'>"
        f"<div style='display:flex;flex-direction:column;padding-right:20px;margin-right:4px'>"
        f"<span style='color:#f0a500;font-weight:700;font-size:1.05rem;"
        f"letter-spacing:-.01em'>{pair_sel}</span>"
        f"<span style='color:#3d5166;font-size:.62rem;margin-top:1px'>"
        f"{CURRENCY_PAIRS[pair_sel]['name']}</span>"
        f"</div>"
        f"<div style='display:flex;flex-direction:column;padding:0 20px;"
        f"border-left:1px solid #1a2535'>"
        f"<span style='color:#f0f6ff;font-family:Menlo,monospace;font-size:1.3rem;"
        f"font-weight:600;letter-spacing:-.02em'>{composite[-1]:.4f}</span>"
        f"<span style='color:{delta_color};font-family:Menlo,monospace;font-size:.75rem;"
        f"font-weight:600'>{delta_arrow} {abs(delta):.5f}</span>"
        f"</div>"
        f"{src_html}"
        f"<div style='margin-left:auto;display:flex;flex-direction:column;"
        f"align-items:flex-end;gap:4px'>"
        f"<span style='color:#2a3f56;font-size:.62rem;letter-spacing:.1em;"
        f"text-transform:uppercase'>信号强度</span>"
        f"<div style='display:flex;align-items:center;gap:8px'>"
        f"<div style='width:80px;background:#111d2c;height:3px'>"
        f"<div style='width:{signal_pct:.0f}%;background:{signal_color};height:3px'></div></div>"
        f"<span style='color:{signal_color};font-family:Menlo,monospace;font-size:.72rem;"
        f"font-weight:600'>{trend_dir} {signal_pct:.0f}%</span>"
        f"</div></div>"
        f"</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    cc, ac = st.columns([2, 1])

    with cc:
        fig5 = go.Figure()
        fig5.add_trace(go.Scatter(
            x=hist_x + hist_x[::-1],
            y=list(src_max) + list(src_min[::-1]),
            fill="toself", fillcolor="rgba(255,255,255,0.02)",
            line=dict(color="rgba(0,0,0,0)"),
            name="报价源区间", showlegend=True, hoverinfo="skip",
        ))
        fig5.add_trace(go.Scatter(
            x=hist_x, y=composite,
            name="综合均线", mode="lines",
            line=dict(color="#c8daea", width=1.8),
            hovertemplate="%{x}<br>%{y:.4f}<extra>综合均线</extra>",
        ))
        fig5.add_trace(go.Scatter(
            x=fut_x + fut_x[::-1],
            y=data["conf_up"] + data["conf_lo"][::-1],
            fill="toself", fillcolor="rgba(240,165,0,0.06)",
            line=dict(color="rgba(0,0,0,0)"),
            name="置信区间", showlegend=True, hoverinfo="skip",
        ))
        fig5.add_trace(go.Scatter(
            x=fut_x, y=data["fut_rates"],
            name="AI 预测", mode="lines",
            line=dict(color="#f0a500", width=2, dash="dot"),
            hovertemplate="%{x}<br>%{y:.4f}<extra>AI预测</extra>",
        ))
        fig5.add_trace(go.Scatter(
            x=[fut_x[opt_i]], y=[data["fut_rates"][opt_i]],
            name="最优锁汇", mode="markers",
            marker=dict(color="#f0a500", size=11, symbol="diamond",
                        line=dict(color="#da3633", width=2)),
            hovertemplate=(
                f"{fut_x[opt_i]}<br>Optimal: {data['fut_rates'][opt_i]:.4f}"
                "<extra>最优锁汇</extra>"
            ),
        ))
        fig5.add_annotation(
            x=fut_x[opt_i], y=data["fut_rates"][opt_i],
            text=f"  锁汇  {data['fut_rates'][opt_i]:.4f}",
            showarrow=False, xanchor="left",
            font=dict(color="#f0a500", size=10, family="'Menlo','Monaco',monospace"),
        )
        fig5.add_vline(x=today_x, line_width=1, line_dash="solid", line_color="#1a2535")
        fig5.add_annotation(
            x=today_x, y=1, yref="paper",
            text="TODAY", showarrow=False, xanchor="right", yanchor="top",
            font=dict(color="#2a3f56", size=8, family="'Menlo','Monaco',monospace"),
        )
        fig5.update_layout(**chart_layout(height=380, hovermode="x unified"))
        fig5.update_yaxes(title_text=pair_sel.split("/")[1], title_font=dict(size=9))
        st.plotly_chart(fig5, width="stretch")

    with ac:
        # 预测信号卡
        st.markdown(
            f"<div style='background:#0a111c;border:1px solid #1a2535;"
            f"border-top:2px solid #f0a500;padding:16px 18px;margin-bottom:16px'>"
            f"<div style='color:#3d5166;font-size:.62rem;font-weight:700;"
            f"letter-spacing:.16em;text-transform:uppercase;margin-bottom:10px'>"
            f"预测信号</div>"
            f"<div style='display:flex;justify-content:space-between;"
            f"align-items:baseline;margin-bottom:6px'>"
            f"<span style='color:#4b6480;font-size:.72rem'>30 天趋势</span>"
            f"<span style='color:#f0a500;font-family:Menlo,monospace;font-size:.9rem;"
            f"font-weight:700'>{trend_dir}</span>"
            f"</div>"
            f"<div style='display:flex;justify-content:space-between;"
            f"align-items:baseline;margin-bottom:4px'>"
            f"<span style='color:#4b6480;font-size:.72rem'>最优锁汇</span>"
            f"<span style='color:#8ba3be;font-family:Menlo,monospace;font-size:.78rem'>"
            f"{fut_x[opt_i]}</span>"
            f"</div>"
            f"<div style='display:flex;justify-content:space-between;align-items:baseline'>"
            f"<span style='color:#4b6480;font-size:.72rem'>参考汇率</span>"
            f"<span style='color:#c8daea;font-family:Menlo,monospace;font-size:.95rem;"
            f"font-weight:600'>{data['fut_rates'][opt_i]:.4f}</span>"
            f"</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        st.markdown(ai_rate_analysis(
            pair_sel, data["trend"], data["optimal_idx"], data["fut_rates"]
        ))

        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        st.markdown(_label(f"各级净收益 / 1M USD · {pair_sel}"), unsafe_allow_html=True)

        cost_bp   = CURRENCY_PAIRS[pair_sel]["cost_bp"]
        rows_html = ""
        for t in TIERS:
            net = 1_000_000 * (t["spread_bp"] - cost_bp) / 10_000
            clr = TIER_COLORS.get(t["tier"], "#4b6480")
            bar_w = int(t["spread_bp"] / 110 * 100)
            rows_html += (
                f"<div style='padding:8px 0;border-bottom:1px solid #111d2c'>"
                f"<div style='display:flex;justify-content:space-between;"
                f"align-items:center;margin-bottom:4px'>"
                f"<span style='color:{clr};font-size:.78rem;font-weight:600'>{t['label']}</span>"
                f"<span style='color:#c8daea;font-family:Menlo,monospace;font-size:.82rem;"
                f"font-weight:600'>${net:,.0f}</span>"
                f"</div>"
                f"<div style='background:#111d2c;height:2px'>"
                f"<div style='width:{bar_w}%;background:{clr};height:2px;opacity:.6'></div>"
                f"</div>"
                f"</div>"
            )
        st.markdown(
            f"<div style='background:#0a111c;padding:4px 14px;border:1px solid #1a2535'>"
            f"{rows_html}</div>",
            unsafe_allow_html=True,
        )

    # ── 多边汇率对比补充（新增功能）──────────────────────────
    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
    st.markdown(_label(f"多边汇率对比  ·  {pair_sel}  ·  市场参考报价"), unsafe_allow_html=True)

    sources = MULTI_EDGE_SOURCES.get(pair_sel, [])
    ksher_bp   = CURRENCY_PAIRS[pair_sel]["cost_bp"] + 28   # S级参考加点
    ksher_rate = CURRENCY_PAIRS[pair_sel]["base"] * (1 + ksher_bp / 10_000)

    type_colors = {
        "competitor":  "#4facfe",
        "blackmarket": "#da3633",
        "logistics":   "#f7971e",
    }
    type_labels = {
        "competitor":  "友商",
        "blackmarket": "黑市",
        "logistics":   "物流",
    }

    # Ksher 自身 + 多边来源横向对比
    me_cols = st.columns(len(sources) + 1)

    # Ksher 自身
    with me_cols[0]:
        st.markdown(
            f"<div style='background:#0a111c;border:1px solid #1a2535;"
            f"border-top:2px solid #f0a500;padding:12px 14px;text-align:center'>"
            f"<div style='color:#f0a500;font-size:.68rem;font-weight:700;"
            f"letter-spacing:.1em;margin-bottom:4px'>KSHER</div>"
            f"<div style='color:#3d5166;font-size:.62rem;margin-bottom:8px'>官方报价（S级）</div>"
            f"<div style='color:#f0f6ff;font-family:Menlo,monospace;font-size:.88rem;"
            f"font-weight:600'>{ksher_rate:.4f}</div>"
            f"<div style='color:#f0a500;font-size:.68rem;margin-top:4px;font-family:Menlo,monospace'>"
            f"{ksher_bp} BP</div>"
            f"<div style='color:#2ea043;font-size:.6rem;margin-top:6px'>✓ 合规通道</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    for col, src in zip(me_cols[1:], sources):
        tc    = type_colors.get(src["type"], "#3d5166")
        tl    = type_labels.get(src["type"], src["type"])
        rate  = CURRENCY_PAIRS[pair_sel]["base"] + src["offset"]
        bp    = src["spread_bp"]
        diff  = src["offset"] / CURRENCY_PAIRS[pair_sel]["base"] * 10_000  # offset in BP terms
        comp_tag = (
            f"<div style='color:#da3633;font-size:.6rem;margin-top:6px'>⚠ 无合规保障</div>"
            if src["type"] == "blackmarket" else
            f"<div style='color:#3d5166;font-size:.6rem;margin-top:6px'>{src['note'][:12]}...</div>"
        )
        with col:
            st.markdown(
                f"<div style='background:#0a111c;border:1px solid #1a2535;"
                f"border-top:2px solid {tc};padding:12px 14px;text-align:center'>"
                f"<div style='color:{tc};font-size:.62rem;font-weight:700;"
                f"letter-spacing:.1em;margin-bottom:2px'>{tl}</div>"
                f"<div style='color:#3d5166;font-size:.6rem;margin-bottom:8px;white-space:nowrap;"
                f"overflow:hidden;text-overflow:ellipsis'>{src['name']}</div>"
                f"<div style='color:#c8daea;font-family:Menlo,monospace;font-size:.88rem;"
                f"font-weight:600'>{rate:.4f}</div>"
                f"<div style='color:{tc};font-size:.68rem;margin-top:4px;font-family:Menlo,monospace'>"
                f"{'N/A' if bp is None else f'{bp} BP'}"
                f"  <span style='color:#2a3f56;font-size:.6rem'>({diff:+.0f}BP vs Ksher)</span>"
                f"</div>"
                f"{comp_tag}"
                f"</div>",
                unsafe_allow_html=True,
            )

    # AI 分析建议
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    with st.expander("AI 定价建议（基于多边对比）", expanded=True):
        s_tier_bp = next(t["spread_bp"] for t in TIERS if t["tier"] == "S")
        st.markdown(ai_multi_edge_analysis(pair_sel, s_tier_bp, CURRENCY_PAIRS[pair_sel]["base"]))


# ══════════════════════════════════════════════════════════════
# TAB 5 — AI 助手
# ══════════════════════════════════════════════════════════════

def _parse_intent(msg: str) -> dict:
    """解析用户意图，返回 intent 类型和关键参数"""
    msg_lower = msg.lower().strip()

    # 报价意图
    quote_patterns = [
        r"(?:报价|出价|定价|quote).*?([A-Z]{3}/[A-Z]{3})",
        r"([A-Z]{3}/[A-Z]{3}).*?(?:报价|出价|定价|quote)",
    ]
    for pat in quote_patterns:
        m = re.search(pat, msg, re.IGNORECASE)
        if m:
            pair = m.group(1).upper()
            vol_m = re.search(r"(\d+(?:\.\d+)?)\s*(?:万|w)", msg)
            vol_m2 = re.search(r"(\d+(?:\.\d+)?)\s*(?:百万|M|million)", msg, re.IGNORECASE)
            vol_m3 = re.search(r"(\d[\d,]*)\s*(?:美元|usd|USD)", msg)
            volume = 1_500_000
            if vol_m:
                volume = int(float(vol_m.group(1)) * 10_000)
            elif vol_m2:
                volume = int(float(vol_m2.group(1)) * 1_000_000)
            elif vol_m3:
                volume = int(vol_m3.group(1).replace(",", ""))
            biz = "B2B" if "b2b" in msg_lower else "B2C"
            return {"intent": "quote", "pair": pair, "volume": volume, "biz_type": biz}

    # 如果只提到了货币对名称
    for pair_key, pair_cfg in CURRENCY_PAIRS.items():
        if pair_key.lower() in msg_lower or pair_cfg["name"].replace("/", "").replace("人民币", "") in msg:
            if any(w in msg for w in ["报价", "出价", "定价", "加点", "spread", "quote"]):
                return {"intent": "quote", "pair": pair_key, "volume": 1_500_000, "biz_type": "B2C"}

    # 商户查询
    for _, row in MERCHANTS.iterrows():
        if row["name"] in msg:
            return {"intent": "merchant", "merchant_name": row["name"]}

    if any(w in msg for w in ["预警", "偏离", "异常", "跟进", "紧急", "问题商户", "需要处理"]):
        return {"intent": "alerts"}

    # 汇率/结算建议
    for pair_key, pair_cfg in CURRENCY_PAIRS.items():
        if pair_key.lower() in msg_lower or pair_cfg["name"] in msg:
            if any(w in msg for w in ["汇率", "预测", "趋势", "锁汇", "结算", "换汇", "走势"]):
                return {"intent": "rate_advice", "pair": pair_key}

    if any(w in msg for w in ["汇率", "预测", "趋势", "锁汇", "结算", "换汇"]):
        return {"intent": "rate_advice", "pair": "THB/CNY"}

    # 概况总结
    if any(w in msg for w in ["概况", "总结", "整体", "dashboard", "情况", "今天", "怎么样"]):
        return {"intent": "summary"}

    # 帮助
    if any(w in msg for w in ["帮助", "help", "你能做什么", "功能", "怎么用"]):
        return {"intent": "help"}

    return {"intent": "unknown"}


def _generate_response(intent_data: dict) -> str:
    """根据意图生成响应"""
    intent = intent_data["intent"]

    if intent == "quote":
        pair = intent_data["pair"]
        if pair not in CURRENCY_PAIRS:
            avail = "、".join(CURRENCY_PAIRS.keys())
            return f"抱歉，暂不支持 **{pair}** 的报价。\n\n当前支持的货币对：{avail}"

        volume = intent_data["volume"]
        biz_type = intent_data["biz_type"]
        q = calculate_quote(pair, volume, biz_type)

        response = (
            f"### 💰 {pair} 报价方案\n\n"
            f"| 项目 | 内容 |\n|------|------|\n"
            f"| 货币对 | **{pair}** · {CURRENCY_PAIRS[pair]['name']} |\n"
            f"| 业务类型 | {biz_type} |\n"
            f"| 月交易量 | ${volume:,.0f} |\n"
            f"| 客户层级 | **{q['tier_label']}** |\n"
            f"| 加点 | **{q['spread_bp']} BP** |\n"
            f"| 报价汇率 | `{q['quote_rate']:.4f}` |\n"
            f"| 预计月毛收入 | ${q['gross_rev_usd']:,.0f} |\n"
            f"| 预计月净利润 | **${q['profit_usd']:,.0f}** |\n"
            f"| 利润率 | {q['margin_pct']:.1f}% |\n\n"
        )

        if biz_type == "B2B":
            response += (
                "**建议**：B2B 客户已享额外 5BP 折扣，建议同步签订季度体量承诺协议，"
                "合同中注明价格回溯条款。\n"
            )
        else:
            response += "**建议**：B2C 流量型客户，重点监控月度体量达标率（预警线 85%）。\n"

        return response

    elif intent == "merchant":
        name = intent_data["merchant_name"]
        row = MERCHANTS[MERCHANTS["name"] == name].iloc[0]
        sc = STATUS_COLORS.get(row["status"], "#4b6480")
        dev_pct = row["deviation_pct"] * 100

        response = (
            f"### 📊 商户档案 — {name}\n\n"
            f"| 项目 | 内容 |\n|------|------|\n"
            f"| 状态 | **{row['status']}** |\n"
            f"| 货币对 | {row['currency']} |\n"
            f"| 承诺层级 | {row['tier_promised']} 级 |\n"
            f"| 实际匹配层级 | {row['tier_correct']} 级 |\n"
            f"| 承诺月交易量 | ${row['promised_volume']:,.0f} |\n"
            f"| 实际月均交易量 | ${row['actual_volume']:,.0f} |\n"
            f"| 体量偏离 | {dev_pct:+.1f}% |\n"
            f"| 当前加点 | {row['spread_current']} BP |\n"
            f"| 应有加点 | {row['spread_correct']} BP |\n"
            f"| 月度偏离损失 | ${row['monthly_loss']:,.0f} |\n"
            f"| 入网时间 | {row['join_months']} 个月 |\n\n"
        )
        response += ai_deviation_alert(row)
        return response

    elif intent == "alerts":
        urgent = (
            MERCHANTS[MERCHANTS["status"].isin(["偏低", "严重偏低"])]
            .sort_values("monthly_loss", ascending=False)
        )
        if urgent.empty:
            return "✅ 当前没有需要紧急处理的商户，所有商户体量达标率正常。"

        response = f"### 🚨 待处理预警 — 共 {len(urgent)} 家商户\n\n"
        response += "| # | 商户 | 状态 | 偏离 | 月损失 |\n|---|------|------|------|--------|\n"
        for i, (_, r) in enumerate(urgent.iterrows(), 1):
            status_icon = "🔴" if r["status"] == "严重偏低" else "🟡"
            response += (
                f"| {i} | {r['name']} | {status_icon} {r['status']} | "
                f"{r['deviation_pct']*100:+.1f}% | ${r['monthly_loss']:,.0f} |\n"
            )

        total_loss = urgent["monthly_loss"].sum()
        response += (
            f"\n**合计月度敞口：${total_loss:,.0f}**\n\n"
            f"**建议优先处理**：{urgent.iloc[0]['name']}（损失最大），"
            f"建议本周内安排 BD 与客户沟通体量预期。"
        )
        return response

    elif intent == "rate_advice":
        pair = intent_data["pair"]
        if pair not in CURRENCY_PAIRS:
            return f"暂不支持 {pair} 的汇率分析，支持：{'、'.join(CURRENCY_PAIRS.keys())}"

        data = generate_rate_history(pair)
        response = f"### 📈 {pair} 汇率研判与结算建议\n\n"
        response += ai_settlement_advice(pair, data["trend"], data["optimal_idx"], data["fut_rates"])
        response += "\n\n---\n\n"
        response += ai_rate_analysis(pair, data["trend"], data["optimal_idx"], data["fut_rates"])
        return response

    elif intent == "summary":
        dev_n = len(MERCHANTS[MERCHANTS["status"].isin(["偏低", "严重偏低"])])
        severe_n = len(MERCHANTS[MERCHANTS["status"] == "严重偏低"])
        total_loss = MERCHANTS["monthly_loss"].sum()
        last_margin = COMPANY_MONTHLY["margin"].iloc[-1]

        response = (
            f"### 📋 今日运营概况\n\n"
            f"| 指标 | 数值 |\n|------|------|\n"
            f"| 在管商户 | {len(MERCHANTS)} 家 |\n"
            f"| 价格偏离商户 | **{dev_n} 家**（其中 {severe_n} 家严重） |\n"
            f"| 月度潜在损失 | **${total_loss:,.0f}** |\n"
            f"| 本月利润率 | {last_margin:.1f}% |\n\n"
        )

        if severe_n > 0:
            top = MERCHANTS[MERCHANTS["status"] == "严重偏低"].sort_values("monthly_loss", ascending=False).iloc[0]
            response += (
                f"⚠️ **需要关注**：{top['name']} 体量严重偏低，"
                f"月损失 ${top['monthly_loss']:,.0f}，建议优先跟进。\n\n"
            )

        response += (
            "**今日建议行动**\n"
            "1. 处理严重偏离商户的价格回调\n"
            "2. 检查大客户结算时机（参见汇率预测）\n"
            "3. 关注近期到期的体量承诺协议"
        )
        return response

    elif intent == "help":
        return (
            "### 🤖 我能帮你做什么\n\n"
            "我是 **竞价夺天下 AI 助手**，专为 BD/运营团队设计，支持以下能力：\n\n"
            "| 场景 | 示例问法 |\n|------|----------|\n"
            "| 快速报价 | \"帮我出一个 THB/CNY 200万月量的 B2B 报价\" |\n"
            "| 商户查询 | \"泰达国际贸易 最近情况怎么样\" |\n"
            "| 预警处理 | \"哪些商户需要紧急跟进\" |\n"
            "| 汇率建议 | \"USD/CNY 最近适合结算吗\" |\n"
            "| 运营概况 | \"今天整体情况怎么样\" |\n\n"
            "直接用自然语言提问即可，我会实时为你分析并给出建议。"
        )

    else:
        return (
            "抱歉，我不太确定你的意思。你可以试试：\n\n"
            "- **报价**：\"帮我出一个 THB/CNY 300万的报价\"\n"
            "- **商户查询**：\"查一下泰达国际贸易\"\n"
            "- **预警**：\"哪些商户需要处理\"\n"
            "- **汇率**：\"THB/CNY 适合结算吗\"\n"
            "- **概况**：\"今天整体怎么样\"\n\n"
            "输入 **帮助** 查看完整功能列表。"
        )


def _build_context() -> str:
    dev_n = len(MERCHANTS[MERCHANTS["status"].isin(["偏低", "严重偏低"])])
    top3  = "; ".join(
        f"{r['name']}(${r['monthly_loss']:,.0f})"
        for _, r in MERCHANTS.nlargest(3, "monthly_loss").iterrows()
    )
    return (
        f"【当前数据快照】在管商户 {len(MERCHANTS)} 家；"
        f"价格偏离商户 {dev_n} 家；"
        f"月损失 TOP3：{top3}；"
        f"本月利润率 {COMPANY_MONTHLY['margin'].iloc[-1]:.1f}%。"
    )


with tab5:
    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    mode_badge = (
        "<span style='color:#00d4aa;font-size:.6rem;border:1px solid #00d4aa;"
        "padding:2px 8px;letter-spacing:.1em'>CLAUDE API</span>"
        if has_api() else
        "<span style='color:#3d5166;font-size:.6rem;border:1px solid #1a2535;"
        "padding:2px 8px;letter-spacing:.1em'>DEMO MODE</span>"
    )
    st.markdown(
        f"<div style='background:#0a111c;border:1px solid #1a2535;border-left:3px solid #f0a500;"
        f"padding:14px 20px;margin-bottom:20px'>"
        f"<div style='display:flex;align-items:center;justify-content:space-between'>"
        f"<div style='display:flex;align-items:center;gap:12px'>"
        f"<span style='font-size:1.3rem'>🤖</span>"
        f"<div>"
        f"<div style='color:#f0f6ff;font-size:.88rem;font-weight:600'>AI 定价助手</div>"
        f"<div style='color:#3d5166;font-size:.72rem;margin-top:2px'>"
        f"由 Claude API 驱动 · 报价 / 汇率研判 / 商户分析 · 自然语言交互</div>"
        f"</div></div>"
        f"<div>{mode_badge}</div>"
        f"</div></div>",
        unsafe_allow_html=True,
    )

    st.markdown(_label("快捷提问"), unsafe_allow_html=True)
    sc1, sc2, sc3, sc4 = st.columns(4)
    shortcuts = [
        ("今天整体情况怎么样", sc1),
        ("哪些商户需要紧急跟进", sc2),
        ("THB/CNY 200万 B2B 报价", sc3),
        ("USD/CNY 适合结算吗", sc4),
    ]
    for text, col in shortcuts:
        with col:
            if st.button(text, use_container_width=True, key=f"sc5_{text}"):
                st.session_state.pending_input5 = text

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": (
                    "你好！我是**竞价夺天下 AI 助手**，由 Claude API 驱动。\n\n"
                    "我已接入实时商户数据，可以帮你：\n"
                    "- **报价**：\"帮我出一个 THB/CNY 200万 B2B 报价\"\n"
                    "- **汇率研判**：\"USD/CNY 现在适合结算吗\"\n"
                    "- **商户分析**：\"泰达国际贸易情况怎么样\"\n"
                    "- **预警处理**：\"哪些商户需要跟进\"\n\n"
                    "直接用自然语言提问即可。"
                ),
            }
        ]
    if "pending_input5" not in st.session_state:
        st.session_state.pending_input5 = None

    chat_container = st.container(height=440)
    with chat_container:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"], avatar="🤖" if msg["role"] == "assistant" else "👤"):
                st.markdown(msg["content"])

    user_input = st.chat_input("输入你的问题，例如：帮我出一个 THB/CNY 300万的报价...")
    final_input = user_input or st.session_state.pop("pending_input5", None)

    if final_input:
        st.session_state.chat_history.append({"role": "user", "content": final_input})
        ctx = _build_context()
        messages_for_claude = [
            {"role": "user", "content": f"{ctx}\n\n用户问题：{final_input}"}
        ]
        with chat_container:
            with st.chat_message("user", avatar="👤"):
                st.markdown(final_input)
            with st.chat_message("assistant", avatar="🤖"):
                full_response = st.write_stream(stream_chat(messages_for_claude))
        st.session_state.chat_history.append(
            {"role": "assistant", "content": full_response}
        )
        st.rerun()

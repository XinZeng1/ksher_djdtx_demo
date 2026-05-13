import { scenarios } from "./data.js";

const state = {
  scenarioId: scenarios[0].id,
  reportLang: "zh"
};

const $ = (selector) => document.querySelector(selector);
const currency = (value) =>
  new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 0 }).format(value);
const pct = (value) => `${value > 0 ? "+" : ""}${value}%`;

function currentScenario() {
  return scenarios.find((scenario) => scenario.id === state.scenarioId) || scenarios[0];
}

function setText(selector, value) {
  const node = $(selector);
  if (node) node.textContent = value;
}

function renderScenarioOptions() {
  const select = $("#scenario-select");
  select.innerHTML = scenarios
    .map((scenario) => `<option value="${scenario.id}">${scenario.name}</option>`)
    .join("");
  select.value = state.scenarioId;
  select.addEventListener("change", (event) => {
    state.scenarioId = event.target.value;
    render();
  });
}

function renderHero(data) {
  setText("#scenario-title", data.title);
  setText("#scenario-summary", data.summary);
  setText("#profit-score", data.profitScore);

  const inputItems = [
    ["商户", data.merchant.name],
    ["行业/地区", `${data.merchant.industry} · ${data.merchant.region}`],
    ["币种", data.merchant.currencyPair],
    ["待结算", `${currency(data.merchant.pendingSettlement)} ${data.merchant.currencyPair.split("/")[0]}`],
    ["月 GPV", `¥${currency(data.merchant.monthlyGpv)}`],
    ["结算 SLA", data.merchant.settlementDeadline],
    ["换汇笔数", `${currency(data.merchant.exchangeTrades)} 笔/月`],
    ["数据来源", data.fx.modelInputs[0]]
  ];

  $("#input-grid").innerHTML = inputItems
    .map(([label, value]) => `<div class="input-item"><span>${label}</span><strong>${value}</strong></div>`)
    .join("");
}

function renderKpis(data) {
  const bestOption = data.settlement.options.find((option) => option.id === data.settlement.recommended);
  const monthlyProfit = data.experiment.aiProfit - data.experiment.controlProfit;
  const kpis = [
    { label: "正收益参考率", value: `${data.fx.accuracy}%`, hint: "历史正收益建议占比" },
    { label: "建议采纳率", value: `${data.experiment.adoption}%`, hint: "试点销售/运营采纳" },
    { label: "单次建议收益", value: `¥${currency(bestOption.expectedProfit)}`, hint: bestOption.label },
    { label: "月利润增量", value: `¥${currency(monthlyProfit)}`, hint: "AI 组 vs 对照组" }
  ];

  $("#kpi-grid").innerHTML = kpis
    .map(
      (item) => `
        <div class="kpi-card">
          <span>${item.label}</span>
          <strong>${item.value}</strong>
          <small>${item.hint}</small>
        </div>
      `
    )
    .join("");
}

function wave(index, seed) {
  return Math.sin(index * 1.73 + seed) + Math.cos(index * 0.47 + seed * 0.3) * 0.55;
}

function createHourlyForecast(data) {
  const total = 72;
  const profile = data.fx.klineProfile || { futureDrift: 0.0012, volatility: 0.001 };
  const seed = data.id.split("").reduce((sum, char) => sum + char.charCodeAt(0), 0) / 17;
  const decimals = data.fx.currentRate >= 1 ? 4 : 5;
  const points = [];
  let rate = data.fx.currentRate;
  for (let index = 0; index < total; index += 1) {
    const drift = (profile.futureDrift / total) * (1 + wave(index, seed) * 0.2);
    const movement = data.fx.currentRate * (drift + wave(index, seed) * profile.volatility * 0.055);
    rate = Math.max(0.0001, rate + movement);
    points.push({
      hour: index + 1,
      rate: Number(rate.toFixed(decimals)),
      day: Math.floor(index / 24) + 1
    });
  }

  return points;
}

function maxOpportunity(data) {
  const points = createHourlyForecast(data);
  const deltas = points.map((point) => ({
    ...point,
    delta: point.rate - data.fx.currentRate
  }));
  const bestGain = deltas.reduce((best, item) => (item.delta > best.delta ? item : best), deltas[0]);
  const worstLoss = deltas.reduce((worst, item) => (item.delta < worst.delta ? item : worst), deltas[0]);
  const target = Math.abs(bestGain.delta) >= Math.abs(worstLoss.delta) ? bestGain : worstLoss;
  return {
    ...target,
    profit: Math.round(target.delta * data.merchant.pendingSettlement * data.merchant.fxMargin * 100),
    points
  };
}

function renderFxChart(data) {
  const points = createHourlyForecast(data);
  const values = [data.fx.currentRate, ...points.map((item) => item.rate)];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const width = 660;
  const height = 210;
  const offsetX = 42;
  const offsetY = 38;

  const y = (value) => offsetY + height - ((value - min) / range) * height;
  const x = (index) => offsetX + (index / points.length) * width;
  const chartPoints = [{ hour: 0, rate: data.fx.currentRate, day: 0 }, ...points];
  const path = chartPoints
    .map((item, index) => `${index === 0 ? "M" : "L"} ${x(index)} ${y(item.rate)}`)
    .join(" ");
  const area = `${path} L ${offsetX + width} ${offsetY + height} L ${offsetX} ${offsetY + height} Z`;
  const opportunity = maxOpportunity(data);
  const opportunityIndex = opportunity.hour;
  const opportunityX = x(opportunityIndex);
  const opportunityY = y(opportunity.rate);

  const grid = Array.from({ length: 5 }, (_, index) => {
    const lineY = offsetY + (height / 4) * index;
    const value = max - (range / 4) * index;
    return `
      <line class="grid-line" x1="${offsetX}" y1="${lineY}" x2="${offsetX + width}" y2="${lineY}" />
      <text class="axis-label" x="6" y="${lineY + 4}">${value.toFixed(data.fx.currentRate >= 1 ? 3 : 5)}</text>
    `;
  }).join("");

  const dayMarkers = [0, 24, 48, 72]
    .map((hour) => {
      const markerX = x(hour);
      return `
        <line class="day-marker" x1="${markerX}" y1="${offsetY}" x2="${markerX}" y2="${offsetY + height}" />
        <text class="x-label" x="${markerX - 14}" y="286">${hour === 0 ? "现在" : `+${hour}h`}</text>
      `;
    })
    .join("");

  $("#fx-chart").innerHTML = `
    <defs>
      <linearGradient id="forecast-area" x1="0" x2="0" y1="0" y2="1">
        <stop offset="0%" stop-color="#1dd3b0" stop-opacity="0.34" />
        <stop offset="100%" stop-color="#60a5fa" stop-opacity="0" />
      </linearGradient>
    </defs>
    ${grid}
    ${dayMarkers}
    <path class="forecast-area-line" d="${area}" />
    <path class="forecast-line" d="${path}" />
    <circle class="current-dot" cx="${offsetX}" cy="${y(data.fx.currentRate)}" r="5" />
    <circle class="opportunity-dot ${opportunity.delta >= 0 ? "gain" : "loss"}" cx="${opportunityX}" cy="${opportunityY}" r="7" />
    <text class="zone-label" x="${offsetX + 8}" y="26">未来 72 小时 · 行情趋势参考</text>
    <text class="zone-label forecast-label" x="${opportunityX - 44}" y="${Math.max(18, opportunityY - 14)}">${opportunity.hour}h · ${opportunity.rate}</text>
  `;

  $("#confidence-pill").textContent = `综合多方参考 · 参考强度 ${data.fx.confidence}%`;
}

function ratePosition(data) {
  const values = data.fx.history;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const pos = (data.fx.currentRate - min) / range;
  const pct = Math.round(pos * 100);
  const label = pos > 0.65 ? "区间偏高" : pos < 0.35 ? "区间偏低" : "区间中位";
  const color = pos > 0.65 ? "var(--green)" : pos < 0.35 ? "var(--rose)" : "var(--amber)";
  const decimals = data.fx.currentRate >= 1 ? 4 : 5;
  return { pct, label, color, min: min.toFixed(decimals), max: max.toFixed(decimals) };
}

function renderRatePosition(data) {
  const rp = ratePosition(data);
  const vol = data.fx.volatility;
  const volHigh = vol === "高" || vol === "中高";
  const volLow = vol === "低";
  const volColor = volHigh ? "var(--amber)" : volLow ? "var(--green)" : "var(--muted)";
  const volTip = volHigh
    ? `⚡ 波动${vol} · 建议分批操作`
    : volLow
    ? `✓ 波动${vol} · 直接结算更稳健`
    : `→ 波动${vol} · 按参考建议执行`;

  $("#rate-position").innerHTML = `
    <div style="display:flex;align-items:center;gap:20px;padding:14px 20px;
      background:rgba(13,20,31,0.9);border-top:1px solid rgba(151,164,191,0.1);
      border-bottom:1px solid rgba(151,164,191,0.1)">
      <div style="flex-shrink:0;min-width:80px">
        <div style="font-size:0.6rem;color:var(--muted);letter-spacing:0.12em;
          text-transform:uppercase;margin-bottom:4px">汇率近期位置</div>
        <div style="font-size:1.1rem;font-weight:700;color:${rp.color};
          letter-spacing:-0.01em">${rp.label}</div>
      </div>
      <div style="flex:1">
        <div style="height:6px;background:rgba(255,255,255,0.06);border-radius:3px;
          position:relative;margin-bottom:6px">
          <div style="position:absolute;left:0;top:0;height:100%;width:${rp.pct}%;
            background:${rp.color};border-radius:3px;opacity:0.75"></div>
          <div style="position:absolute;top:-5px;left:${rp.pct}%;width:16px;height:16px;
            border-radius:50%;background:${rp.color};transform:translateX(-50%);
            box-shadow:0 0 10px ${rp.color};border:2px solid rgba(7,10,16,0.8)"></div>
        </div>
        <div style="display:flex;justify-content:space-between">
          <span style="font-size:0.65rem;color:var(--muted);opacity:0.55;
            font-variant-numeric:tabular-nums">${rp.min}</span>
          <span style="font-size:0.6rem;color:var(--muted);opacity:0.3">近30日区间</span>
          <span style="font-size:0.65rem;color:var(--muted);opacity:0.55;
            font-variant-numeric:tabular-nums">${rp.max}</span>
        </div>
      </div>
      <div style="flex-shrink:0;padding:7px 14px;border:1px solid ${volColor};
        border-radius:20px;font-size:0.75rem;color:${volColor};font-weight:500;
        white-space:nowrap;background:rgba(13,20,31,0.6)">${volTip}</div>
    </div>`;
}

function renderPredictionTable(data) {
  const points = createHourlyForecast(data);
  const opportunity = maxOpportunity(data);
  const lastPoint = points[points.length - 1];
  const rows = [
    {
      horizon: "+1h",
      rate: points[0].rate,
      change: Number((((points[0].rate - data.fx.currentRate) / data.fx.currentRate) * 100).toFixed(2)),
      confidence: Math.min(95, data.fx.confidence + 4),
      action: points[0].rate >= data.fx.currentRate ? "短线观察" : "提前止损"
    },
    {
      horizon: `${opportunity.hour}h`,
      rate: opportunity.rate,
      change: Number(((opportunity.delta / data.fx.currentRate) * 100).toFixed(2)),
      confidence: data.fx.confidence,
      action: opportunity.delta >= 0 ? "峰值止盈" : "亏损预警"
    },
    {
      horizon: "+72h",
      rate: lastPoint.rate,
      change: Number((((lastPoint.rate - data.fx.currentRate) / data.fx.currentRate) * 100).toFixed(2)),
      confidence: Math.max(60, data.fx.confidence - 8),
      action: "三日收敛"
    }
  ]
    .map(
      (item) => `
        <div class="prediction-row">
          <span>${item.horizon}</span>
          <strong>${item.rate.toFixed(4)}</strong>
          <em class="${item.change >= 0 ? "up" : "down"}">${pct(item.change)}</em>
          <small>${item.confidence}% · ${item.action}</small>
        </div>
      `
    )
    .join("");

  const quotes = data.fx.competitors
    .map((item) => `<div><span>${item.name}</span><strong>${item.rate.toFixed(4)}</strong></div>`)
    .join("");

  $("#prediction-table").innerHTML = `
    <div class="mini-table">${rows}</div>
    <div class="quote-strip">${quotes}</div>
    <div class="alert-stack">${data.fx.alerts.map((alert) => `<p>${alert}</p>`).join("")}</div>
  `;
}

function renderSettlement(data) {
  const recommended = data.settlement.options.find((option) => option.id === data.settlement.recommended);
  const immediate = data.settlement.options.find((option) => option.id === "now") || data.settlement.options[0];
  const split = data.settlement.options.find((option) => option.id === "split") || recommended;
  const opportunity = maxOpportunity(data);
  const opportunityLabel = opportunity.delta >= 0 ? "收益最大化" : "亏损最大化";
  const opportunityCopy =
    opportunity.delta >= 0
      ? `${opportunity.hour} 小时后行情参考区间高点约 ${opportunity.rate}，适合捕捉短线收益窗口。`
      : `${opportunity.hour} 小时后行情参考区间低点约 ${opportunity.rate}，需要提前止损或避免等待。`;
  const opportunityProfit = Math.round(
    opportunity.delta * data.merchant.pendingSettlement * data.merchant.fxMargin * 100
  );
  $("#recommendation-main").innerHTML = `
    <span>参考建议</span>
    <strong>${recommended.label}</strong>
    <p>${recommended.output}</p>
    <div>
      <b>预计收益 ¥${currency(recommended.expectedProfit)}</b>
      <em>风险 ${recommended.risk}</em>
    </div>
  `;

  const decisionPoints = [
    {
      id: "now",
      title: "立即换汇",
      value: immediate.expectedProfit,
      status: "确定性收益",
      detail: immediate.output,
      input: immediate.input
    },
    {
      id: "wait",
      title: `${opportunity.hour} 小时后${opportunityLabel}`,
      value: opportunityProfit,
      status: opportunity.delta >= 0 ? "参考收益峰值" : "参考亏损峰值",
      detail: opportunityCopy,
      input: `行情趋势参考 72h + 当前汇率 ${data.fx.currentRate}`
    },
    {
      id: "split",
      title: "分批止盈",
      value: split.expectedProfit,
      status: "收益/风险平衡",
      detail: split.output,
      input: split.input
    }
  ];

  $("#option-list").innerHTML = decisionPoints
    .map(
      (option) => `
        <div class="option-card ${option.id === data.settlement.recommended ? "selected" : ""}">
          <div>
            <span>${option.title}</span>
            <strong class="${option.value >= 0 ? "up" : "down"}">${option.value >= 0 ? "" : "-"}¥${currency(Math.abs(option.value))}</strong>
          </div>
          <p>${option.status}</p>
          <small>输入：${option.input}</small>
          <small>输出：${option.detail}</small>
        </div>
      `
    )
    .join("");
}

function renderMerchant(data) {
  const healthScore = $("#health-score");
  healthScore.textContent = `${data.merchantOps.health}`;
  healthScore.parentElement.style.setProperty("--health", `${data.merchantOps.health}%`);
  $("#merchant-grid").innerHTML = data.merchantOps.metrics
    .map(
      (metric) => `
        <div class="metric-tile">
          <span>${metric.label}</span>
          <strong>${metric.value}</strong>
          <small>${metric.trend}</small>
        </div>
      `
    )
    .join("");

  $("#anomaly-list").innerHTML = data.merchantOps.anomalies
    .map(
      (item) => `
        <div class="anomaly-item level-${item.level}">
          <span>${item.level}</span>
          <div>
            <strong>${item.title}</strong>
            <p>${item.detail}</p>
          </div>
        </div>
      `
    )
    .join("");
}

function renderGrowth(data) {
  const total = data.growth.reduce((sum, item) => sum + item.expectedProfit, 0);
  $("#impact-total").textContent = `¥${currency(total)}`;
  $("#growth-list").innerHTML = data.growth
    .map(
      (item) => `
        <div class="growth-item">
          <div class="growth-type">${item.type}</div>
          <div>
            <strong>${item.title}</strong>
            <p>${item.output}</p>
            <small>输入：${item.input}</small>
            ${item.salesScript ? `<div style="margin-top:8px;padding:8px 10px;background:rgba(246,200,95,0.06);border-left:2px solid var(--amber);border-radius:0 4px 4px 0"><span style="font-size:0.6rem;color:var(--amber);letter-spacing:0.08em;text-transform:uppercase;font-weight:600">话术参考</span><p style="margin:4px 0 0;font-size:0.72rem;color:var(--muted);line-height:1.55">${item.salesScript}</p></div>` : ""}
          </div>
          <div class="growth-impact">
            <span>GPV ${pct(Math.round(item.expectedGpv * 100))}</span>
            <b>¥${currency(item.expectedProfit)}</b>
          </div>
        </div>
      `
    )
    .join("");
}

function renderExperiment(data) {
  const rows = [
    ["对照组利润", data.experiment.controlProfit],
    ["AI 组利润", data.experiment.aiProfit],
    ["换汇收益提升", data.experiment.fxUplift],
    ["留存收益提升", data.experiment.retentionUplift],
    ["交易量收益提升", data.experiment.gpvUplift]
  ];
  const max = Math.max(...rows.map((row) => row[1]));

  $("#experiment-bars").innerHTML = rows
    .map(
      ([label, value]) => `
        <div class="bar-row">
          <span>${label}</span>
          <div><i style="width: ${(value / max) * 100}%"></i></div>
          <strong>¥${currency(value)}</strong>
        </div>
      `
    )
    .join("");

  $("#value-model").innerHTML = `
    <div><span>人工耗时降低</span><strong>${data.experiment.laborReduction}%</strong></div>
    <div><span>建议正收益率</span><strong>${data.experiment.positiveRate}%</strong></div>
    <div><span>利润模型</span><strong>换汇收益 + 留存收益 + GPV 增量</strong></div>
  `;
}

function renderReport(data) {
  const bestOption = data.settlement.options.find((option) => option.id === data.settlement.recommended);
  const zh = `
    <h3>${data.merchant.name} 经营周报</h3>
    <p>本周期商户健康度 ${data.merchantOps.health} 分，流失风险 ${data.merchantOps.retentionRisk}%。综合参考建议采用「${bestOption.label}」，预计单次结算收益 ¥${currency(bestOption.expectedProfit)}。</p>
    <p>主要问题：${data.merchantOps.anomalies[0].title}。建议销售优先沟通「${data.growth[0].title}」，预计带来 ¥${currency(data.growth[0].expectedProfit)} 利润增量。</p>
    <p>下一步：执行建议后记录采纳状态、实际收益和商户反馈，用于 A/B 归因和模型迭代。</p>
  `;
  const en = `
    <h3>${data.merchant.name} Weekly Insight</h3>
    <p>The merchant health score is ${data.merchantOps.health}, with ${data.merchantOps.retentionRisk}% retention risk. The recommended action is "${bestOption.label}", with estimated settlement profit of CNY ${currency(bestOption.expectedProfit)}.</p>
    <p>Key issue: ${data.merchantOps.anomalies[0].title}. Suggested action: "${data.growth[0].title}", estimated profit uplift CNY ${currency(data.growth[0].expectedProfit)}.</p>
    <p>Next step: capture adoption, actual profit and merchant feedback for A/B attribution and model iteration.</p>
  `;

  $("#report-card").innerHTML = state.reportLang === "zh" ? zh : en;
}

function renderFlow() {
  const steps = [
    ["市场信号识别", "行情参考数据、商户异常、增长机会"],
    ["收益测算", "预计收益、参考强度、风险等级"],
    ["人工确认", "运营/销售采纳、修改或拒绝"],
    ["执行动作", "结算、触达、通道、营销方案"],
    ["A/B 归因", "对照组比较、利润模型回算"],
    ["持续优化", "沉淀反馈，优化下一轮参考建议"]
  ];

  $("#flow-strip").innerHTML = steps
    .map(
      ([title, detail], index) => `
        <div class="flow-step">
          <span>${String(index + 1).padStart(2, "0")}</span>
          <strong>${title}</strong>
          <p>${detail}</p>
        </div>
      `
    )
    .join("");
}

function bindReportTabs() {
  document.querySelectorAll(".segmented button").forEach((button) => {
    button.addEventListener("click", () => {
      state.reportLang = button.dataset.lang;
      document.querySelectorAll(".segmented button").forEach((item) => item.classList.toggle("active", item === button));
      renderReport(currentScenario());
    });
  });
}

function bindRefresh() {
  $("#refresh-button").addEventListener("click", () => {
    const button = $("#refresh-button");
    button.classList.add("spinning");
    window.setTimeout(() => button.classList.remove("spinning"), 650);
    renderSettlement(currentScenario());
  });
}

function bindNav() {
  const links = [...document.querySelectorAll(".nav-list a")];
  const sections = links.map((link) => document.querySelector(link.getAttribute("href")));
  window.addEventListener("scroll", () => {
    const activeIndex = sections.findLastIndex((section) => section && section.getBoundingClientRect().top < 180);
    links.forEach((link, index) => link.classList.toggle("active", index === Math.max(activeIndex, 0)));
  });
}

function bootCanvas() {
  const canvas = $("#matrix-canvas");
  const ctx = canvas.getContext("2d");
  const particles = [];

  function resize() {
    canvas.width = window.innerWidth * window.devicePixelRatio;
    canvas.height = window.innerHeight * window.devicePixelRatio;
    canvas.style.width = `${window.innerWidth}px`;
    canvas.style.height = `${window.innerHeight}px`;
  }

  function seed() {
    particles.length = 0;
    const count = Math.min(90, Math.floor(window.innerWidth / 18));
    for (let i = 0; i < count; i += 1) {
      particles.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        vx: (Math.random() - 0.5) * 0.35,
        vy: (Math.random() - 0.5) * 0.35,
        size: 1 + Math.random() * 2
      });
    }
  }

  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "rgba(29, 211, 176, 0.46)";
    ctx.strokeStyle = "rgba(96, 165, 250, 0.13)";
    particles.forEach((particle, index) => {
      particle.x += particle.vx;
      particle.y += particle.vy;
      if (particle.x < 0 || particle.x > canvas.width) particle.vx *= -1;
      if (particle.y < 0 || particle.y > canvas.height) particle.vy *= -1;

      ctx.beginPath();
      ctx.arc(particle.x, particle.y, particle.size * window.devicePixelRatio, 0, Math.PI * 2);
      ctx.fill();

      for (let j = index + 1; j < particles.length; j += 1) {
        const other = particles[j];
        const distance = Math.hypot(particle.x - other.x, particle.y - other.y);
        if (distance < 150 * window.devicePixelRatio) {
          ctx.globalAlpha = 1 - distance / (150 * window.devicePixelRatio);
          ctx.beginPath();
          ctx.moveTo(particle.x, particle.y);
          ctx.lineTo(other.x, other.y);
          ctx.stroke();
          ctx.globalAlpha = 1;
        }
      }
    });
    requestAnimationFrame(draw);
  }

  resize();
  seed();
  window.addEventListener("resize", () => {
    resize();
    seed();
  });
  draw();
}

function render() {
  const data = currentScenario();
  renderHero(data);
  renderKpis(data);
  renderFxChart(data);
  renderRatePosition(data);
  renderPredictionTable(data);
  renderSettlement(data);
  renderMerchant(data);
  renderGrowth(data);
  renderExperiment(data);
  renderReport(data);
  renderFlow();
}

renderScenarioOptions();
bindReportTabs();
bindRefresh();
bindNav();
bootCanvas();
render();

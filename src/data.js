export const scenarios = [
  {
    id: "usd-fashion",
    name: "USD 高波动服饰出口商",
    title: "北美独立站服饰商户利润优化",
    summary: "订单高峰集中在北京时间夜间，USD/CNY 波动放大，商户对 T+0 到账敏感，适合用分批结算和流失预警验证收益。",
    profitScore: 86,
    merchant: {
      name: "LunaWear Global",
      industry: "跨境服饰 DTC",
      region: "北美",
      tier: "B2 成长型",
      currencyPair: "USD/CNY",
      pendingSettlement: 2860000,
      monthlyGpv: 41800000,
      monthlyTrades: 126500,
      exchangeTrades: 1880,
      avgTicket: 330.4,
      feeRate: 0.0052,
      fxMargin: 0.003,
      settlementDeadline: "T+0 18:00",
      pilotMerchants: 200
    },
    fx: {
      currentRate: 7.2438,
      accuracy: 78,
      confidence: 82,
      volatility: "高",
      klineProfile: { pastDrift: 0.0046, futureDrift: 0.0068, volatility: 0.0024 },
      modelInputs: [
        "近 90 天 USD/CNY 分钟级汇率",
        "商户待结算金额 286 万 USD",
        "美联储议息窗口",
        "北美订单夜间峰值",
        "节假日物流履约延迟"
      ],
      history: [7.214, 7.221, 7.218, 7.229, 7.236, 7.232, 7.241, 7.238, 7.244, 7.249, 7.246, 7.244],
      forecast: [
        { horizon: "1h", rate: 7.2489, change: 0.07, confidence: 86, action: "等待观察" },
        { horizon: "峰值", rate: 7.2615, change: 0.24, confidence: 82, action: "分批换汇" },
        { horizon: "72h", rate: 7.2556, change: 0.16, confidence: 75, action: "锁定上限" }
      ],
      competitors: [
        { name: "实时牌价", rate: 7.2438 },
        { name: "银行 A", rate: 7.2308 },
        { name: "物流平台 B", rate: 7.2352 },
        { name: "Ksher 综合参考", rate: 7.2615 }
      ],
      alerts: [
        "综合多方行情参考：USD/CNY 近期处于上行通道，72 小时内存在短线收益窗口，可覆盖 T+0 到账要求。",
        "夜间流动性偏弱叠加美元波动放大，建议将 60% 金额在参考强度较高的时段执行。",
        "若实时汇率跌破 7.2320，触发止损参考提醒。"
      ]
    },
    settlement: {
      recommended: "split",
      options: [
        {
          id: "now",
          label: "立即换汇",
          eta: "现在执行",
          expectedProfit: 8580,
          upliftPct: 0,
          risk: "低",
          input: "待结算金额 286 万 USD + 当前实时汇率",
          output: "保障到账时效，但放弃行情最优窗口收益"
        },
        {
          id: "wait",
          label: "延迟换汇",
          eta: "预计 17:40",
          expectedProfit: 15420,
          upliftPct: 79.7,
          risk: "中",
          input: "综合多方行情参考 72h + 参考强度 82%",
          output: "收益最高，但对回撤更敏感"
        },
        {
          id: "split",
          label: "分批换汇",
          eta: "40% 立即 + 60% 峰值窗口",
          expectedProfit: 13260,
          upliftPct: 54.5,
          risk: "中低",
          input: "到账 SLA + 行情参考窗口 + 止损阈值",
          output: "兼顾到账确定性和增量收益"
        }
      ]
    },
    merchantOps: {
      health: 74,
      retentionRisk: 32,
      metrics: [
        { label: "支付成功率", value: "91.8%", trend: "-2.1%" },
        { label: "退款率", value: "4.6%", trend: "+0.8%" },
        { label: "近 30 日 GPV", value: "4180 万", trend: "+12.4%" },
        { label: "人工报表耗时", value: "6.5h", trend: "可降至 1.9h" }
      ],
      anomalies: [
        { level: "高", title: "加拿大地区成功率下滑", detail: "近 7 日成功率从 94.2% 降至 88.7%，疑似发卡行风控收紧。" },
        { level: "中", title: "客单价上涨但复购下降", detail: "AOV 上升 9.2%，复购频次下降 6.5%，适合推分层折扣。" },
        { level: "低", title: "夜间支付失败集中", detail: "失败交易 42% 集中于 01:00-04:00，可切换备用通道。" }
      ]
    },
    growth: [
      {
        type: "定价",
        title: "高峰订单费率阶梯优惠",
        expectedGpv: 0.08,
        expectedProfit: 38800,
        input: "月 GPV 4180 万 + 成功率下滑地区",
        output: "对北美高峰时段交易费率下调 5bp，换取通道优先级和留存",
        salesScript: "LunaWear，我们发现您加拿大地区成功率近期有些波动。我们可以为北美高峰时段提供优先通道保障，同时小幅调整费率换取更稳定的成功率，旺季结束后恢复正常。您看本周能安排15分钟聊一下方案吗？"
      },
      {
        type: "营销",
        title: "高客单用户复购券",
        expectedGpv: 0.06,
        expectedProfit: 24600,
        input: "AOV 增长 9.2% + 复购下降 6.5%",
        output: "建议商户对 80 美元以上订单发放二次购买券",
        salesScript: "您的客单价在增长，说明高价值用户在增加，但复购频次略有下滑。我们可以帮您设计一个针对高客单用户的专属优惠方案，先小范围测试再决定是否推开，不用承担大规模投入的风险。"
      },
      {
        type: "续约",
        title: "结算收益分成证明",
        expectedGpv: 0.03,
        expectedProfit: 17200,
        input: "分批结算收益 + 对照组收益",
        output: "销售可展示 30 天节省金额，推动年度续约",
        salesScript: "这个月通过结算时机优化，您预计多获得了约 1.3 万元的收益，我们可以出一份结算收益对比报告。这是您和老板汇报'这套服务为什么值得续'的最直接素材，需要的话我来帮您整理。"
      }
    ],
    experiment: {
      controlProfit: 228000,
      aiProfit: 364000,
      fxUplift: 112000,
      retentionUplift: 50000,
      gpvUplift: 24000,
      laborReduction: 70,
      adoption: 46,
      positiveRate: 64
    }
  },
  {
    id: "hkd-saas",
    name: "HKD 稳态 SaaS 订阅商户",
    title: "港澳 SaaS 商户续费与结算优化",
    summary: "HKD/CNY 波动较小，核心价值不在单次换汇套利，而在续费期流失预警、套餐定价建议和经营报告自动化。",
    profitScore: 72,
    merchant: {
      name: "CloudBridge Pro",
      industry: "B2B SaaS",
      region: "港澳",
      tier: "A1 稳定型",
      currencyPair: "HKD/CNY",
      pendingSettlement: 920000,
      monthlyGpv: 18600000,
      monthlyTrades: 24600,
      exchangeTrades: 820,
      avgTicket: 756.1,
      feeRate: 0.0046,
      fxMargin: 0.0018,
      settlementDeadline: "T+1 12:00",
      pilotMerchants: 120
    },
    fx: {
      currentRate: 0.9265,
      accuracy: 81,
      confidence: 76,
      volatility: "低",
      klineProfile: { pastDrift: 0.0012, futureDrift: 0.0008, volatility: 0.0007 },
      modelInputs: [
        "近 180 天 HKD/CNY 日线",
        "订阅续费批次",
        "港币联系汇率约束",
        "企业客户月度付款日",
        "CRM 续费阶段"
      ],
      history: [0.9249, 0.9251, 0.9255, 0.9252, 0.9258, 0.9261, 0.9264, 0.9262, 0.9267, 0.9265, 0.9268, 0.9265],
      forecast: [
        { horizon: "1h", rate: 0.9267, change: 0.02, confidence: 83, action: "立即执行" },
        { horizon: "峰值", rate: 0.9271, change: 0.06, confidence: 76, action: "小额等待" },
        { horizon: "72h", rate: 0.9262, change: -0.03, confidence: 71, action: "不建议延迟" }
      ],
      competitors: [
        { name: "实时牌价", rate: 0.9265 },
        { name: "银行 A", rate: 0.9247 },
        { name: "钱包 C", rate: 0.9254 },
        { name: "Ksher 综合参考", rate: 0.9271 }
      ],
      alerts: [
        "港币联系汇率约束下波动收益有限，建议把优化资源优先投向续费流失预警。",
        "下月 15 日有 31 家企业客户续费，适合提前生成经营证明。",
        "待结算金额未超过高风险阈值，可使用立即结算保障体验。"
      ]
    },
    settlement: {
      recommended: "now",
      options: [
        {
          id: "now",
          label: "立即换汇",
          eta: "现在执行",
          expectedProfit: 1656,
          upliftPct: 0,
          risk: "低",
          input: "低波动币种 + T+1 到账要求",
          output: "体验最稳，适合 SaaS 续费场景"
        },
        {
          id: "wait",
          label: "延迟换汇",
          eta: "预计 16:00",
          expectedProfit: 2190,
          upliftPct: 32.2,
          risk: "中低",
          input: "综合多方行情参考 72h + 参考强度 76%",
          output: "收益略高，但利润弹性有限"
        },
        {
          id: "split",
          label: "20% 观察仓",
          eta: "80% 立即 + 20% 峰值窗口",
          expectedProfit: 1763,
          upliftPct: 6.5,
          risk: "低",
          input: "稳定币种 + 小比例试探",
          output: "在不影响体验下保留收益机会"
        }
      ]
    },
    merchantOps: {
      health: 82,
      retentionRisk: 21,
      metrics: [
        { label: "续费成功率", value: "88.5%", trend: "+1.4%" },
        { label: "退款率", value: "1.2%", trend: "-0.2%" },
        { label: "近 30 日 GPV", value: "1860 万", trend: "+4.1%" },
        { label: "人工报表耗时", value: "4.2h", trend: "可降至 1.2h" }
      ],
      anomalies: [
        { level: "中", title: "中小客户续费前活跃度下降", detail: "续费前 14 天登录频次下降 18%，需要销售提前触达。" },
        { level: "中", title: "API 失败率小幅上升", detail: "近 3 日 API 支付失败率从 0.8% 升至 1.7%。" },
        { level: "低", title: "大客户结算周期偏好稳定", detail: "83% 大客户仍选择 T+1，可作为套餐权益锚点。" }
      ]
    },
    growth: [
      {
        type: "续约",
        title: "续费前 14 天健康度提醒",
        expectedGpv: 0.05,
        expectedProfit: 33200,
        input: "续费日期 + 登录频次 + 支付失败率",
        output: "提前分配销售任务，生成客户价值证明",
        salesScript: "您下个月有31家企业客户到期续费，我们可以在续费前14天为每家客户生成一份经营价值证明，帮您的销售团队提前介入。数据显示这类提前触达能将续费率提升约8%，需要我们帮您设置自动提醒吗？"
      },
      {
        type: "套餐",
        title: "T+1 稳定结算权益包",
        expectedGpv: 0.03,
        expectedProfit: 18600,
        input: "低波动结算 + 企业客户偏好",
        output: "把稳定到账包装成高阶套餐权益",
        salesScript: "HKD 波动小、T+1 稳定到账其实是您的核心优势，83% 的大客户已经在用这个模式。我们可以把这个能力包装成高阶套餐权益，给您的价格谈判提供更多筹码，同时提升客户感知价值。"
      },
      {
        type: "报告",
        title: "多语言月度经营报告",
        expectedGpv: 0.02,
        expectedProfit: 9800,
        input: "CRM 续费阶段 + 月度交易表现",
        output: "自动生成中文/英文报告，减少商服准备时间",
        salesScript: "我们可以每月自动生成中英文双语经营报告，帮您的商服团队节省约3小时准备时间，同时给客户一份专业的数据参考。下个月试点三家客户看看反馈，不满意随时停，怎么样？"
      }
    ],
    experiment: {
      controlProfit: 146000,
      aiProfit: 221000,
      fxUplift: 12000,
      retentionUplift: 51000,
      gpvUplift: 12000,
      laborReduction: 71,
      adoption: 52,
      positiveRate: 68
    }
  },
  {
    id: "eur-marketplace",
    name: "EUR 回撤风险平台商户",
    title: "欧洲平台商户风险预警与增长修复",
    summary: "EUR/CNY 处于回撤风险窗口，平台商户退款率和通道失败率上升，需要把汇率止损、交易异常和运营动作统一到一个利润闭环里。",
    profitScore: 79,
    merchant: {
      name: "EuroHome Market",
      industry: "家居平台型商户",
      region: "欧洲",
      tier: "B1 规模型",
      currencyPair: "EUR/CNY",
      pendingSettlement: 1720000,
      monthlyGpv: 29500000,
      monthlyTrades: 57400,
      exchangeTrades: 1310,
      avgTicket: 513.9,
      feeRate: 0.005,
      fxMargin: 0.0026,
      settlementDeadline: "T+0 20:00",
      pilotMerchants: 160
    },
    fx: {
      currentRate: 7.7824,
      accuracy: 76,
      confidence: 79,
      volatility: "中高",
      klineProfile: { pastDrift: -0.005, futureDrift: -0.0048, volatility: 0.0021 },
      modelInputs: [
        "EUR/CNY 1 小时行情数据",
        "欧洲央行讲话日程",
        "平台退款率",
        "物流延误指数",
        "待结算敞口 172 万 EUR"
      ],
      history: [7.821, 7.814, 7.806, 7.798, 7.801, 7.792, 7.786, 7.788, 7.781, 7.776, 7.779, 7.782],
      forecast: [
        { horizon: "1h", rate: 7.7791, change: -0.04, confidence: 84, action: "立即止盈" },
        { horizon: "谷值", rate: 7.7645, change: -0.23, confidence: 79, action: "加速换汇" },
        { horizon: "72h", rate: 7.7722, change: -0.13, confidence: 73, action: "保守结算" }
      ],
      competitors: [
        { name: "实时牌价", rate: 7.7824 },
        { name: "银行 A", rate: 7.7651 },
        { name: "平台 D", rate: 7.7718 },
        { name: "Ksher 综合参考", rate: 7.7791 }
      ],
      alerts: [
        "综合多方参考：EUR/CNY 受欧央行政策压力，市场情绪偏空，建议优先保障当前换汇利润。",
        "退款率上行会放大净结算波动，需要同步触发经营预警。",
        "若欧央行讲话后波动率超过 0.35%，停止延迟结算策略。"
      ]
    },
    settlement: {
      recommended: "now",
      options: [
        {
          id: "now",
          label: "立即换汇",
          eta: "现在执行",
          expectedProfit: 4472,
          upliftPct: 0,
          risk: "低",
          input: "当前汇率 7.7824 + 参考回撤区间",
          output: "锁定利润，规避未来 72 小时下行风险"
        },
        {
          id: "wait",
          label: "延迟换汇",
          eta: "预计 18:20",
          expectedProfit: -13640,
          upliftPct: -405,
          risk: "高",
          input: "综合多方行情参考 72h",
          output: "预计侵蚀利润，不建议执行"
        },
        {
          id: "split",
          label: "止损分批",
          eta: "70% 立即 + 30% 观察",
          expectedProfit: 2068,
          upliftPct: -53.8,
          risk: "中",
          input: "风险阈值 + 部分观察仓",
          output: "保留少量反弹机会，但总收益低于立即执行"
        }
      ]
    },
    merchantOps: {
      health: 69,
      retentionRisk: 39,
      metrics: [
        { label: "支付成功率", value: "89.6%", trend: "-3.4%" },
        { label: "退款率", value: "6.9%", trend: "+1.9%" },
        { label: "近 30 日 GPV", value: "2950 万", trend: "-2.8%" },
        { label: "人工报表耗时", value: "7.1h", trend: "可降至 2.1h" }
      ],
      anomalies: [
        { level: "高", title: "退款率连续三周上升", detail: "德国和法国地区退款率分别上升 2.3% 和 1.7%。" },
        { level: "高", title: "通道失败导致订单损失", detail: "高峰时段通道失败率达到 5.8%，估算损失 GPV 63 万。" },
        { level: "中", title: "汇率回撤叠加退款敞口", detail: "未结算金额与退款周期重叠，净利润波动扩大。" }
      ]
    },
    growth: [
      {
        type: "通道",
        title: "高峰时段备用通道切换",
        expectedGpv: 0.07,
        expectedProfit: 29600,
        input: "支付失败率 5.8% + 高峰时段订单",
        output: "在失败率超过 3.5% 时自动推荐备用通道",
        salesScript: "EuroHome，近期您德法两地退款率有些上升，高峰时段通道失败率达到5.8%，我们估算这部分订单损失约63万。我们可以帮您设置自动切换规则，失败率超过3.5%就切备用通道，不需要人工干预，您觉得这个方向值得试试吗？"
      },
      {
        type: "风控",
        title: "高退款 SKU 限额策略",
        expectedGpv: 0.04,
        expectedProfit: 21400,
        input: "SKU 退款率 + 国家维度退款分布",
        output: "对高风险品类增加验证，降低净收入波动",
        salesScript: "退款主要集中在几个SKU，可能是特定供应商的品质问题。我们可以帮您做一个精细化的退款归因分析，对高风险品类设置前置验证规则，这个不需要您改前端，我们在通道层处理就行。"
      },
      {
        type: "汇率",
        title: "回撤窗口止损结算",
        expectedGpv: 0.02,
        expectedProfit: 18600,
        input: "EUR/CNY 多方行情参考 + 待结算敞口",
        output: "销售解释为利润保护，而非单纯提前结算",
        salesScript: "EUR/CNY 近期有回撤压力，您目前有172万欧元待结算。我们建议提前执行，锁定当前利润——这不是催您结算，是主动的利润保护。我们可以帮您出一份保护了多少利润的对比说明，方便您向财务汇报。"
      }
    ],
    experiment: {
      controlProfit: 183000,
      aiProfit: 283000,
      fxUplift: 46000,
      retentionUplift: 34000,
      gpvUplift: 20000,
      laborReduction: 69,
      adoption: 41,
      positiveRate: 61
    }
  },
  {
    id: "thb-travel",
    name: "THB 东南亚旅游平台商户",
    title: "泰国旅游平台商户旺季结算与增长优化",
    summary: "THB/CNY 在旅游旺季订单和节假日现金流影响下呈现短周期波动，适合结合行情趋势参考捕捉结算窗口，并结合商户营销建议提升交易量。",
    profitScore: 81,
    merchant: {
      name: "SiamTrip Connect",
      industry: "东南亚旅游 OTA",
      region: "泰国",
      tier: "B1 旺季增长型",
      currencyPair: "THB/CNY",
      pendingSettlement: 12400000,
      monthlyGpv: 25600000,
      monthlyTrades: 88400,
      exchangeTrades: 1460,
      avgTicket: 289.6,
      feeRate: 0.0055,
      fxMargin: 0.0024,
      settlementDeadline: "T+0 16:00",
      pilotMerchants: 150
    },
    fx: {
      currentRate: 0.2196,
      accuracy: 77,
      confidence: 80,
      volatility: "中",
      klineProfile: { pastDrift: 0.0034, futureDrift: 0.0042, volatility: 0.0016 },
      modelInputs: [
        "近 120 天 THB/CNY 小时级汇率",
        "泰国节假日与旅游旺季指数",
        "商户待结算金额 1240 万 THB",
        "东南亚订单高峰时段",
        "酒店/门票退款周期"
      ],
      history: [0.2182, 0.2186, 0.2184, 0.2189, 0.2191, 0.2188, 0.2193, 0.2195, 0.2192, 0.2197, 0.2194, 0.2196],
      forecast: [
        { horizon: "1h", rate: 0.2198, change: 0.09, confidence: 84, action: "小额等待" },
        { horizon: "峰值", rate: 0.2204, change: 0.36, confidence: 80, action: "分批换汇" },
        { horizon: "72h", rate: 0.2201, change: 0.23, confidence: 74, action: "设置止盈" }
      ],
      competitors: [
        { name: "实时牌价", rate: 0.2196 },
        { name: "银行 A", rate: 0.2189 },
        { name: "钱包 E", rate: 0.2192 },
        { name: "Ksher 综合参考", rate: 0.2204 }
      ],
      alerts: [
        "综合多方行情参考：旅游旺季资金流入支撑泰铢走强，72 小时内存在止盈窗口。",
        "酒店退款周期较长，建议将 50% 敞口设置动态止盈和回撤提醒。",
        "若 THB/CNY 突破 0.2202，可触发旺季结算收益证明给商户。"
      ]
    },
    settlement: {
      recommended: "split",
      options: [
        {
          id: "now",
          label: "立即换汇",
          eta: "现在执行",
          expectedProfit: 2976,
          upliftPct: 0,
          risk: "低",
          input: "待结算金额 1240 万 THB + 当前实时汇率",
          output: "保障旅游商户当日现金流，但收益弹性较低"
        },
        {
          id: "wait",
          label: "延迟换汇",
          eta: "预计 15:40",
          expectedProfit: 7142,
          upliftPct: 140,
          risk: "中",
          input: "综合多方行情参考 72h + 参考强度 80%",
          output: "旺季订单高峰叠加汇率窗口，收益最高"
        },
        {
          id: "split",
          label: "分批止盈",
          eta: "50% 立即 + 50% 峰值窗口",
          expectedProfit: 5238,
          upliftPct: 76,
          risk: "中低",
          input: "现金流 SLA + 未来 72 小时行情上行参考 + 止盈阈值",
          output: "兼顾当日结算体验和汇率收益"
        }
      ]
    },
    merchantOps: {
      health: 77,
      retentionRisk: 28,
      metrics: [
        { label: "支付成功率", value: "93.1%", trend: "+0.6%" },
        { label: "退款率", value: "5.2%", trend: "+1.1%" },
        { label: "近 30 日 GPV", value: "2560 万", trend: "+18.7%" },
        { label: "人工报表耗时", value: "5.8h", trend: "可降至 1.7h" }
      ],
      anomalies: [
        { level: "高", title: "节假日前退款集中上升", detail: "酒店类订单退款率从 3.8% 升至 6.4%，需要识别高风险供应商。" },
        { level: "中", title: "移动端支付成功率分化", detail: "Android 端成功率低于 iOS 端 4.1%，建议调整备用通道。" },
        { level: "低", title: "夜间订单增长明显", detail: "22:00-02:00 订单占比提升至 37%，适合做高峰期费率和通道策略。" }
      ]
    },
    growth: [
      {
        type: "定价",
        title: "旺季高峰费率保护包",
        expectedGpv: 0.09,
        expectedProfit: 31800,
        input: "旅游旺季 GPV + 夜间高峰订单",
        output: "对高峰期订单保障通道成功率，用小幅费率优惠换取交易增量",
        salesScript: "旅游旺季来了，您的夜间订单增长很快，占比已经到37%。我们可以为这个时段提供优先通道保障，同时给一个小幅费率优惠换取交易量增量，旺季结束后恢复正常费率。这个方案对您零风险，只是旺季期间的特别安排，您看可以吗？"
      },
      {
        type: "风控",
        title: "高退款供应商识别",
        expectedGpv: 0.04,
        expectedProfit: 16400,
        input: "酒店 SKU 退款率 + 供应商维度",
        output: "提前标记退款风险，降低净结算波动",
        salesScript: "您的酒店类退款率最近从3.8%涨到了6.4%，节假日前这种波动会放大。我们可以帮您做一个供应商维度的退款归因，提前标记高风险供应商，在节假日订单高峰前把这个隐患处理掉，避免净收入大幅波动。"
      },
      {
        type: "汇率",
        title: "THB 旺季分批止盈",
        expectedGpv: 0.03,
        expectedProfit: 20800,
        input: "THB/CNY 多方行情参考 + 待结算敞口",
        output: "将结算收益包装成商户旺季现金流增益",
        salesScript: "泰铢旺季走强，您这次分批结算预计多获得约2万元的收益。我们可以把这个数据做成一份收益证明——这是您向老板汇报'这套服务为什么值得用'的最好素材，也是我们续约谈判时最有说服力的数据。需要我帮您整理吗？"
      }
    ],
    experiment: {
      controlProfit: 168000,
      aiProfit: 268000,
      fxUplift: 38000,
      retentionUplift: 27000,
      gpvUplift: 35000,
      laborReduction: 70,
      adoption: 48,
      positiveRate: 66
    }
  }
];

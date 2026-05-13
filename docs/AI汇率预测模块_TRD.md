# AI汇率预测模块技术需求文档（TRD）

| 文档项 | 内容 |
| --- | --- |
| 项目名称 | PricingDemo / AI 汇率预测与结算建议模块 |
| 模块名称 | AI 汇率预测模块 |
| 文档版本 | v1.0 |
| 输出日期 | 2026-05-11 |
| 适用场景 | 跨境支付商户结算、换汇收益优化、汇率波动预警、商户经营报告 |
| 目标币种 | USD/CNY、HKD/CNY、EUR/CNY、THB/CNY，可扩展至更多币种对 |
| 预测窗口 | 未来 3 天，粒度 1 小时，即未来 72 个预测点 |

## 1. 背景与目标

AI 汇率预测模块服务于跨境支付业务中的定价和结算决策。当前商户通常只能接受实时汇率，缺少对短周期汇率波动的预判能力；运营和销售人员也缺少统一的收益测算工具，无法清楚解释“立即换汇、延迟换汇、分批止盈”分别会带来多少收益或风险。

本模块的目标是：基于内部交易数据、待结算数据、历史汇率数据和外部市场数据，生成未来 72 小时的 1h 汇率预测折线，并输出可执行的结算建议。模块不在第一阶段自动执行换汇，而是提供 AI 辅助决策，由运营、结算或销售人员确认后执行。

核心业务输出包括：

- 未来 72 小时 1h 汇率预测曲线。
- 未来 72 小时内最大收益或最大亏损时点识别。
- 立即换汇收益、延迟换汇峰值收益/亏损、分批止盈收益三类策略测算。
- 汇率波动预警、置信度、风险等级。
- 结算建议输入 CRM、商户后台和经营报告。

## 2. 模块范围

### 2.1 范围内

- 多币种对汇率数据接入与清洗。
- 未来 72 小时 1h 预测点生成。
- 汇率预测置信度计算。
- 结算收益测算。
- 最大收益/亏损窗口识别。
- 分批止盈策略生成。
- 预测结果 API 输出。
- 预测结果前端展示。
- 预测准确率、建议采纳率、实际收益的回测和监控。

### 2.2 范围外

- 自动执行真实换汇交易。
- 直接修改商户合约费率。
- 替代财务、风控或资金团队审批。
- 对宏观黑天鹅事件提供确定性判断。

## 3. 总体技术架构

模块采用“数据层 + 特征层 + 模型层 + 决策层 + 服务层 + 展示层”的分层架构。

```text
内部交易/结算数据     外部汇率/市场数据      日历/宏观/新闻数据
        |                  |                   |
        +-------- 数据接入与清洗层 --------------+
                           |
                    特征工程与特征库
                           |
             预测模型训练 / 回测 / 模型注册
                           |
                  在线推理服务 1h x 72
                           |
            结算收益测算与策略推荐引擎
                           |
         API / CRM / 商户后台 / Demo 前端 / 报告
                           |
             监控、反馈、A/B 归因、模型迭代
```

推荐第一阶段采用云端推理服务 + 业务系统 API 调用方式落地。预测服务独立部署，不直接侵入结算核心系统；结算系统只消费预测建议和策略结果。

## 4. 输入数据与获取方式

### 4.1 内部数据

| 数据类别 | 关键字段 | 获取方式 | 更新频率 | 用途 |
| --- | --- | --- | --- | --- |
| 商户基础信息 | merchant_id、行业、地区、商户等级、合同费率、结算周期 | CRM 数据库只读视图或 API | T+1 或准实时 | 商户画像、策略差异化 |
| 待结算数据 | merchant_id、currency、pending_amount、settlement_deadline、到账 SLA | 结算系统 API 或消息队列 | 5-15 分钟 | 收益测算、结算建议 |
| 历史换汇记录 | trade_id、currency_pair、amount、executed_rate、executed_time、cost_rate | 资金/结算数据库 | T+1，回测时全量 | 回测、利润归因 |
| 交易流水 | order_id、amount、currency、success_flag、refund_flag、channel、country | 交易数据库 CDC 或数据仓库 | 准实时或小时级 | 交易高峰、现金流预测 |
| 商户采纳反馈 | suggestion_id、accepted、operator、reason、actual_execute_time | CRM 操作日志 | 实时 | 模型反馈、A/B 归因 |

内部数据建议通过以下方式获取：

- 对实时性要求高的数据，例如待结算金额和结算截止时间，通过结算系统 API 或 Kafka/Pulsar Topic 接入。
- 对历史训练数据，通过数据仓库离线表同步，例如 Hive、ClickHouse、BigQuery、Snowflake。
- 对 CRM 反馈数据，通过业务操作日志落库，并定期回流到特征库。
- 对敏感字段进行脱敏或最小化使用，模型训练不需要商户联系人、邮箱、手机号等个人信息。

### 4.2 外部数据

| 数据类别 | 示例来源 | 获取方式 | 更新频率 | 用途 |
| --- | --- | --- | --- | --- |
| 即期汇率 | 银行报价、支付通道报价、市场数据供应商 | HTTPS API、SFTP、专线 | 1 分钟至 15 分钟 | 当前基准汇率 |
| 历史汇率 OHLC | 市场数据供应商、内部报价归档 | API 拉取 + 本地落库 | 小时级/日级 | 时间序列建模 |
| 宏观事件 | 央行议息、CPI、PMI、非农、利率决议 | 第三方日历 API | 日级 | 波动率特征 |
| 节假日 | 中国、美国、欧洲、泰国、香港等节假日 | 静态日历表 + 年度更新 | 年度/日级 | 流动性与交易峰值 |
| 新闻与市场情绪 | 财经新闻标题、市场风险指数 | 新闻 API 或内部舆情服务 | 小时级 | 情绪与风险特征 |

外部数据接入要求：

- 至少接入两个独立汇率源，用于交叉校验。
- 每条汇率数据需记录 source、timestamp、bid、ask、mid、latency。
- 出现源数据延迟、断流、异常跳变时，进入降级逻辑。
- 所有原始报价保留，用于事后审计。

## 5. 数据模型与核心字段

### 5.1 汇率原始表 fx_quote_raw

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| quote_id | string | 报价唯一 ID |
| currency_pair | string | 币种对，例如 USD/CNY |
| source | string | 数据来源 |
| bid | decimal | 买入价 |
| ask | decimal | 卖出价 |
| mid | decimal | 中间价 |
| quote_time | timestamp | 报价时间 |
| ingest_time | timestamp | 入库时间 |
| quality_flag | string | normal、delayed、outlier、missing |

### 5.2 预测结果表 fx_forecast_hourly

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| forecast_id | string | 预测批次 ID |
| currency_pair | string | 币种对 |
| base_time | timestamp | 预测起点 |
| horizon_hour | int | 预测小时，1-72 |
| predicted_rate | decimal | 预测汇率 |
| lower_bound | decimal | 置信区间下界 |
| upper_bound | decimal | 置信区间上界 |
| confidence | decimal | 置信度，0-1 |
| model_version | string | 模型版本 |
| created_at | timestamp | 生成时间 |

### 5.3 结算建议表 fx_settlement_suggestion

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| suggestion_id | string | 建议 ID |
| merchant_id | string | 商户 ID |
| currency_pair | string | 币种对 |
| pending_amount | decimal | 待结算外币金额 |
| current_rate | decimal | 当前汇率 |
| immediate_profit | decimal | 立即换汇预计收益 |
| peak_hour | int | 最大收益/亏损时点 |
| peak_rate | decimal | 峰值或谷值预测汇率 |
| peak_profit | decimal | 峰值策略预计收益或亏损 |
| split_profit | decimal | 分批止盈预计收益 |
| recommended_action | string | now、wait、split、avoid_wait |
| risk_level | string | low、medium、high |
| explanation | string | 给运营/销售看的解释 |

## 6. 数据处理与特征工程

### 6.1 数据清洗

汇率数据清洗规则：

- 时间戳统一为 UTC，展示层再转换为本地时区。
- 对重复 quote_time + source 数据保留最新 ingest_time。
- bid/ask 缺失时不参与 mid 价计算。
- bid > ask 或价差超过历史 P99 的报价标记为异常。
- 单点跳变超过滚动 30 分钟均值 5 倍标准差时进入 outlier 检查。
- 某一数据源延迟超过 2 个采样周期，则该源权重降为 0。

### 6.2 特征列表

| 特征类型 | 示例特征 | 说明 |
| --- | --- | --- |
| 价格特征 | lag_1h、lag_4h、lag_24h、rolling_mean_6h、rolling_std_24h | 汇率自身走势 |
| 波动率特征 | high_low_spread、rolling_volatility、atr_like_range | 判断风险和区间 |
| 时间特征 | hour_of_day、day_of_week、is_weekend、is_holiday | 交易时段和节假日 |
| 宏观特征 | rate_decision_flag、cpi_release_flag、interest_rate_diff | 宏观事件冲击 |
| 流动性特征 | quote_count、source_spread、data_latency | 报价质量和市场活跃度 |
| 商户侧特征 | pending_amount、settlement_deadline_hours、trade_peak_hour | 决策收益相关 |
| 情绪特征 | news_sentiment_score、risk_event_score | 可选增强特征 |

特征计算建议使用特征库或可复用特征服务，例如 Feast、Hopsworks，或公司内部特征平台。第一阶段也可以使用数据仓库离线特征表 + Redis 在线特征缓存。

## 7. 汇率预测技术方案

### 7.1 预测目标

对每个币种对，在每个预测批次生成未来 72 小时的 1h 汇率预测：

```text
输入：base_time 之前的历史汇率、外部事件、节假日、商户待结算信息
输出：t+1h 到 t+72h 的 predicted_rate、lower_bound、upper_bound、confidence
```

### 7.2 模型分层

建议采用三层模型策略：

#### 第一层：基线模型

用于兜底和回测对照。

- Random Walk：预测未来汇率等于当前汇率。
- Moving Average：短周期移动均值。
- ARIMA/SARIMAX：适合低波动稳定币种，例如 HKD/CNY。

基线模型用于衡量 AI 模型是否真正产生增益。如果机器学习模型长期无法显著超过基线，应降级为规则策略。

#### 第二层：机器学习模型

推荐第一阶段主模型采用 LightGBM 或 XGBoost 回归模型。

原因：

- 对结构化特征支持好。
- 训练和推理成本低。
- 可解释性强，可以输出特征重要性。
- 对中小样本和多币种场景更稳。
- 便于快速上线和 A/B 验证。

训练方式：

- 目标变量：未来 h 小时汇率变化率，h = 1...72。
- 可训练多输出模型，也可以为不同 horizon 训练多个模型。
- 输出 predicted_return，再还原为 predicted_rate。
- 对不同币种可以共享模型并加入 currency_pair 特征，也可以为高交易量币种单独训练。

#### 第三层：深度时序模型

第二阶段可引入深度模型增强长序列建模能力。

- Temporal Fusion Transformer：适合多变量时间序列预测，可输出多 horizon 结果。
- N-BEATS / N-HiTS：适合纯时序预测。
- LSTM/GRU：可作为轻量深度模型，但可解释性较弱。

深度模型不建议作为第一阶段唯一模型。第一阶段应优先保证可解释、可回测、可快速上线。

### 7.3 集成策略

推荐使用 Ensemble：

```text
final_prediction =
  w1 * baseline_prediction
  + w2 * lightgbm_prediction
  + w3 * deep_model_prediction
```

权重根据币种、波动率和历史回测表现动态调整。低波动币种提高基线模型权重，高波动币种提高机器学习模型权重。

### 7.4 置信度计算

置信度不应只等于模型分数，而应综合：

- 历史回测方向准确率。
- 预测区间宽度。
- 当前数据源质量。
- 是否处于重大宏观事件窗口。
- 当前波动率是否超过阈值。
- 模型是否超过基线。

示例公式：

```text
confidence =
  0.35 * directional_accuracy
  + 0.20 * interval_stability_score
  + 0.20 * data_quality_score
  + 0.15 * baseline_uplift_score
  + 0.10 * event_risk_score
```

当 confidence < 0.65 时，不输出强建议，只输出观察或风险提示。

## 8. 结算收益与策略推荐

### 8.1 立即换汇收益

```text
immediate_profit =
  pending_amount
  * current_rate
  * fx_margin
```

其中 pending_amount 是待结算外币金额，current_rate 是当前汇率，fx_margin 是公司在该币种对上的外汇收益率或点差收益率。

### 8.2 未来最大收益/亏损点

对未来 72 个预测点逐点计算：

```text
delta_rate[h] = predicted_rate[h] - current_rate
predicted_profit[h] =
  pending_amount
  * delta_rate[h]
  * fx_margin_adjustment
```

当最大正值绝对值更大时，输出“X 小时后收益最大化”；当最大负值绝对值更大时，输出“X 小时后亏损最大化”，并提示提前换汇或止损。

### 8.3 分批止盈策略

第一阶段推荐固定策略模板：

```text
split_profit =
  立即换汇部分收益
  + 峰值窗口换汇部分收益
  - 风险缓冲成本
```

默认比例：

- 低风险：30% 立即 + 70% 峰值窗口。
- 中风险：50% 立即 + 50% 峰值窗口。
- 高风险：70% 立即 + 30% 观察仓。

当预测方向为下行时，分批止盈改为分批止损策略，推荐提高立即换汇比例。

### 8.4 推荐动作规则

| 条件 | 推荐动作 |
| --- | --- |
| confidence < 0.65 | 观察，不给强建议 |
| peak_profit > immediate_profit * 1.3 且 risk_level != high | 延迟或分批 |
| peak_profit < 0 且 abs(peak_profit) > immediate_profit * 0.3 | 立即换汇或止损 |
| settlement_deadline_hours < peak_hour | 分批或立即换汇 |
| 数据质量异常 | 降级为实时汇率 + 人工判断 |

## 9. API 设计

### 9.1 获取未来 72 小时预测

```http
GET /api/v1/fx/forecast?currency_pair=USD/CNY&base_time=2026-05-11T10:00:00Z
```

响应：

```json
{
  "currency_pair": "USD/CNY",
  "base_time": "2026-05-11T10:00:00Z",
  "model_version": "fx-lgbm-v1.3.0",
  "confidence": 0.82,
  "points": [
    {
      "horizon_hour": 1,
      "predicted_rate": 7.2449,
      "lower_bound": 7.2381,
      "upper_bound": 7.2512
    }
  ]
}
```

### 9.2 获取结算建议

```http
POST /api/v1/fx/settlement-suggestion
```

请求：

```json
{
  "merchant_id": "M10001",
  "currency_pair": "USD/CNY",
  "pending_amount": 2860000,
  "current_rate": 7.2438,
  "settlement_deadline": "2026-05-11T18:00:00+08:00",
  "fx_margin": 0.003
}
```

响应：

```json
{
  "suggestion_id": "SUG202605110001",
  "recommended_action": "split",
  "risk_level": "medium_low",
  "immediate": {
    "label": "立即换汇",
    "expected_profit": 8580
  },
  "peak": {
    "label": "70 小时后收益最大化",
    "horizon_hour": 70,
    "predicted_rate": 7.2920,
    "expected_profit": 41356
  },
  "split": {
    "label": "分批止盈",
    "expected_profit": 13260,
    "ratio": "40% now + 60% peak window"
  },
  "explanation": "未来 72 小时折线显示存在短线收益窗口，可覆盖商户 T+0 时效要求。"
}
```

## 10. 技术组件清单

| 层级 | 推荐技术 | 说明 |
| --- | --- | --- |
| 数据接入 | Kafka/Pulsar、Airflow、dbt、Flink CDC | 实时和离线数据同步 |
| 数据存储 | ClickHouse、PostgreSQL、Hive、S3/OSS | 明细查询、训练样本、归档 |
| 特征计算 | Spark、Flink、Python Pandas、Feast | 离线/在线特征 |
| 模型训练 | Python、scikit-learn、LightGBM、XGBoost、PyTorch | 回归与深度时序模型 |
| 模型管理 | MLflow、Model Registry | 模型版本、指标、回滚 |
| 在线推理 | FastAPI、gRPC、Redis Cache | 低延迟预测服务 |
| 任务调度 | Airflow、CronJob、Kubernetes Job | 定时训练、定时预测 |
| 前端展示 | HTML/CSS/JavaScript、ECharts 或自研 SVG | 未来 72 小时折线展示 |
| 监控告警 | Prometheus、Grafana、ELK、Sentry | 服务、数据、模型监控 |
| 权限安全 | OAuth2、RBAC、审计日志、字段脱敏 | 合规与权限控制 |

## 11. 部署方案

### 11.1 第一阶段 Demo / MVP

- 前端：静态页面部署到 Nginx 或对象存储静态站点。
- 后端：FastAPI 单服务，提供预测和建议接口。
- 数据：使用数据仓库离线样本 + 定时拉取外部汇率 API。
- 模型：LightGBM + Random Walk baseline。
- 推理：每小时生成未来 72 小时预测，结果写入 PostgreSQL/Redis。

### 11.2 生产阶段

- 数据接入层拆分为实时流和离线批。
- 特征工程纳入特征平台。
- 模型训练流水线纳入 MLflow。
- 推理服务容器化部署在 Kubernetes。
- CRM、结算后台、商户后台通过 API 获取建议。
- 所有建议必须落日志，用于审计和归因。

## 12. 监控与评估指标

### 12.1 模型指标

| 指标 | 目标 |
| --- | --- |
| 方向准确率 | 未来 24h > 75% |
| MAE | 按币种设定阈值 |
| RMSE | 按币种设定阈值 |
| 区间覆盖率 | 80% 置信区间覆盖率 > 75% |
| Baseline Uplift | 相比 Random Walk 有稳定提升 |

### 12.2 业务指标

| 指标 | 目标 |
| --- | --- |
| 单笔换汇收益提升 | 2%-5% |
| AI 建议采纳率 | 30%-50% |
| AI 建议正收益率 | >60% |
| 月度结算利润增量 | 按试点币种和商户规模测算 |
| 人工决策耗时 | 降低 70% |

### 12.3 系统指标

| 指标 | 目标 |
| --- | --- |
| 预测 API P95 延迟 | < 300ms |
| 结算建议 API P95 延迟 | < 500ms |
| 数据延迟 | 关键报价源 < 5 分钟 |
| 服务可用性 | > 99.5% |
| 异常报价拦截率 | 100% 标记，不直接进入强建议 |

## 13. 风险与降级策略

| 风险 | 影响 | 应对 |
| --- | --- | --- |
| 汇率预测失准 | 建议带来亏损 | 设置置信度阈值、止损阈值和人工确认 |
| 外部数据源断流 | 预测不可用 | 多源冗余，降级为实时牌价 |
| 宏观事件突发 | 波动超出模型经验 | 事件窗口降低建议强度 |
| 商户不采纳 | 收益无法兑现 | 在 CRM 中沉淀拒绝原因，优化解释话术 |
| 归因争议 | 难证明利润来自 AI | 设计 A/B 对照组和建议执行日志 |
| 过度自动化 | 资金风险 | 第一阶段只做辅助建议，不自动执行 |

## 14. 落地步骤与输入输出

| 步骤 | 输入 | 处理动作 | 输出 |
| --- | --- | --- | --- |
| 1. 数据源确认 | 交易库、结算库、CRM、汇率源清单 | 明确字段、负责人、更新频率 | 数据字典和接入清单 |
| 2. 数据接入 | API、CDC、离线表 | 接入原始数据并打质量标签 | fx_quote_raw、settlement_pending |
| 3. 特征工程 | 历史汇率、宏观事件、节假日、商户数据 | 生成 lag、rolling、volatility、event 特征 | 特征表与特征校验报告 |
| 4. 基线模型 | 历史汇率 | Random Walk、移动均值、ARIMA 回测 | 基线指标 |
| 5. 机器学习模型 | 训练样本和特征 | LightGBM/XGBoost 训练 | 模型文件和回测结果 |
| 6. 预测服务 | 当前汇率和在线特征 | 生成未来 72 个预测点 | fx_forecast_hourly |
| 7. 策略引擎 | 预测点、待结算金额、SLA、点差 | 计算立即、峰值、分批收益 | settlement_suggestion |
| 8. 前端/CRM 接入 | API 输出 | 展示折线图和三点建议 | AI 汇率预测页面 |
| 9. 试点运行 | 试点商户、对照组 | 记录采纳和执行结果 | A/B 归因报表 |
| 10. 模型迭代 | 实际汇率、执行收益、反馈 | 优化特征、模型和规则 | 新模型版本 |

## 15. 验收标准

MVP 验收应满足：

- 支持至少 4 个币种对：USD/CNY、HKD/CNY、EUR/CNY、THB/CNY。
- 每个币种对可输出未来 72 小时 1h 折线预测。
- 每次结算建议必须包含立即换汇、未来收益/亏损峰值、分批止盈三点数据。
- 每条建议必须带置信度、风险等级和解释文案。
- 预测结果和建议结果可通过 API 查询。
- 所有建议采纳、拒绝、执行结果可落库。
- 试点期可输出模型指标和业务收益归因。

## 16. 第一阶段推荐技术选型

为了快速落地，第一阶段建议：

- 数据：PostgreSQL + ClickHouse。
- 调度：Airflow 或轻量 CronJob。
- 模型：Random Walk baseline + LightGBM。
- 服务：FastAPI + Redis 缓存。
- 模型管理：MLflow。
- 前端：PricingDemo 现有静态前端，后续替换 mock 数据为 API。
- 监控：Prometheus + Grafana + 应用日志。

该组合实现成本低、上线速度快、可解释性强，适合作为比赛 Demo 到真实试点的过渡方案。


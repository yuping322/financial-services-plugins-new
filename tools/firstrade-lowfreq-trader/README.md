# firstrade-lowfreq-trader (v1)

用 Firstrade 小资金账户做低频（每周最多 2 次）ETF Put Credit Spread 自动化的第一版脚手架：

- **只生成候选订单 + 自动填单**（Playwright）
- **默认停在 Preview 页**等待人工确认，不自动提交
- v1 **只允许** `QQQ/SPY/IWM/VNQ` 的 **Put Credit Spread**
- **禁止**裸卖 Put、单票期权、半导体相关期权、非 Limit 单
- **每笔最大亏损**不得超过账户净值 `1%`（按 spread 最大亏损估算）

> 免责声明：本项目输出的是交易计划与候选单，不构成任何投资建议。期权交易风险极高，请自行评估。

## Quickstart

### 1) 安装

```bash
cd firstrade-lowfreq-trader
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
pip install -e .
playwright install
```

### 2) 配置

```bash
cp config/config.template.yml config/config.yml
```

- Gmail OAuth：把 Google Cloud 的 OAuth client secret JSON 放到 `credentials_json_path` 指定路径。
- Firstrade 账号密码：用环境变量提供（默认 `FIRSTRADE_USERNAME` / `FIRSTRADE_PASSWORD`）。

### 3) 拉邮件 + 解析信号

```bash
ftlt gmail fetch --days 3 --out state/mail_signals.json
```

### 4) 拉市场数据与期权链快照

```bash
ftlt market snapshot --out state/market_snapshot.json
```

### 5) 生成候选 Put Spread 交易计划（不触达券商）

```bash
ftlt plan --nav 10000 --out state/trade_plan.json
```

### 6) 自动填单（停在 Preview 页，不提交）

```bash
export FIRSTRADE_USERNAME="..."
export FIRSTRADE_PASSWORD="..."
ftlt broker fill --candidate-id CANDIDATE_ID_FROM_PLAN --plan state/trade_plan.json
```

### 7) 人工提交后记账（用于每周最多 2 次）

```bash
ftlt broker confirm-log
```

## Notes

- `yfinance` 的期权链字段有时缺失；v1 遇到无法计算 delta 时会跳过该候选（或用近似降级）。
- Firstrade 可能有 2FA：v1 允许你在浏览器里手动完成 2FA；脚本会用 `storage_state` 复用会话。
- Playwright 的页面选择器在 `src/firstrade_lowfreq_trader/broker/selectors.py`，需要按你实际页面调整。


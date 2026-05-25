---
name: retail-firstrade-lowfreq-trader
description: |
  Build a low-frequency (<=2 trades/week) ETF put credit spread workflow:
  - Ingest Gmail signals (TheMarketMemo / 老雷 / OptionsDaily)
  - Pull market data + options chain (yfinance)
  - Generate candidate put credit spreads with strict risk controls
  - Optionally prefill Firstrade order ticket via Playwright and stop at Preview (no auto submit)

  **Hard constraints (v1):**
  - Only underlyings: QQQ/SPY/IWM/VNQ
  - Put credit spreads only (no naked puts)
  - Limit orders only
  - No single-name options; no semiconductors
  - Max loss per trade <= 1% NAV
  - Max trades per week <= 2
---

# Firstrade Low-Frequency Trader (v1)

## Intent

Generate *candidate* ETF put credit spreads and produce a Chinese trade plan. Broker automation is limited to **prefilling** and must stop at **Preview**.

## Data sources

- **Gmail**: TheMarketMemo / 老雷 / OptionsDaily — extract:
  - NQ key levels, QQQ key levels
  - TQQQ position change (if mentioned)
  - Strong/weak ETFs
  - Call/put sentiment
- **Market**: yfinance options chain for whitelisted ETFs.

## Execution workflow

1) Configure `tools/firstrade-lowfreq-trader/config/config.yml` (copy from template)
2) `ftlt gmail fetch` -> `state/mail_signals.json`
3) `ftlt plan` (requires options chain) -> `state/trade_plan.json`
4) Optional: `ftlt broker fill` -> open Firstrade and prefill, stop at Preview
5) If you manually submit, run `ftlt broker confirm-log` to record a trade event.

## Risk logic

- Put credit spread max loss per contract: `(width - credit) * 100`
- Contracts: `floor((NAV * 1%)/(max_loss_per_contract))`
- If contracts < 1 => reject candidate
- If weekly trades already >=2 => do not generate/execute

## Known calibration step

Firstrade UI changes frequently; selectors in:
- `tools/firstrade-lowfreq-trader/src/firstrade_lowfreq_trader/broker/selectors.py`

must be updated using Playwright Inspector after first run.

---
description: Generate low-frequency ETF put credit spread candidates and optionally prefill a Firstrade order ticket (preview-only)
argument-hint: "[optional: NAV]"
---

# Firstrade Low-Frequency Trader (Preview-Only)

This command guides Claude to:

1) Read Gmail signals (TheMarketMemo / 老雷 / OptionsDaily)
2) Fetch market data + options chain (yfinance)
3) Generate **ETF put credit spread** candidates (strict whitelist + risk controls)
4) Optionally open Firstrade via Playwright and **prefill the order ticket**, then stop at **Preview** (no auto submit)

## Safety invariants (v1)

- Only underlyings: `QQQ`, `SPY`, `IWM`, `VNQ`
- Only **Put Credit Spread** (no naked puts)
- **Limit orders only**
- Weekly max trades: `<= 2`
- Max loss per trade: `<= 1% NAV`
- Broker automation must stop at Preview; never clicks final submit

## Implementation reference

Python project lives at:
- `tools/firstrade-lowfreq-trader/`

Recommended workflow:

```bash
cd tools/firstrade-lowfreq-trader
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
pip install -e .
playwright install

cp config/config.template.yml config/config.yml

ftlt gmail fetch --days 3 --out state/mail_signals.json
ftlt market snapshot --out state/market_snapshot.json
ftlt plan --nav 10000 --out state/trade_plan.json
```

Then to prefill (preview-only):

```bash
export FIRSTRADE_USERNAME="..."
export FIRSTRADE_PASSWORD="..."
ftlt broker fill --candidate-id <ID> --plan state/trade_plan.json
```

You must calibrate selectors once in `src/firstrade_lowfreq_trader/broker/selectors.py`.

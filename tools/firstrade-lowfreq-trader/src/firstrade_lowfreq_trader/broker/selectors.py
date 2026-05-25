from __future__ import annotations

# NOTE:
# Firstrade web UI changes over time. Keep all selectors centralized here.
# You will likely need to update these after first manual run with Playwright inspector.


class Sel:
    # Login
    USERNAME = "input[name='userid'], input#userid"
    PASSWORD = "input[name='password'], input#password"
    LOGIN_BUTTON = "button[type='submit'], input[type='submit']"

    # Navigation (best-effort)
    TRADING_MENU = "text=Trading"
    OPTIONS_MENU = "text=Options"

    # Order ticket (placeholder selectors; update per actual DOM)
    SYMBOL_INPUT = "input[name='symbol'], input#symbol"
    STRATEGY_SELECT = "select[name='strategy'], select#strategy"
    EXPIRY_SELECT = "select[name='expiration'], select#expiration"
    LEG1_STRIKE_SELECT = "select[name='leg1_strike'], select#leg1_strike"
    LEG2_STRIKE_SELECT = "select[name='leg2_strike'], select#leg2_strike"
    QTY_INPUT = "input[name='quantity'], input#quantity"
    ORDER_TYPE_SELECT = "select[name='ordertype'], select#ordertype"
    NET_PRICE_INPUT = "input[name='netprice'], input#netprice"
    PREVIEW_BUTTON = "text=Preview"



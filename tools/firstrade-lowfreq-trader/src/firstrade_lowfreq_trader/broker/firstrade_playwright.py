from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from playwright.sync_api import sync_playwright

from .selectors import Sel


@dataclass
class FirstradePlaywright:
    base_url: str
    username: str
    password: str
    storage_state_path: str
    headless: bool = False

    def prefill_put_credit_spread(self, candidate: Dict[str, Any]) -> None:
        """Open Firstrade and prefill a put credit spread, then STOP at Preview page.

        Security invariant: must NOT click final submit/send button.
        """

        storage_state_file = Path(self.storage_state_path).expanduser().resolve()
        storage_state_file.parent.mkdir(parents=True, exist_ok=True)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            context = (
                browser.new_context(storage_state=str(storage_state_file))
                if storage_state_file.exists()
                else browser.new_context()
            )
            page = context.new_page()
            page.goto(self.base_url, wait_until="domcontentloaded")

            # Best-effort login flow; if already logged in, fields won't exist and we'll continue.
            try:
                if page.locator(Sel.USERNAME).count() > 0:
                    page.fill(Sel.USERNAME, self.username)
                    page.fill(Sel.PASSWORD, self.password)
                    page.click(Sel.LOGIN_BUTTON)
                    page.wait_for_load_state("networkidle")
            except Exception:
                # Allow manual intervention (e.g., 2FA) in headed mode.
                pass

            # Save session (may still require 2FA; user can rerun after completing it)
            try:
                context.storage_state(path=str(storage_state_file))
            except Exception:
                pass

            # Navigate to Trading -> Options (best-effort; UI may vary)
            try:
                page.click(Sel.TRADING_MENU, timeout=5000)
                page.click(Sel.OPTIONS_MENU, timeout=5000)
                page.wait_for_load_state("networkidle")
            except Exception:
                # If navigation fails, keep the browser open for manual navigation.
                pass

            # Prefill ticket (placeholder selectors; update with actual DOM)
            underlying = candidate["underlying"]
            expiry = candidate["expiry"]
            qty = str(candidate.get("contracts") or 1)
            net_credit = str(candidate["limit_credit"])

            try:
                if page.locator(Sel.SYMBOL_INPUT).count() > 0:
                    page.fill(Sel.SYMBOL_INPUT, underlying)
                if page.locator(Sel.STRATEGY_SELECT).count() > 0:
                    page.select_option(Sel.STRATEGY_SELECT, label="Put Spread")
                if page.locator(Sel.EXPIRY_SELECT).count() > 0:
                    page.select_option(Sel.EXPIRY_SELECT, value=expiry)
                if page.locator(Sel.LEG1_STRIKE_SELECT).count() > 0:
                    page.select_option(Sel.LEG1_STRIKE_SELECT, value=str(candidate["short_put_strike"]))
                if page.locator(Sel.LEG2_STRIKE_SELECT).count() > 0:
                    page.select_option(Sel.LEG2_STRIKE_SELECT, value=str(candidate["long_put_strike"]))
                if page.locator(Sel.QTY_INPUT).count() > 0:
                    page.fill(Sel.QTY_INPUT, qty)
                if page.locator(Sel.ORDER_TYPE_SELECT).count() > 0:
                    page.select_option(Sel.ORDER_TYPE_SELECT, label="Limit")
                if page.locator(Sel.NET_PRICE_INPUT).count() > 0:
                    page.fill(Sel.NET_PRICE_INPUT, net_credit)

                if page.locator(Sel.PREVIEW_BUTTON).count() > 0:
                    page.click(Sel.PREVIEW_BUTTON)
                    page.wait_for_load_state("networkidle")
            except Exception:
                pass

            # Stop here; do NOT submit. Keep the browser open.
            print("\n=== PREVIEW MODE ===")
            print("- Verify legs/expiry/qty/net credit on Preview page")
            print("- Script will NOT click final submit/send")
            print("- Close the browser when done")
            page.screenshot(path=str(storage_state_file.parent / "preview.png"))

            # Keep the browser open for manual verification.
            page.wait_for_timeout(60 * 60 * 1000)


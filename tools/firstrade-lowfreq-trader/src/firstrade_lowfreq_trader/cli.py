from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rich.console import Console

from .config import AppConfig, get_secret_from_env, load_config, resolve_state_path
from .gmail.client import GmailClient
from .gmail.parsers import extract_mail_signal
from .gmail.schemas import MailSignal
from .market.yahoo import MarketDataClient
from .report.render import render_trade_plan_cn
from .risk.frequency import TradeLedger
from .risk.limits import max_loss_ok
from .risk.sizing import size_contracts_for_spread
from .strategy.candidates import build_candidates
from .strategy.filters import enforce_hard_constraints
from .strategy.rules import StrategyRules


console = Console()


def _load_app_config(config_path: str) -> tuple[AppConfig, Path]:
    p = Path(config_path).expanduser().resolve()
    return load_config(p), p


def cmd_gmail_fetch(args: argparse.Namespace) -> int:
    cfg, cfg_path = _load_app_config(args.config)
    token_path = resolve_state_path(cfg_path, cfg.gmail.token_path)
    token_path.parent.mkdir(parents=True, exist_ok=True)

    client = GmailClient.from_oauth_files(
        credentials_json_path=cfg.gmail.credentials_json_path,
        token_path=str(token_path),
    )

    days = int(args.days)
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    signals: list[dict] = []
    for name, q in cfg.gmail.queries.items():
        query = q.query
        if "newer_than:" not in query:
            query = f"newer_than:{days}d " + query
        messages = client.search(query=query, max_results=args.max_results)
        for m in messages:
            body = client.get_message_body(m.id)
            sig = extract_mail_signal(source=name, subject=m.subject, body=body)
            signals.append(sig.model_dump())

    out.write_text(json.dumps(signals, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    console.print(f"[green]Wrote[/green] {out}")
    return 0


def cmd_market_snapshot(args: argparse.Namespace) -> int:
    cfg, _cfg_path = _load_app_config(args.config)
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    client = MarketDataClient()
    snapshot = client.snapshot(universe=cfg.universe.allowed_underlyings)
    out.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    console.print(f"[green]Wrote[/green] {out}")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    cfg, cfg_path = _load_app_config(args.config)
    ledger_path = resolve_state_path(cfg_path, "state/trade_ledger.sqlite3")
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger = TradeLedger(str(ledger_path), timezone=cfg.timezone)

    remaining = ledger.remaining_trades_this_week(max_per_week=cfg.risk.max_trades_per_week)
    if remaining <= 0:
        console.print("[yellow]Trade limit reached for this week; no plan generated.[/yellow]")
        return 2

    nav = float(args.nav) if args.nav is not None else float(cfg.risk.manual_nav_usd)
    rules = StrategyRules.from_config(cfg.strategy)

    market_client = MarketDataClient()
    chains = market_client.get_option_chains(cfg.universe.allowed_underlyings)

    candidates = build_candidates(chains=chains, rules=rules)
    candidates = [enforce_hard_constraints(c, cfg) for c in candidates]
    candidates = [c for c in candidates if c is not None]

    approved: list[dict] = []
    for c in candidates:
        contracts = size_contracts_for_spread(nav=nav, max_loss_pct=cfg.risk.max_loss_pct_nav, spread=c)
        if contracts < 1:
            continue
        c.contracts = contracts
        if not max_loss_ok(nav=nav, max_loss_pct=cfg.risk.max_loss_pct_nav, spread=c):
            continue
        approved.append(c.model_dump())

    plan = {
        "nav_usd": nav,
        "max_trades_remaining_this_week": remaining,
        "candidates": approved,
    }
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    console.print(f"[green]Wrote[/green] {out}")
    console.print(render_trade_plan_cn(plan))
    return 0


def cmd_broker_fill(args: argparse.Namespace) -> int:
    from .broker.firstrade_playwright import FirstradePlaywright

    cfg, cfg_path = _load_app_config(args.config)
    username = get_secret_from_env(cfg.firstrade.username_env_var)
    password = get_secret_from_env(cfg.firstrade.password_env_var)
    storage_state_path = resolve_state_path(cfg_path, cfg.firstrade.storage_state_path)
    storage_state_path.parent.mkdir(parents=True, exist_ok=True)

    plan_path = Path(args.plan).expanduser().resolve()
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    candidates = {c["candidate_id"]: c for c in plan.get("candidates", [])}
    if args.candidate_id not in candidates:
        raise SystemExit(f"candidate_id not found: {args.candidate_id}")

    candidate = candidates[args.candidate_id]
    trader = FirstradePlaywright(
        base_url=cfg.firstrade.base_url,
        username=username,
        password=password,
        storage_state_path=str(storage_state_path),
        headless=bool(args.headless),
    )
    trader.prefill_put_credit_spread(candidate)
    return 0


def cmd_broker_confirm_log(args: argparse.Namespace) -> int:
    cfg, cfg_path = _load_app_config(args.config)
    ledger_path = resolve_state_path(cfg_path, "state/trade_ledger.sqlite3")
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger = TradeLedger(str(ledger_path), timezone=cfg.timezone)

    console.print("After you manually submitted the order, press Enter to log a trade event...")
    input()
    ledger.log_trade_event(note="manual_confirm_after_preview")
    console.print("[green]Logged.[/green]")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ftlt")
    p.add_argument("--config", default="config/config.yml", help="Path to config.yml")
    sub = p.add_subparsers(dest="cmd", required=True)

    gmail = sub.add_parser("gmail")
    gmail_sub = gmail.add_subparsers(dest="gmail_cmd", required=True)
    fetch = gmail_sub.add_parser("fetch")
    fetch.add_argument("--days", type=int, default=3)
    fetch.add_argument("--max-results", type=int, default=20)
    fetch.add_argument("--out", default="state/mail_signals.json")
    fetch.set_defaults(func=cmd_gmail_fetch)

    market = sub.add_parser("market")
    market_sub = market.add_subparsers(dest="market_cmd", required=True)
    snap = market_sub.add_parser("snapshot")
    snap.add_argument("--out", default="state/market_snapshot.json")
    snap.set_defaults(func=cmd_market_snapshot)

    plan = sub.add_parser("plan")
    plan.add_argument("--nav", type=float, default=None, help="Override NAV (USD)")
    plan.add_argument("--out", default="state/trade_plan.json")
    plan.set_defaults(func=cmd_plan)

    broker = sub.add_parser("broker")
    broker_sub = broker.add_subparsers(dest="broker_cmd", required=True)
    fill = broker_sub.add_parser("fill")
    fill.add_argument("--plan", default="state/trade_plan.json")
    fill.add_argument("--candidate-id", required=True)
    fill.add_argument("--headless", action="store_true", default=False)
    fill.set_defaults(func=cmd_broker_fill)

    confirm = broker_sub.add_parser("confirm-log")
    confirm.set_defaults(func=cmd_broker_confirm_log)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    ns = parser.parse_args(argv)
    return int(ns.func(ns))



"""Authenticated read-only web dashboard for Dominion Precision Trader.

This first dashboard deliberately reports unavailable broker data as unavailable;
it never invents balances, P&L, positions, or execution state.
"""
from __future__ import annotations

import secrets
from decimal import Decimal
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from .config import Settings
from .strategy import StrategyConfig

app = FastAPI(title="Dominion Precision Trader", version="0.1.0")
security = HTTPBasic()

DASHBOARD_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dominion Precision Trader</title>
<style>
:root{color-scheme:dark;font-family:Inter,system-ui,sans-serif;background:#0b1020;color:#e8edf8}
body{margin:0;padding:28px;max-width:1100px;margin:auto}header{display:flex;justify-content:space-between;align-items:center;gap:16px}
h1{font-size:24px;margin:0}.muted{color:#94a3b8}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-top:24px}
.card{background:#141c30;border:1px solid #26334f;border-radius:14px;padding:18px}.value{font-size:22px;font-weight:700;margin-top:10px}
.status{display:inline-block;border-radius:99px;padding:5px 10px;background:#183b32;color:#8ee2bd;font-size:12px}
.warn{background:#49351c;color:#ffd28a}.wide{grid-column:1/-1}button{background:#263957;color:#fff;border:0;padding:10px 14px;border-radius:8px}
footer{margin-top:24px;color:#94a3b8;font-size:13px}
</style></head><body>
<header><div><h1>DOMINION PRECISION TRADER</h1><p class="muted">Trading control centre</p></div><span class="status" id="mode">CONNECTING</span></header>
<div class="grid">
<section class="card"><div class="muted">Execution mode</div><div class="value" id="modeValue">—</div></section>
<section class="card"><div class="muted">Broker connection</div><div class="value" id="broker">Not connected</div></section>
<section class="card"><div class="muted">Active strategy</div><div class="value" id="strategy">—</div></section>
<section class="card"><div class="muted">Learning engine</div><div class="value" id="learning">Research module</div></section>
<section class="card"><div class="muted">Live trading</div><div class="value">DISABLED</div></section>
<section class="card"><div class="muted">Account figures</div><div class="value">Not connected</div><p class="muted">No balance or P&amp;L is reported until a broker account is connected.</p></section>
<section class="card wide"><h3>System safety</h3><p id="safety">Loading safety configuration…</p><p class="muted">This dashboard currently provides authenticated monitoring. Trading controls will be enabled only after their backend safety workflows and audit logging are implemented.</p></section>
</div>
<footer>Local-first dashboard · Live execution disabled · <span id="updated">Waiting for status</span></footer>
<script>
async function refresh(){try{
 const r=await fetch('/api/status',{credentials:'same-origin'});
 if(!r.ok)throw new Error('Authentication required or API unavailable');
 const d=await r.json();
 document.getElementById('mode').textContent=d.trading_mode.toUpperCase();
 document.getElementById('modeValue').textContent=d.trading_mode.toUpperCase();
 document.getElementById('broker').textContent=d.broker_status;
 document.getElementById('strategy').textContent=d.strategy;
 document.getElementById('learning').textContent=d.learning_status;
 document.getElementById('safety').textContent=d.safety.join(' · ');
 document.getElementById('updated').textContent='Updated '+new Date().toLocaleTimeString();
 }catch(e){document.getElementById('mode').textContent='AUTH REQUIRED';document.getElementById('updated').textContent=e.message;}}
refresh();setInterval(refresh,10000);
</script></body></html>"""


def require_dashboard_auth(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)],
) -> str:
    import os

    expected_user = os.getenv("DASHBOARD_USERNAME", "")
    expected_password = os.getenv("DASHBOARD_PASSWORD", "")
    if not expected_user or not expected_password:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Set DASHBOARD_USERNAME and DASHBOARD_PASSWORD")
    user_ok = secrets.compare_digest(credentials.username, expected_user)
    password_ok = secrets.compare_digest(credentials.password, expected_password)
    if not (user_ok and password_ok):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Invalid dashboard credentials",
                            headers={"WWW-Authenticate": "Basic"})
    return credentials.username


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return DASHBOARD_HTML


@app.get("/api/status")
def status_snapshot(_: Annotated[str, Depends(require_dashboard_auth)]) -> dict[str, object]:
    settings = Settings.from_env()
    strategy = StrategyConfig()
    return {
        "trading_mode": settings.trading_mode,
        "live_trading_enabled": False,
        "broker_status": "Not connected",
        "account_status": "Unavailable",
        "balance": None,
        "equity": None,
        "daily_pnl": None,
        "open_positions": None,
        "strategy": "Multi-timeframe Trend Pullback v1.0.0",
        "strategy_parameters": {
            "ema": [strategy.fast_ema, strategy.slow_ema, strategy.trend_ema],
            "rsi": strategy.rsi_period,
            "atr": strategy.atr_period,
            "stop_atr": str(strategy.stop_atr_multiple),
            "reward_risk": str(strategy.reward_risk),
        },
        "learning_status": "Evaluation primitives available; no live learning job running",
        "safety": [
            f"Risk per trade {settings.risk_per_trade_pct}%",
            f"Daily stop {settings.daily_loss_limit_pct}%",
            "Live trading disabled",
            "Broker not connected",
        ],
    }

"""Deterministic risk checks. This module never sends broker orders."""
from decimal import Decimal
from .config import Settings
from .models import AccountSnapshot, RiskDecision, Side, TradePlan

def validate_trade_plan(plan: TradePlan, settings: Settings) -> RiskDecision:
    settings.validate()
    if not plan.symbol.strip():
        return RiskDecision(False, 'Symbol is required')
    if min(plan.entry, plan.stop_loss, plan.take_profit) <= 0:
        return RiskDecision(False, 'Entry, stop-loss, and take-profit must be positive')
    if plan.side is Side.BUY:
        if not plan.stop_loss < plan.entry < plan.take_profit:
            return RiskDecision(False, 'BUY requires SL < entry < TP')
    elif plan.side is Side.SELL:
        if not plan.take_profit < plan.entry < plan.stop_loss:
            return RiskDecision(False, 'SELL requires TP < entry < SL')
    else:
        return RiskDecision(False, 'Unsupported side')
    risk_distance = abs(plan.entry - plan.stop_loss)
    reward_distance = abs(plan.take_profit - plan.entry)
    ratio = reward_distance / risk_distance
    required = Decimal(str(settings.target_reward_risk))
    if ratio < required:
        return RiskDecision(False, f'Reward:risk {ratio:.4f} is below {required}:1')
    return RiskDecision(True, f'Valid {plan.side.value.upper()} plan at {ratio:.2f}:1',
                        risk_distance, reward_distance)

def check_account_limits(account: AccountSnapshot, settings: Settings) -> RiskDecision:
    settings.validate()
    if account.equity <= 0 or account.start_of_day_equity <= 0:
        return RiskDecision(False, 'Invalid account equity')
    if account.open_positions >= settings.max_concurrent_positions:
        return RiskDecision(False, 'Maximum concurrent positions reached')
    if account.trades_today >= settings.max_trades_per_day:
        return RiskDecision(False, 'Maximum trades for today reached')
    if account.consecutive_losses >= settings.max_consecutive_losses:
        return RiskDecision(False, 'Consecutive-loss safety stop reached')
    loss_limit = account.start_of_day_equity * Decimal(str(settings.daily_loss_limit_pct)) / 100
    if account.daily_net_pnl <= -loss_limit:
        return RiskDecision(False, 'Daily loss safety stop reached')
    return RiskDecision(True, 'Account risk limits passed')

def calculate_risk_budget(equity: Decimal, risk_pct: Decimal) -> Decimal:
    if equity <= 0 or not Decimal('0') < risk_pct <= Decimal('1'):
        raise ValueError('Equity and risk percentage are outside safe bounds')
    return equity * risk_pct / Decimal('100')
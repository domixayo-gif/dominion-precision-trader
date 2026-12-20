from decimal import Decimal
from dominion_trader.config import Settings
from dominion_trader.models import AccountSnapshot, Side, TradePlan
from dominion_trader.risk import check_account_limits, validate_trade_plan

def test_buy_one_to_two_plan_is_approved():
    p = TradePlan('EURUSD', Side.BUY, Decimal('1.1000'), Decimal('1.0950'), Decimal('1.1100'))
    assert validate_trade_plan(p, Settings()).approved

def test_sell_one_to_two_plan_is_approved():
    p = TradePlan('BTCUSD', Side.SELL, Decimal('90000'), Decimal('90500'), Decimal('89000'))
    assert validate_trade_plan(p, Settings()).approved

def test_plan_below_two_r_is_rejected():
    p = TradePlan('EURUSD', Side.BUY, Decimal('1.1'), Decimal('1.095'), Decimal('1.105'))
    assert not validate_trade_plan(p, Settings()).approved

def test_missing_protection_is_rejected():
    p = TradePlan('EURUSD', Side.BUY, Decimal('1.1'), Decimal('0'), Decimal('1.2'))
    assert not validate_trade_plan(p, Settings()).approved

def test_daily_loss_stop_blocks_new_trade():
    a = AccountSnapshot(Decimal('990'), Decimal('1000'), Decimal('-10'), 0, 1, 0)
    assert not check_account_limits(a, Settings()).approved

def test_consecutive_loss_stop_blocks_new_trade():
    a = AccountSnapshot(Decimal('1000'), Decimal('1000'), Decimal('0'), 0, 2, 3)
    assert not check_account_limits(a, Settings()).approved

def test_live_mode_is_disabled_by_default():
    s = Settings()
    assert s.trading_mode == 'paper' and s.live_trading_enabled is False

def test_live_mode_without_explicit_enable_is_rejected():
    s = Settings(trading_mode='live', live_trading_enabled=False)
    try:
        s.validate()
    except ValueError:
        return
    raise AssertionError('Live mode must fail closed')
from decimal import Decimal

from dominion_trader.backtest import BacktestCosts, run_backtest
from dominion_trader.models import Side, TradePlan
from dominion_trader.strategy import Candle


def bars():
    return [
        Candle(1, Decimal("100"), Decimal("101"), Decimal("99"), Decimal("100")),
        Candle(2, Decimal("100"), Decimal("102"), Decimal("99"), Decimal("101")),
        Candle(3, Decimal("101"), Decimal("106"), Decimal("100"), Decimal("105")),
        Candle(4, Decimal("105"), Decimal("106"), Decimal("104"), Decimal("105")),
    ]


def long_signal(index, history):
    if index == 0:
        return TradePlan("TEST", Side.BUY, Decimal("100"), Decimal("98"), Decimal("104"))
    return None


def test_backtest_records_take_profit_in_r_units():
    result = run_backtest("TEST", bars(), long_signal)
    assert len(result.trades) == 1
    assert result.trades[0].exit_reason == "take_profit"
    assert result.trades[0].gross_r == Decimal("2")


def test_backtest_costs_reduce_net_return():
    result = run_backtest("TEST", bars(), long_signal,
                          BacktestCosts(spread_price=Decimal("0.1")))
    assert result.trades[0].net_r < result.trades[0].gross_r


def test_same_bar_stop_and_target_assumes_stop_first():
    data = bars()
    data[1] = Candle(2, Decimal("100"), Decimal("105"), Decimal("97"), Decimal("101"))
    result = run_backtest("TEST", data, long_signal)
    assert result.trades[0].exit_reason == "stop_and_target_same_bar_stop_assumed"
    assert result.trades[0].gross_r == Decimal("-1")

# Baseline Strategy: Multi-Timeframe Trend Pullback

## Why this is the starting point

The initial system uses a deterministic, explainable trend-following setup rather than an opaque machine-learning model. It is a research baseline, not a claim of profitability. The system will measure it against alternatives using realistic costs and out-of-sample data before considering any promotion.

## Signal design

- Execution timeframe: begin with H1 for major FX pairs; allow configuration and broker-discovered availability.
- Context timeframe: H4.
- Trend alignment: execution-timeframe EMA 20 > EMA 50 > EMA 200 for long setups; inverse for short setups. H4 EMA 20/50 must agree.
- Pullback timing: RSI(14) was in a moderate pullback band on the previous closed candle and turns back with the trend on the latest closed candle.
- Volatility filter: ATR(14) as a percentage of price must be within configured bounds.
- Entry: only after a candle is closed; never use an unfinished candle as a confirmed signal.
- Stop: 1.5 x ATR(14) from entry.
- Target: 2 x initial price risk (minimum 1:2 reward:risk).
- No signal when history, quotes, or market conditions are incomplete.

The strategy intentionally does not trade every market movement. It can miss moves; that is preferable to manufacturing signals in uncertain conditions.

## Research plan

Compare the baseline with controlled variants: EMA periods, pullback RSI bands, ATR stop multiples, volatility filters, and session filters. Change one variable at a time where practical. Evaluate with spreads, commissions, swaps, slippage and realistic fills. Use chronological splits, walk-forward tests, and a final untouched holdout. Record trade count, net expectancy, profit factor, drawdown, stability by symbol/timeframe/session, and uncertainty.

A candidate is not promoted because its win rate looks attractive. The learning gate requires adequate independent holdout trades, positive expectancy, profit factor above the configured floor, bounded drawdown, and better expectancy than the current champion. Promotion changes strategy version only; it cannot change risk limits or execution safety.

## Initial limitations

This first implementation is a strategy proposal module and evaluation primitive. It does not yet connect to market data, perform a complete historical backtest, submit broker orders, or prove an edge. Those require the paper broker, data pipeline, cost model, and integration tests.

## Backtesting assumptions

The event-driven backtester enters at the next candle open, applies spread and slippage, charges per-unit commissions and per-bar swap assumptions, and resolves a candle touching both stop and target conservatively as a stop-out. It records returns in initial-risk (R) units for later learning evaluation. Broker-specific cost schedules and intrabar tick replay remain required before treating historical results as evidence of tradable performance.

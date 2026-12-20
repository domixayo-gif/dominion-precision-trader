# Dominion Precision Trader

A demo-first Forex and cryptocurrency trading system for FP Markets MetaTrader 5. The project is designed around explicit risk controls, broker-independent strategy logic, auditable trade decisions, and measured research.

## Safety status

- **Live trading is disabled by default and must remain disabled during development.**
- No broker credentials, account numbers, tokens, or terminal secrets belong in Git.
- The first milestone is a tested simulation/risk engine, followed by FP Markets MT5 demo connectivity.
- A nominal 1:2 reward-to-risk target is a trade-planning rule, not a profitability guarantee.

## Current baseline strategy

The initial research strategy is a multi-timeframe trend pullback: EMA 20/50/200 alignment, H4 EMA confirmation, RSI(14) pullback recovery, ATR(14) volatility filtering, a 1.5 ATR stop, and a 2R target. It is a hypothesis to test, not a proven profitable system. Candidates must beat it on realistic out-of-sample results before automatic PAPER/DEMO promotion.

## Planned architecture

- `src/dominion_trader/`: application, configuration, domain models, risk, strategies, execution, broker adapters, learning, and reporting.
- `tests/`: unit and integration tests, including safety interlocks.
- `docs/`: architecture, broker setup, risk policy, and development milestones.

## Broker integration

The initial broker target is FP Markets via MetaTrader 5. The MT5 Python package is Windows-oriented and requires a locally installed/running MetaTrader 5 terminal for the standard desktop integration. Broker symbol names, contract specifications, trading sessions, volume steps, minimum stops, and supported order protections must be discovered from the connected demo terminal rather than assumed.

## Development

The implementation guide and safety requirements will be maintained in `AGENTS.md` and `docs/`. Do not enable live execution until demo tests, broker-specific validation, and explicit user approval are complete.

# Claude Code Handoff — Continue the build

Repository: domixayo-gif/dominion-precision-trader
Working branch: claude/initial-foundation

Read README.md, AGENTS.md, docs/ARCHITECTURE.md, and inspect every existing file before coding. Continue the project autonomously; do not replace the initial work without understanding it.

User's broker choice: FP Markets using MetaTrader 5. Instruments: normal Forex and cryptocurrency market positions (BUY/SELL), not binary options. The exact symbol list and contract specifications must be discovered from the FP Markets MT5 demo terminal.

Build a complete, maintainable Python application in stages. Start by running the existing tests and correcting any issues. Then implement:
1. A broker protocol and paper/simulation broker, with explicit order lifecycle states and idempotent/reconciliation-safe submission.
2. A MetaTrader5 adapter in an optional Windows-only dependency. It must verify the connected account is DEMO before any order submission and refuse a live account. Discover symbol metadata and validate tick values, volume step/min/max, stop levels, margin, trading sessions and supported order types.
3. Risk-aware position sizing based on actual broker tick-value/contract specifications. Round volume down and reject if minimum volume breaches the configured risk budget.
4. Price/quote freshness, spread, slippage, market-hours, margin and data-quality guards.
5. Trade execution that attaches SL and TP, verifies protection, and fails closed if protection cannot be confirmed. Never blindly resubmit after an uncertain timeout; reconcile against broker positions/orders first.
6. A scanner and strategy interface. Add only transparent, testable baseline strategies after the backtesting harness exists.
7. Historical data ingestion and a backtester with spread, commission, swaps, slippage, realistic fills, chronological train/validation/test splits and walk-forward evaluation.
8. An immutable trade journal, analytics, daily report, experiment registry and learning loop. Candidate strategies must be evaluated out-of-sample and cannot self-deploy or alter risk limits.
9. CLI/dashboard, health checks, structured logs, GitHub Actions CI, setup docs and demo-account connection guide.

Risk defaults: 0.25% equity risk per trade, 1.0% daily loss stop, minimum 1:2 reward:risk, max 2 open positions, max 5 entries/day, pause after 3 consecutive losses. Keep these configurable but validate conservative bounds. Never add martingale, grid, averaging down or loss chasing.

Safety: paper mode by default; demo only for broker testing; live trading disabled and not implemented as an active execution path. Do not ask for or print secrets. Use environment variables locally and .env.example placeholders. Do not commit credentials or account details. Do not deploy, merge to main, or enable live trading.

Run all tests, lint and type checks. Add tests for every safety interlock, broker failure, uncertain order state, volume rounding, invalid stops, and risk caps. Report precisely what works, what is mocked, what requires a Windows PC and FP Markets demo login, and the next user action. Do not claim real broker connectivity or profitability unless actually verified.
# Claude Code Instructions — Dominion Precision Trader

## Mission
Build a demo-first Forex and crypto trading system for FP Markets through MetaTrader 5 (MT5). This is normal market BUY/SELL position trading, not binary/options trading. Keep strategy and risk logic broker-independent.

## Non-negotiable safety rules
1. Live trading stays OFF by default. No restart, reconnect, fallback, or configuration typo may silently enable it.
2. Never place live orders during development or tests. Use mocks and FP Markets demo only.
3. Never commit broker credentials, account IDs, passwords, tokens, terminal data, private logs, or .env files. Use .env.example only.
4. No martingale, grid recovery, averaging down, loss-chasing, or automatic risk increases after losses.
5. Every order must have a validated stop-loss and take-profit. If broker-side protection cannot be confirmed, do not open the trade; if already open, attempt safe closure and raise a critical alert.
6. Fail closed on stale prices, unknown symbols, invalid contract specifications, excessive spread/slippage, closed market, insufficient margin, API errors, or uncertain order state.
7. Never claim profitability based on backtests or small samples. Include spread, commission, swaps, slippage, and out-of-sample testing.

## Conservative initial policy
- Paper mode by default; demo before any live consideration.
- Target reward:risk at least 2.0 (1:2).
- Risk per trade default 0.25% of equity.
- Daily loss stop default 1.0% of start-of-day equity.
- Maximum concurrent positions 2; maximum trades per day 5.
- Stop new entries after 3 consecutive losses pending review.
- Position sizing must use live broker symbol metadata: tick size/value, contract size, volume min/max/step, stop level, margin, and order modes. Never hardcode BTC or FX contract assumptions.
- Round volume DOWN. If minimum lot exceeds the risk budget, reject the trade.

## Architecture
- Python 3.11+, src layout, typed modules and tests.
- MT5 adapter isolated behind a broker protocol. The MetaTrader5 Python package is platform-specific; tests must run without MT5 installed.
- Strategies produce proposals only. Risk engine approves/rejects. Separate execution service submits orders.
- Build deterministic simulation and realistic-cost backtesting before strategies.
- Learning loop: immutable journal, labeled outcomes, experiment registry, walk-forward/out-of-sample evaluation, and automatic promotion of candidates that pass objective gates into PAPER/DEMO only. The learner must never bypass risk controls or deploy unvalidated changes.
- Structured logs, decision explanations, order lifecycle tracking, health checks, daily reports.

## Work sequence
1. Inspect repository and preserve existing work.
2. Finish domain models, config validation, risk checks, broker-aware sizing and unit tests.
3. Implement paper/simulation broker and realistic costs.
4. Implement FP Markets MT5 demo adapter: account-mode verification, symbol discovery, quotes, contract specs, positions, order send/modify/close and protection verification.
5. Add scanner and strategy interface, then baseline strategies and backtesting.
6. Add journal, analytics, learning experiments, CLI/dashboard, CI and documentation.
7. Run tests, lint/type checks, inspect diffs, report exact limitations.
8. Keep live execution disabled. Do not enable or deploy live trading without explicit user authorization.

## Acceptance criteria
- Tests run without MT5 installed.
- Tests prove default config cannot send live orders and missing SL/TP rejects a trade.
- Tests cover BUY/SELL direction, minimum 1:2 ratio, daily loss/trade/consecutive-loss limits.
- Broker-aware sizing respects min/max/step and never rounds risk above cap.
- API timeout/uncertain order state never causes blind duplicate order submission.
- Demo connection clearly reports account mode and refuses live accounts.
- Docs explain install, demo setup, symbol mapping, risk, tests and limitations.

Work autonomously through routine implementation. Ask only for genuine external account/credential choices or irreversible actions. Never ask the user to paste secrets into chat. Provide a concise final report with tests, changes, remaining work and next action.
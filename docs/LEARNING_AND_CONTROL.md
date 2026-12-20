# Learning, Strategy Promotion, and Control Centre

## Product requirement
The user explicitly wants a system that learns from trading mistakes, changes its strategy when evidence supports a change, and then executes the improved strategy. A report-only learning system is insufficient.

Implement a closed-loop research and deployment pipeline. The system may automatically promote a candidate strategy/configuration to **paper and FP Markets demo execution** only after it passes the objective gates below. The system must never let a learner bypass the risk engine, modify account risk limits, disable protection, or directly submit orders.

## Learning loop
1. Capture every market snapshot relevant to a decision, strategy version, feature values, signal, rejected signal, order lifecycle event, fill, SL/TP, costs, exit reason, and realized outcome. Store timestamps, symbol, timeframe, session, spread, slippage, and broker metadata. Keep an immutable audit trail.
2. Label outcomes and classify likely failure modes (for example trend/chop mismatch, late entry, false breakout, volatility regime, spread/cost impact, invalid data). Treat labels as hypotheses, not facts; retain uncertainty.
3. Generate bounded experiments. Change one strategy variable at a time where practical. Record hypothesis, baseline version, candidate version, data window, parameters, and expected effect. Never let the learning process change risk settings or safety rules.
4. Evaluate using realistic spread, commission, swap, slippage, execution assumptions, and broker symbol specifications. Prevent look-ahead bias and data leakage. Use chronological train/validation/test splits and walk-forward validation; keep a final untouched holdout.
5. Compare candidate to current champion using adequate sample size and predeclared acceptance criteria. Track net expectancy, profit factor, drawdown, win rate, average win/loss, trade count, stability by symbol/timeframe/regime, and uncertainty. Include costs. Do not optimize on win rate alone.
6. Reject candidates that fail any risk, robustness, sample-size, or out-of-sample gate. Preserve the previous champion and full experiment report.
7. If all gates pass, automatically promote candidate to PAPER first, then DEMO after a configurable observation period and successful health checks. The user should be notified of promotion, version, evidence, and rollback option.
8. Monitor post-promotion performance against champion expectations. Automatically roll back to the previous known-good version and pause new entries if degradation or a safety threshold is detected.
9. Repeat continuously. The system should learn from losses and wins, including missed opportunities and rejected signals where reliable labels are available.

## Promotion and execution safety
- Strategy promotion is separate from order execution. A promoted strategy only emits trade proposals.
- Every proposal passes through the unchanged risk manager, account limits, quote freshness, spread/slippage, market session, margin, broker metadata, and SL/TP validation.
- Maintain immutable strategy versions and an auditable champion/challenger registry.
- Promotion must not increase per-trade risk, daily loss limit, position count, trade count, leverage, or any other risk budget. A candidate requiring higher risk is rejected.
- No martingale, grid, averaging down, revenge trading, or automatic risk escalation.
- Do not claim a candidate is better based on a handful of trades. Use configurable minimum samples and statistical/robustness checks; explain uncertainty.
- Paper and demo strategy promotion can be automatic after gates. Live strategy changes must never be automatically activated. Any future live use requires explicit user approval and must use a separately pinned, reviewed version.
- If data quality is inadequate or performance is uncertain, keep the current strategy or pause; do not force an update.
- Provide one-click rollback in the dashboard and a safe pause/kill switch. The kill switch blocks new entries; position management and protective exits must remain operational.

## Strategy research methods
Start with transparent, deterministic strategies and parameter experiments. Add ML only when the dataset and evaluation justify it. Any ML model must be versioned, reproducible, explainable enough to audit, and evaluated out-of-sample. The learner may propose code/config changes but must not execute arbitrary generated code in the trading process. Use constrained, reviewed strategy interfaces and validated parameter schemas.

## Main website dashboard
Build a responsive web dashboard as the primary control centre, suitable for desktop and mobile:
- Overview: account mode (PAPER/DEMO/LIVE), connection health, equity/balance, daily P&L, open positions, current strategy/version, system status.
- Markets: available broker-discovered Forex and crypto symbols, quotes, spread, sessions, scanner status.
- Positions: open positions, entry, size, SL, TP, floating P&L, close action with confirmation.
- Strategy lab: current champion, challenger experiments, results, promotion/rollback history, learning status and explanation of changes.
- Risk controls: read-only display of risk settings, daily stop, consecutive-loss stop, max positions/trades; safe pause/resume controls. Changes to risk limits require explicit confirmation and validation, never learner control.
- Journal/reports: searchable trades, reasons for entry/exit, costs, outcomes, daily/weekly performance.
- Settings: broker connection status and configuration instructions. Never display secrets.
- Strong authentication, secure sessions, CSRF protection where applicable, input validation, rate limiting, audit logs, and no public unauthenticated trading controls.
- Dashboard must show clearly whether execution is PAPER or DEMO. Do not expose a LIVE control while live execution is disabled.

## Telegram companion
Telegram is a companion notification and limited-control interface, not the only control plane:
- Push alerts for trade opened/closed, SL/TP, daily report, connection loss, risk stop, strategy experiment result, promotion, rollback, and critical errors.
- Start with read-only commands such as /status, /positions, /pnl, /report, /strategy, /help.
- Add /pause and /resume only with strict Telegram user/chat allowlisting, confirmation for resume, audit logging, and safe semantics. Pause blocks new entries but does not disable position protection or monitoring.
- Do not accept broker passwords, API tokens, or other secrets through Telegram messages.
- No unauthenticated trade-opening command. Do not allow Telegram to bypass strategy/risk checks.
- Keep Telegram bot token in local environment/secret storage, never Git.
- If Telegram is unavailable, the trading engine and dashboard must continue safely.

## Architecture
- Keep trading engine, broker adapter, learning service, API backend, and web frontend separated.
- Prefer a simple maintainable web stack selected by the implementation agent after inspecting repository constraints. Document the choice.
- Provide a local-first deployment path initially, then document VPS deployment and secure remote access. Never expose MT5 terminal or trading API directly to the public internet.
- Web UI and Telegram must call authenticated backend services; neither should connect directly to MT5.
- Build tests for strategy versioning, promotion gates, automatic demo promotion, rollback, immutable risk settings, authorization, Telegram allowlisting, pause/resume semantics, and learner failure.

## Acceptance criteria
- A losing trade is recorded and can produce a traceable diagnostic/experiment, not an unsupported automatic conclusion.
- A candidate strategy can be tested against realistic costs and chronological out-of-sample data.
- A passing candidate can be promoted automatically to paper/demo and the active version used for subsequent eligible signals.
- A failing candidate is rejected and the champion remains unchanged.
- Any promoted strategy still passes the same risk engine and SL/TP checks.
- Degradation can trigger automatic rollback and pause new entries.
- UI clearly shows current strategy/version and why it changed.
- Telegram alerts and safe status commands work without being required for core trading.
- Live execution remains disabled; no learning event can enable it.

## Implemented adaptive service contract

The bounded adaptive service creates eight one-parameter challengers (EMA periods, RSI period, or ATR stop multiple), ranks them on validation returns, and evaluates only the selected challenger on the untouched holdout. A passing challenger becomes the active strategy configuration and increments the strategy version in PAPER/DEMO only. The service supports rollback to the previous configuration. The caller must provide returns from the chronological cost-aware backtester; persistent scheduling, journal ingestion, and runtime wiring remain separate integration milestones.

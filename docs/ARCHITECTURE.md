# Architecture and milestone plan

## Execution pipeline
Market data -> data-quality/session checks -> strategy proposal -> risk approval -> broker pre-trade checks -> order submission -> protection verification -> position monitoring -> journal -> analytics.

Strategies cannot call the broker. Only the execution service can submit orders, and it must require a risk-approved plan plus a demo-only execution policy.

## FP Markets / MetaTrader 5
The initial integration target is FP Markets MT5. The standard MetaTrader5 Python package communicates with a local MT5 terminal and is platform-specific (normally Windows). First connect only to a clearly identified demo account. Discover exact broker symbol names, contract size, tick size/value, volume min/max/step, stop distances, trading sessions, margin, and supported filling modes at runtime. Never assume BTCUSD is the exact broker symbol.

## Risk model
A 1:2 reward-to-risk target means planned gross reward is at least twice planned price risk. Net outcomes can be lower after spread, commission, swap, slippage, gaps, and execution differences. Position size must use broker tick-value/contract metadata and round DOWN to a valid volume step. If minimum lot exceeds the risk budget, reject the trade.

## Learning and adaptation
Keep an immutable trade journal and record the exact strategy/config version used. Evaluate candidate changes with chronological splits, walk-forward tests, realistic costs, and out-of-sample holdouts. Candidates that pass predefined sample-size, realistic-cost, walk-forward and untouched out-of-sample gates may be automatically promoted into PAPER/DEMO. Live strategy changes remain disabled and require future explicit user approval. Learning cannot modify risk limits or execution safeguards.
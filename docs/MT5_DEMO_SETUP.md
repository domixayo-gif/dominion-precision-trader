# FP Markets MT5 demo connection

The MT5 Python package communicates with a locally installed MetaTrader 5 terminal and is intended for the Windows host running that terminal. Install the optional dependency on that host:

```powershell
py -m pip install -e ".[mt5]"
```

Install and sign in to the FP Markets MetaTrader 5 **demo** account using the broker's official terminal. Do not provide account credentials in ChatGPT, GitHub source files, Telegram, or screenshots.

The adapter currently verifies demo account mode, reads account metadata, discovers symbol contract/volume specifications, and reads closed historical candles. It deliberately does not submit orders. Order submission must not be enabled until broker-side SL/TP verification, idempotent reconciliation after uncertain responses, margin checks, and integration tests are complete.

Never expose the MT5 terminal or its control interface to the public internet. Keep live trading disabled.

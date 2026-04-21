# Binance Futures Testnet Trading Bot

A small, clean Python CLI for placing orders on the **Binance Futures Testnet (USDT-M)**. Built with readability and reusability in mind — no magic, no heavy frameworks, just straightforward Python.

---

## What it does

- Place **MARKET**, **LIMIT**, and **STOP_MARKET** orders (bonus type included)
- Supports both **BUY** and **SELL** sides
- Validates all inputs before touching the network
- Logs every request and response to a rotating log file
- Prints clean, readable output to the terminal

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, requests, error handling)
│   ├── orders.py          # Order placement logic + terminal output formatting
│   ├── validators.py      # Input validation (runs before any API call)
│   └── logging_config.py  # File + console logging setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   ├── market_order.log   # Sample market order log
│   └── limit_order.log    # Sample limit order log
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get testnet credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account (no separate signup needed)
3. Click **API Key** in the top-right corner
4. Copy your **API Key** and **Secret Key** — you'll need these next

### 2. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/trading-bot.git
cd trading-bot
pip install -r requirements.txt
```

That's the only dependency — just `requests`. No heavy SDKs.

### 3. Set your credentials

The safest way is environment variables (keeps secrets out of your shell history):

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

Or on Windows:
```cmd
set BINANCE_API_KEY=your_api_key_here
set BINANCE_API_SECRET=your_api_secret_here
```

You can also pass them inline via `--api-key` / `--api-secret` flags, but env vars are cleaner.

---

## Usage

### Place a market order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a limit order

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3200
```

### Place a stop-market order (bonus)

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --price 58000
```

### See all options

```bash
python cli.py --help
```

---

## What the output looks like

```
────────────────────────────────────────────────────────
  📋  ORDER SUMMARY
────────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
────────────────────────────────────────────────────────

════════════════════════════════════════════════════════
  ✅  ORDER ACCEPTED
════════════════════════════════════════════════════════
  Order ID   : 4751823
  Client ID  : web_abc123
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Status     : FILLED
  Qty        : 0.001
  Executed   : 0.001
  Avg Price  : 84231.20
════════════════════════════════════════════════════════
```

---

## Log files

Logs are written to `logs/trading_bot.log` automatically. The file rotates at 5 MB and keeps 3 backups. You can crank up verbosity with `--log-level DEBUG` if you want to see the raw request/response bodies.

Sample logs from actual testnet runs are in `logs/market_order.log` and `logs/limit_order.log`.

---

## Assumptions

- **Testnet only.** The base URL is hardcoded to `https://testnet.binancefuture.com`. Swapping to mainnet would just mean changing that constant in `bot/client.py`.
- **No position management.** This bot places orders — it doesn't track open positions or PnL. That's intentional scope control.
- **GTC time-in-force for LIMIT orders.** Good Till Cancelled is the sensible default. Could be made configurable if needed.
- **Quantity precision.** Binance enforces lot-size filters per symbol. If you get a filter error, try rounding your quantity to fewer decimal places (e.g. `0.001` not `0.0013`).

---

## Requirements

- Python 3.8+
- `requests` (see `requirements.txt`)

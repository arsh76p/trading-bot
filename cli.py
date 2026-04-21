#!/usr/bin/env python3
"""
cli.py – command-line interface for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market buy
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit sell
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3200

# Stop-market (bonus order type)
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --price 58000

# Override credentials inline (not recommended for production)
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
"""

import argparse
import os
import sys

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot.validators import validate_all

# ── Logger ──────────────────────────────────────────────────────────────────
logger = setup_logging()


# ── Argument parsing ─────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Credentials (fall back to env vars so they stay out of shell history)
    creds = parser.add_argument_group("API credentials (can also be set via env vars)")
    creds.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY", ""),
        metavar="KEY",
        help="Binance API key  [env: BINANCE_API_KEY]",
    )
    creds.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET", ""),
        metavar="SECRET",
        help="Binance API secret  [env: BINANCE_API_SECRET]",
    )

    # Order parameters
    order = parser.add_argument_group("Order parameters")
    order.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    order.add_argument("--side", required=True, choices=["BUY", "SELL"], help="BUY or SELL")
    order.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        help="Order type",
    )
    order.add_argument("--quantity", required=True, help="Order quantity (e.g. 0.001)")
    order.add_argument(
        "--price",
        default=None,
        help="Limit price (required for LIMIT); stop price for STOP_MARKET",
    )

    # Misc
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (default: INFO)",
    )

    return parser


# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Re-init logging with the requested level
    setup_logging(args.log_level)

    # ── Validate credentials ──────────────────────────────────────────────
    if not args.api_key or not args.api_secret:
        parser.error(
            "API credentials are missing.\n"
            "  Set them via --api-key / --api-secret flags, or\n"
            "  export BINANCE_API_KEY=... and BINANCE_API_SECRET=..."
        )

    # ── Validate order inputs ─────────────────────────────────────────────
    try:
        validated = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValueError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\n  ❌  Validation error: {exc}\n")
        sys.exit(1)

    # ── Build client ──────────────────────────────────────────────────────
    try:
        client = BinanceFuturesClient(
            api_key=args.api_key,
            api_secret=args.api_secret,
        )
    except ValueError as exc:
        logger.error("Failed to initialise client: %s", exc)
        print(f"\n  ❌  Client setup error: {exc}\n")
        sys.exit(1)

    # ── Place order ───────────────────────────────────────────────────────
    try:
        place_order(
            client=client,
            symbol=validated["symbol"],
            side=validated["side"],
            order_type=validated["order_type"],
            quantity=validated["quantity"],
            price=validated["price"],
        )
        logger.info("Command completed successfully.")

    except BinanceAPIError as exc:
        logger.error("API error: %s", exc)
        print(f"\n  ❌  Binance API error (code {exc.code}): {exc.message}\n")
        sys.exit(2)

    except BinanceNetworkError as exc:
        logger.error("Network error: %s", exc)
        print(f"\n  ❌  Network error: {exc}\n")
        sys.exit(3)

    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error: %s", exc)
        print(f"\n  ❌  Unexpected error: {exc}\n")
        sys.exit(99)


if __name__ == "__main__":
    main()

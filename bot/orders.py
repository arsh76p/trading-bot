"""
orders.py – order placement logic and pretty-printing helpers.

Sits between the CLI and the raw client layer. Handles:
  - building the final validated order params
  - calling the client
  - formatting and printing the result to stdout
"""

import logging
from decimal import Decimal
from typing import Optional

from bot.client import BinanceFuturesClient

logger = logging.getLogger("trading_bot.orders")


# ------------------------------------------------------------------
# Output formatting
# ------------------------------------------------------------------

def _divider(char: str = "─", width: int = 56) -> str:
    return char * width


def print_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
) -> None:
    """Print a clean order-request summary before hitting the API."""
    print()
    print(_divider("─"))
    print("  📋  ORDER SUMMARY")
    print(_divider("─"))
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price:
        label = "Stop Price" if order_type == "STOP_MARKET" else "Price"
        print(f"  {label:<11}: {price}")
    print(_divider("─"))


def print_order_response(response: dict) -> None:
    """Print the key fields from a Binance order response."""
    print()
    print(_divider("═"))
    print("  ✅  ORDER ACCEPTED")
    print(_divider("═"))
    print(f"  Order ID   : {response.get('orderId', 'N/A')}")
    print(f"  Client ID  : {response.get('clientOrderId', 'N/A')}")
    print(f"  Symbol     : {response.get('symbol', 'N/A')}")
    print(f"  Side       : {response.get('side', 'N/A')}")
    print(f"  Type       : {response.get('type', 'N/A')}")
    print(f"  Status     : {response.get('status', 'N/A')}")
    print(f"  Qty        : {response.get('origQty', 'N/A')}")
    print(f"  Executed   : {response.get('executedQty', '0')}")

    avg_price = response.get("avgPrice") or response.get("price") or "N/A"
    print(f"  Avg Price  : {avg_price}")

    stop_price = response.get("stopPrice")
    if stop_price and stop_price != "0":
        print(f"  Stop Price : {stop_price}")

    print(_divider("═"))
    print()


# ------------------------------------------------------------------
# Order placement
# ------------------------------------------------------------------

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
) -> dict:
    """
    Place an order through the client and return the response dict.
    Prints a summary before the request and the result afterwards.
    Callers are responsible for catching exceptions.
    """
    print_order_summary(symbol, side, order_type, quantity, price)

    logger.debug(
        "Submitting order via client: %s %s %s qty=%s price=%s",
        symbol, side, order_type, quantity, price,
    )

    kwargs = dict(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=str(quantity),
    )

    if order_type == "LIMIT":
        kwargs["price"] = str(price)
    elif order_type == "STOP_MARKET":
        kwargs["stop_price"] = str(price)

    response = client.place_order(**kwargs)
    print_order_response(response)
    return response

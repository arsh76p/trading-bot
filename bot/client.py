"""
client.py – thin wrapper around Binance Futures Testnet REST API.

Handles:
  - HMAC-SHA256 request signing
  - server time sync (to avoid timestamp drift errors)
  - structured logging of every request and response
  - clean exception hierarchy so callers don't need to know requests internals
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

BASE_URL = "https://testnet.binancefuture.com"

# How many milliseconds of clock drift to tolerate before re-syncing
_RECV_WINDOW = 5000


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response or an error payload."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceNetworkError(Exception):
    """Raised when we can't reach Binance at all."""


class BinanceFuturesClient:
    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must both be non-empty strings.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()  # bytes for hmac
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        self._time_offset_ms: int = 0
        self._sync_server_time()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sync_server_time(self) -> None:
        """
        Fetch Binance server time once at startup so our timestamps stay in sync.
        Silently falls back to local time if the endpoint is unreachable.
        """
        try:
            resp = self._session.get(f"{BASE_URL}/fapi/v1/time", timeout=5)
            server_ms = resp.json()["serverTime"]
            local_ms = int(time.time() * 1000)
            self._time_offset_ms = server_ms - local_ms
            logger.debug("Server time synced. Offset: %d ms", self._time_offset_ms)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not sync server time (%s). Using local clock.", exc)

    def _timestamp(self) -> int:
        return int(time.time() * 1000) + self._time_offset_ms

    def _sign(self, params: dict) -> str:
        query = urlencode(params)
        return hmac.new(self._api_secret, query.encode(), hashlib.sha256).hexdigest()

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> dict:
        params = params or {}
        if signed:
            params["timestamp"] = self._timestamp()
            params["recvWindow"] = _RECV_WINDOW
            params["signature"] = self._sign(params)

        url = f"{BASE_URL}{path}"
        logger.debug("→ %s %s  params=%s", method.upper(), url, {k: v for k, v in params.items() if k != "signature"})

        try:
            if method.upper() == "GET":
                response = self._session.get(url, params=params, timeout=10)
            else:
                response = self._session.post(url, data=params, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error reaching Binance: %s", exc)
            raise BinanceNetworkError(f"Could not connect to Binance: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise BinanceNetworkError("Request to Binance timed out.") from exc

        logger.debug("← HTTP %d  body=%s", response.status_code, response.text[:500])

        try:
            data = response.json()
        except ValueError:
            raise BinanceAPIError(-1, f"Non-JSON response (HTTP {response.status_code}): {response.text[:200]}")

        if not response.ok or (isinstance(data, dict) and "code" in data and data["code"] < 0):
            code = data.get("code", response.status_code)
            msg = data.get("msg", response.text)
            logger.error("Binance returned error %s: %s", code, msg)
            raise BinanceAPIError(code, msg)

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_account_info(self) -> dict:
        """Fetch futures account details (balance, positions, etc.)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """
        Place a futures order. Returns the raw Binance order response dict.

        Parameters
        ----------
        symbol       : e.g. "BTCUSDT"
        side         : "BUY" or "SELL"
        order_type   : "MARKET", "LIMIT", or "STOP_MARKET"
        quantity     : order quantity as a string (avoids float precision issues)
        price        : required for LIMIT orders
        stop_price   : required for STOP_MARKET orders
        time_in_force: "GTC" (default), "IOC", "FOK" — only relevant for LIMIT
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            if not price:
                raise ValueError("price is required for LIMIT orders")
            params["price"] = price
            params["timeInForce"] = time_in_force

        elif order_type == "STOP_MARKET":
            if not stop_price:
                raise ValueError("stop_price is required for STOP_MARKET orders")
            params["stopPrice"] = stop_price

        logger.info(
            "Placing order: symbol=%s side=%s type=%s qty=%s price=%s",
            symbol, side, order_type, quantity, price or stop_price or "N/A",
        )

        result = self._request("POST", "/fapi/v1/order", params=params, signed=True)
        logger.info("Order placed successfully. orderId=%s status=%s", result.get("orderId"), result.get("status"))
        return result

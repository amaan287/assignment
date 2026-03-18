"""Helpers for user-facing error hints."""

from __future__ import annotations

from decimal import Decimal

from .exceptions import APIError
from .validators import decimal_to_str


def build_api_error_hint(
    error: APIError,
    *,
    order_type: str,
    quantity: str,
    price: str | None,
) -> str | None:
    """Return a helpful hint for known API error cases."""
    if error.code == -4164:
        if order_type == "LIMIT" and price is not None:
            quantity_dec = Decimal(quantity)
            price_dec = Decimal(price)
            notional = quantity_dec * price_dec
            if price_dec > 0:
                min_quantity = decimal_to_str(Decimal("100") / price_dec)
                return (
                    "Binance requires notional >= 100 USDT. "
                    f"Current notional is {decimal_to_str(notional)}; try quantity >= {min_quantity} "
                    f"at price {price}."
                )
        return (
            "Binance requires order notional >= 100 USDT. "
            "Increase quantity (and/or price for LIMIT orders)."
        )
    return None

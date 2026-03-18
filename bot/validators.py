"""Input validation and normalization helpers."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from .exceptions import ValidationError


ALLOWED_SIDES = {"BUY", "SELL"}
ALLOWED_ORDER_TYPES = {"MARKET", "LIMIT"}
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


def normalize_symbol(symbol: str) -> str:
    value = (symbol or "").strip().upper()
    if not value:
        raise ValidationError("symbol is required.")
    if not SYMBOL_PATTERN.fullmatch(value):
        raise ValidationError(
            "symbol must contain only letters/numbers (example: BTCUSDT)."
        )
    return value


def normalize_side(side: str) -> str:
    value = (side or "").strip().upper()
    if value not in ALLOWED_SIDES:
        raise ValidationError("side must be BUY or SELL.")
    return value


def normalize_order_type(order_type: str) -> str:
    value = (order_type or "").strip().upper()
    if value not in ALLOWED_ORDER_TYPES:
        raise ValidationError("order type must be MARKET or LIMIT.")
    return value


def parse_positive_decimal(
    raw_value: str | float | int | Decimal, field_name: str
) -> Decimal:
    if raw_value is None:
        raise ValidationError(f"{field_name} is required.")

    try:
        value = Decimal(str(raw_value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc

    if value <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")

    return value


def decimal_to_str(value: Decimal) -> str:
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def validate_order_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float | int | Decimal,
    price: str | float | int | Decimal | None = None,
) -> tuple[str, str, str, Decimal, Decimal | None]:
    normalized_symbol = normalize_symbol(symbol)
    normalized_side = normalize_side(side)
    normalized_order_type = normalize_order_type(order_type)
    normalized_quantity = parse_positive_decimal(quantity, "quantity")

    normalized_price: Decimal | None = None
    if normalized_order_type == "LIMIT":
        if price is None:
            raise ValidationError("price is required when order type is LIMIT.")
        normalized_price = parse_positive_decimal(price, "price")
    elif price is not None:
        normalized_price = parse_positive_decimal(price, "price")

    return (
        normalized_symbol,
        normalized_side,
        normalized_order_type,
        normalized_quantity,
        normalized_price,
    )

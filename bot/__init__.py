"""Core package exports for the Binance Futures testnet trading bot."""

from .client import BinanceFuturesClient
from .config import Settings
from .exceptions import (
    APIError,
    ConfigError,
    NetworkError,
    TradingBotError,
    ValidationError,
)
from .hints import build_api_error_hint
from .logging_config import configure_logging
from .orders import OrderRequest, OrderResult, prepare_order_request, submit_order
from .validators import (
    ALLOWED_ORDER_TYPES,
    ALLOWED_SIDES,
    decimal_to_str,
    normalize_order_type,
    normalize_side,
    normalize_symbol,
    parse_positive_decimal,
    validate_order_inputs,
)

__all__ = [
    "ALLOWED_ORDER_TYPES",
    "ALLOWED_SIDES",
    "APIError",
    "BinanceFuturesClient",
    "ConfigError",
    "NetworkError",
    "OrderRequest",
    "OrderResult",
    "Settings",
    "TradingBotError",
    "ValidationError",
    "build_api_error_hint",
    "configure_logging",
    "decimal_to_str",
    "normalize_order_type",
    "normalize_side",
    "normalize_symbol",
    "parse_positive_decimal",
    "prepare_order_request",
    "submit_order",
    "validate_order_inputs",
]

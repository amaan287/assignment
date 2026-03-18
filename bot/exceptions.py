"""Custom exception types for the trading bot."""

from __future__ import annotations

from typing import Any


class TradingBotError(Exception):
    """Base exception for all application-specific errors."""


class ConfigError(TradingBotError):
    """Raised when required runtime configuration is missing or invalid."""


class ValidationError(TradingBotError):
    """Raised when CLI or order input values fail validation."""


class NetworkError(TradingBotError):
    """Raised when an HTTP/network operation fails."""


class APIError(TradingBotError):
    """Raised when Binance API returns an error response."""

    def __init__(
        self,
        message: str,
        *,
        code: int | None = None,
        status_code: int | None = None,
        response_body: dict[str, Any] | str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.response_body = response_body

    def __str__(self) -> str:
        parts = [super().__str__()]
        if self.code is not None:
            parts.append(f"code={self.code}")
        if self.status_code is not None:
            parts.append(f"http_status={self.status_code}")
        return " | ".join(parts)

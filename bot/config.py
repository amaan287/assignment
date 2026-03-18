"""Configuration loading for environment-driven settings."""

from __future__ import annotations

from dataclasses import dataclass
import os

from dotenv import load_dotenv

from .exceptions import ConfigError


DEFAULT_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_LOG_DIR = "logs"
DEFAULT_TIMEOUT_SECONDS = 10.0


def _first_env(*names: str) -> str | None:
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return None


@dataclass(frozen=True)
class Settings:
    api_key: str
    api_secret: str
    base_url: str = DEFAULT_BASE_URL
    log_dir: str = DEFAULT_LOG_DIR
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()

        api_key = _first_env("BINANCE_API_KEY", "API_KEY")
        api_secret = _first_env("BINANCE_API_SECRET", "API_SECRET")
        base_url = (_first_env("BINANCE_BASE_URL") or DEFAULT_BASE_URL).strip()
        log_dir = (_first_env("LOG_DIR") or DEFAULT_LOG_DIR).strip()
        timeout_raw = (
            _first_env("BINANCE_TIMEOUT") or str(DEFAULT_TIMEOUT_SECONDS)
        ).strip()

        if not api_key:
            raise ConfigError(
                "Missing Binance API key. Set BINANCE_API_KEY (or API_KEY) in .env."
            )
        if not api_secret:
            raise ConfigError(
                "Missing Binance API secret. Set BINANCE_API_SECRET (or API_SECRET) in .env."
            )

        try:
            timeout_seconds = float(timeout_raw)
        except ValueError as exc:
            raise ConfigError("BINANCE_TIMEOUT must be a valid number.") from exc

        if timeout_seconds <= 0:
            raise ConfigError("BINANCE_TIMEOUT must be greater than 0.")

        if not base_url:
            raise ConfigError("BINANCE_BASE_URL cannot be empty.")

        base_url = base_url.rstrip("/")

        if not log_dir:
            raise ConfigError("LOG_DIR cannot be empty.")

        return cls(
            api_key=api_key,
            api_secret=api_secret,
            base_url=base_url,
            log_dir=log_dir,
            timeout_seconds=timeout_seconds,
        )

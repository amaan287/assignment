"""HTTP client wrapper for Binance USDT-M Futures testnet."""

from __future__ import annotations

from typing import Any
import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import httpx

from .exceptions import APIError, NetworkError


class BinanceFuturesClient:
    """Minimal signed client for Binance Futures endpoints."""

    def __init__(
        self,
        *,
        api_key: str,
        api_secret: str,
        base_url: str,
        timeout_seconds: float = 10.0,
    ) -> None:
        self._logger = logging.getLogger(__name__)
        self._api_secret = api_secret.encode("utf-8")
        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_seconds,
            headers={"X-MBX-APIKEY": api_key},
        )

    def __enter__(self) -> "BinanceFuturesClient":
        return self

    def __exit__(self, exc_type: object, exc: object, exc_tb: object) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    def _sign_params(self, params: dict[str, Any]) -> dict[str, Any]:
        signed_params = dict(params)
        signed_params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(signed_params, doseq=True)
        signature = hmac.new(
            self._api_secret,
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed_params["signature"] = signature
        return signed_params

    @staticmethod
    def _sanitize_params(params: dict[str, Any]) -> dict[str, Any]:
        sanitized = dict(params)
        if "signature" in sanitized:
            sanitized["signature"] = "<redacted>"
        return sanitized

    @staticmethod
    def _safe_log_payload(payload: Any, max_chars: int = 800) -> str:
        text = str(payload)
        if len(text) <= max_chars:
            return text
        return text[:max_chars] + "...<truncated>"

    def _request(
        self,
        method: str,
        path: str,
        *,
        signed: bool,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        request_params: dict[str, Any] = dict(params or {})
        if signed:
            request_params = self._sign_params(request_params)

        self._logger.info(
            "API request method=%s path=%s params=%s",
            method,
            path,
            self._sanitize_params(request_params),
        )

        try:
            response = self._http.request(method, path, params=request_params)
        except httpx.RequestError as exc:
            self._logger.error("Network error during request: %s", exc)
            raise NetworkError(
                f"Network failure while calling Binance API: {exc}"
            ) from exc

        try:
            payload = response.json()
        except ValueError:
            payload = {"raw": response.text}

        self._logger.info(
            "API response status=%s body=%s",
            response.status_code,
            self._safe_log_payload(payload),
        )

        if response.is_error:
            message = "Unknown Binance API error"
            code: int | None = None
            if isinstance(payload, dict):
                message = str(payload.get("msg") or message)
                raw_code = payload.get("code")
                if isinstance(raw_code, int):
                    code = raw_code

            self._logger.error(
                "API error status=%s code=%s message=%s",
                response.status_code,
                code,
                message,
            )
            raise APIError(
                message,
                code=code,
                status_code=response.status_code,
                response_body=payload,
            )

        if not isinstance(payload, dict):
            raise APIError(
                "Unexpected API response format.",
                status_code=response.status_code,
                response_body=payload,
            )

        return payload

    def create_order(
        self,
        *,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: str | None = None,
        time_in_force: str = "GTC",
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["timeInForce"] = time_in_force
            params["price"] = price

        return self._request(
            "POST",
            "/fapi/v1/order",
            signed=True,
            params=params,
        )

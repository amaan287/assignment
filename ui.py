"""Lightweight web UI for placing Binance Futures testnet orders."""

from __future__ import annotations

import logging

from flask import Flask, render_template, request

from bot import (
    APIError,
    BinanceFuturesClient,
    ConfigError,
    NetworkError,
    Settings,
    TradingBotError,
    ValidationError,
    build_api_error_hint,
    configure_logging,
    decimal_to_str,
    prepare_order_request,
    submit_order,
)


app = Flask(__name__)


def _form_defaults() -> dict[str, str]:
    return {
        "symbol": "BTCUSDT",
        "side": "BUY",
        "order_type": "MARKET",
        "quantity": "0.002",
        "price": "",
    }


def _clean_form_value(name: str, fallback: str = "") -> str:
    return request.form.get(name, fallback).strip()


def _build_context() -> dict[str, object]:
    return {
        "form": _form_defaults(),
        "errors": [],
        "success": None,
        "hint": None,
        "order_request": None,
        "order_response": None,
        "log_path": None,
    }


@app.route("/", methods=["GET", "POST"])
def index() -> str:
    context = _build_context()

    if request.method == "GET":
        return render_template("index.html", **context)

    context["form"] = {
        "symbol": _clean_form_value("symbol"),
        "side": _clean_form_value("side", "BUY").upper(),
        "order_type": _clean_form_value("order_type", "MARKET").upper(),
        "quantity": _clean_form_value("quantity"),
        "price": _clean_form_value("price"),
    }

    try:
        order_request = prepare_order_request(
            symbol=str(context["form"]["symbol"]),
            side=str(context["form"]["side"]),
            order_type=str(context["form"]["order_type"]),
            quantity=str(context["form"]["quantity"]),
            price=str(context["form"]["price"]) or None,
        )

        settings = Settings.from_env()
        log_path = configure_logging(settings.log_dir)

        with BinanceFuturesClient(
            api_key=settings.api_key,
            api_secret=settings.api_secret,
            base_url=settings.base_url,
            timeout_seconds=settings.timeout_seconds,
        ) as client:
            result = submit_order(client, order_request)

        context["order_request"] = {
            "symbol": order_request.symbol,
            "side": order_request.side,
            "type": order_request.order_type,
            "quantity": decimal_to_str(order_request.quantity),
            "price": decimal_to_str(order_request.price)
            if order_request.price
            else None,
        }
        context["order_response"] = {
            "orderId": result.order_id,
            "status": result.status,
            "executedQty": result.executed_qty,
            "avgPrice": result.avg_price,
        }
        context["log_path"] = log_path
        context["success"] = "Order submitted successfully."

    except ValidationError as exc:
        context["errors"] = [f"ValidationError: {exc}"]
    except ConfigError as exc:
        context["errors"] = [f"ConfigError: {exc}"]
    except NetworkError as exc:
        logging.getLogger(__name__).error("Network error: %s", exc)
        context["errors"] = [f"NetworkError: {exc}"]
    except APIError as exc:
        logging.getLogger(__name__).error("API error: %s", exc)
        context["errors"] = [f"APIError: {exc}"]
        hint = build_api_error_hint(
            exc,
            order_type=str(context["form"]["order_type"]),
            quantity=str(context["form"]["quantity"]),
            price=str(context["form"]["price"]) or None,
        )
        if hint:
            context["hint"] = hint
    except TradingBotError as exc:
        logging.getLogger(__name__).error("Trading bot error: %s", exc)
        context["errors"] = [str(exc)]
    except Exception as exc:  # pragma: no cover - defensive fallback
        logging.getLogger(__name__).exception("Unhandled exception")
        context["errors"] = [f"UnexpectedError: {exc}"]

    return render_template("index.html", **context)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

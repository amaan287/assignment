"""CLI entry point for placing Binance Futures testnet orders."""

from __future__ import annotations

import argparse
from collections.abc import Callable
import logging
import sys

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
    normalize_order_type,
    normalize_side,
    normalize_symbol,
    parse_positive_decimal,
    prepare_order_request,
    submit_order,
)

REQUIRED_FIELDS = ("symbol", "side", "order_type", "quantity")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET or LIMIT orders on Binance Futures Testnet (USDT-M).",
        epilog=(
            "Examples:\n"
            "  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.002\n"
            "  python cli.py --interactive"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("--symbol", help="Trading pair symbol (e.g., BTCUSDT)")
    parser.add_argument("--side", help="Order side: BUY or SELL")
    parser.add_argument("--type", dest="order_type", help="Order type: MARKET or LIMIT")
    parser.add_argument("--quantity", help="Order quantity (must be > 0)")
    parser.add_argument("--price", help="Price (required for LIMIT orders)")
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Prompt for missing/invalid values with guided input.",
    )
    return parser


def _prompt_input(label: str, *, default: str | None = None) -> str:
    if default is not None:
        raw = input(f"{label} [{default}]: ").strip()
        return raw if raw else default
    return input(f"{label}: ").strip()


def _normalize_quantity(raw_value: str) -> str:
    return decimal_to_str(parse_positive_decimal(raw_value, "quantity"))


def _normalize_price(raw_value: str) -> str:
    return decimal_to_str(parse_positive_decimal(raw_value, "price"))


def _validated_default(
    raw_value: str | None,
    validator: Callable[[str], str],
    field_label: str,
) -> str | None:
    if raw_value is None:
        return None
    try:
        return validator(raw_value)
    except ValidationError:
        print(f"Note: ignoring invalid provided {field_label}: {raw_value}")
        return None


def _collect_interactive_inputs(args: argparse.Namespace) -> dict[str, str | None]:
    print("Interactive Order Entry")
    print("- Enter values when prompted")
    print("- Press Enter to accept a shown default")
    print()

    symbol_default = _validated_default(args.symbol, normalize_symbol, "symbol")
    side_default = _validated_default(args.side, normalize_side, "side")
    type_default = _validated_default(args.order_type, normalize_order_type, "type")
    quantity_default = _validated_default(
        args.quantity, _normalize_quantity, "quantity"
    )
    price_default = _validated_default(args.price, _normalize_price, "price")

    while True:
        try:
            symbol = normalize_symbol(
                _prompt_input("Symbol (e.g., BTCUSDT)", default=symbol_default)
            )
            break
        except ValidationError as exc:
            print(f"Invalid symbol: {exc}")

    while True:
        try:
            side = normalize_side(
                _prompt_input("Side (BUY/SELL)", default=side_default)
            )
            break
        except ValidationError as exc:
            print(f"Invalid side: {exc}")

    while True:
        try:
            order_type = normalize_order_type(
                _prompt_input("Order Type (MARKET/LIMIT)", default=type_default)
            )
            break
        except ValidationError as exc:
            print(f"Invalid order type: {exc}")

    while True:
        try:
            quantity = _normalize_quantity(
                _prompt_input("Quantity (> 0)", default=quantity_default)
            )
            break
        except ValidationError as exc:
            print(f"Invalid quantity: {exc}")

    price: str | None = None
    if order_type == "LIMIT":
        while True:
            try:
                price = _normalize_price(
                    _prompt_input("Price (> 0)", default=price_default)
                )
                break
            except ValidationError as exc:
                print(f"Invalid price: {exc}")
    elif args.price:
        print("Note: price is ignored for MARKET orders.")

    return {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
    }


def _collect_non_interactive_inputs(args: argparse.Namespace) -> dict[str, str | None]:
    missing = [field for field in REQUIRED_FIELDS if getattr(args, field) in (None, "")]
    if missing:
        missing_fields = ", ".join(missing)
        raise ValidationError(
            f"Missing required arguments: {missing_fields}. "
            "Provide all required flags or use --interactive."
        )

    symbol = normalize_symbol(args.symbol)
    side = normalize_side(args.side)
    order_type = normalize_order_type(args.order_type)
    quantity = _normalize_quantity(args.quantity)

    price: str | None = None
    if args.price is not None:
        price = _normalize_price(args.price)
    if order_type == "MARKET" and price is not None:
        print("Note: --price is ignored for MARKET orders.")
        price = None

    return {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
    }


def collect_inputs(args: argparse.Namespace) -> dict[str, str | None]:
    missing_fields = [
        field for field in REQUIRED_FIELDS if getattr(args, field) in (None, "")
    ]
    interactive = args.interactive
    if missing_fields and not interactive and sys.stdin.isatty():
        print("Missing required flags detected. Switching to guided interactive mode.")
        interactive = True

    if interactive:
        return _collect_interactive_inputs(args)
    return _collect_non_interactive_inputs(args)


def confirm_submission() -> bool:
    while True:
        choice = input("Submit order now? [y/N]: ").strip().lower()
        if choice in {"", "n", "no"}:
            return False
        if choice in {"y", "yes"}:
            return True
        print("Please enter y or n.")


def print_request_summary(
    symbol: str, side: str, order_type: str, quantity: str, price: str | None
) -> None:
    print("Order Request Summary")
    print(f"- Symbol: {symbol}")
    print(f"- Side: {side}")
    print(f"- Type: {order_type}")
    print(f"- Quantity: {quantity}")
    if price is not None and order_type == "LIMIT":
        print(f"- Price: {price}")
    print()


def print_response_details(
    order_id: int | None,
    status: str | None,
    executed_qty: str | None,
    avg_price: str | None,
) -> None:
    print("Order Response")
    print(f"- orderId: {order_id if order_id is not None else 'N/A'}")
    print(f"- status: {status if status is not None else 'N/A'}")
    print(f"- executedQty: {executed_qty if executed_qty is not None else 'N/A'}")
    print(f"- avgPrice: {avg_price if avg_price is not None else 'N/A'}")
    print()


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    order_request = None

    try:
        inputs = collect_inputs(args)

        order_request = prepare_order_request(
            symbol=inputs["symbol"] or "",
            side=inputs["side"] or "",
            order_type=inputs["order_type"] or "",
            quantity=inputs["quantity"] or "",
            price=inputs["price"],
        )

        print_request_summary(
            symbol=order_request.symbol,
            side=order_request.side,
            order_type=order_request.order_type,
            quantity=decimal_to_str(order_request.quantity),
            price=decimal_to_str(order_request.price) if order_request.price else None,
        )

        if args.interactive and not confirm_submission():
            print("Result: CANCELLED")
            return 0

        settings = Settings.from_env()
        log_path = configure_logging(settings.log_dir)

        with BinanceFuturesClient(
            api_key=settings.api_key,
            api_secret=settings.api_secret,
            base_url=settings.base_url,
            timeout_seconds=settings.timeout_seconds,
        ) as client:
            result = submit_order(client, order_request)

        print_response_details(
            order_id=result.order_id,
            status=result.status,
            executed_qty=result.executed_qty,
            avg_price=result.avg_price,
        )
        print("Result: SUCCESS")
        print(f"Log File: {log_path}")
        return 0

    except ValidationError as exc:
        print(f"Result: FAILED (ValidationError: {exc})")
        print(
            "Tip: Use --interactive for guided prompts, or provide: "
            "--symbol --side --type --quantity [--price for LIMIT]."
        )
        return 2
    except ConfigError as exc:
        print(f"Result: FAILED (ConfigError: {exc})")
        return 3
    except NetworkError as exc:
        logging.getLogger(__name__).error("Network error: %s", exc)
        print(f"Result: FAILED (NetworkError: {exc})")
        return 4
    except APIError as exc:
        logging.getLogger(__name__).error("API error: %s", exc)
        print(f"Result: FAILED (APIError: {exc})")
        if order_request is not None:
            hint = build_api_error_hint(
                exc,
                order_type=order_request.order_type,
                quantity=decimal_to_str(order_request.quantity),
                price=decimal_to_str(order_request.price)
                if order_request.price
                else None,
            )
            if hint:
                print(f"Hint: {hint}")
        return 5
    except TradingBotError as exc:
        logging.getLogger(__name__).error("Trading bot error: %s", exc)
        print(f"Result: FAILED ({exc})")
        return 6
    except Exception as exc:  # pragma: no cover - defensive fallback
        logging.getLogger(__name__).exception("Unhandled exception")
        print(f"Result: FAILED (UnexpectedError: {exc})")
        return 1


if __name__ == "__main__":
    sys.exit(main())

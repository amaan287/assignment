"""Order request preparation and submission logic."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .validators import decimal_to_str, validate_order_inputs


@dataclass(frozen=True)
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    time_in_force: str = "GTC"


@dataclass(frozen=True)
class OrderResult:
    request: OrderRequest
    order_id: int | None
    status: str | None
    executed_qty: str | None
    avg_price: str | None
    raw_response: dict[str, Any]


def prepare_order_request(
    *,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None,
) -> OrderRequest:
    (
        normalized_symbol,
        normalized_side,
        normalized_order_type,
        normalized_quantity,
        normalized_price,
    ) = validate_order_inputs(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
    )

    return OrderRequest(
        symbol=normalized_symbol,
        side=normalized_side,
        order_type=normalized_order_type,
        quantity=normalized_quantity,
        price=normalized_price,
    )


def submit_order(client: Any, order_request: OrderRequest) -> OrderResult:
    response = client.create_order(
        symbol=order_request.symbol,
        side=order_request.side,
        order_type=order_request.order_type,
        quantity=decimal_to_str(order_request.quantity),
        price=decimal_to_str(order_request.price) if order_request.price else None,
        time_in_force=order_request.time_in_force,
    )

    order_id_raw = response.get("orderId")
    order_id = order_id_raw if isinstance(order_id_raw, int) else None

    status = str(response.get("status")) if response.get("status") is not None else None
    executed_qty = (
        str(response.get("executedQty"))
        if response.get("executedQty") is not None
        else None
    )
    avg_price = (
        str(response.get("avgPrice")) if response.get("avgPrice") is not None else None
    )

    return OrderResult(
        request=order_request,
        order_id=order_id,
        status=status,
        executed_qty=executed_qty,
        avg_price=avg_price,
        raw_response=response,
    )

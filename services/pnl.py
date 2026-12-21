from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

import models
from services.market_data import (
    MONEY_PRECISION,
    PRICE_PRECISION,
    calculate_trade_total,
    get_latest_price,
)


def quantize_money(value: Decimal) -> Decimal:
    return value.quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


def calculate_total_realized_pnl(
    trades: list[models.Trade],
) -> Decimal:
    simulated_positions: dict[str, tuple[Decimal, Decimal]] = {}
    realized_pnl = Decimal("0.00")

    for trade in trades:
        quantity, average_cost = simulated_positions.get(
            trade.ticker,
            (Decimal("0"), Decimal("0")),
        )

        if trade.side == "BUY":
            new_quantity = quantity + trade.quantity

            new_average_cost = (
                (quantity * average_cost)
                + (trade.quantity * trade.price)
            ) / new_quantity

            simulated_positions[trade.ticker] = (
                new_quantity,
                new_average_cost.quantize(
                    PRICE_PRECISION,
                    rounding=ROUND_HALF_UP,
                ),
            )

        elif trade.side == "SELL":
            if quantity < trade.quantity:
                raise ValueError(
                    "Trade history contains a sell with insufficient shares"
                )

            sale_realized_pnl = (
                (trade.price - average_cost) * trade.quantity
            )

            realized_pnl += quantize_money(sale_realized_pnl)

            remaining_quantity = quantity - trade.quantity

            if remaining_quantity == Decimal("0"):
                del simulated_positions[trade.ticker]
            else:
                simulated_positions[trade.ticker] = (
                    remaining_quantity,
                    average_cost,
                )

        else:
            raise ValueError(
                f"Unsupported trade side: {trade.side}"
            )

    return quantize_money(realized_pnl)


def build_portfolio_summary(
    db: Session,
    user_id: int,
) -> dict:
    user = (
        db.query(models.User)
        .filter(models.User.id == user_id)
        .first()
    )

    if user is None:
        raise ValueError("User does not exist")

    trades = (
        db.query(models.Trade)
        .filter(models.Trade.user_id == user.id)
        .order_by(
            models.Trade.created_at.asc(),
            models.Trade.id.asc(),
        )
        .all()
    )

    holdings = (
        db.query(models.Holding)
        .filter(models.Holding.user_id == user.id)
        .order_by(models.Holding.ticker.asc())
        .all()
    )

    positions = []
    total_market_value = Decimal("0.00")
    total_unrealized_pnl = Decimal("0.00")

    for holding in holdings:
        current_price = get_latest_price(holding.ticker)

        market_value = calculate_trade_total(
            current_price,
            holding.quantity,
        )

        cost_basis = calculate_trade_total(
            holding.average_cost,
            holding.quantity,
        )

        unrealized_pnl = quantize_money(
            market_value - cost_basis
        )

        positions.append(
            {
                "ticker": holding.ticker,
                "quantity": holding.quantity,
                "average_cost": holding.average_cost,
                "current_price": current_price,
                "market_value": market_value,
                "unrealized_pnl": unrealized_pnl,
            }
        )

        total_market_value += market_value
        total_unrealized_pnl += unrealized_pnl

    total_realized_pnl = calculate_total_realized_pnl(trades)

    total_market_value = quantize_money(total_market_value)
    total_unrealized_pnl = quantize_money(
        total_unrealized_pnl
    )

    net_liquidation_value = quantize_money(
        user.cash_balance + total_market_value
    )

    return {
        "cash_balance": user.cash_balance,
        "positions": positions,
        "total_market_value": total_market_value,
        "total_unrealized_pnl": total_unrealized_pnl,
        "total_realized_pnl": total_realized_pnl,
        "net_liquidation_value": net_liquidation_value,
    }
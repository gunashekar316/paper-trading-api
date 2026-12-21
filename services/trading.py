from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy.orm import Session

import models
import schemas
from services.market_data import (
    PRICE_PRECISION,
    calculate_trade_total,
)


def _calculate_validated_trade_total(
    price: Decimal,
    quantity: Decimal,
) -> Decimal:
    total = calculate_trade_total(price, quantity)
    if total <= Decimal("0.00"):
        raise HTTPException(
            status_code=400,
            detail="Trade total must be at least $0.01",
        )
    return total


def execute_buy(
    db: Session,
    user_id: int,
    trade: schemas.TradeCreate,
    price: Decimal,
) -> models.Trade:
    total = _calculate_validated_trade_total(price, trade.quantity)

    try:
        user = (
            db.query(models.User)
            .filter(models.User.id == user_id)
            .populate_existing()
            .with_for_update()
            .first()
        )

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Could not validate credentials",
            )

        holding = (
            db.query(models.Holding)
            .filter(
                models.Holding.user_id == user.id,
                models.Holding.ticker == trade.ticker,
            )
            .with_for_update()
            .first()
        )

        if user.cash_balance < total:
            raise HTTPException(
                status_code=400,
                detail="Insufficient cash balance",
            )

        user.cash_balance -= total

        if holding is None:
            holding = models.Holding(
                user_id=user.id,
                ticker=trade.ticker,
                quantity=trade.quantity,
                average_cost=price,
            )
            db.add(holding)

        else:
            existing_cost = holding.quantity * holding.average_cost
            purchase_cost = trade.quantity * price
            new_quantity = holding.quantity + trade.quantity

            holding.quantity = new_quantity
            holding.average_cost = (
                (existing_cost + purchase_cost) / new_quantity
            ).quantize(
                PRICE_PRECISION,
                rounding=ROUND_HALF_UP,
            )

        new_trade = models.Trade(
            user_id=user.id,
            ticker=trade.ticker,
            side="BUY",
            quantity=trade.quantity,
            price=price,
            total=total,
        )
        db.add(new_trade)

        db.commit()

    except Exception:
        db.rollback()
        raise

    db.refresh(new_trade)
    return new_trade


def execute_sell(
    db: Session,
    user_id: int,
    trade: schemas.TradeCreate,
    price: Decimal,
) -> models.Trade:
    total = _calculate_validated_trade_total(price, trade.quantity)

    try:
        user = (
            db.query(models.User)
            .filter(models.User.id == user_id)
            .populate_existing()
            .with_for_update()
            .first()
        )

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Could not validate credentials",
            )

        holding = (
            db.query(models.Holding)
            .filter(
                models.Holding.user_id == user.id,
                models.Holding.ticker == trade.ticker,
            )
            .with_for_update()
            .first()
        )

        if holding is None or holding.quantity < trade.quantity:
            raise HTTPException(
                status_code=400,
                detail="Insufficient shares",
            )

        user.cash_balance += total

        remaining_quantity = holding.quantity - trade.quantity

        if remaining_quantity == Decimal("0"):
            db.delete(holding)
        else:
            holding.quantity = remaining_quantity

        new_trade = models.Trade(
            user_id=user.id,
            ticker=trade.ticker,
            side="SELL",
            quantity=trade.quantity,
            price=price,
            total=total,
        )
        db.add(new_trade)

        db.commit()

    except Exception:
        db.rollback()
        raise

    db.refresh(new_trade)
    return new_trade
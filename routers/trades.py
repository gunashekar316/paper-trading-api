from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from dependencies import get_current_user
from services.market_data import get_latest_price
from services.trading import execute_buy, execute_sell


router = APIRouter(tags=["Trades"])


@router.post(
    "/buy",
    response_model=schemas.TradeResponse,
    status_code=status.HTTP_201_CREATED,
)
def buy_stock(
    trade: schemas.TradeCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    price = get_latest_price(trade.ticker)

    return execute_buy(
        db=db,
        user_id=current_user.id,
        trade=trade,
        price=price,
    )


@router.post(
    "/sell",
    response_model=schemas.TradeResponse,
    status_code=status.HTTP_201_CREATED,
)
def sell_stock(
    trade: schemas.TradeCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    price = get_latest_price(trade.ticker)

    return execute_sell(
        db=db,
        user_id=current_user.id,
        trade=trade,
        price=price,
    )


@router.get(
    "/trades",
    response_model=schemas.TradeHistoryResponse,
)
def get_trade_history(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    base_query = (
        db.query(models.Trade)
        .filter(models.Trade.user_id == current_user.id)
    )

    total = base_query.count()

    trades = (
        base_query
        .order_by(
            models.Trade.created_at.desc(),
            models.Trade.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "items": trades,
        "total": total,
        "offset": offset,
        "limit": limit,
    }
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import models
import schemas


def add_watchlist_item(
    db: Session,
    user_id: int,
    watchlist_data: schemas.WatchlistCreate,
) -> models.Watchlist:
    existing_item = (
        db.query(models.Watchlist)
        .filter(
            models.Watchlist.user_id == user_id,
            models.Watchlist.ticker == watchlist_data.ticker,
        )
        .first()
    )

    if existing_item is not None:
        raise HTTPException(
            status_code=409,
            detail="Ticker already exists in watchlist",
        )

    watchlist_item = models.Watchlist(
        user_id=user_id,
        ticker=watchlist_data.ticker,
    )
    db.add(watchlist_item)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Ticker already exists in watchlist",
        )

    db.refresh(watchlist_item)
    return watchlist_item


def list_watchlist_items(
    db: Session,
    user_id: int,
) -> list[models.Watchlist]:
    return (
        db.query(models.Watchlist)
        .filter(models.Watchlist.user_id == user_id)
        .order_by(
            models.Watchlist.created_at.desc(),
            models.Watchlist.id.desc(),
        )
        .all()
    )


def remove_watchlist_item(
    db: Session,
    user_id: int,
    ticker: str,
) -> None:
    normalized_ticker = ticker.strip().upper()

    if not normalized_ticker:
        raise HTTPException(
            status_code=422,
            detail="Ticker cannot be empty",
        )

    watchlist_item = (
        db.query(models.Watchlist)
        .filter(
            models.Watchlist.user_id == user_id,
            models.Watchlist.ticker == normalized_ticker,
        )
        .first()
    )

    if watchlist_item is None:
        raise HTTPException(
            status_code=404,
            detail="Ticker not found in watchlist",
        )

    try:
        db.delete(watchlist_item)
        db.commit()
    except Exception:
        db.rollback()
        raise
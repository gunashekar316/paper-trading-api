from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from dependencies import get_current_user
from services.watchlist import (
    add_watchlist_item,
    list_watchlist_items,
    remove_watchlist_item,
)


router = APIRouter(tags=["Watchlists"])


@router.post(
    "/watchlists",
    response_model=schemas.WatchlistResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_to_watchlist(
    watchlist_data: schemas.WatchlistCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return add_watchlist_item(
        db=db,
        user_id=current_user.id,
        watchlist_data=watchlist_data,
    )


@router.get(
    "/watchlists",
    response_model=list[schemas.WatchlistResponse],
)
def get_watchlist(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_watchlist_items(
        db=db,
        user_id=current_user.id,
    )


@router.delete(
    "/watchlists/{ticker}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_from_watchlist(
    ticker: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    remove_watchlist_item(
        db=db,
        user_id=current_user.id,
        ticker=ticker,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
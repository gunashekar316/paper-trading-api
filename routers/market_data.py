from fastapi import APIRouter, HTTPException, Query
from typing import Literal

import schemas
from services.market_data import (
    get_historical_prices,
    get_latest_price,
    search_stocks,
)


router = APIRouter(tags=["Market Data"])


@router.get(
        "/price/{ticker}",
        response_model=schemas.CurrentPriceResponse
)
def get_stock_price(ticker: str):
    normalized_ticker = ticker.strip().upper()

    if not normalized_ticker:
        raise HTTPException(
            status_code=422,
            detail="Ticker cannot be empty",
        )

    price = get_latest_price(normalized_ticker)

    return {
        "ticker": normalized_ticker,
        "current_price": price,
    }


@router.get(
    "/stocks/search",
    response_model=list[schemas.StockSearchResult],
)
def search_stock_symbols(
    query: str = Query(min_length=1, max_length=50),
    limit: int = Query(default=10, ge=1, le=20),
):
    normalized_query = query.strip()

    if not normalized_query:
        raise HTTPException(
            status_code=422,
            detail="Search query cannot be empty",
        )

    return search_stocks(
        query=normalized_query,
        limit=limit,
    )


@router.get(
    "/stocks/{ticker}/history",
    response_model=schemas.HistoricalPriceResponse,
)
def get_stock_history(
    ticker: str,
    period: Literal[
        "5d",
        "1mo",
        "3mo",
        "6mo",
        "1y",
        "2y",
        "5y",
    ] = Query(default="1mo"),
    interval: Literal[
        "1d",
        "1wk",
        "1mo",
    ] = Query(default="1d"),
):
    normalized_ticker = ticker.strip().upper()

    if not normalized_ticker:
        raise HTTPException(
            status_code=422,
            detail="Ticker cannot be empty",
        )

    points = get_historical_prices(
        ticker=normalized_ticker,
        period=period,
        interval=interval,
    )

    return {
        "ticker": normalized_ticker,
        "period": period,
        "interval": interval,
        "points": points,
    }
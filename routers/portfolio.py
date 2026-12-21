from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from dependencies import get_current_user
from services.pnl import build_portfolio_summary


router = APIRouter(tags=["Portfolio"])


@router.get(
    "/portfolio",
    response_model=schemas.PortfolioResponse,
)
def get_user_portfolio(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    holdings = (
        db.query(models.Holding)
        .filter(models.Holding.user_id == current_user.id)
        .all()
    )

    return {
        "username": current_user.username,
        "cash_balance": current_user.cash_balance,
        "holdings": [
            {
                "ticker": holding.ticker,
                "quantity": holding.quantity,
                "average_cost": holding.average_cost,
            }
            for holding in holdings
        ],
    }


@router.get(
    "/portfolio/summary",
    response_model=schemas.PortfolioSummaryResponse,
)
def get_portfolio_summary(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return build_portfolio_summary(
        db=db,
        user_id=current_user.id,
    )

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    String,
    ForeignKey,
    DateTime,
    Numeric,
    UniqueConstraint,
    CheckConstraint,
    text,
)
from sqlalchemy.orm import relationship

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)

    cash_balance = Column(
        Numeric(18, 2),
        nullable=False,
        default=Decimal("100000.00")
    )

    __table_args__ = (
        CheckConstraint(
            "cash_balance >= 0",
            name="ck_user_cash_balance_nonnegative",
        ),
    )

    holdings = relationship(
        "Holding",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    trades = relationship(
        "Trade",
        back_populates="user",
    )

    watchlists = relationship(
        "Watchlist",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )


class Holding(Base):
    __tablename__ = "holdings"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    ticker = Column(String(20), nullable=False)

    quantity = Column(Numeric(18, 6), nullable=False)

    average_cost = Column(Numeric(18, 4), nullable=False)

    user = relationship("User", back_populates="holdings")

    __table_args__ = (
        UniqueConstraint("user_id", "ticker", name="uq_user_holding"),
        CheckConstraint("quantity > 0", name="ck_holding_quantity_positive"),
        CheckConstraint("average_cost >= 0", name="ck_holding_average_cost_nonnegative"),
    )


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    ticker = Column(String(20), nullable=False)

    side = Column(String(4), nullable=False)

    quantity = Column(Numeric(18, 6), nullable=False)

    price = Column(Numeric(18, 4), nullable=False)

    total = Column(Numeric(18, 2), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    user = relationship("User", back_populates="trades")

    __table_args__ = (
        CheckConstraint("side IN ('BUY', 'SELL')", name="ck_trade_side"),
        CheckConstraint("quantity > 0", name="ck_trade_quantity_positive"),
        CheckConstraint("price > 0", name="ck_trade_price_positive"),
        CheckConstraint("total > 0", name="ck_trade_total_positive"),
    )


class Watchlist(Base):
    __tablename__ = "watchlists"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    ticker = Column(String(20), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    user = relationship("User", back_populates="watchlists")

    __table_args__ = (
        UniqueConstraint("user_id", "ticker", name="uq_user_watchlist_ticker"),
    )

"""add user cash balance check

Revision ID: 1953fe1194bd
Revises: 20fb415704d8
Create Date: 2026-12-20 18:48:21.942597

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1953fe1194bd'
down_revision: Union[str, Sequence[str], None] = '20fb415704d8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_user_cash_balance_nonnegative",
        "users",
        "cash_balance >= 0",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_user_cash_balance_nonnegative",
        "users",
        type_="check",
    )
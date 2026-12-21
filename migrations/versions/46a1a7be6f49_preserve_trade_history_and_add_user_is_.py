"""preserve trade history and add user is_active

Revision ID: 46a1a7be6f49
Revises: 1953fe1194bd
Create Date: 2026-12-21 21:37:43.452509

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '46a1a7be6f49'
down_revision: Union[str, Sequence[str], None] = '1953fe1194bd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint(op.f("trades_user_id_fkey"), "trades", type_="foreignkey")
    op.create_foreign_key(
        op.f("trades_user_id_fkey"),
        "trades",
        "users",
        ["user_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.add_column(
        "users",
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "is_active")
    op.drop_constraint(op.f("trades_user_id_fkey"), "trades", type_="foreignkey")
    op.create_foreign_key(
        op.f("trades_user_id_fkey"),
        "trades",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )

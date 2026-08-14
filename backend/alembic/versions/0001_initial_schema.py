"""initial schema: tickers, price_bars

Revision ID: 0001
Revises:
Create Date: 2026-08-10

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tickers",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("symbol", sa.String, nullable=False, unique=True),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("asset_class", sa.String, nullable=False, server_default="equity"),
        sa.Column("exchange", sa.String, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        ),
    )
    op.create_index("ix_tickers_symbol", "tickers", ["symbol"])

    op.create_table(
        "price_bars",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "ticker_id",
            sa.Integer,
            sa.ForeignKey("tickers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("timeframe", sa.String, nullable=False, server_default="1d"),
        sa.Column("open", sa.Numeric(18, 6), nullable=False),
        sa.Column("high", sa.Numeric(18, 6), nullable=False),
        sa.Column("low", sa.Numeric(18, 6), nullable=False),
        sa.Column("close", sa.Numeric(18, 6), nullable=False),
        sa.Column("volume", sa.BigInteger, nullable=True),
        sa.Column("source", sa.String, nullable=False, server_default="mock"),
        sa.UniqueConstraint(
            "ticker_id", "ts", "timeframe", name="uq_price_bar_ticker_ts_tf"
        ),
    )
    op.create_index("ix_price_bars_ticker_ts", "price_bars", ["ticker_id", "ts"])


def downgrade() -> None:
    op.drop_index("ix_price_bars_ticker_ts", table_name="price_bars")
    op.drop_table("price_bars")
    op.drop_index("ix_tickers_symbol", table_name="tickers")
    op.drop_table("tickers")

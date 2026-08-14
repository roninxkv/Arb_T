from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Signal(Base):
    """Latest-known state of a tracked pairs signal. One row per
    (strategy, symbol_a, symbol_b) — refreshed in place as new scans run,
    per the watching -> candidate -> triggered -> open -> closed/invalidated
    state machine (see app/services/signal_engine.py). No signal is ever
    surfaced without its `evidence` (see PROJECT_SPEC.md 5.9).
    """

    __tablename__ = "signals"
    __table_args__ = (
        UniqueConstraint("strategy", "symbol_a", "symbol_b", name="uq_signal_strategy_pair"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    strategy: Mapped[str] = mapped_column(String, nullable=False, default="pairs_mean_reversion")
    symbol_a: Mapped[str] = mapped_column(String, nullable=False)
    symbol_b: Mapped[str] = mapped_column(String, nullable=False)

    status: Mapped[str] = mapped_column(String, nullable=False, default="watching")
    signal_type: Mapped[str | None] = mapped_column(String, nullable=True)
    signal_strength: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    entry_condition: Mapped[str | None] = mapped_column(String, nullable=True)
    exit_condition: Mapped[str | None] = mapped_column(String, nullable=True)

    current_values: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    historical_context: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    risk_factors: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    evidence: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

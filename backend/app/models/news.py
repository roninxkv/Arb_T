from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class NewsArticle(Base):
    """A stored news article, deduplicated by `url`. Ingested from the
    provider abstraction (`MarketDataProvider.get_news`) — see
    app/services/news_service.py for the deterministic filtering/mapping
    to watchlists and pairs (PROJECT_SPEC.md 5.11).
    """

    __tablename__ = "news_articles"

    id: Mapped[int] = mapped_column(primary_key=True)
    headline: Mapped[str] = mapped_column(String, nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    tickers: Mapped[list] = mapped_column(JSON, nullable=False)
    url: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    summary: Mapped[str] = mapped_column(String, nullable=False)
    sentiment: Mapped[float | None] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

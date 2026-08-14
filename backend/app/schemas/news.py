from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NewsArticleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    headline: str
    source: str
    published_at: datetime
    tickers: list[str]
    url: str
    summary: str
    sentiment: float | None
    created_at: datetime

from pydantic import BaseModel, ConfigDict


class SymbolInfo(BaseModel):
    """Lightweight search result — may or may not exist in our DB yet."""

    symbol: str
    name: str
    asset_class: str = "equity"
    exchange: str | None = None


class TickerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    symbol: str
    name: str
    asset_class: str
    exchange: str | None
    is_active: bool

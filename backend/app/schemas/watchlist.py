from datetime import datetime

from pydantic import BaseModel


class WatchlistCreate(BaseModel):
    name: str
    symbols: list[str] = []


class WatchlistRead(BaseModel):
    id: int
    name: str
    symbols: list[str]
    created_at: datetime


class UniverseInfo(BaseModel):
    default_symbols: list[str]
    sectors: dict[str, list[str]]

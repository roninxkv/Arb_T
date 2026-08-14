from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    backtests,
    explain,
    health,
    news,
    options,
    pairs,
    paper,
    prices,
    risk,
    scanner,
    signals,
    stat_arb,
    strategies,
    tickers,
    universe,
    volatility,
    watchlists,
)
from app.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Quant Research API", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, prefix="/api", tags=["health"])
    app.include_router(tickers.router, prefix="/api", tags=["tickers"])
    app.include_router(prices.router, prefix="/api", tags=["prices"])
    app.include_router(pairs.router, prefix="/api", tags=["pairs"])
    app.include_router(universe.router, prefix="/api", tags=["universe"])
    app.include_router(watchlists.router, prefix="/api", tags=["watchlists"])
    app.include_router(scanner.router, prefix="/api", tags=["scanner"])
    app.include_router(signals.router, prefix="/api", tags=["signals"])
    app.include_router(backtests.router, prefix="/api", tags=["backtests"])
    app.include_router(options.router, prefix="/api", tags=["options"])
    app.include_router(volatility.router, prefix="/api", tags=["volatility"])
    app.include_router(strategies.router, prefix="/api", tags=["strategies"])
    app.include_router(news.router, prefix="/api", tags=["news"])
    app.include_router(explain.router, prefix="/api", tags=["explain"])
    app.include_router(paper.router, prefix="/api", tags=["paper"])
    app.include_router(risk.router, prefix="/api", tags=["risk"])
    app.include_router(stat_arb.router, prefix="/api", tags=["stat-arb"])

    return app


app = create_app()

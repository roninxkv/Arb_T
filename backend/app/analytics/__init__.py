"""Pure, reusable, unit-testable quant analytics. No DB/HTTP side effects —
see ARCHITECTURE.md 3. Populated starting Phase 2.
"""

from app.analytics.basket import basket_hedge_ratios, basket_spread
from app.analytics.cointegration import adf_test, engle_granger_cointegration, half_life
from app.analytics.correlation import beta, correlation, covariance, rolling_correlation
from app.analytics.kalman import KalmanHedgeResult, kalman_hedge_ratio
from app.analytics.options import (
    Greeks,
    bs_greeks,
    bs_price,
    breakeven,
    extrinsic_value,
    implied_volatility,
    intrinsic_value,
    moneyness,
)
from app.analytics.pca import PCAResult, pca_factors, residualize
from app.analytics.regression import (
    compute_residuals,
    linear_regression,
    residual_analysis,
    rolling_regression,
)
from app.analytics.risk import (
    concentration,
    gross_exposure,
    max_drawdown,
    net_exposure,
    neutrality_checks,
    parametric_var,
    portfolio_beta,
    portfolio_volatility,
)
from app.analytics.spread import rolling_hedge_ratio, spread, static_hedge_ratio, zscore
from app.analytics.timeseries import (
    ema,
    log_returns,
    moving_average,
    realized_volatility,
    rolling_std,
    simple_returns,
)
from app.analytics.types import StatResult
from app.analytics.vol_surface import (
    dispersion_analysis,
    iv_percentile,
    iv_rank,
    iv_vs_rv,
    skew_slope,
    term_structure_slope,
    volatility_regime,
)

__all__ = [
    "StatResult",
    # correlation.py
    "correlation",
    "rolling_correlation",
    "covariance",
    "beta",
    # regression.py
    "linear_regression",
    "rolling_regression",
    "compute_residuals",
    "residual_analysis",
    # spread.py
    "static_hedge_ratio",
    "rolling_hedge_ratio",
    "spread",
    "zscore",
    # timeseries.py
    "simple_returns",
    "log_returns",
    "moving_average",
    "ema",
    "rolling_std",
    "realized_volatility",
    # cointegration.py
    "adf_test",
    "engle_granger_cointegration",
    "half_life",
    # options.py
    "Greeks",
    "bs_price",
    "bs_greeks",
    "implied_volatility",
    "moneyness",
    "intrinsic_value",
    "extrinsic_value",
    "breakeven",
    # vol_surface.py
    "iv_percentile",
    "iv_rank",
    "iv_vs_rv",
    "term_structure_slope",
    "skew_slope",
    "volatility_regime",
    "dispersion_analysis",
    # risk.py
    "gross_exposure",
    "net_exposure",
    "concentration",
    "portfolio_beta",
    "portfolio_volatility",
    "parametric_var",
    "max_drawdown",
    "neutrality_checks",
    # pca.py
    "PCAResult",
    "pca_factors",
    "residualize",
    # kalman.py
    "KalmanHedgeResult",
    "kalman_hedge_ratio",
    # basket.py
    "basket_hedge_ratios",
    "basket_spread",
]

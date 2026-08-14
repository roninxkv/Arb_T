"""Kalman-filter (time-varying) hedge ratio estimation — an alternative to
the static/rolling-window hedge ratios in `app/analytics/spread.py` that
adapts continuously instead of jumping between window snapshots (see
ROADMAP.md Phase 8). Pure functions — no DB/HTTP side effects
(ARCHITECTURE.md 3).

Standard two-state (intercept + slope) formulation: y_t = alpha_t + beta_t
* x_t + eps_t, with [alpha_t, beta_t] following a random walk. This is the
textbook approach used for pairs trading (e.g. Ernest Chan's "Algorithmic
Trading"), implemented directly rather than pulled in from a Kalman-filter
library, since it's a compact, fully-specified recursion.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from app.analytics._utils import align_series


@dataclass(frozen=True)
class KalmanHedgeResult:
    alpha: pd.Series
    beta: pd.Series
    innovation: pd.Series  # y_t - predicted y_t, i.e. the one-step-ahead spread surprise
    innovation_std: pd.Series
    zscore: pd.Series  # innovation / innovation_std


def kalman_hedge_ratio(
    y: pd.Series | list[float],
    x: pd.Series | list[float],
    delta: float = 1e-4,
    observation_variance: float = 1e-3,
) -> KalmanHedgeResult:
    """`delta` controls how fast [alpha, beta] are allowed to drift (process
    noise = delta/(1-delta) * I — larger delta tracks faster but noisier);
    `observation_variance` is the assumed noise variance of y given the
    current state estimate.
    """
    if not 0 < delta < 1:
        raise ValueError("delta must be in (0, 1)")
    if observation_variance <= 0:
        raise ValueError("observation_variance must be positive")

    y, x = align_series(y, x)
    n = len(y)
    if n < 10:
        raise ValueError("need at least 10 overlapping observations for the Kalman filter")

    process_cov = delta / (1 - delta) * np.eye(2)
    theta = np.zeros(2)  # [alpha, beta]
    # An uninformative (large-variance) prior, not a zero matrix: starting
    # from P=0 tells the filter it's already certain theta=[0,0], so the
    # first observation produces a pathological outlier innovation before
    # it's had any evidence. A large prior lets it adapt within the first
    # few steps instead.
    state_cov = np.eye(2) * 1e6

    alphas = np.empty(n)
    betas = np.empty(n)
    innovations = np.empty(n)
    innovation_vars = np.empty(n)

    y_vals, x_vals = y.to_numpy(), x.to_numpy()
    for t in range(n):
        obs = np.array([1.0, x_vals[t]])

        state_cov_pred = state_cov + process_cov  # theta_pred = theta (random walk)
        y_hat = obs @ theta
        innovation = y_vals[t] - y_hat
        innovation_var = obs @ state_cov_pred @ obs.T + observation_variance
        kalman_gain = state_cov_pred @ obs / innovation_var

        theta = theta + kalman_gain * innovation
        state_cov = state_cov_pred - np.outer(kalman_gain, obs) @ state_cov_pred

        alphas[t] = theta[0]
        betas[t] = theta[1]
        innovations[t] = innovation
        innovation_vars[t] = innovation_var

    innovation_std = np.sqrt(innovation_vars)
    return KalmanHedgeResult(
        alpha=pd.Series(alphas, index=y.index, name="alpha"),
        beta=pd.Series(betas, index=y.index, name="beta"),
        innovation=pd.Series(innovations, index=y.index, name="innovation"),
        innovation_std=pd.Series(innovation_std, index=y.index, name="innovation_std"),
        zscore=pd.Series(innovations / innovation_std, index=y.index, name="zscore"),
    )

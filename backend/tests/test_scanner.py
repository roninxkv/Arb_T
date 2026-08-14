from datetime import date

import pytest

from app.providers.mock_provider import MockProvider
from app.services.scanner import scan_universe

UNIVERSE = ["AAPL", "MSFT", "GOOGL", "SPY", "QQQ", "KO", "PEP", "XOM", "CVX"]


def test_scan_universe_covers_all_combinations():
    provider = MockProvider()
    outcome = scan_universe(provider, UNIVERSE, date(2024, 1, 1), date(2024, 12, 31), window=30)
    n = len(UNIVERSE)
    assert len(outcome.results) == n * (n - 1) // 2
    assert outcome.skipped == []


def test_scan_universe_is_ranked_cointegrated_first_then_by_pvalue():
    provider = MockProvider()
    outcome = scan_universe(provider, UNIVERSE, date(2024, 1, 1), date(2024, 12, 31), window=30)

    cointegrated_flags = [r.is_cointegrated for r in outcome.results]
    # once a False appears, no True should follow
    first_false = next((i for i, c in enumerate(cointegrated_flags) if not c), len(cointegrated_flags))
    assert all(cointegrated_flags[:first_false])
    assert not any(cointegrated_flags[first_false:])

    p_values = [r.cointegration_p_value for r in outcome.results]
    assert p_values == sorted(p_values[:first_false]) + sorted(p_values[first_false:])


def test_scan_universe_deduplicates_and_normalizes_symbols():
    provider = MockProvider()
    outcome = scan_universe(provider, ["aapl", "AAPL", "msft"], date(2024, 1, 1), date(2024, 6, 30))
    assert len(outcome.results) == 1
    assert outcome.results[0].symbol_a == "AAPL"
    assert outcome.results[0].symbol_b == "MSFT"


def test_scan_universe_requires_at_least_two_symbols():
    provider = MockProvider()
    with pytest.raises(ValueError):
        scan_universe(provider, ["AAPL"], date(2024, 1, 1), date(2024, 6, 30))


def test_scan_universe_skips_pairs_with_insufficient_overlap():
    provider = MockProvider()
    outcome = scan_universe(
        provider, ["AAPL", "MSFT"], date(2024, 1, 1), date(2024, 1, 10), window=30
    )
    assert outcome.results == []
    assert len(outcome.skipped) == 1
    assert "overlapping bars" in outcome.skipped[0]


def test_scan_result_fields_are_well_formed():
    provider = MockProvider()
    outcome = scan_universe(provider, UNIVERSE, date(2024, 1, 1), date(2024, 12, 31), window=30)
    for r in outcome.results:
        assert -1.0 <= r.correlation <= 1.0
        assert 0.0 <= r.cointegration_p_value <= 1.0
        assert 0.0 <= r.adf_p_value <= 1.0
        assert r.n_bars > 0

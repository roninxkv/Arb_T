import pytest

from app.services.signal_engine import next_status


@pytest.mark.parametrize(
    "previous_status,is_cointegrated,zscore_value,expected",
    [
        (None, True, 0.2, "watching"),
        (None, True, 1.7, "candidate"),
        (None, True, 2.5, "triggered"),
        (None, False, 3.0, "watching"),
        ("watching", True, 2.5, "triggered"),
        ("candidate", True, 0.1, "watching"),
        ("triggered", True, 2.5, "open"),
        ("triggered", True, 0.3, "closed"),
        ("open", True, 0.1, "closed"),
        ("open", True, 3.0, "open"),
        ("open", False, 2.5, "invalidated"),
        ("triggered", False, 2.5, "invalidated"),
        ("closed", True, 2.5, "triggered"),
        ("invalidated", True, 2.5, "triggered"),
        ("closed", False, 0.1, "watching"),
    ],
)
def test_next_status_transition_table(previous_status, is_cointegrated, zscore_value, expected):
    assert next_status(previous_status, is_cointegrated, zscore_value) == expected


def test_next_status_uses_absolute_zscore():
    assert next_status(None, True, -2.5) == "triggered"
    assert next_status(None, True, -1.7) == "candidate"


def test_next_status_rejects_invalid_threshold_ordering():
    with pytest.raises(ValueError):
        next_status(None, True, 1.0, candidate_z=2.0, entry_z=1.5)
    with pytest.raises(ValueError):
        next_status(None, True, 1.0, exit_z=-0.1)

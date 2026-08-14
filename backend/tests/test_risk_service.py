"""Regression test for a real timezone bug: `PaperFill.filled_at` is
stored in UTC, but `reconstruct_equity_curve`'s `end` boundary used to be
derived from local server time (`date.today()`). In the evening in any
timezone behind UTC, UTC has already rolled to the next calendar day, so
`start` (from a same-moment fill) could land after `end` — an inverted
date range that silently produced zero equity-curve points.

To prove the fix without depending on what timezone/time of day the test
actually runs, this monkeypatches `date.today()` (local-time semantics) to
an obviously wrong value. If the function still used `date.today()` for
its `end` boundary, this would force exactly the old bug (an inverted
range); since it now uses `datetime.now(timezone.utc).date()` instead, the
patched value should have no effect at all.
"""

from datetime import date as real_date
from datetime import datetime, timezone

from app.db import SessionLocal
from app.models.paper import PaperFill
from app.providers.mock_provider import MockProvider
from app.services import risk_service
from app.services.paper_broker import get_or_create_account
from app.services.risk_service import reconstruct_equity_curve


def test_equity_curve_ignores_local_date_today(client, monkeypatch):
    class _WrongToday(real_date):
        @classmethod
        def today(cls):
            return real_date(2000, 1, 1)

    monkeypatch.setattr(risk_service, "date", _WrongToday)

    session = SessionLocal()
    try:
        account = get_or_create_account(session, "tz-regression")
        session.add(
            PaperFill(
                order_id=1,
                account_id=account.id,
                symbol="AAPL",
                side="buy",
                quantity=10,
                price=100.0,
                realized_pnl=0.0,
                filled_at=datetime.now(timezone.utc),
            )
        )
        session.commit()

        equity = reconstruct_equity_curve(session, MockProvider(), account)

        assert len(equity) >= 1
    finally:
        session.close()

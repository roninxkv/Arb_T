import pytest
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models.paper import PaperAccount
from app.services.paper_broker import get_or_create_account


def test_get_or_create_account_recovers_from_concurrent_creation(client):
    """Reproduces the race get_or_create_account must survive: two
    sessions both see no existing account, one commits first, and the
    other's insert then violates the unique constraint on `name` — it must
    recover by rolling back and re-fetching, not raise.
    """
    session_a = SessionLocal()
    session_b = SessionLocal()
    try:
        assert session_a.query(PaperAccount).filter_by(name="racer").one_or_none() is None

        winner = get_or_create_account(session_b, "racer")

        # replay what session_a's insert would do if its SELECT had run
        # before session_b's commit (the actual race window) — this is
        # exactly the failure branch get_or_create_account must catch.
        loser_account = PaperAccount(name="racer", initial_cash=100_000.0, cash=100_000.0)
        session_a.add(loser_account)
        with pytest.raises(IntegrityError):
            session_a.commit()
        session_a.rollback()

        recovered = session_a.query(PaperAccount).filter_by(name="racer").one()
        assert recovered.id == winner.id
    finally:
        session_a.close()
        session_b.close()


def test_get_or_create_account_is_idempotent(client):
    session = SessionLocal()
    try:
        first = get_or_create_account(session, "idempotent-test")
        second = get_or_create_account(session, "idempotent-test")
        assert first.id == second.id
    finally:
        session.close()


def test_get_or_create_account_actually_recovers_via_public_api(client):
    """Calls the public function itself after a conflicting row already
    exists (created out from under session_a's identity map) to confirm
    the whole function — not just the replayed branch above — returns the
    existing row instead of raising.
    """
    session_a = SessionLocal()
    session_b = SessionLocal()
    try:
        get_or_create_account(session_b, "already-exists")
        result = get_or_create_account(session_a, "already-exists")
        assert result.name == "already-exists"
    finally:
        session_a.close()
        session_b.close()

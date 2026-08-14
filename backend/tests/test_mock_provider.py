from datetime import date

from app.providers.mock_provider import MockProvider


def test_get_historical_bars_skips_weekends():
    provider = MockProvider()
    # 2024-01-06 is a Saturday, 2024-01-07 a Sunday
    bars = provider.get_historical_bars("AAPL", date(2024, 1, 5), date(2024, 1, 8))
    weekdays = {b.ts.weekday() for b in bars}
    assert 5 not in weekdays  # Saturday
    assert 6 not in weekdays  # Sunday


def test_get_historical_bars_deterministic_for_same_symbol():
    provider = MockProvider()
    bars_a = provider.get_historical_bars("SPY", date(2024, 1, 1), date(2024, 1, 31))
    bars_b = provider.get_historical_bars("SPY", date(2024, 1, 1), date(2024, 1, 31))
    assert [b.close for b in bars_a] == [b.close for b in bars_b]


def test_different_symbols_produce_different_series():
    provider = MockProvider()
    aapl = provider.get_historical_bars("AAPL", date(2024, 1, 1), date(2024, 1, 31))
    msft = provider.get_historical_bars("MSFT", date(2024, 1, 1), date(2024, 1, 31))
    assert [b.close for b in aapl] != [b.close for b in msft]


def test_search_symbols_empty_query_returns_empty():
    provider = MockProvider()
    assert provider.search_symbols("") == []


def test_get_option_chain_is_deterministic():
    provider = MockProvider()
    chain_a = provider.get_option_chain("AAPL", as_of=date(2024, 6, 3))
    chain_b = provider.get_option_chain("AAPL", as_of=date(2024, 6, 3))
    assert chain_a == chain_b


def test_get_option_chain_has_calls_and_puts_at_every_strike_and_expiration():
    provider = MockProvider()
    chain = provider.get_option_chain("AAPL", as_of=date(2024, 6, 3))
    expiries = {c.expiration for c in chain}
    strikes = {c.strike for c in chain}
    assert len(chain) == len(expiries) * len(strikes) * 2
    for expiration in expiries:
        for strike in strikes:
            types = {c.option_type for c in chain if c.expiration == expiration and c.strike == strike}
            assert types == {"call", "put"}


def test_get_option_chain_expirations_are_fridays_in_the_future():
    provider = MockProvider()
    as_of = date(2024, 6, 3)
    chain = provider.get_option_chain("AAPL", as_of=as_of)
    for expiration in {c.expiration for c in chain}:
        assert expiration.weekday() == 4  # Friday
        assert expiration > as_of


def test_get_option_chain_bid_below_ask_and_deep_itm_call_priced_above_deep_otm():
    provider = MockProvider()
    chain = provider.get_option_chain("AAPL", as_of=date(2024, 6, 3))
    for c in chain:
        assert c.bid <= c.ask

    calls = sorted((c for c in chain if c.option_type == "call"), key=lambda c: c.strike)
    assert calls[0].last > calls[-1].last  # lowest strike call worth more than highest strike call


def test_get_option_chain_respects_explicit_expirations():
    provider = MockProvider()
    custom = [date(2024, 7, 19)]
    chain = provider.get_option_chain("AAPL", as_of=date(2024, 6, 3), expirations=custom)
    assert {c.expiration for c in chain} == set(custom)


def test_get_news_is_deterministic():
    provider = MockProvider()
    since = date(2024, 5, 1)
    a = provider.get_news(["AAPL"], since=since)
    b = provider.get_news(["AAPL"], since=since)
    assert a == b


def test_get_news_tags_articles_with_requested_symbol():
    provider = MockProvider()
    articles = provider.get_news(["AAPL", "MSFT"], since=date(2024, 5, 1))
    assert articles
    for a in articles:
        assert a.tickers[0] in ("AAPL", "MSFT")
        assert a.source == "mock"
        assert a.url.startswith("https://mock.invalid/")


def test_get_news_sorted_newest_first():
    provider = MockProvider()
    articles = provider.get_news(["AAPL", "MSFT", "GOOGL"], since=date(2024, 4, 1))
    dates = [a.published_at for a in articles]
    assert dates == sorted(dates, reverse=True)


def test_get_news_respects_limit():
    provider = MockProvider()
    articles = provider.get_news(["AAPL", "MSFT", "GOOGL", "SPY"], since=date(2024, 1, 1), limit=5)
    assert len(articles) <= 5


def test_get_news_sentiment_bounded():
    provider = MockProvider()
    articles = provider.get_news(["AAPL"], since=date(2024, 1, 1))
    for a in articles:
        assert a.sentiment is not None
        assert -1.0 <= a.sentiment <= 1.0


def test_get_news_empty_for_no_symbols():
    provider = MockProvider()
    assert provider.get_news([], since=date(2024, 5, 1)) == []

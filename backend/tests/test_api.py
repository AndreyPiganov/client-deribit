import pytest


def test_history_returns_only_requested_ticker_newest_first(client, seed_history):
    response = client.get("/prices", params={"ticker": "btc_usd"})

    assert response.status_code == 200
    assert [quote["price"] for quote in response.json()] == ["85.04", "84.03", "82.02", "80.01"]
    assert {quote["ticker"] for quote in response.json()} == {"btc_usd"}


def test_latest_returns_single_quote(client, seed_history):
    response = client.get("/prices/latest", params={"ticker": "eth_usd"})

    assert response.status_code == 200
    assert response.json() == {"ticker": "eth_usd", "price": "31.20", "timestamp": 1735689600}


def test_date_includes_utc_midnight_and_excludes_next_midnight(client, seed_history):
    response = client.get("/prices/by-date", params={"ticker": "btc_usd", "date": "2025-01-01"})

    assert response.status_code == 200
    assert [quote["timestamp"] for quote in response.json()] == [1735775999, 1735689600]


def test_empty_history(client):
    assert client.get("/prices?ticker=btc_usd").json() == []
    assert client.get("/prices/by-date?ticker=btc_usd&date=2025-01-01").json() == []
    assert client.get("/prices/latest?ticker=btc_usd").status_code == 404


@pytest.mark.parametrize("route", ["/prices", "/prices/latest", "/prices/by-date?date=2025-01-01"])
def test_ticker_is_required_and_must_be_supported(client, route):
    assert client.get(route).status_code == 422
    invalid_ticker_url = f"{route}{'&' if '?' in route else '?'}ticker=xrp_usd"
    assert client.get(invalid_ticker_url).status_code == 422


@pytest.mark.parametrize("date_value", [None, "2025-02-29", "20250101", "1735689600"])
def test_date_must_be_a_calendar_day(client, date_value):
    params = {"ticker": "btc_usd"}
    if date_value is not None:
        params["date"] = date_value

    assert client.get("/prices/by-date", params=params).status_code == 422

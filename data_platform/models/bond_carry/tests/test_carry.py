"""bond_carry: pricing, and the funding rate."""
from __future__ import annotations

import datetime as dt

import pytest

from data_platform.collectors.pdmo import isin as isin_mod
from data_platform.models._lib import bond_workspace as ws
from data_platform.models.bond_carry import compute as carry


def test_a_bond_priced_at_its_coupon_on_a_coupon_date_is_at_par():
    price, duration = carry.price_and_duration(10.0, 10.0, 3.0)
    assert price == pytest.approx(100.0)
    assert 0 < duration < 3.0


def test_a_one_period_bond_has_duration_equal_to_its_life_discounted():
    price, duration = carry.price_and_duration(8.0, 0.0, 0.5)
    assert price == pytest.approx(100 / 1.04)
    assert duration == pytest.approx(0.5 / 1.04)


def test_funding_is_volume_weighted_12_month_bills_plus_the_spread():
    conn = ws.open_workspace()
    day = dt.date(2026, 9, 30)
    one_year = isin_mod.build_bill(364, day + dt.timedelta(days=300))
    three_month = isin_mod.build_bill(91, day + dt.timedelta(days=60))
    ws.upsert_trade_summary(conn, "2026-09-29", one_year, "Tbill", None, None, None, None, 9.0, 300, 1, None)
    ws.upsert_trade_summary(conn, "2026-09-26", one_year + "", "Tbill", None, None, None, None, 9.0, 300, 1, None)
    other = isin_mod.build_bill(364, day + dt.timedelta(days=320))
    ws.upsert_trade_summary(conn, "2026-09-29", other, "Tbill", None, None, None, None, 10.0, 100, 1, None)
    ws.upsert_trade_summary(conn, "2026-09-29", three_month, "Tbill", None, None, None, None, 7.0, 10_000, 1, None)
    f = carry.funding_rate(conn, day.isoformat())
    assert f["bill_pct"] == pytest.approx((9.0 * 600 + 10.0 * 100) / 700)   # the 3-month bill is not 12-month
    assert f["rate_pct"] == pytest.approx(f["bill_pct"] + 0.05)
    assert f["as_of"] == "2026-09-29" and f["stale_days"] == 1 and f["n_bills"] == 3


@pytest.mark.db
def test_carry_on_a_real_day(bond_models):
    conn = bond_models
    funding = conn.execute("select * from models.bond_funding where method_version = '1.0.0'").fetchone()
    assert str(funding["obs_date"]) == "2026-08-31" and funding["stale_days"] == 3   # bills from the 08-28 trades
    rows = conn.execute("select * from models.bond_carry where method_version = '1.0.0'").fetchall()
    assert len(rows) > 40
    for r in rows:
        assert r["total_bp"] == pytest.approx(r["carry_bp"] + r["roll_bp"])
        assert r["carry_bp"] == pytest.approx((r["entry_yield"] - funding["rate_pct"]) * 100)
        assert r["per_duration_bp"] == pytest.approx(r["total_bp"] / r["duration"])


@pytest.mark.db
def test_step_coupon_bonds_are_never_priced(bond_models):
    from data_platform.collectors.pdmo import series
    rows = bond_models.execute("""select c.isin, r.series_label from models.bond_carry c
                                  join models.bond_reference r on r.isin = c.isin and r.method_version = '2.0.0'
                                  where c.method_version = '1.1.0'""").fetchall()
    assert rows and all(len(series.coupon_steps(r["series_label"])) <= 1 for r in rows)


@pytest.mark.db
def test_administered_quotes_are_never_priced(bond_models):
    wide = bond_models.execute("""select c.isin from models.bond_carry c
                                  join models.bond_quotes q on q.isin = c.isin and q.obs_date = c.obs_date
                                   and q.method_version = '2.0.0'
                                  where c.method_version = '1.1.0' and (q.bid_yield - q.offer_yield) * 100 > 50""").fetchall()
    assert wide == []


def test_convexity_matches_repricing():
    """price change / price is about -D dy + C dy^2 / 2: checked against a full repricing at +-100 bp."""
    from data_platform.models.bond_carry.compute import convexity, price_and_duration
    y, coupon, tau = 11.5, 10.0, 7.3
    p0, d = price_and_duration(y, coupon, tau)
    c = convexity(y, coupon, tau)
    for dy in (0.01, -0.01):
        exact = price_and_duration(y + dy * 100, coupon, tau)[0] / p0 - 1
        approx = -d * dy + 0.5 * c * dy * dy
        assert abs(exact - approx) < 2e-4               # third-order error only
        assert abs(exact - (-d * dy)) > abs(exact - approx)   # and better than duration alone
    assert c > 0


def test_the_clean_price_leaves_out_accrued_interest():
    from data_platform.models.bond_carry.compute import accrued_interest, clean_price, price_and_duration

    # A 10 % bond at a 10 % yield with 2.3 years left: the next coupon is 0.3 years away, so 0.2 of the 0.5-year
    # period has passed and 0.4 of the half-year coupon (5) has accrued, 2.0. The full price includes it; the clean
    # price is par.
    assert accrued_interest(10.0, 2.3) == pytest.approx(2.0)
    full = price_and_duration(10.0, 10.0, 2.3)[0]
    assert full > 101.0
    assert clean_price(10.0, 10.0, 2.3) == pytest.approx(100.0, abs=0.05)
    assert accrued_interest(10.0, 3.0) == pytest.approx(0.0)          # on a coupon date nothing has accrued
    assert clean_price(10.0, 10.0, 3.0) == pytest.approx(100.0)
    assert clean_price(12.0, 10.0, 2.3) < 100.0 < clean_price(8.0, 10.0, 2.3)

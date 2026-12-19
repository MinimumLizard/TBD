"""The history migration replays the old terminal's refill folders (MinimumLizard/CSE cse/refill.py, from
December 2026) with the old refill's rules: only sessions with no data, never past the folder's session, the official
ASPI close where a market summary gives it, and each index's change against the previous session.
Fixtures: the real 2026-10-02 session folder, plus synthetic chart responses (no network)."""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

import pytest

from data_platform.collectors.cse import collector as cse
from data_platform.collectors.cse import parse
from data_platform.collectors.cse.models import SLT
from data_platform.core import db
from data_platform.migration import cse as mig

FIX = Path(__file__).parent / "fixtures" / "cse" / "2026-10-02"
AT = dt.datetime(2026, 10, 2, 12, 0, tzinfo=dt.timezone.utc)
REFILL_AT = dt.datetime(2026, 10, 7, 12, 46, tzinfo=dt.timezone.utc)


def ms(day: str) -> int:
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(), SLT).timestamp() * 1000)


def bars(*days_prices) -> bytes:
    return json.dumps({"chartData": [{"t": ms(d), "p": p, "h": p + 1, "l": p - 1, "q": 1000.0}
                                     for d, p in days_prices]}).encode()


def points(*days_values) -> bytes:
    return json.dumps([{"d": ms(d), "v": v} for d, v in days_values]).encode()


def old_repo(tmp_path: Path, symbol: str) -> Path:
    """A miniature old terminal: the real 2026-10-02 session, then a refill run on 2026-10-07 for the sessions of
    5 and 6 October (its raw folder is named after 6 October, the newest session it refilled)."""
    repo = tmp_path / "CSE"
    shutil.copytree(FIX, repo / "data" / "raw" / "2026-10-02")
    d = repo / "data" / "raw" / "2026-10-06" / "refill"
    (d / "companyChartDataByStock").mkdir(parents=True)
    (d / "chartData").mkdir()
    shutil.copy(FIX / "allSecurityCode.json", d / "allSecurityCode.json")
    shutil.copy(FIX / "allSectors.json", d / "allSectors.json")
    # 2 Oct is stored by the daily run, 7 Oct is after the folder's session: neither may come from the refill
    (d / "companyChartDataByStock" / f"{symbol}.json").write_bytes(
        bars(("2026-10-02", 10.0), ("2026-10-05", 11.0), ("2026-10-06", 12.0), ("2026-10-07", 13.0)))
    (d / "chartData" / "1.json").write_bytes(
        points(("2026-10-02", 20000.0), ("2026-10-05", 20100.0), ("2026-10-06", 20200.0), ("2026-10-07", 20300.0)))
    (d / "chartData" / "223.json").write_bytes(
        points(("2026-10-02", 2691.33), ("2026-10-05", 2700.0), ("2026-10-06", 2710.0), ("2026-10-07", 2720.0)))
    (repo / "data").mkdir(exist_ok=True)
    (repo / "data" / "runs.csv").write_text(
        "run_at_utc,command,status,session,message\n"
        f"{AT:%Y-%m-%dT%H:%M:%SZ},fetch,ok,2026-10-02,fetched\n"
        f"{REFILL_AT:%Y-%m-%dT%H:%M:%SZ},refill,ok,2026-10-06,"
        '"refilled 2026-10-05, 2026-10-06: prices +1 (1 securities, history period 3) (6 API calls)"\n')
    return repo


def test_a_refill_only_folder_is_not_a_session_and_its_run_is_found(tmp_path):
    repo = old_repo(tmp_path, "AAA.N0000")
    raw = repo / "data" / "raw"
    assert mig.is_session_folder(raw / "2026-10-02")
    assert not mig.is_session_folder(raw / "2026-10-06")
    assert mig.refill_runs(repo) == {"2026-10-06": (REFILL_AT, 3)}


@pytest.mark.db
def test_the_refill_is_replayed_with_the_old_refill_rules(conn, store, tmp_path):
    symbol = parse.trade_summary((FIX / "tradeSummary.json").read_bytes(), dt.date(2026, 10, 2))[0]["symbol"]
    repo = old_repo(tmp_path, symbol)
    r = mig.Replay(conn, store, repo, "test")
    r.session(repo / "data" / "raw" / "2026-10-02", AT)

    # A market summary that carries 5 October's official ASPI close (as a later daily run's "previous session").
    body = (FIX / "dailyMarketSummery.json").read_bytes()
    market = parse.session_and_market(body)[1][0]
    fid, _ = db.record_fetch(conn, store, source_id="cse_api", method="POST", url=cse.API + "dailyMarketSummery",
                             params=None, http_status=200, body=body + b" ", content_type="application/json",
                             fetched_at=AT, origin="migration", note="test")
    cse.store(conn, "cse.market_daily", [dict(market, session_date=dt.date(2026, 10, 5), aspi=20111.5)],
              ["session_date", "source"], fid, AT)
    asi_0210 = conn.execute("select value from cse.indices_daily where index_code = 'ASI' "
                            "and session_date = '2026-10-02'").fetchone()["value"]

    r.refill(repo / "data" / "raw" / "2026-10-06" / "refill", REFILL_AT, 3)

    prices = conn.execute("select session_date, source, close, previous_close from cse.prices_daily "
                          "where symbol = %s order by session_date", (symbol,)).fetchall()
    assert [(str(p["session_date"]), p["source"], p["close"]) for p in prices] == [
        ("2026-10-02", "daily", prices[0]["close"]), ("2026-10-05", "backfill", 11.0), ("2026-10-06", "backfill", 12.0)]
    assert prices[1]["previous_close"] == 10.0          # the previous bar's close, as the old refill stored it

    asi = {str(x["session_date"]): x for x in conn.execute(
        "select session_date, source, value, change from cse.indices_daily where index_code = 'ASI'")}
    assert sorted(asi) == ["2026-10-02", "2026-10-05", "2026-10-06"]
    assert (asi["2026-10-05"]["source"], asi["2026-10-05"]["value"]) == ("daily", 20111.5)    # the official close
    assert asi["2026-10-05"]["change"] == pytest.approx(20111.5 - asi_0210)
    assert (asi["2026-10-06"]["source"], asi["2026-10-06"]["value"]) == ("backfill", 20200.0)
    assert asi["2026-10-06"]["change"] == pytest.approx(20200.0 - 20111.5)                   # against the official

    egy = [str(x["session_date"]) for x in conn.execute(
        "select session_date from cse.indices_daily where index_code = 'EGY' and source = 'backfill'")]
    assert sorted(egy) == ["2026-10-05", "2026-10-06"]

    # Replaying it again adds nothing.
    before = conn.execute("select count(*) n from cse.prices_daily").fetchone()["n"]
    r.refill(repo / "data" / "raw" / "2026-10-06" / "refill", REFILL_AT, 3)
    assert conn.execute("select count(*) n from cse.prices_daily").fetchone()["n"] == before

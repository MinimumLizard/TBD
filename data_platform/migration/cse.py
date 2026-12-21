"""Migrate the CSE history: replay the old terminal's raw API responses through the new parsers, then reconcile.

    python -m data_platform.migration.cse --old-repo <CSE clone> --chart-archive <archive>/cse_chart_2026-10-11 \\
        --report docs/migration/cse-reconciliation.json

The old repo kept every daily response under data/raw/<session>/, plus the one-year backfill. So, as for the
bonds, the old CSV tables are not copied: they are rebuilt by the new collectors' parse functions and stores, in
the order the old jobs ran, and then compared row by row with the CSVs at the pinned commit.

Then the chart history archived on 2026-10-11 is replayed exactly as the weekly history job would. It fills
the 2026-10-05 session the old daily job missed (audit F4) and nothing else.

Sessions the old daily job missed after October are filled by its own refill job (MinimumLizard/CSE
cse/refill.py, from December 2026), which keeps its untouched responses under data/raw/<through>/refill/. Those are
replayed too, with the old refill's rules, so the refilled rows are rebuilt from their raw source like the rest.

Every other old raw file (announcement and dealing caches, interim-report text, annual-report extracts) is
archived as-is, catalogued under source 'legacy_cse', for the models that read them in Phase 3.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from ..collectors.cse import parse
from ..collectors.cse.collector import API, GET_ENDPOINTS, store, store_indices, store_prices
from ..core import db, rawstore, settings as settings_mod

LEGACY = "legacy_cse"
ARCHIVE_SYNC = 500         # files sent to the database between two waits for its answers (archive_other)
# The old refill writes these indices' official closes (from the market summary) in place of their chart values.
OFFICIAL = {"ASI": "aspi", "S&P SL20": "spsl20"}


def _ts(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def run_times(repo: Path) -> dict[str, dt.datetime]:
    """When each old raw session folder was written: the old run log's successful fetch for that session."""
    times = {}
    for r in csv.DictReader((repo / "data" / "runs.csv").open()):
        if r["command"] == "fetch" and r["status"] == "ok":
            times.setdefault(r["session"], _ts(r["run_at_utc"]))
        if r["command"] == "backfill" and r["status"] == "ok":
            times.setdefault("backfill", _ts(r["run_at_utc"]))
    return times


def refill_runs(repo: Path) -> dict[str, tuple[dt.datetime, int | None]]:
    """When each old refill ran, keyed by the session its raw folder is named after, and the history period it
    asked for (in its run-log message)."""
    runs = {}
    for r in csv.DictReader((repo / "data" / "runs.csv").open()):
        if r["command"] == "refill" and r["status"] == "ok" and r["session"]:
            m = re.search(r"history period (\d+)", r["message"])
            runs.setdefault(r["session"], (_ts(r["run_at_utc"]), int(m.group(1)) if m else None))
    return runs


def is_session_folder(d: Path) -> bool:
    """A daily session folder. A folder named after a session with only a refill/ subfolder in it is not one."""
    return d.name[:4].isdigit() and (d / "dailyMarketSummery.json").exists()


class Replay:
    def __init__(self, conn, store_, repo: Path, commit: str):
        self.conn, self.store, self.repo, self.commit = conn, store_, repo, commit
        self.stats = Counter()

    def fetch(self, path: Path, endpoint: str, params: dict | None, at: dt.datetime) -> tuple[int, bytes]:
        body = path.read_bytes()
        method = "GET" if endpoint in GET_ENDPOINTS else "POST"
        fetch_id, _ = db.record_fetch(
            self.conn, self.store, source_id="cse_api", method=method, url=API + endpoint, params=params,
            http_status=200, body=body, content_type="application/json", fetched_at=at, origin="migration",
            note=f"MinimumLizard/CSE@{self.commit}:{path.relative_to(self.repo)} (fetched_at from old runs.csv)")
        self.stats["raw_files_replayed"] += 1
        return fetch_id, body

    def fetch_many(self, files: list[tuple[Path, str, dict | None]], at: dt.datetime) -> list[tuple[int, bytes]]:
        """fetch() for many files, catalogued in one round trip to the database (db.record_fetches)."""
        bodies = [path.read_bytes() for path, _, _ in files]
        ids = db.record_fetches(self.conn, self.store, [dict(
            source_id="cse_api", method="GET" if endpoint in GET_ENDPOINTS else "POST", url=API + endpoint,
            params=params, http_status=200, body=body, content_type="application/json", fetched_at=at,
            origin="migration",
            note=f"MinimumLizard/CSE@{self.commit}:{path.relative_to(self.repo)} (fetched_at from old runs.csv)")
            for (path, endpoint, params), body in zip(files, bodies)])
        self.stats["raw_files_replayed"] += len(files)
        return [(fid, body) for (fid, _), body in zip(ids, bodies)]

    def session(self, d: Path, at: dt.datetime) -> None:
        f_dms, b = self.fetch(d / "dailyMarketSummery.json", "dailyMarketSummery", None, at)
        session, market, tri = parse.session_and_market(b)
        assert session.isoformat() == d.name, f"{d.name}: dailyMarketSummery says {session}"
        f_secs, b_secs = self.fetch(d / "allSecurityCode.json", "allSecurityCode", None, at)
        securities = parse.security_list(b_secs, session)
        f_tr, b_tr = self.fetch(d / "tradeSummary.json", "tradeSummary", None, at)
        f_sec, b_sec = self.fetch(d / "allSectors.json", "allSectors", None, at)
        c = self.conn
        self.stats["security_list"] += store(c, "cse.security_list", securities, ["session_date", "symbol"], f_secs, at)
        self.stats["prices_daily"] += store_prices(c, parse.trade_summary(b_tr, session), f_tr, at)
        self.stats["indices_daily"] += store_indices(c, parse.sectors(b_sec, session), f_sec, at)
        self.stats["indices_daily"] += store_indices(c, tri, f_dms, at)
        self.stats["market_daily"] += store(c, "cse.market_daily", market, ["session_date", "source"], f_dms, at)
        for name in ("aspiData", "snpData", "marketSummery", "marketStatus"):
            if (d / f"{name}.json").exists():
                self.fetch(d / f"{name}.json", name, None, at)
        # ~290 company files a session: catalogued together and stored together (each row keeps its own file's id),
        # the same rows as one file at a time, in a few round trips to the database instead of two per file
        infos = sorted((d / "companyInfoSummery").glob("*.json"))
        got = self.fetch_many([(p, "companyInfoSummery", {"symbol": p.stem}) for p in infos], at)
        self.stats["company_info_daily"] += db.insert_facts(c, "cse.company_info_daily", [
            dict(parse.company_info(body, p.stem, session), fetch_id=fid, fetched_at=at)
            for p, (fid, body) in zip(infos, got)], key=["session_date", "symbol"], fetch_id_from_rows=True)[0]
        profiles = sorted((d / "companyProfile").glob("*.json"))
        got = self.fetch_many([(p, "companyProfile", {"symbol": p.stem}) for p in profiles], at)
        self.stats["company_profiles"] += db.insert_facts(c, "cse.company_profiles", [
            dict(parse.company_profile(body, p.stem), raw_sha256=rawstore.sha256_of(body), fetch_id=fid,
                 fetched_at=at)
            for p, (fid, body) in zip(profiles, got)], key=["symbol", "raw_sha256"], fetch_id_from_rows=True)[0]
        self.announcements(d, securities, at)
        c.commit()

    def announcements(self, d: Path, securities: list[dict], at: dt.datetime) -> None:
        by_name = parse.company_codes(securities)
        known = {r["announcement_id"] for r in self.conn.execute("select announcement_id from cse.announcements")}
        f_list, body = self.fetch(d / "approvedAnnouncement.json", "approvedAnnouncement", None, at)
        rows = []
        for a in parse.approved_announcements(body):
            aid = str(a.announcementId)
            if aid in known:
                continue
            detail, detail_fid, endpoint = None, None, None
            for ep in ("getAnnouncementById", "getGeneralAnnouncementById"):
                p = d / ep / f"{aid}.json"
                if p.exists():
                    detail_fid, raw = self.fetch(p, ep, {"announcementId": a.announcementId}, at)
                    detail, endpoint = parse.announcement_detail(raw, ep, aid), ep
                    break
            rows.append(dict(parse.announcement_row(a, detail, by_name), detail_endpoint=endpoint,
                             list_fetch_id=f_list, detail_fetch_id=detail_fid, fetched_at=at))
            known.add(aid)
        f_fin, body = self.fetch(d / "getFinancialAnnouncement.json", "getFinancialAnnouncement", None, at)
        for row in parse.financial_announcements(body, by_name):
            if row["announcement_id"] not in known:
                rows.append(dict(row, detail_endpoint=None, list_fetch_id=f_fin, detail_fetch_id=None, fetched_at=at))
        self.stats["announcements"] += db.insert_facts(self.conn, "cse.announcements", rows, key=["announcement_id"])[0]

    def backfill(self, d: Path, at: dt.datetime) -> None:
        """The old one-off backfill (2026-10-04): saved chart responses for every equity and index."""
        secs = {s["symbol"]: s for s in parse.security_list((d / "allSecurityCode.json").read_bytes(),
                                                             dt.date.fromisoformat(d.name))}
        for p in sorted((d / "companyChartDataByStock").glob("*.json")):
            fid, body = self.fetch(p, "companyChartDataByStock", {"stockId": secs[p.stem]["stock_id"], "period": 5}, at)
            self.stats["prices_backfill"] += store_prices(self.conn, parse.stock_chart(body, p.stem), fid, at)
        codes = dict(parse.sector_ids((d / "allSectors.json").read_bytes()))
        for p in sorted((d / "chartData").glob("*_p5.json")):
            sector_id = int(p.stem.split("_")[0])
            fid, body = self.fetch(p, "chartData", {"chartId": sector_id, "period": 5}, at)
            self.stats["indices_backfill"] += store_indices(self.conn, parse.index_chart(body, codes[sector_id]), fid, at)
        self.conn.commit()

    def refill(self, d: Path, at: dt.datetime, period: int | None) -> None:
        """One old refill (data/raw/<through>/refill/), with its rules (old cse/refill.py): prices for sessions up to
        <through> that have no price row at all, index values for sessions with no ASI row, the official ASPI and
        S&P SL20 closes where a market summary gives them, and market totals and TRI rows from the market summary it
        kept (when it kept one) for sessions that have none."""
        c = self.conn
        through = dt.date.fromisoformat(d.parent.name)
        daily = c.execute("select min(session_date) d from cse.prices_daily where source = 'daily'").fetchone()["d"]
        since = daily or through
        price_dates = {r["d"] for r in c.execute("select distinct session_date d from cse.prices_daily")}
        asi_dates = {r["d"] for r in c.execute("select session_date d from cse.indices_daily where index_code = 'ASI'")}

        if (d / "dailyMarketSummery.json").exists():
            f_dms, b = self.fetch(d / "dailyMarketSummery.json", "dailyMarketSummery", None, at)
            _, market, tri = parse.session_and_market(b)
            have_m = {r["d"] for r in c.execute("select session_date d from cse.market_daily")}
            have_i = {(r["d"], r["c"]) for r in c.execute("select session_date d, index_code c from cse.indices_daily")}
            self.stats["market_refill"] += store(
                c, "cse.market_daily", [m for m in market if since <= m["session_date"] <= through
                                        and m["session_date"] not in have_m], ["session_date", "source"], f_dms, at)
            refilled = lambda day: day not in price_dates or day not in asi_dates or day not in have_m
            self.stats["indices_refill"] += store_indices(
                c, [t for t in tri if since <= t["session_date"] <= through and refilled(t["session_date"])
                    and (t["session_date"], t["index_code"]) not in have_i], f_dms, at)

        if (d / "allSecurityCode.json").exists():
            secs = {s["symbol"]: s for s in parse.security_list((d / "allSecurityCode.json").read_bytes(), through)}
            for p in sorted((d / "companyChartDataByStock").glob("*.json")):
                fid, body = self.fetch(p, "companyChartDataByStock",
                                       {"stockId": secs[p.stem]["stock_id"], "period": period}, at)
                rows = [x for x in parse.stock_chart(body, p.stem)
                        if since <= x["session_date"] <= through and x["session_date"] not in price_dates]
                self.stats["prices_refill"] += store_prices(c, rows, fid, at)

        if (d / "allSectors.json").exists():
            codes = dict(parse.sector_ids((d / "allSectors.json").read_bytes()))
            charts = {}
            for p in sorted((d / "chartData").glob("*.json")):
                sector_id = int(p.stem)
                charts[codes[sector_id]] = self.fetch(p, "chartData", {"chartId": sector_id, "period": period}, at)
            calendar = sorted({x["session_date"] for x in parse.index_chart(charts["ASI"][1], "ASI")}) \
                if "ASI" in charts else []
            prev = {day: calendar[i - 1] for i, day in enumerate(calendar) if i}
            official = {r["session_date"]: r for r in c.execute(
                "select session_date, aspi, spsl20, fetch_id, fetched_at from cse.market_daily where source = 'daily'")}
            for code, (fid, body) in charts.items():
                series = {r["d"]: r["v"] for r in c.execute(
                    "select session_date d, value v from cse.indices_daily where index_code = %s", (code,))}
                new = [x for x in parse.index_chart(body, code)
                       if since <= x["session_date"] <= through and x["session_date"] not in asi_dates
                       and x["session_date"] not in series]
                for x in new:
                    m = official.get(x["session_date"]) if code in OFFICIAL else None
                    if m is not None and m[OFFICIAL[code]] is not None:
                        x.update(value=m[OFFICIAL[code]], source="daily", _fetch=(m["fetch_id"], m["fetched_at"]))
                series.update({x["session_date"]: x["value"] for x in new})
                for x in new:       # change against the previous session's value, stored or new (old _with_change)
                    p_day = prev.get(x["session_date"])
                    x["change"] = (x["value"] - series[p_day]) if p_day in series else None
                for x in new:
                    f_id, f_at = x.pop("_fetch", (fid, at))
                    self.stats["indices_refill"] += store_indices(c, [x], f_id, f_at)
        c.commit()

    def chart_archive(self, archive: Path) -> None:
        """Replay the 2026-10-11 chart archive as the weekly history job would: fills only missing sessions."""
        at = dt.datetime(2026, 10, 11, 10, 0, tzinfo=dt.timezone.utc)
        manifest = {(r["endpoint"], r["name"]): r for r in csv.DictReader((archive / "manifest.csv").open())}
        secs = {s["symbol"]: s for s in parse.security_list((archive / "allSecurityCode.json").read_bytes(), at.date())}
        before = self.stats["prices_backfill"]
        for p in sorted((archive / "companyChartDataByStock").glob("*.json")):
            m = manifest[("companyChartDataByStock", p.stem)]
            at_p = dt.datetime.fromisoformat(m["fetched_at_utc"])
            fid, _ = db.record_fetch(self.conn, self.store, source_id="cse_api", method="POST",
                                     url=API + "companyChartDataByStock", params=json.loads(m["params"]),
                                     http_status=200, body=p.read_bytes(), content_type="application/json",
                                     fetched_at=at_p, origin="re-download", note="chart archive 2026-10-11")
            self.stats["prices_backfill_2026_10_11"] += store_prices(self.conn, parse.stock_chart(p.read_bytes(), p.stem),
                                                                     fid, at_p)
        for p in sorted((archive / "chartData").glob("*.json")):
            m = manifest[("chartData", p.stem)]
            at_p = dt.datetime.fromisoformat(m["fetched_at_utc"])
            fid, _ = db.record_fetch(self.conn, self.store, source_id="cse_api", method="POST", url=API + "chartData",
                                     params=json.loads(m["params"]), http_status=200, body=p.read_bytes(),
                                     content_type="application/json", fetched_at=at_p, origin="re-download",
                                     note="chart archive 2026-10-11")
            code = p.stem.split("_", 1)[1]
            self.stats["indices_backfill_2026_10_11"] += store_indices(self.conn, parse.index_chart(p.read_bytes(), code),
                                                                       fid, at_p)
        assert self.stats["prices_backfill"] == before
        self.conn.commit()

    def archive_other(self) -> None:
        """Every other raw file in the old repo, archived untouched (inputs to Phase 3 models).

        Thousands of files whose catalogue ids are not needed, so they are sent as a pipeline, synchronised every
        ARCHIVE_SYNC files, rather than waiting for the database after each one."""
        session_dirs = {p for p in (self.repo / "data" / "raw").iterdir() if p.name[:4].isdigit()}
        others = [p for p in sorted((self.repo / "data" / "raw").rglob("*"))
                  if p.is_file() and not any(sd in p.parents for sd in session_dirs)]
        # session-folder files that the replay does not parse (e.g. Step 0 screen responses) are archived too, once:
        # what is already archived is read in one query, and each file archived here is added to it
        archived = {r["sha256"] for r in self.conn.execute("select sha256 from ops.raw_objects")}
        with self.conn.pipeline() as pipeline:
            n = 0
            for p in others:
                rel = p.relative_to(self.repo)
                _, sha = db.record_fetch(self.conn, self.store, source_id=LEGACY, method="GIT",
                                         url=f"git://github.com/MinimumLizard/CSE@{self.commit}/{rel}", params={},
                                         http_status=200, body=p.read_bytes(), content_type=None,
                                         fetched_at=dt.datetime.now(dt.timezone.utc), origin="migration",
                                         note="old repo raw file, archived as-is", want_id=False)
                archived.add(sha)
                self.stats["legacy_files_archived"] += 1
                n += 1
                if n % ARCHIVE_SYNC == 0:
                    pipeline.sync()
            for sd in sorted(session_dirs):
                for p in sorted(sd.rglob("*")):
                    if not p.is_file():
                        continue
                    body = p.read_bytes()
                    if rawstore.sha256_of(body) in archived:
                        continue
                    rel = p.relative_to(self.repo)
                    _, sha = db.record_fetch(self.conn, self.store, source_id=LEGACY, method="GIT",
                                             url=f"git://github.com/MinimumLizard/CSE@{self.commit}/{rel}", params={},
                                             http_status=200, body=body, content_type=None,
                                             fetched_at=dt.datetime.now(dt.timezone.utc), origin="migration",
                                             note="old repo raw file not replayed by the migration, archived as-is",
                                             want_id=False)
                    archived.add(sha)
                    self.stats["legacy_files_archived"] += 1
                    n += 1
                    if n % ARCHIVE_SYNC == 0:
                        pipeline.sync()
        self.conn.commit()


def load(conn, store_, repo: Path, chart_archive: Path | None) -> dict:
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True,
                            text=True).stdout.strip() or "unknown"
    times = run_times(repo)
    r = Replay(conn, store_, repo, commit)
    raw = repo / "data" / "raw"
    sessions = sorted(p for p in raw.iterdir() if is_session_folder(p))
    for i, d in enumerate(sessions):
        r.session(d, times[d.name])
        if i == 0:                      # the old backfill ran right after the first daily fetch
            r.backfill(d, times["backfill"])
    refills = refill_runs(repo)
    for d in sorted(p for p in raw.glob("*/refill") if p.is_dir()):
        if d.parent.name not in refills:
            raise ValueError(f"{d.relative_to(repo)}: no successful refill for {d.parent.name} in data/runs.csv")
        r.refill(d, *refills[d.parent.name])
    if chart_archive:
        r.chart_archive(chart_archive)
    r.archive_other()
    return dict(r.stats)


# --- reconciliation -------------------------------------------------------------------------------------------

def _num(v):
    """Numbers as the old CSV writer stored them: floats rounded to 8 decimals (old cse/storage.py fmt())."""
    if v in (None, ""):
        return None
    return round(float(v), 8)


def _txt(v):
    return None if v in (None, "") else str(v)


def reconcile(conn, repo: Path) -> dict:
    hist = repo / "data" / "history"
    report = {}

    def compare(name, old: dict, new: dict, expected_extra=lambda k: False, expected_missing=lambda k: False,
                expected_differ=lambda k: False) -> None:
        missing_all = [k for k in old if k not in new]
        missing = [k for k in missing_all if not expected_missing(k)]
        extra = [k for k in new if k not in old]
        unexpected = [k for k in extra if not expected_extra(k)]
        differ_all = [k for k in old if k in new and old[k] != new[k]]
        differ = [k for k in differ_all if not expected_differ(k)]
        report[name] = {"old": len(old), "new": len(new), "missing_in_new": len(missing),
                        "missing_not_replayable": sorted(list(map(str, k)) for k in missing_all if expected_missing(k)),
                        "differ_after_not_replayable": sorted(list(map(str, k)) for k in differ_all
                                                              if expected_differ(k)),
                        "extra_in_new": len(extra), "extra_expected": len(extra) - len(unexpected),
                        "extra_unexpected": len(unexpected), "values_differ": len(differ),
                        "examples": {"missing": [list(map(str, k)) for k in missing[:3]],
                                     "unexpected_extra": [list(map(str, k)) for k in unexpected[:3]],
                                     "differ": [[list(map(str, k)), list(map(str, old[k])), list(map(str, new[k]))]
                                                for k in differ[:3]]},
                        "ok": not missing and not unexpected and not differ}

    old_p = {}
    for r in csv.DictReader((hist / "prices.csv").open(newline="")):
        old_p[(r["date"], r["symbol"], r["source"])] = (
            _num(r["close"]), _num(r["previous_close"]), _num(r["high"]), _num(r["low"]), _num(r["volume"]),
            _num(r["turnover"]), _num(r["turnover_est"]))
    old_sessions = {k[0] for k in old_p}

    def is_gap_fill(k) -> bool:
        """Chart-history rows for a session the old CSVs do not have at all: a day the old daily job missed
        (2026-10-05, and any later one), restored from the chart archive. Expected, and reported."""
        return k[-1] == "backfill" and k[0] not in old_sessions
    new_p = {}
    for r in conn.execute("select * from cse.prices_daily"):
        vol = r["volume_regular"] if r["source"] == "daily" else r["volume_total"]
        new_p[(str(r["session_date"]), r["symbol"], r["source"])] = (
            _num(r["close"]), _num(r["previous_close"]), _num(r["high"]), _num(r["low"]), _num(vol),
            _num(r["turnover"]), _num(r["turnover_est"]))
    compare("prices", old_p, new_p, is_gap_fill)

    # A 'daily' row on a session that no raw response the old repo kept covers (no session folder, and no market
    # summary in any session or refill folder carries it) cannot be rebuilt from raw: the old refill took it from a
    # market summary it did not keep (2026-12-14, refilled on 2026-12-15, before refills kept theirs). Reported by
    # key; for ASPI and S&P SL20 the new database has that session's chart value instead.
    covered = {d.name for d in (repo / "data" / "raw").iterdir() if is_session_folder(d)}
    covered |= {str(r["d"]) for r in conn.execute("select session_date d from cse.market_daily")}

    def not_replayable(k) -> bool:
        return k[-1] == "daily" and k[0] not in covered

    old_i = {(r["date"], r["index"], r["source"]): (_num(r["value"]), _num(r["change"]))
             for r in csv.DictReader((hist / "indices.csv").open(newline=""))}
    new_i = {(str(r["session_date"]), r["index_code"], r["source"]): (_num(r["value"]), _num(r["change"]))
             for r in conn.execute("select * from cse.indices_daily")}

    def index_expected_extra(k) -> bool:
        return is_gap_fill(k) or (k[-1] == "backfill" and (k[0], k[1], "daily") in old_i
                                  and not_replayable((k[0], k[1], "daily")))
    # The session after such a row: same value, but its change was taken against the official close the old table
    # has and the new database cannot (it has the chart value there). Reported by key.
    old_days = {}
    for d, code, _ in old_i:
        old_days.setdefault(code, set()).add(d)

    def change_after_not_replayable(k) -> bool:
        before = [d for d in old_days.get(k[1], ()) if d < k[0]]
        return (bool(before) and old_i[k][0] == new_i[k][0]
                and not_replayable((max(before), k[1], "daily")) and (max(before), k[1], "daily") in old_i)
    compare("indices", old_i, new_i, index_expected_extra, not_replayable, change_after_not_replayable)

    cols = ["turnover", "volume", "trades", "foreign_buy", "foreign_sell", "listed", "traded", "market_cap", "aspi",
            "spsl20", "astri", "spsl20_tri", "per", "pbv", "dy"]
    old_m = {(r["date"], r["source"]): tuple(_num(r[c]) for c in cols) for r in csv.DictReader((hist / "market.csv").open(newline=""))}
    new_m = {(str(r["session_date"]), r["source"]): tuple(_num(r[c]) for c in cols)
             for r in conn.execute("select * from cse.market_daily")}
    compare("market", old_m, new_m, expected_missing=not_replayable)

    old_a = {(r["id"],): (r["date"], _txt(r["symbol"]), r["company"], r["title"], r["category"], _txt(r["url"]))
             for r in csv.DictReader((hist / "announcements.csv").open(newline=""))}
    new_a = {(r["announcement_id"],): (str(r["announced_date"]), _txt(r["symbol"]), r["company"], r["title"],
                                       r["category"], _txt(r["document_url"]))
             for r in conn.execute("select * from cse.announcements")}
    compare("announcements", old_a, new_a)

    gap = conn.execute("""select count(*) n from cse.prices_daily where session_date = '2026-10-05'""").fetchone()["n"]
    report["gap_2026_10_05_filled_rows"] = gap
    report["sessions_restored_from_chart"] = sorted({k[0] for k in new_p if is_gap_fill(k)})
    report["value_conflicts"] = conn.execute("select count(*) n from ops.value_conflicts").fetchone()["n"]
    report["ok"] = all(v.get("ok") for v in report.values() if isinstance(v, dict)) and report["value_conflicts"] == 0
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Migrate and reconcile the CSE history")
    ap.add_argument("--old-repo", type=Path, required=True)
    ap.add_argument("--chart-archive", type=Path)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args(argv)
    s = settings_mod.load()
    conn = db.connect(s.database_url)
    db.migrate(conn)
    loaded = load(conn, rawstore.from_settings(s), args.old_repo, args.chart_archive)
    rec = reconcile(conn, args.old_repo)
    report = {"loaded": loaded, "reconciliation": rec,
              "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(json.dumps(report, indent=2, default=str)[:4000])
    return 0 if rec["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

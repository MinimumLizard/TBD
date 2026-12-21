"""Layer 2 access: connections, the migration runner, and the one way facts are written.

Plain SQL through psycopg 3. No ORM: the SQL in db/migrations/ is the schema, and it reads like a spreadsheet's
column list. (For an R user: think DBI + raw SQL, not dbplyr.)
"""
from __future__ import annotations

import datetime as dt
import decimal
import hashlib
import json
from pathlib import Path
from typing import Iterable, Sequence

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .settings import REPO_ROOT

MIGRATIONS_DIR = REPO_ROOT / "db" / "migrations"


def connect(url: str) -> psycopg.Connection:
    if not url:
        raise RuntimeError("DATABASE_URL is not set (see .env.example)")
    return psycopg.connect(url, row_factory=dict_row, autocommit=False)


# --- migrations -----------------------------------------------------------------------------------------------

class MigrationChanged(RuntimeError):
    """An already-applied migration file was edited. Add a new numbered file instead."""


def migrate(conn: psycopg.Connection, directory: Path = MIGRATIONS_DIR) -> list[str]:
    """Apply every db/migrations/NNNN_*.sql not yet applied, in order, each in its own transaction.

    Safe to call from every job: a Postgres advisory lock makes concurrent callers wait their turn.
    """
    conn.execute("select pg_advisory_lock(727272)")
    conn.commit()   # the lock is held by the session; committing here lets each migration be its own transaction
    try:
        done = _migrate(conn, directory)
        conn.commit()
        return done
    except BaseException:
        conn.rollback()  # a failed migration's own transaction is already rolled back; discard anything else
        raise
    finally:
        conn.execute("select pg_advisory_unlock(727272)")
        conn.commit()


def _migrate(conn: psycopg.Connection, directory: Path) -> list[str]:
    with conn.transaction():
        conn.execute("create schema if not exists ops")
        conn.execute("""create table if not exists ops.schema_migrations (
                          version text primary key, sha256 text not null,
                          applied_at timestamptz not null default now())""")
    applied = {r["version"]: r["sha256"] for r in conn.execute("select version, sha256 from ops.schema_migrations")}
    conn.commit()   # end the read's implicit transaction, so each migration below is a real transaction of its own
    done = []
    for path in sorted(directory.glob("[0-9][0-9][0-9][0-9]_*.sql")):
        sql = path.read_text()
        digest = hashlib.sha256(sql.encode()).hexdigest()
        version = path.stem
        if version in applied:
            if applied[version] != digest:
                raise MigrationChanged(f"{path.name} was changed after it was applied; add a new migration instead")
            continue
        with conn.transaction():
            conn.execute(sql)
            conn.execute("insert into ops.schema_migrations (version, sha256) values (%s, %s)", (version, digest))
        done.append(version)
    return done


# --- writing facts -------------------------------------------------------------------------------------------

def _jsonable(value):
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return float(value)
    return value


def _same(a, b) -> bool:
    """Equality for stored-vs-incoming comparison (numbers compare as floats; dates as dates)."""
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float, decimal.Decimal)) and isinstance(b, (int, float, decimal.Decimal)):
        return float(a) == float(b)
    if isinstance(a, dt.datetime) and isinstance(b, dt.datetime):
        return a == b
    if isinstance(a, dt.date) and isinstance(b, str):
        return a.isoformat() == b
    return a == b


FACT_BATCH = 1000   # rows sent to the database per round trip (psycopg pipelines each batch)


def insert_facts(conn: psycopg.Connection, table: str, rows: Sequence[dict], key: Sequence[str],
                 compare_ignore: Iterable[str] = ("fetch_id", "fetched_at", "ingested_at", "list_fetch_id",
                                                  "detail_fetch_id"),
                 fetch_id: int | None = None, fetch_id_from_rows: bool = False) -> tuple[int, int]:
    """Append rows; never overwrite. Returns (rows added, conflicts recorded).

    fetch_id names the response a recorded conflict came from; with fetch_id_from_rows, each row's own fetch_id
    does (rows stored together from many responses).

    A row whose key already exists is not written. If its values differ from the stored ones, the difference
    is recorded in ops.value_conflicts so a person can decide; history itself is untouched.

    One round trip per batch of FACT_BATCH rows (a single row: one round trip, whether new or already stored),
    instead of one or two per row. Over a slow link (a GitHub runner to Supabase in Mumbai is about 0.2 s a round
    trip) that is the difference between hours and minutes for the history load.
    """
    if not rows:
        return 0, 0
    cols = list(rows[0].keys())
    ignore = set(compare_ignore)
    placeholders = ", ".join(["%s"] * len(cols))
    col_sql = ", ".join(cols)
    key_sql = ", ".join(key)
    # One statement per row: insert it, and in the same statement read what was stored under its key before this
    # statement (all of a statement's parts see the same snapshot), so a row that was already there comes back for
    # the comparison without a second round trip. Rows are sent as one pipeline per batch, in order, so a later row
    # sees an earlier row of the same batch exactly as it would one at a time.
    key_match = " and ".join(f"s.{k} = %s" for k in key)
    sql = (f"with ins as (insert into {table} ({col_sql}) values ({placeholders}) "
           f"on conflict ({key_sql}) do nothing returning 1) "
           f"select exists (select 1 from ins) as inserted__, s.* "
           f"from (select 1) as one left join {table} s on {key_match}")
    added = conflicts = 0
    for start in range(0, len(rows), FACT_BATCH):
        batch = rows[start:start + FACT_BATCH]
        params = [[row[c] for c in cols] + [row[k] for k in key] for row in batch]
        if len(batch) == 1:
            results = [conn.execute(sql, params[0]).fetchone()]
        else:
            results = []
            with conn.cursor() as cur:
                cur.executemany(sql, params, returning=True)
                for _ in batch:
                    results.append(cur.fetchone())
                    cur.nextset()
        records = []
        for row, res in zip(batch, results):
            if res["inserted__"]:
                added += 1
                continue
            stored = res
            # A blank incoming value is "not provided in this response", not a disagreement: e.g. the CSE repeats
            # the previous session but cannot give that session's change. Only a different, non-blank value is a
            # conflict.
            diff = {c: (stored.get(c), row[c]) for c in cols
                    if c not in ignore and row[c] is not None and not _same(stored.get(c), row[c])}
            if diff:
                records.append((table, Jsonb({k: _jsonable(row[k]) for k in key}),
                                Jsonb({c: _jsonable(v[0]) for c, v in diff.items()}),
                                Jsonb({c: _jsonable(v[1]) for c, v in diff.items()}),
                                row.get("fetch_id") if fetch_id_from_rows else fetch_id))
        if records:
            with conn.cursor() as cur:
                cur.executemany("insert into ops.value_conflicts (table_name, key, stored, incoming, fetch_id) "
                                "values (%s,%s,%s,%s,%s)", records)
            conflicts += len(records)
    return added, conflicts


# --- the raw archive catalogue ----------------------------------------------------------------------------------

def record_fetch(conn: psycopg.Connection, store, *, source_id: str, method: str, url: str, params: dict | None,
                 http_status: int, body: bytes, content_type: str | None, fetched_at: dt.datetime,
                 run_id: int | None = None, origin: str = "live", note: str | None = None,
                 ext: str | None = None, want_id: bool = True) -> tuple[int | None, str]:
    """Archive `body` (layer 1) and catalogue the request (ops.raw_fetches). Returns (fetch_id, sha256).

    want_id=False returns (None, sha256) without waiting for the database: inside `with conn.pipeline():` a caller
    that never uses the id (archiving many files) then sends one file after another without a round trip each.

    Called for every response BEFORE it is parsed: store first, parse second (architecture §2).
    Migration records (origin 'migration' / 're-download') are idempotent: replaying the same file again reuses
    its existing catalogue entry, so a repeated migration adds nothing anywhere.
    """
    cur, sha = _send_fetch(conn, store, source_id=source_id, method=method, url=url, params=params,
                           http_status=http_status, body=body, content_type=content_type, fetched_at=fetched_at,
                           run_id=run_id, origin=origin, note=note, ext=ext)
    if not want_id:
        return None, sha
    return cur.fetchone()["fetch_id"], sha


def record_fetches(conn: psycopg.Connection, store, requests: Sequence[dict]) -> list[tuple[int, str]]:
    """record_fetch for many files at once (each dict holds record_fetch's arguments), in one pipeline: one round
    trip to the database for the lot instead of one per file. Returns [(fetch_id, sha256)] in the same order."""
    sent = []
    with conn.pipeline():
        for req in requests:
            sent.append(_send_fetch(conn, store, **req))
    return [(cur.fetchone()["fetch_id"], sha) for cur, sha in sent]


def _send_fetch(conn, store, *, source_id, method, url, params, http_status, body, content_type, fetched_at,
                run_id=None, origin="live", note=None, ext=None):
    from .rawstore import sniff_ext

    ext = ext or sniff_ext(body, content_type)
    obj = store.put(body, ext)
    # One statement, so one round trip to the database per file: catalogue the object, reuse a replayed file's
    # existing entry, else record the request. (Over a slow link the history load is mostly these round trips.)
    # The object's row and the request's row are written by the same statement, so the request's reference to the
    # object is checked against it; a live fetch is always a new request.
    cur = conn.execute(
        """with obj as (
               insert into ops.raw_objects (sha256, bytes, content_type, ext, storage_key)
               values (%(sha)s, %(bytes)s, %(ctype)s, %(ext)s, %(key)s) on conflict (sha256) do nothing),
           replayed as (
               select fetch_id from ops.raw_fetches
                where %(replay)s and source_id = %(source)s and url = %(url)s and params = %(params)s
                  and sha256 = %(sha)s and origin = %(origin)s and note is not distinct from %(note)s::text
                limit 1),
           added as (
               insert into ops.raw_fetches (source_id, run_id, method, url, params, http_status, fetched_at, sha256,
                                            origin, note)
               select %(source)s::text, %(run)s::bigint, %(method)s::text, %(url)s::text, %(params)s::jsonb,
                      %(status)s::integer, %(at)s::timestamptz, %(sha)s::text, %(origin)s::text, %(note)s::text
                where not exists (select 1 from replayed)
               returning fetch_id)
           select fetch_id from replayed union all select fetch_id from added""",
        {"sha": obj.sha256, "bytes": obj.bytes, "ctype": content_type, "ext": obj.ext, "key": obj.key,
         "replay": origin != "live", "source": source_id, "url": url, "params": Jsonb(params or {}),
         "origin": origin, "note": note, "run": run_id, "method": method, "status": http_status,
         "at": fetched_at})
    return cur, obj.sha256


def raw_bytes(conn: psycopg.Connection, store, sha256: str) -> bytes:
    ext = conn.execute("select ext from ops.raw_objects where sha256 = %s", (sha256,)).fetchone()["ext"]
    return store.get(sha256, ext)


def to_json(obj) -> str:
    return json.dumps(obj, default=_jsonable, sort_keys=True)

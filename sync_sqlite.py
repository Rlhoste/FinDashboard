#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import sqlite3
from datetime import date, datetime
from pathlib import Path


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS instruments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL UNIQUE,
    company TEXT NOT NULL,
    yahoo_symbol TEXT NOT NULL,
    country TEXT,
    region TEXT,
    exchange TEXT,
    currency TEXT,
    sector TEXT,
    industry TEXT,
    quote_type TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_prices (
    instrument_id INTEGER NOT NULL,
    day TEXT NOT NULL,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    adj_close REAL,
    volume INTEGER,
    PRIMARY KEY (instrument_id, day),
    FOREIGN KEY (instrument_id) REFERENCES instruments(id)
);

CREATE INDEX IF NOT EXISTS idx_daily_prices_day ON daily_prices(day);

CREATE TABLE IF NOT EXISTS market_cap_snapshots (
    instrument_id INTEGER NOT NULL,
    as_of_date TEXT NOT NULL,
    market_cap INTEGER,
    market_cap_currency TEXT,
    PRIMARY KEY (instrument_id, as_of_date),
    FOREIGN KEY (instrument_id) REFERENCES instruments(id)
);

CREATE TABLE IF NOT EXISTS fetch_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    message TEXT
);

CREATE TABLE IF NOT EXISTS ticker_lists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    is_system INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ticker_list_members (
    list_id INTEGER NOT NULL,
    instrument_id INTEGER NOT NULL,
    PRIMARY KEY (list_id, instrument_id),
    FOREIGN KEY (list_id) REFERENCES ticker_lists(id) ON DELETE CASCADE,
    FOREIGN KEY (instrument_id) REFERENCES instruments(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_ticker_list_members_instrument ON ticker_list_members(instrument_id);
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sync CSV market data into SQLite.")
    parser.add_argument("--db", default="market_data.db", help="SQLite database path")
    parser.add_argument(
        "--prices",
        default="data/all_instruments_daily_history.csv",
        help="Combined prices CSV path",
    )
    parser.add_argument(
        "--metadata",
        default="data/instrument_metadata.csv",
        help="Instrument metadata CSV path",
    )
    return parser.parse_args()


def parse_float(raw: str) -> float | None:
    if raw in (None, ""):
        return None
    value = float(raw)
    if value != value or value in (float("inf"), float("-inf")):
        return None
    return value


def parse_int(raw: str) -> int | None:
    if raw in (None, ""):
        return None
    return int(raw)


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


def start_fetch_run(conn: sqlite3.Connection) -> int:
    started_at = datetime.utcnow().isoformat(timespec="seconds")
    cursor = conn.execute(
        "INSERT INTO fetch_runs (started_at, status, message) VALUES (?, ?, ?)",
        (started_at, "running", "sqlite sync from CSV"),
    )
    return int(cursor.lastrowid)


def finish_fetch_run(conn: sqlite3.Connection, run_id: int, status: str, message: str) -> None:
    finished_at = datetime.utcnow().isoformat(timespec="seconds")
    conn.execute(
        "UPDATE fetch_runs SET finished_at = ?, status = ?, message = ? WHERE id = ?",
        (finished_at, status, message, run_id),
    )


def upsert_instruments(conn: sqlite3.Connection, metadata_path: Path) -> dict[str, int]:
    now = datetime.utcnow().isoformat(timespec="seconds")

    with metadata_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            conn.execute(
                """
                INSERT INTO instruments (
                    ticker, company, yahoo_symbol, country, region, exchange, currency,
                    sector, industry, quote_type, is_active, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT(ticker) DO UPDATE SET
                    company = excluded.company,
                    yahoo_symbol = excluded.yahoo_symbol,
                    country = excluded.country,
                    region = excluded.region,
                    exchange = excluded.exchange,
                    currency = excluded.currency,
                    sector = excluded.sector,
                    industry = excluded.industry,
                    quote_type = excluded.quote_type,
                    is_active = 1,
                    updated_at = excluded.updated_at
                """,
                (
                    row["input_symbol"],
                    row["company"],
                    row["yahoo_symbol"],
                    row.get("country") or None,
                    row.get("region") or None,
                    row.get("exchange") or None,
                    row.get("currency") or None,
                    row.get("sector") or None,
                    row.get("industry") or None,
                    row.get("quote_type") or None,
                    now,
                    now,
                ),
            )

    rows = conn.execute("SELECT id, ticker FROM instruments").fetchall()
    return {row[1]: row[0] for row in rows}


def upsert_market_caps(conn: sqlite3.Connection, metadata_path: Path, instrument_ids: dict[str, int]) -> int:
    as_of_date = date.today().isoformat()
    count = 0

    with metadata_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            instrument_id = instrument_ids.get(row["input_symbol"])
            if instrument_id is None:
                continue
            conn.execute(
                """
                INSERT INTO market_cap_snapshots (instrument_id, as_of_date, market_cap, market_cap_currency)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(instrument_id, as_of_date) DO UPDATE SET
                    market_cap = excluded.market_cap,
                    market_cap_currency = excluded.market_cap_currency
                """,
                (
                    instrument_id,
                    as_of_date,
                    parse_int(row.get("market_cap")),
                    row.get("currency") or None,
                ),
            )
            count += 1

    return count


def upsert_prices(conn: sqlite3.Connection, prices_path: Path, instrument_ids: dict[str, int]) -> int:
    count = 0

    with prices_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            instrument_id = instrument_ids.get(row["input_symbol"])
            if instrument_id is None:
                continue
            conn.execute(
                """
                INSERT INTO daily_prices (instrument_id, day, open, high, low, close, adj_close, volume)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(instrument_id, day) DO UPDATE SET
                    open = excluded.open,
                    high = excluded.high,
                    low = excluded.low,
                    close = excluded.close,
                    adj_close = excluded.adj_close,
                    volume = excluded.volume
                """,
                (
                    instrument_id,
                    row["date"],
                    parse_float(row.get("open")),
                    parse_float(row.get("high")),
                    parse_float(row.get("low")),
                    parse_float(row.get("close")),
                    parse_float(row.get("adj_close")),
                    parse_int(row.get("volume")),
                ),
            )
            count += 1

    return count


def main() -> int:
    args = parse_args()
    db_path = Path(args.db)
    prices_path = Path(args.prices)
    metadata_path = Path(args.metadata)

    if not prices_path.exists():
        raise SystemExit(f"Prices file not found: {prices_path}")
    if not metadata_path.exists():
        raise SystemExit(f"Metadata file not found: {metadata_path}")

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")

    run_id = None
    try:
        create_schema(conn)
        run_id = start_fetch_run(conn)

        with conn:
            instrument_ids = upsert_instruments(conn, metadata_path)
            market_cap_rows = upsert_market_caps(conn, metadata_path, instrument_ids)
            price_rows = upsert_prices(conn, prices_path, instrument_ids)
            finish_fetch_run(
                conn,
                run_id,
                "success",
                f"synced {len(instrument_ids)} instruments, {market_cap_rows} market cap rows, {price_rows} price rows",
            )

        print(f"SQLite database synced to {db_path}")
        print(f"Instruments: {len(instrument_ids)}")
        print(f"Market cap rows processed: {market_cap_rows}")
        print(f"Price rows processed: {price_rows}")
        return 0
    except Exception as exc:  # noqa: BLE001
        with conn:
            if run_id is not None:
                finish_fetch_run(conn, run_id, "failed", str(exc))
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())

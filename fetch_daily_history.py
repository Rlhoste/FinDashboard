#!/usr/bin/env python3
from __future__ import annotations

import argparse
import calendar
import csv
import io
import math
import sqlite3
import sys
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

try:
    import yfinance as yf
except ImportError as exc:
    raise SystemExit(
        "Missing dependency: yfinance. Install it with: pip install yfinance"
    ) from exc

from sync_sqlite import create_schema, finish_fetch_run, start_fetch_run


@dataclass(frozen=True)
class Instrument:
    input_symbol: str
    company: str
    yahoo_symbol: str


INSTRUMENTS = [
    Instrument("ALO", "ALSTOM SA", "ALO.PA"),
    Instrument("AKE", "ARKEMA SA", "AKE.PA"),
    Instrument("BESI", "BE SEMICONDUCTOR INDUSTRIES", "BESI.AS"),
    Instrument("EN", "BOUYGUES SA", "EN.PA"),
    Instrument("BVI", "BUREAU VERITAS SA", "BVI.PA"),
    Instrument("CAN", "CANAL+ SA", "CAN.L"),
    Instrument("ALCJ", "CROSSJECT SA", "ALCJ.PA"),
    Instrument("DSY", "DASSAULT SYSTEMES SE", "DSY.PA"),
    Instrument("ENEL", "ENEL SPA", "ENEL.MI"),
    Instrument("ERF", "EUROFINS SCIENTIFIC SE", "ERF.PA"),
    Instrument("IBE", "IBERDROLA SA.", "IBE.MC"),
    Instrument("ENX", "EURONEXT NV", "ENX.PA"),
    Instrument("ESTX50", "EURO STOXX 50 INDEX", "^STOXX50E"),
    Instrument("GTT", "GAZTRANSPORT ET TECHNIGAZ SA", "GTT.PA"),
    Instrument("NG.", "NATIONAL GRID PLC", "NG.L"),
    Instrument("HAVAS", "HAVAS NV", "HAVAS.AS"),
    Instrument("LAGA", "LAGARDERE SA", "MMB.PA"),
    Instrument("LHH", "LOUIS HACHETTE GROUP", "LHH.AS"),
    Instrument("CAC40", "CAC 40 INDEX", "^FCHI"),
    Instrument("MIB", "FTSE MIB INDEX", "FTSEMIB.MI"),
    Instrument("NASDAQ", "NASDAQ COMPOSITE INDEX", "^IXIC"),
    Instrument("NOKIA", "NOKIA OYJ", "NOKIA.HE"),
    Instrument("RWE", "RWE AG", "RWE.DE"),
    Instrument("EOAN", "E.ON SE", "EOAN.DE"),
    Instrument("ENGI", "ENGIE", "ENGI.PA"),
    Instrument("TRN", "TERNA-RETE ELETTRICA NAZIONA", "TRN.MI"),
    Instrument("REDE3", "REDE ENERGIA SA", "REDE3.SA"),
    Instrument("RDEIY", "RED ELECTRICA COR-UNSPON ADR", "RDEIY"),
    Instrument("TTE", "TOTALENERGIES SE", "TTE"),
    Instrument("SIE", "SIEMENS AG-REG", "SIE.DE"),
    Instrument("SU", "SCHNEIDER ELECTRIC SE", "SU.PA"),
    Instrument("ABB", "ABB LTD", "ABBN.SW"),
    Instrument("HON", "HONEYWELL INTERNATIONAL INC", "HON"),
    Instrument("GE", "GENERAL ELECTRIC", "GE"),
    Instrument("EMR", "EMERSON ELECTRIC CO", "EMR"),
    Instrument("SAN1", "SANOFI", "SAN.PA"),
    Instrument("ROP", "ROCHE HOLDING AG", "ROG.SW"),
    Instrument("NVS", "NOVARTIS AG-SPONSORED ADR", "NVS"),
    Instrument("PFE", "PFIZER INC", "PFE"),
    Instrument("JNJ", "JOHNSON & JOHNSON", "JNJ"),
    Instrument("MRK", "MERCK & CO INC", "MRK"),
    Instrument("VIE", "VEOLIA ENVIRONNEMENT", "VIE.PA"),
    Instrument("AWK", "AMERICAN WATER WORKS CO INC", "AWK"),
    Instrument("XYL", "XYLEM INC", "XYL"),
    Instrument("CSCO", "CISCO SYSTEMS INC", "CSCO"),
    Instrument("MT", "ARCELORMITTAL", "MT"),
    Instrument("LR", "LEGRAND SA", "LR.PA"),
    Instrument("NEX", "NEXANS SA", "NEX.PA"),
    Instrument("ORA", "ORANGE SA", "ORA.PA"),
    Instrument("RI", "PERNOD RICARD SA", "RI.PA"),
    Instrument("PRY", "PRYSMIAN SPA", "PRY.MI"),
    Instrument("PUB", "PUBLICIS GROUPE SA", "PUB.PA"),
    Instrument("RXL", "REXEL SA", "RXL.PA"),
    Instrument("SGO", "COMPAGNIE DE SAINT-GOBAIN", "SGO.PA"),
    Instrument("ACO4", "ATLAS COPCO AB-A SHS", "ATCO-A.ST"),
    Instrument("SPX", "SPIRAX GROUP PLC", "SPX.L"),
    Instrument("IMI", "IMI PLC", "IMI.L"),
    Instrument("AA9", "ALFA LAVAL AB", "ALFA.ST"),
    Instrument("SKFA", "SKF AB-A SHS", "SKF-A.ST"),
    Instrument("KEYS", "KEYSIGHT TECHNOLOGIES IN", "KEYS"),
    Instrument("ASML", "ASML HOLDING NV-NY REG SHS", "ASML"),
    Instrument("IFX", "INFINEON TECHNOLOGIES AG", "IFX.DE"),
    Instrument("STMPA", "STMICROELECTRONICS NV", "STMPA.PA"),
    Instrument("HO", "THALES SA", "HO.PA"),
    Instrument("TXN", "TEXAS INSTRUMENTS INC", "TXN"),
    Instrument("UBI", "UBISOFT ENTERTAINMENT SA", "UBI.PA"),
    Instrument("ADI", "ANALOG DEVICES INC", "ADI"),
    Instrument("VIV", "VIVENDI SE", "VIV.PA"),
    Instrument("WORLD", "ISHARES CORE MSCI WORLD UCITS ETF", "SWDA.L"),
    Instrument("NXPI", "NXP SEMICONDUCTORS NV", "NXPI"),
    Instrument("PNR", "PENTAIR PLC", "PNR"),
    Instrument("BMI", "BADGER METER INC", "BMI"),
    Instrument("FRE", "FRESENIUS SE & CO KGAA", "FRE.DE"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sync daily historical prices into SQLite and optionally export CSVs."
    )
    parser.add_argument(
        "--db",
        default="market_data.db",
        help="SQLite database path. Default: market_data.db",
    )
    parser.add_argument(
        "--start",
        default="1900-01-01",
        help="Backfill start date in YYYY-MM-DD format for instruments not yet in the database.",
    )
    parser.add_argument(
        "--end",
        default=None,
        help="Optional end date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--outdir",
        default="data",
        help="Directory for optional CSV exports. Default: data",
    )
    parser.add_argument(
        "--combined-file",
        default="all_instruments_daily_history.csv",
        help="Combined CSV file name for optional export.",
    )
    parser.add_argument(
        "--metadata-file",
        default="instrument_metadata.csv",
        help="Metadata CSV file name for optional export.",
    )
    parser.add_argument(
        "--export-csvs",
        action="store_true",
        help="Export combined, metadata, and per-instrument CSV files after syncing SQLite.",
    )
    return parser.parse_args()


def parse_float(raw) -> float | None:
    if raw in (None, ""):
        return None
    value = float(raw)
    if math.isnan(value) or math.isinf(value):
        return None
    return value


def to_timestamp(current: date) -> int:
    return calendar.timegm(datetime(current.year, current.month, current.day).utctimetuple())


def normalize_history(frame):
    if frame.empty:
        return []

    records = []
    for _, row in frame.reset_index().iterrows():
        current = row.to_dict()
        dt = current.get("Date") or current.get("Datetime")
        records.append(
            {
                "date": dt.strftime("%Y-%m-%d"),
                "open": parse_float(current.get("Open")),
                "high": parse_float(current.get("High")),
                "low": parse_float(current.get("Low")),
                "close": parse_float(current.get("Close")),
                "adj_close": parse_float(current.get("Adj Close")),
                "volume": int(current.get("Volume", 0) or 0),
            }
        )
    return records


def fetch_metadata(ticker: yf.Ticker) -> dict:
    currency = None
    market_cap = None
    country = None
    region = None
    exchange = None
    sector = None
    industry = None
    quote_type = None
    info = {}

    fast_info = getattr(ticker, "fast_info", None)
    if fast_info:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            try:
                currency = fast_info.get("currency") or currency
            except Exception:  # noqa: BLE001
                pass
            try:
                market_cap = fast_info.get("market_cap") or market_cap
            except Exception:  # noqa: BLE001
                pass

    if any(
        value is None
        for value in [market_cap, currency, country, region, exchange, sector, industry, quote_type]
    ):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            try:
                info = ticker.info
            except Exception:  # noqa: BLE001
                info = {}
        currency = info.get("currency") or currency
        market_cap = info.get("marketCap") or market_cap
        country = info.get("country") or country
        region = info.get("region") or region
        exchange = info.get("exchange") or info.get("fullExchangeName") or exchange
        sector = info.get("sectorDisp") or info.get("sector") or sector
        industry = info.get("industryDisp") or info.get("industry") or industry
        quote_type = info.get("quoteType") or quote_type

    return {
        "country": country or "",
        "region": region or "",
        "exchange": exchange or "",
        "currency": currency or "",
        "sector": sector or "",
        "industry": industry or "",
        "quote_type": quote_type or "",
        "market_cap": int(market_cap) if market_cap else None,
    }


def upsert_instrument(conn: sqlite3.Connection, instrument: Instrument, metadata: dict) -> int:
    now = datetime.utcnow().isoformat(timespec="seconds")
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
            instrument.input_symbol,
            instrument.company,
            instrument.yahoo_symbol,
            metadata["country"] or None,
            metadata["region"] or None,
            metadata["exchange"] or None,
            metadata["currency"] or None,
            metadata["sector"] or None,
            metadata["industry"] or None,
            metadata["quote_type"] or None,
            now,
            now,
        ),
    )
    row = conn.execute(
        "SELECT id FROM instruments WHERE ticker = ?", (instrument.input_symbol,)
    ).fetchone()
    return int(row[0])


def insert_market_cap_snapshot(
    conn: sqlite3.Connection, instrument_id: int, currency: str, market_cap: int | None
) -> None:
    conn.execute(
        """
        INSERT INTO market_cap_snapshots (instrument_id, as_of_date, market_cap, market_cap_currency)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(instrument_id, as_of_date) DO UPDATE SET
            market_cap = excluded.market_cap,
            market_cap_currency = excluded.market_cap_currency
        """,
        (instrument_id, date.today().isoformat(), market_cap, currency or None),
    )


def max_existing_day(conn: sqlite3.Connection, instrument_id: int) -> str | None:
    row = conn.execute(
        "SELECT MAX(day) FROM daily_prices WHERE instrument_id = ?", (instrument_id,)
    ).fetchone()
    return row[0] if row and row[0] else None


def ensure_default_list(conn: sqlite3.Connection, list_name: str = "All-resilience") -> None:
    row = conn.execute("SELECT id FROM ticker_lists WHERE name = ?", (list_name,)).fetchone()
    if row is not None:
        return

    now = datetime.utcnow().isoformat(timespec="seconds")
    cursor = conn.execute(
        """
        INSERT INTO ticker_lists (name, description, is_system, created_at, updated_at)
        VALUES (?, ?, 1, ?, ?)
        """,
        (
            list_name,
            "Initial resilience universe snapshot",
            now,
            now,
        ),
    )
    list_id = int(cursor.lastrowid)
    instrument_rows = conn.execute("SELECT id FROM instruments ORDER BY ticker").fetchall()
    conn.executemany(
        "INSERT INTO ticker_list_members (list_id, instrument_id) VALUES (?, ?)",
        [(list_id, int(instrument_id)) for (instrument_id,) in instrument_rows],
    )


def fetch_history(
    ticker: yf.Ticker, start: str, end: str | None
) -> list[dict]:
    today = date.today().isoformat()
    effective_end = end or today
    if start > effective_end:
        return []
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        history = ticker.history(start=start, end=end, interval="1d", auto_adjust=False)
    return normalize_history(history)


def insert_prices(conn: sqlite3.Connection, instrument_id: int, rows: list[dict]) -> int:
    inserted = 0
    for row in rows:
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
                row["open"],
                row["high"],
                row["low"],
                row["close"],
                row["adj_close"],
                row["volume"],
            ),
        )
        inserted += 1
    return inserted


def export_metadata_csv(conn: sqlite3.Connection, path: Path) -> None:
    fieldnames = [
        "input_symbol",
        "company",
        "yahoo_symbol",
        "country",
        "region",
        "exchange",
        "currency",
        "sector",
        "industry",
        "quote_type",
        "market_cap",
    ]
    rows = conn.execute(
        """
        SELECT i.ticker, i.company, i.yahoo_symbol, i.country, i.region, i.exchange, i.currency,
               i.sector, i.industry, i.quote_type,
               m.market_cap
        FROM instruments i
        LEFT JOIN market_cap_snapshots m
          ON m.instrument_id = i.id
         AND m.as_of_date = (
             SELECT MAX(as_of_date) FROM market_cap_snapshots latest WHERE latest.instrument_id = i.id
         )
        ORDER BY i.ticker
        """
    ).fetchall()
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "input_symbol": row[0],
                    "company": row[1],
                    "yahoo_symbol": row[2],
                    "country": row[3] or "",
                    "region": row[4] or "",
                    "exchange": row[5] or "",
                    "currency": row[6] or "",
                    "sector": row[7] or "",
                    "industry": row[8] or "",
                    "quote_type": row[9] or "",
                    "market_cap": row[10] or "",
                }
            )


def export_price_csvs(conn: sqlite3.Connection, outdir: Path, combined_file: str) -> None:
    combined_path = outdir / combined_file
    fieldnames = [
        "input_symbol",
        "company",
        "yahoo_symbol",
        "date",
        "open",
        "high",
        "low",
        "close",
        "adj_close",
        "volume",
    ]
    rows = conn.execute(
        """
        SELECT i.ticker, i.company, i.yahoo_symbol, p.day, p.open, p.high, p.low, p.close, p.adj_close, p.volume
        FROM daily_prices p
        JOIN instruments i ON i.id = p.instrument_id
        ORDER BY i.ticker, p.day
        """
    ).fetchall()

    with combined_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "input_symbol": row[0],
                    "company": row[1],
                    "yahoo_symbol": row[2],
                    "date": row[3],
                    "open": row[4],
                    "high": row[5],
                    "low": row[6],
                    "close": row[7],
                    "adj_close": row[8],
                    "volume": row[9],
                }
            )

    by_ticker: dict[str, list[dict]] = {}
    for row in rows:
        by_ticker.setdefault(row[0], []).append(
            {
                "input_symbol": row[0],
                "company": row[1],
                "yahoo_symbol": row[2],
                "date": row[3],
                "open": row[4],
                "high": row[5],
                "low": row[6],
                "close": row[7],
                "adj_close": row[8],
                "volume": row[9],
            }
        )

    for ticker, ticker_rows in by_ticker.items():
        with (outdir / f"{ticker}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(ticker_rows)


def main() -> int:
    args = parse_args()
    db_path = Path(args.db)
    outdir = Path(args.outdir)
    end = args.end

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")

    run_id = None
    failures: list[str] = []
    total_rows = 0

    try:
        create_schema(conn)
        run_id = start_fetch_run(conn)

        with conn:
            for instrument in INSTRUMENTS:
                ticker = yf.Ticker(instrument.yahoo_symbol)
                metadata = fetch_metadata(ticker)
                instrument_id = upsert_instrument(conn, instrument, metadata)
                insert_market_cap_snapshot(
                    conn,
                    instrument_id,
                    metadata["currency"],
                    metadata["market_cap"],
                )

                latest_day = max_existing_day(conn, instrument_id)
                fetch_start = args.start
                if latest_day is not None:
                    fetch_start = latest_day

                try:
                    rows = fetch_history(ticker, fetch_start, end)
                except Exception as exc:  # noqa: BLE001
                    failures.append(f"{instrument.input_symbol} ({instrument.yahoo_symbol}): {exc}")
                    continue

                if latest_day is not None:
                    rows = [row for row in rows if row["date"] > latest_day]

                if not rows:
                    print(f"No new rows for {instrument.input_symbol}")
                    continue

                inserted = insert_prices(conn, instrument_id, rows)
                total_rows += inserted
                print(
                    f"Inserted {inserted:>6} rows for {instrument.input_symbol} "
                    f"from {rows[0]['date']} to {rows[-1]['date']}"
                )

            ensure_default_list(conn)

            finish_fetch_run(
                conn,
                run_id,
                "success" if not failures else "partial_success",
                f"synced {total_rows} price rows across {len(INSTRUMENTS)} instruments",
            )

        if args.export_csvs:
            outdir.mkdir(parents=True, exist_ok=True)
            export_price_csvs(conn, outdir, args.combined_file)
            export_metadata_csv(conn, outdir / args.metadata_file)
            print(f"Exported CSVs to {outdir}")

        if failures:
            print("\nSome instruments could not be fetched:", file=sys.stderr)
            for failure in failures:
                print(f"- {failure}", file=sys.stderr)

        print(f"SQLite database synced to {db_path}")
        print(f"Price rows processed this run: {total_rows}")
        return 0 if not failures else 1
    except Exception as exc:  # noqa: BLE001
        with conn:
            if run_id is not None:
                finish_fetch_run(conn, run_id, "failed", str(exc))
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, Response

from build_financial_dashboard import generate_dashboard_html
from sync_sqlite import create_schema


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve the live dashboard with list editing.")
    parser.add_argument("--db", default="market_data.db", help="SQLite database path")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind")
    parser.add_argument("--port", type=int, default=5000, help="Port to bind")
    parser.add_argument("--column", default="close", help="Price column to visualize")
    parser.add_argument("--min-valid-ratio", type=float, default=0.6, help="Coverage threshold")
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable Flask debug mode with automatic reload on Python file changes.",
    )
    return parser.parse_args()


def fetch_saved_list(conn: sqlite3.Connection, name: str) -> dict | None:
    row = conn.execute(
        "SELECT id, name, is_system FROM ticker_lists WHERE name = ?",
        (name,),
    ).fetchone()
    if row is None:
        return None

    members = conn.execute(
        """
        SELECT i.ticker
        FROM ticker_list_members m
        JOIN instruments i ON i.id = m.instrument_id
        WHERE m.list_id = ?
        ORDER BY i.ticker
        """,
        (row[0],),
    ).fetchall()
    return {"name": row[1], "members": [ticker for (ticker,) in members], "is_system": bool(row[2])}


def create_app(db_path: Path, column: str, min_valid_ratio: float) -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index() -> Response:
        html = generate_dashboard_html(db_path, column, min_valid_ratio)
        return Response(html, mimetype="text/html")

    @app.post("/api/lists")
    def create_list() -> Response:
        payload = request.get_json(silent=True) or {}
        name = str(payload.get("name", "")).strip()
        members = payload.get("members") or []

        if not name:
            return jsonify({"error": "List name is required"}), 400
        if not isinstance(members, list) or not members:
            return jsonify({"error": "At least one ticker is required"}), 400

        unique_members = sorted({str(member).strip() for member in members if str(member).strip()})
        if not unique_members:
            return jsonify({"error": "At least one valid ticker is required"}), 400

        conn = sqlite3.connect(db_path)
        try:
            create_schema(conn)
            now = datetime.utcnow().isoformat(timespec="seconds")

            existing = conn.execute(
                "SELECT id, is_system FROM ticker_lists WHERE name = ?",
                (name,),
            ).fetchone()

            instrument_rows = conn.execute(
                f"SELECT id, ticker FROM instruments WHERE ticker IN ({','.join('?' for _ in unique_members)})",
                unique_members,
            ).fetchall()
            instrument_map = {ticker: instrument_id for instrument_id, ticker in instrument_rows}
            missing = [ticker for ticker in unique_members if ticker not in instrument_map]
            if missing:
                return jsonify({"error": f"Unknown tickers: {', '.join(missing)}"}), 400

            with conn:
                if existing is None:
                    cursor = conn.execute(
                        """
                        INSERT INTO ticker_lists (name, description, is_system, created_at, updated_at)
                        VALUES (?, ?, 0, ?, ?)
                        """,
                        (name, "Created from dashboard", now, now),
                    )
                    list_id = int(cursor.lastrowid)
                else:
                    list_id = int(existing[0])
                    if int(existing[1]):
                        return jsonify({"error": "System lists cannot be overwritten"}), 409
                    conn.execute(
                        "UPDATE ticker_lists SET updated_at = ? WHERE id = ?",
                        (now, list_id),
                    )
                    conn.execute("DELETE FROM ticker_list_members WHERE list_id = ?", (list_id,))

                conn.executemany(
                    "INSERT INTO ticker_list_members (list_id, instrument_id) VALUES (?, ?)",
                    [(list_id, instrument_map[ticker]) for ticker in unique_members],
                )

            saved = fetch_saved_list(conn, name)
            return jsonify(saved), 200
        finally:
            conn.close()

    @app.delete("/api/lists/<name>")
    def delete_list(name: str) -> Response:
        conn = sqlite3.connect(db_path)
        try:
            create_schema(conn)
            row = conn.execute(
                "SELECT id, is_system FROM ticker_lists WHERE name = ?",
                (name,),
            ).fetchone()
            if row is None:
                return jsonify({"error": "List not found"}), 404
            if int(row[1]):
                return jsonify({"error": "System lists cannot be deleted"}), 409

            with conn:
                conn.execute("DELETE FROM ticker_lists WHERE id = ?", (int(row[0]),))

            return jsonify({"deleted": name}), 200
        finally:
            conn.close()

    return app


def main() -> int:
    args = parse_args()
    db_path = Path(args.db)
    if not db_path.exists():
        raise SystemExit(f"Database file not found: {db_path}")

    app = create_app(db_path, args.column, args.min_valid_ratio)
    print(f"Live dashboard: http://{args.host}:{args.port}/")
    if args.debug:
        print("Debug reload enabled")
    app.run(host=args.host, port=args.port, debug=args.debug, use_reloader=args.debug)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Investment Dashboard

Python scripts for collecting market data with `yfinance`, storing it in SQLite, and generating a local financial dashboard.

![UI screenshot](image/image.png)

## What This Project Does

- Fetches daily historical price data for a curated list of instruments
- Stores instrument metadata and price history in `market_data.db`
- Optionally exports CSV files for downstream use
- Builds a static HTML dashboard in `plots/financial_dashboard.html`
- Serves a live Flask dashboard with editable saved ticker lists

## Project Files

- `fetch_daily_history.py`: pulls market data and can export CSV files
- `sync_sqlite.py`: defines the SQLite schema and CSV-to-database sync helpers
- `build_financial_dashboard.py`: generates the static HTML dashboard
- `live_dashboard.py`: runs a local Flask app for the dashboard
- `run_daily.ps1`: Windows helper to fetch data and rebuild the static dashboard
- `run_live_dashboard.ps1`: Windows helper to start the live dashboard
- `requirements.txt`: Python dependencies

## Requirements

- Python 3.11+
- Windows PowerShell for the included `.ps1` helper scripts

## Setup

1. Create a virtual environment:

```powershell
python -m venv .venv
```

2. Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

## Usage

### Fetch data

```powershell
python .\fetch_daily_history.py
```

This creates or updates `market_data.db`.

To also export CSV files into `data/`:

```powershell
python .\fetch_daily_history.py --export-csvs
```

### Build the static dashboard

```powershell
python .\build_financial_dashboard.py
```

Output:

- `plots/financial_dashboard.html`

### Run the daily workflow

```powershell
.\run_daily.ps1
```

### Run the live dashboard

```powershell
python .\live_dashboard.py --debug
```

Or:

```powershell
.\run_live_dashboard.ps1
```

Then open `http://127.0.0.1:5000/`.

## Public Repo Notes

- The repository contains generated data and local runtime files that should not be committed.
- The included `.gitignore` excludes the virtual environment, SQLite databases, exported CSVs, generated dashboard files, Playwright artifacts, and local secret files.
- Keep all API keys and local credentials in ignored local-only files.

## Install Dependencies Again Later

```powershell
pip install -r requirements.txt
```

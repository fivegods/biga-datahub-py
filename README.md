# biga-datahub-py

A Python data hub for Chinese A-share market data. Fetches daily bar data from [Tushare](https://tushare.pro/) API and stores it in SQLite for local analysis.

## Features

- Fetch daily OHLCV data for all A-share stocks (SSE & SZSE)
- Incremental sync - only fetches new data since last update
- Redis-based caching to avoid redundant syncs within the same day
- Automatic ST stock filtering
- Rate limiting to comply with Tushare API limits (45 requests/minute)

## Requirements

- Python 3.10+
- Redis (optional, for sync caching)
- Tushare Pro account with API token

## Installation

```bash
# Install dependencies using Poetry
poetry install
```

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
# Tushare API token (required)
TUSHARE_TOKEN=your_tushare_token

# SQLite database path (required)
SQLITE_PATH=/path/to/your/database.db

# Redis configuration (optional, for sync caching)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
# REDIS_PASSWORD=your_password
```

## Usage

### Sync All Stocks

```bash
make sync
```

Or directly:

```bash
poetry run python -m src.datahub.main
```

Output example:
```
Loading all stock symbols...
Found 5000 stocks to sync
Redis connected: localhost:6379
Already synced today: 0

[1/5000] 600000.SH: +100 records (ETA: 2h30m)
[2/5000] 600001.SH: up to date (ETA: 2h29m)
...

==================================================
Sync completed!
  Total stocks: 5000
  Updated: 100
  Skipped (up to date): 4800
  Skipped (cached): 0
  Errors: 100
  Total new records: 5000
  Time elapsed: 2h15m
==================================================
```

### Using as a Library

```python
from src.datahub.daily_bar import sync_daily_bar, get_daily_bar_from_db
from src.market.symbol import load_all_symbols

# Load all stock symbols (ST stocks excluded by default)
symbols = load_all_symbols()

# Sync a single stock
sync_daily_bar("000001.SZ")

# Query data from local database
df = get_daily_bar_from_db("000001.SZ", start_date="20230101", end_date="20231231")
print(df)
```

## Project Structure

```
biga-datahub-py/
|-- src/
|   |-- datahub/           # Data hub core
|   |   |-- cache.py       # Redis cache for sync status
|   |   |-- daily_bar.py   # Daily bar sync and query
|   |   |-- db.py          # SQLite database operations
|   |   |-- main.py        # Main sync script
|   |   +-- tushare.py     # Tushare API wrapper with rate limiting
|   +-- market/            # Market data utilities
|       |-- symbol.py      # Stock symbol loading (SSE/SZSE)
|       |-- sse.xls        # Shanghai Stock Exchange symbols
|       +-- szse.xlsx      # Shenzhen Stock Exchange symbols
|-- tests/                 # Test files
|-- .data/                 # Cache directory (auto-created)
|-- pyproject.toml         # Project configuration
|-- Makefile               # Development commands
+-- .env.example           # Environment variables template
```

## Development

```bash
make install     # Install dependencies
make test        # Run all tests
make test-cov    # Run tests with coverage
make lint        # Run pylint
make format      # Format code (black + isort)
make check       # Check formatting
make redis-test  # Test Redis connection
make clean       # Clean cache files
```

## API Reference

### Symbol Module (`src.market.symbol`)

| Function | Description |
|----------|-------------|
| `load_all_symbols(exclude_st=True)` | Load all stock symbols from both exchanges |
| `load_sse_symbols(exclude_st=True)` | Load Shanghai Stock Exchange symbols |
| `load_szse_symbols(exclude_st=True)` | Load Shenzhen Stock Exchange symbols |
| `is_st_stock(name)` | Check if a stock is ST based on name |

### Daily Bar Module (`src.datahub.daily_bar`)

| Function | Description |
|----------|-------------|
| `sync_daily_bar(ts_code)` | Sync daily bar data for a single stock |
| `batch_sync_daily_bar(ts_codes)` | Sync daily bar data for multiple stocks |
| `get_daily_bar_from_db(ts_code, start_date, end_date)` | Query data from SQLite |
| `get_date_range(ts_code)` | Get available date range for a stock |

### Cache Module (`src.datahub.cache`)

| Function | Description |
|----------|-------------|
| `is_synced_today(ts_code)` | Check if stock was synced today |
| `mark_synced(ts_code)` | Mark stock as synced for today |
| `clear_sync_cache(date)` | Clear sync cache for a date |
| `get_synced_count(date)` | Get count of synced stocks |

## Data Schema

### daily_bar Table

| Column | Type | Description |
|--------|------|-------------|
| ts_code | TEXT | Stock code (e.g., '000001.SZ') |
| trade_date | TEXT | Trade date (YYYYMMDD) |
| open | REAL | Opening price |
| high | REAL | Highest price |
| low | REAL | Lowest price |
| close | REAL | Closing price |
| pre_close | REAL | Previous closing price |
| change | REAL | Price change |
| pct_chg | REAL | Percentage change |
| vol | REAL | Volume |
| amount | REAL | Trading amount |

Primary Key: `(ts_code, trade_date)`

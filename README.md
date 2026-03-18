# Simplified Trading Bot (Binance Futures Testnet)

This project is a Python CLI application that places `MARKET` and `LIMIT` orders on Binance USDT-M Futures Testnet.
Base URL used by default:

- `https://testnet.binancefuture.com`

## Features

- Places `MARKET` and `LIMIT` orders
- Supports both sides: `BUY` and `SELL`
- Validates CLI input (`symbol`, `side`, `type`, `quantity`, `price` for limit)
- Enhanced CLI UX with `--interactive` guided prompts and retry-on-invalid input
- Includes a lightweight dark-mode web UI (`ui.py`)
- Structured code with separate layers:
  - API client layer (`bot/client.py`)
  - CLI layer (`cli.py`)
- Logs API requests, responses, and errors to file
- Handles validation errors, API errors, and network failures clearly

## Project Structure

```text
.
├── bot/
│   ├── __init__.py
│   ├── client.py
│   ├── config.py
│   ├── exceptions.py
│   ├── logging_config.py
│   ├── orders.py
│   └── validators.py
├── cli.py
├── ui.py
├── templates/
│   └── index.html
├── logs/
├── .env.example
├── requirements.txt
└── README.md
```

## Setup

1. Clone the repo then cd into it and activate a Python 3 virtual environment

```bash
git clone https://github.com/amaan287/assignment.git
cd assignment
python -m venv venv
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure environment variables in `.env`:

```env
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
BINANCE_BASE_URL=https://testnet.binancefuture.com
BINANCE_TIMEOUT=10
LOG_DIR=logs
```

Supported key aliases:

- `BINANCE_API_KEY` or `API_KEY`
- `BINANCE_API_SECRET` or `API_SECRET`

## How To Run

4. Place a MARKET order:

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

5. Place a LIMIT order:

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 90000
```

6. Run in interactive guided mode:

```bash
python cli.py --interactive
```

You can also provide some values and let the CLI prompt for the rest:

```bash
python cli.py --symbol BTCUSDT --interactive
```

## Run Web UI

7. Start the lightweight UI server:

```bash
python ui.py
```

8. Open in browser:

- `http://127.0.0.1:5000`
  UI behavior:
- Submit MARKET/LIMIT orders from a dark-themed single page
- Shows request summary, response details, success/failure, and hints for known errors (like minimum notional)

## Output

The CLI prints:

- Order request summary
- Key order response details:
  - `orderId`
  - `status`
  - `executedQty`
  - `avgPrice` (when available)
- Final `SUCCESS` or `FAILED` result message

## Logging

- Logs are written to `logs/trading_bot.log` by default.
- Log includes:
  - API request metadata
  - API response payload/status
  - Error context for failures

## Assumptions

- This bot targets Binance **USDT-M Futures Testnet** only.
- Exchange-level precision/notional checks are enforced by Binance API.
- No extra account management flow (leverage, position mode changes) is implemented.

## Common Errors

- `ValidationError`: input is invalid (example: negative quantity, missing limit price)
- `ConfigError`: missing API credentials in `.env`
- `NetworkError`: connectivity/timeout issue
- `APIError`: Binance returns an API-level error

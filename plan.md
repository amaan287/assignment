# Simplified Trading Bot (Binance Futures Testnet) — Detailed Implementation Plan

## 1) Requirement Understanding (Precisely Mapped)

This assignment requires a Python 3 application that places **USDT-M Futures** orders on **Binance Futures Testnet** using:

- Base URL: `https://testnet.binancefuture.com`
- Order types (must): `MARKET`, `LIMIT`
- Sides (must): `BUY`, `SELL`
- CLI input (must): `symbol`, `side`, `order type`, `quantity`, and `price` required for `LIMIT`
- Clear terminal output (must):
  - order request summary
  - key response fields (`orderId`, `status`, `executedQty`, `avgPrice` if available)
  - success/failure message
- Code organization (must):
  - separate API/client layer from CLI/command layer
- Logging (must):
  - API requests, API responses, errors to file
- Error handling (must):
  - invalid input
  - API errors
  - network failures
- Deliverables (must):
  - source code
  - `README.md` with setup/run/assumptions
  - `requirements.txt` or `pyproject.toml`
  - log evidence for at least one `MARKET` and one `LIMIT` order

---

## 2) Technical Approach

### Chosen approach
Use **direct REST calls with `httpx`** (instead of `python-binance`) for stronger control over:

- explicit testnet base URL handling
- request signing visibility
- structured request/response logging
- clear error classification

This also demonstrates stronger API-layer engineering quality.

### Core API endpoints to use
- `POST /fapi/v1/order` (create order)

Authentication/signing:
- Include `timestamp`
- Sign query string via HMAC SHA256 with API secret (`signature`)
- Send API key in `X-MBX-APIKEY` header

---

## 3) Proposed Project Structure

```text
trading_bot/
  bot/
    __init__.py
    config.py           # env/config loading
    client.py           # signed HTTP Binance client
    orders.py           # order placement service
    validators.py       # input validation & normalization
    exceptions.py       # domain-specific exceptions
    logging_config.py   # file + console logging setup
  cli.py                # argparse entry point
  .env.example          # API key placeholders
  requirements.txt
  README.md
  logs/
    .gitkeep
```

This matches the assignment’s suggested separation (API layer vs CLI layer).

---

## 4) Implementation Plan (Step-by-Step)

## Step 1: Bootstrap project and dependencies

Dependencies (minimum):
- `httpx`
- `python-dotenv`

Standard library usage:
- `argparse`, `logging`, `hmac`, `hashlib`, `time`, `urllib.parse`, `dataclasses`, `decimal`

Create `requirements.txt` and base package structure.

## Step 2: Configuration module (`bot/config.py`)

Implement loading for:
- `BINANCE_API_KEY`
- `BINANCE_API_SECRET`
- optional `BINANCE_BASE_URL` defaulting to `https://testnet.binancefuture.com`
- optional `LOG_DIR` defaulting to `logs`

Behavior:
- Fail fast with clear error if key/secret missing.
- Keep secrets out of logs.

## Step 3: Logging setup (`bot/logging_config.py`)

Logging goals:
- file-based logs with timestamps and levels
- include request metadata + response metadata + error details
- avoid logging sensitive values (API secret/signature)

Plan:
- Configure `RotatingFileHandler` (e.g., `logs/trading_bot.log`)
- Optional console handler for user-friendly runtime feedback
- Define consistent format:
  - time | level | logger | message

## Step 4: Validators (`bot/validators.py`)

Validation rules:
- `symbol`: uppercase, non-empty, basic format check (e.g., alphanumeric)
- `side`: only `BUY`/`SELL`
- `order_type`: only `MARKET`/`LIMIT`
- `quantity`: positive numeric
- `price`: required and positive for `LIMIT`; ignored/not required for `MARKET`

Output:
- normalized values (uppercase enums, decimal-safe numbers)
- descriptive error messages for CLI display

## Step 5: API client (`bot/client.py`)

Implement `BinanceFuturesClient`:
- holds base URL, API key, API secret, timeout
- methods:
  - `_sign_params(params)`
  - `_request(method, path, signed=True, params=None)`
  - `create_order(symbol, side, order_type, quantity, price=None, time_in_force='GTC')`

Logging in client:
- log outgoing request: method, endpoint, non-sensitive params
- log incoming response: status code, body snippet/json
- log failures with context

Error handling in client:
- network exceptions (`httpx.RequestError`) → custom `NetworkError`
- non-2xx API response → custom `APIError` with message/code
- invalid JSON handling

## Step 6: Order service (`bot/orders.py`)

Implement reusable function/class to:
- validate/normalize inputs
- prepare payload for market vs limit
- call client
- parse important fields from response:
  - `orderId`
  - `status`
  - `executedQty`
  - `avgPrice` (if present)

Return structured result object for CLI output.

## Step 7: CLI entry (`cli.py`)

CLI contract (argparse):
- `--symbol BTCUSDT`
- `--side BUY`
- `--type MARKET|LIMIT`
- `--quantity 0.001`
- `--price 30000` (required when `--type LIMIT`)

Runtime behavior:
1. parse args
2. validate args
3. print request summary
4. execute order
5. print key response details
6. print final success/failure status

Exit codes:
- `0` success
- non-zero for validation/API/network/config errors

## Step 8: README and operational docs

`README.md` will include:
- project overview
- prerequisites
- setup steps (venv, install, `.env`)
- example commands (market + limit)
- assumptions and notes (testnet only)
- troubleshooting section (common API errors)

## Step 9: Evidence logging for deliverables

Run at least:
- one successful `MARKET` command
- one successful `LIMIT` command

Store logs in `logs/` and ensure submission contains log evidence for both executions.

---

## 5) Output Format Plan (CLI UX)

Example runtime output shape:

```text
Order Request Summary
- Symbol: BTCUSDT
- Side: BUY
- Type: LIMIT
- Quantity: 0.001
- Price: 50000

Order Response
- orderId: 123456789
- status: NEW
- executedQty: 0.000
- avgPrice: 0.00

Result: SUCCESS
```

On failure:
- concise human-readable error message
- e.g., `Result: FAILED (APIError: Invalid quantity)`
- detailed context remains in log file

---

## 6) Error-Handling Matrix

- **Input/validation errors**: reject before API call with clear CLI message
- **Config errors**: missing API keys → fail fast with setup hint
- **Network errors**: timeout/DNS/connection issues → catch and report as network failure
- **Binance API errors**: non-2xx responses parsed and surfaced with code/message
- **Unexpected errors**: catch-all handler in CLI with traceback suppressed from user output but logged

---

## 7) Assumptions

- Orders are placed on **USDT-M Futures Testnet only**.
- The account has testnet permissions and sufficient test balance.
- Precision/min-notional constraints are enforced by Binance; validator will do baseline checks but API remains source of truth.
- No leverage/margin mode/position side management is required unless needed by account defaults.

---

## 8) Bonus Option (Recommended)

Implement **enhanced CLI UX** (bonus) by adding:
- clearer validation messages
- optional interactive prompts when arguments are missing (while still supporting full flags)

Reason: lowest risk bonus that improves evaluation without adding complex order logic.

---

## 9) Execution Checklist Before Submission

- [ ] `MARKET` BUY order works
- [ ] `MARKET` SELL order works
- [ ] `LIMIT` BUY order works
- [ ] `LIMIT` SELL order works
- [ ] Validation blocks bad inputs (negative quantity, missing limit price, invalid side/type)
- [ ] Logs include request/response/error context
- [ ] `README.md` has setup + run examples + assumptions
- [ ] `requirements.txt` complete
- [ ] `logs/` includes evidence for at least one market and one limit order

---

## 10) Suggested Timeline

- **Hour 1**: scaffold project, config, logging
- **Hour 2**: client signing + order API integration
- **Hour 3**: validators + CLI + response formatting
- **Hour 4**: testnet execution, collect logs, README polish

This plan is intentionally scoped to deliver all must-have requirements first, then bonus only if time remains.

# IDX Stock Screener

Realtime Indonesian stock screener that taps Stockbit's API via Playwright interception,
scores stocks 0-100 on volume absorption, broker flow, and order book signals,
and streams results to a React dashboard over WebSocket.

---

## Quick Start

### 1. Backend

```bash
cd backend
pip install -r requirements.txt
playwright install chromium
```

**Step 1 — Intercept Stockbit (run once to get your auth token)**

```bash
python interceptor.py
```

- A Chrome window opens pointing to stockbit.com
- Log in with your Stockbit account within 5 seconds
- The script navigates to each ticker automatically
- When it prints `[✓] Config saved`, it's done — `config.json` is written
- If auto-capture fails, open DevTools in Chrome manually (F12 → Network → XHR)
  and copy the endpoint URL + Bearer token into `config.json`

**Step 2 — Start the API server**

```bash
uvicorn main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

---

## Architecture

```
stockbit.com  ──(Playwright)──►  interceptor.py  ──► config.json
                                                          │
                              poller.py  ◄────────────────┘
                                 │  polls every 5s
                                 ▼
                          signal_engine.py  (scores 0-100)
                                 │
                          main.py (FastAPI)
                                 │  WebSocket /ws
                                 ▼
                          React dashboard
```

## Signal Scoring

| Layer | Signal | Max Points |
|-------|--------|-----------|
| 1 | Volume spike >2x 20-day avg (absorption) | 35 |
| 2 | Smart broker net buy (DB, CS, BK, ZP…) | 35 |
| 3 | Large lot trades + bid stack depth | 30 |

Stocks scoring **>70** trigger an alert shown in the Alert Panel.

## Config (config.json)

Generated automatically by `interceptor.py`. Fields:

- `endpoint_template` — Stockbit API URL with `{ticker}` placeholder
- `auth_token` — Bearer token from your Stockbit session
- `field_map` — maps canonical field names to actual JSON paths in response
- `watchlist` — list of IDX tickers to monitor

Tokens expire (typically every few hours). Re-run `interceptor.py` to refresh.

## Project Structure

```
stockbit-screener/
├── backend/
│   ├── interceptor.py   # Playwright → discovers endpoint + token → config.json
│   ├── poller.py        # Polls Stockbit API, maintains StockData objects
│   ├── signal_engine.py # Scores each stock 0-100
│   ├── main.py          # FastAPI + WebSocket server
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.jsx
        └── components/
            ├── StockTable.jsx
            ├── AlertPanel.jsx
            └── ScoreBar.jsx
```

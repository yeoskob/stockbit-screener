"""
main.py — FastAPI day trader signal server.
  WS  /ws                  — streams all signals every 3s
  GET /api/signals          — snapshot of all signals
  GET /api/ticker/{ticker}  — full detail for one stock
  GET /api/watchlist        — current watchlist
  POST /api/watchlist       — update watchlist
"""

import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Set

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from poller import get_poller, Poller
from signal_engine import get_engine, DayTraderEngine
import notifier

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

WS_PUSH_INTERVAL = 3


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = get_engine()
    poller = get_poller()
    task = asyncio.create_task(poller.start(engine=engine))
    logger.info("Poller + engine started.")
    yield
    poller.stop()
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="IDX Day Trader", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def build_payload(engine: DayTraderEngine) -> dict:
    signals = engine.get_all_signals()
    for s in signals:
        notifier.notify(s)
    total_foreign = sum(
        s.get("foreign_vel", {}).get("recent_bil", 0)
        for s in signals if s.get("ready")
    )
    return {
        "timestamp": time.time(),
        "signals": signals,
        "total_foreign_bil": round(total_foreign, 2),
    }


# ── REST ──────────────────────────────────────────────────────────────────────

@app.get("/api/signals")
async def get_signals():
    return build_payload(get_engine())


@app.get("/api/ticker/{ticker}")
async def get_ticker(ticker: str):
    eng = get_engine()
    result = eng._last_results.get(ticker.upper())
    if not result:
        raise HTTPException(status_code=404, detail=f"{ticker} not found")
    return result


@app.get("/api/watchlist")
async def get_watchlist():
    return {"tickers": get_poller().watchlist}


class WatchlistUpdate(BaseModel):
    tickers: List[str]


@app.post("/api/watchlist")
async def update_watchlist(body: WatchlistUpdate):
    tickers = [t.strip().upper() for t in body.tickers if t.strip()]
    if not tickers:
        raise HTTPException(status_code=400, detail="Watchlist cannot be empty.")
    config_path = Path(__file__).parent / "config.json"
    cfg = json.loads(config_path.read_text())
    cfg["watchlist"] = tickers
    config_path.write_text(json.dumps(cfg, indent=2))
    get_poller().reload_config()
    logger.info(f"Watchlist updated: {tickers}")
    return {"status": "ok", "tickers": tickers}


# ── WebSocket ─────────────────────────────────────────────────────────────────

active_connections: Set[WebSocket] = set()


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    active_connections.add(ws)
    logger.info(f"WS connected. Total: {len(active_connections)}")
    try:
        engine = get_engine()
        while True:
            try:
                payload = build_payload(engine)
                await ws.send_text(json.dumps(payload))
            except RuntimeError:
                break
            except Exception:
                logger.exception("WS push error")
            await asyncio.sleep(WS_PUSH_INTERVAL)
    except WebSocketDisconnect:
        pass
    finally:
        active_connections.discard(ws)
        logger.info(f"WS disconnected. Total: {len(active_connections)}")

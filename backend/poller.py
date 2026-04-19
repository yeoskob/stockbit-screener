"""
poller.py — Fetches realtime tick data for each ticker every 3 seconds.
Passes raw tick dicts to DayTraderEngine for signal computation.
Auto-refreshes auth token via interceptor.py on 401.
"""

import asyncio
import json
import logging
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

CONFIG_PATH   = Path(__file__).parent / "config.json"
POLL_INTERVAL = 3
REQUEST_TIMEOUT = 8

FOREIGN_URL = (
    "https://exodus.stockbit.com/findata-view/foreign-domestic/v1/chart-data"
    "/{ticker}?market_type=MARKET_TYPE_REGULAR&period=PERIOD_RANGE_1D"
)
# Fallback orderbook URL — interceptor will override this from config.json if found
ORDERBOOK_URL_FALLBACK = "https://exodus.stockbit.com/emitten/{ticker}/orderbook"

DEFAULT_WATCHLIST = [
    "BBCA", "BBRI", "BMRI", "TLKM", "ASII",
    "GOTO", "ADRO", "BUMI", "PTBA", "DEWA",
]


def _parse_orderbook(body: dict) -> dict:
    """
    Parse orderbook response into normalized bid/offer level lists.
    Tries multiple known Stockbit response shapes.
    Returns: {
        "bids": [{"price": 9840, "volume": 5000}, ...],  # sorted high→low
        "offers": [{"price": 9860, "volume": 3000}, ...], # sorted low→high
        "bid_total": int,   # total lots on bid side
        "offer_total": int, # total lots on offer side
    }
    """
    empty = {"bids": [], "offers": [], "bid_total": 0, "offer_total": 0}
    if not isinstance(body, dict):
        return empty

    # Try to locate bid/offer arrays in various response shapes
    data = body.get("data", body)

    def extract_levels(node, price_key, vol_key) -> list:
        if not isinstance(node, list):
            return []
        levels = []
        for item in node:
            if not isinstance(item, dict):
                continue
            p = item.get(price_key, 0) or 0
            v = item.get(vol_key, 0) or 0
            if p > 0:
                levels.append({"price": float(p), "volume": int(v)})
        return levels

    bids = []
    offers = []

    # Shape 1: data.bid / data.offer as lists with price/volume keys
    for pk, vk in [("price", "volume"), ("Price", "Volume"), ("p", "v"), ("harga", "lot")]:
        bids   = extract_levels(data.get("bid", data.get("bids", [])), pk, vk)
        offers = extract_levels(data.get("offer", data.get("offers", data.get("ask", data.get("asks", [])))), pk, vk)
        if bids or offers:
            break

    # Shape 2: data.orderbook.bid / data.orderbook.offer
    if not bids and not offers:
        ob = data.get("orderbook", {})
        for pk, vk in [("price", "volume"), ("Price", "Volume")]:
            bids   = extract_levels(ob.get("bid", []), pk, vk)
            offers = extract_levels(ob.get("offer", ob.get("ask", [])), pk, vk)
            if bids or offers:
                break

    # Sort: bids high→low, offers low→high
    bids.sort(key=lambda x: x["price"], reverse=True)
    offers.sort(key=lambda x: x["price"])

    bid_total   = sum(l["volume"] for l in bids)
    offer_total = sum(l["volume"] for l in offers)

    return {"bids": bids[:10], "offers": offers[:10],
            "bid_total": bid_total, "offer_total": offer_total}


class Poller:
    def __init__(self):
        self.watchlist: List[str] = []
        self.endpoint_template: str = ""
        self.headers: dict = {}
        self.field_map: dict = {}
        self._running = False
        self._last_ticks: Dict[str, dict] = {}
        self._auth_refreshing = False
        self.orderbook_template: str = ""
        self._load_config()

    def _load_config(self):
        if not CONFIG_PATH.exists():
            raise FileNotFoundError(f"config.json not found. Run interceptor.py first.")
        cfg = json.loads(CONFIG_PATH.read_text())
        self.endpoint_template = cfg.get("endpoint_template", "")
        self.field_map = cfg.get("field_map", {})
        self.watchlist = cfg.get("watchlist") or DEFAULT_WATCHLIST
        self.orderbook_template = cfg.get("orderbook_template", "") or ORDERBOOK_URL_FALLBACK
        token = cfg.get("auth_token", "")
        self.headers = {
            "Authorization": token if token.startswith("Bearer ") else f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://stockbit.com/",
        }
        for ticker in self.watchlist:
            if ticker not in self._last_ticks:
                self._last_ticks[ticker] = {}
        logger.info(f"Config loaded. Watching: {self.watchlist}")

    def reload_config(self):
        old = set(self.watchlist)
        self._load_config()
        new = set(self.watchlist)
        for removed in old - new:
            self._last_ticks.pop(removed, None)
        logger.info(f"Config reloaded. +{new-old} -{old-new}")

    def get_last_ticks(self) -> Dict[str, dict]:
        return dict(self._last_ticks)

    async def _refresh_token(self):
        if self._auth_refreshing:
            return
        self._auth_refreshing = True
        logger.warning("401 detected — re-running interceptor.py to refresh token...")
        try:
            proc = await asyncio.create_subprocess_exec(
                sys.executable, str(Path(__file__).parent / "interceptor.py"),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            await asyncio.wait_for(proc.communicate(), timeout=120)
            self._load_config()
            logger.info("Token refreshed successfully.")
        except Exception as e:
            logger.error(f"Token refresh failed: {e}")
        finally:
            self._auth_refreshing = False

    async def _fetch_ticker(self, client: httpx.AsyncClient, ticker: str) -> dict:
        url = self.endpoint_template.replace("{ticker}", ticker)
        foreign_url = FOREIGN_URL.replace("{ticker}", ticker)
        ob_url = self.orderbook_template.replace("{ticker}", ticker)

        main_task    = client.get(url, headers=self.headers)
        foreign_task = client.get(foreign_url, headers=self.headers)
        ob_task      = client.get(ob_url, headers=self.headers)
        main_resp, foreign_resp, ob_resp = await asyncio.gather(
            main_task, foreign_task, ob_task, return_exceptions=True
        )

        if isinstance(main_resp, Exception):
            raise main_resp

        if main_resp.status_code == 401:
            asyncio.create_task(self._refresh_token())
            return self._last_ticks.get(ticker, {})

        main_resp.raise_for_status()
        body = main_resp.json()

        def g(path: str, default=0):
            parts = path.split(".")
            val = body
            for p in parts:
                if isinstance(val, dict):
                    val = val.get(p, default)
                else:
                    return default
            return val if val is not None else default

        def sf(val):
            try:
                return float(val) if val not in (None, "N/A", "", "-") else 0.0
            except (TypeError, ValueError):
                return 0.0

        fm = self.field_map
        tick = {
            "lastprice":  sf(g(fm.get("last_price", "data.price"))),
            "change_pct": sf(g(fm.get("change_pct", "data.percentage"))),
            "volume":     int(sf(g(fm.get("volume", "data.volume")))),
            "bid":        sf(g(fm.get("bid", "data.orderbook.bid.price"))),
            "offer":      sf(g(fm.get("offer", "data.orderbook.offer.price"))),
            "foreign_net": 0.0,
            "fetched_at": time.time(),
        }

        if not isinstance(foreign_resp, Exception):
            try:
                foreign_resp.raise_for_status()
                fb = foreign_resp.json()
                tick["foreign_net"] = float(
                    fb.get("data", {}).get("summary", {})
                    .get("net_foreign", {}).get("value", {}).get("raw", 0) or 0
                )
            except Exception:
                pass

        # Orderbook — parse bid/offer levels
        if not isinstance(ob_resp, Exception):
            try:
                ob_resp.raise_for_status()
                ob = ob_resp.json()
                tick["orderbook"] = _parse_orderbook(ob)
            except Exception:
                pass

        return tick

    async def start(self, engine=None):
        self._running = True
        logger.info(f"Poller started. {len(self.watchlist)} tickers, {POLL_INTERVAL}s interval.")
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT, follow_redirects=True) as client:
            while self._running:
                tasks = [self._fetch_ticker(client, t) for t in self.watchlist]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for ticker, result in zip(self.watchlist, results):
                    if isinstance(result, Exception):
                        logger.warning(f"[{ticker}] fetch error: {result}")
                    elif result:
                        self._last_ticks[ticker] = result
                        if engine:
                            engine.ingest(ticker, result)
                await asyncio.sleep(POLL_INTERVAL)

    def stop(self):
        self._running = False


_poller: Optional[Poller] = None


def get_poller() -> Poller:
    global _poller
    if _poller is None:
        _poller = Poller()
    return _poller

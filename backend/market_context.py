"""
market_context.py — Fetches IHSG (^JKSE) and USD/IDR (USDIDR=X) via yfinance.
Runs as a background task, refreshed every REFRESH_INTERVAL seconds.
"""

import asyncio
import logging
import statistics
from typing import Optional

logger = logging.getLogger(__name__)

REFRESH_INTERVAL = 300  # 5 minutes

_ctx: dict = {
    "ihsg": {"above_ma20": None, "detail": "Fetching…"},
    "usdidr": {"rate": 0, "detail": "Fetching…"},
}


def get() -> dict:
    return dict(_ctx)


async def start():
    while True:
        try:
            await asyncio.get_event_loop().run_in_executor(None, _fetch)
        except Exception as e:
            logger.warning(f"Market context fetch error: {e}")
        await asyncio.sleep(REFRESH_INTERVAL)


def _fetch():
    try:
        import yfinance as yf
    except ImportError:
        _ctx["ihsg"]["detail"] = "yfinance not installed — run: pip install yfinance"
        _ctx["usdidr"]["detail"] = "yfinance not installed"
        return

    # ── IHSG ─────────────────────────────────────────────────────────────
    try:
        ihsg = yf.Ticker("^JKSE")
        hist = ihsg.history(period="30d")
        if not hist.empty and len(hist) >= 5:
            closes = [float(x) for x in hist["Close"].tolist()]
            current = closes[-1]
            ma20 = statistics.mean(closes[-20:]) if len(closes) >= 20 else statistics.mean(closes)
            ma5 = statistics.mean(closes[-5:])
            above_ma20 = bool(current > ma20)
            trend = "uptrend" if current > ma20 else "downtrend"
            _ctx["ihsg"] = {
                "price": round(current, 2),
                "ma5": round(ma5, 2),
                "ma20": round(ma20, 2),
                "above_ma20": above_ma20,
                "detail": f"IHSG: {current:,.0f} | MA20: {ma20:,.0f} — {trend}",
            }
    except Exception as e:
        _ctx["ihsg"]["detail"] = f"Error: {e}"

    # ── USD/IDR ───────────────────────────────────────────────────────────
    try:
        usdidr = yf.Ticker("USDIDR=X")
        hist = usdidr.history(period="5d")
        if not hist.empty:
            rate = float(hist["Close"].iloc[-1])
            stable = rate <= 16500
            _ctx["usdidr"] = {
                "rate": round(rate, 0),
                "stable": stable,
                "detail": f"USD/IDR: {rate:,.0f} — {'stable ✓' if stable else 'ABOVE 16,500 ⚠'}",
            }
    except Exception as e:
        _ctx["usdidr"]["detail"] = f"Error: {e}"

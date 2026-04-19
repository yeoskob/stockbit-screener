"""
notifier.py — Sends Telegram alerts for STRONG BUY and EXIT transitions only.
Set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID in config.json.
"""

import json
import logging
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)
CONFIG_PATH = Path(__file__).parent / "config.json"

_prev_signals: dict[str, str] = {}
_token: str = ""
_chat_id: str = ""


def _load_credentials():
    global _token, _chat_id
    try:
        cfg = json.loads(CONFIG_PATH.read_text())
        _token   = cfg.get("telegram_token", "")
        _chat_id = cfg.get("telegram_chat_id", "")
    except Exception:
        pass


_load_credentials()


def _send(text: str):
    if not _token or not _chat_id:
        logger.debug("Telegram not configured — skipping alert.")
        return
    try:
        url = f"https://api.telegram.org/bot{_token}/sendMessage"
        httpx.post(url, json={"chat_id": _chat_id, "text": text, "parse_mode": "HTML"}, timeout=5)
    except Exception as e:
        logger.warning(f"Telegram send failed: {e}")


def notify(result: dict):
    """Call with each signal result. Sends alert only on NEW STRONG BUY or EXIT."""
    ticker = result.get("ticker", "")
    signal = result.get("signal", "")
    prev   = _prev_signals.get(ticker, "")

    if signal == prev:
        return  # no change, no alert

    _prev_signals[ticker] = signal

    if signal == "STRONG BUY":
        va  = result.get("vol_accel", {})
        bp  = result.get("bid_pressure", {})
        fv  = result.get("foreign_vel", {})
        msg = (
            f"<b>🟢 STRONG BUY: {ticker}</b> @ {result.get('price', 0):,.0f}\n"
            f"Vol accel: {va.get('ratio', 0)}x | Bid pressure: {bp.get('position', 0)}\n"
            f"Foreign: +{fv.get('recent_bil', 0):.2f}B accelerating\n"
            f"<i>{result.get('timestamp', '')}</i>"
        )
        _send(msg)
        logger.info(f"[{ticker}] STRONG BUY alert sent.")

    elif signal == "EXIT":
        ex  = result.get("exit", {})
        reasons = ", ".join(ex.get("reasons", []))
        msg = (
            f"<b>🔴 EXIT: {ticker}</b> @ {result.get('price', 0):,.0f}\n"
            f"Reasons: {reasons}\n"
            f"<i>{result.get('timestamp', '')}</i>"
        )
        _send(msg)
        logger.info(f"[{ticker}] EXIT alert sent.")

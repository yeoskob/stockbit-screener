"""
checks.py — Evaluates the full trading checklist for a stock.

Each check returns: id, label, kind (auto/partial/human), passed (True/False/None), detail.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional

WIB = timezone(timedelta(hours=7))


@dataclass
class Check:
    id: str
    label: str
    kind: str           # "auto" | "partial" | "human"
    passed: Optional[bool]  # None = human judgment / not enough data
    detail: str = ""

    def to_dict(self):
        return {
            "id": self.id,
            "label": self.label,
            "kind": self.kind,
            "passed": self.passed,
            "detail": self.detail,
        }


def get_cap_tier(traded_value: float) -> dict:
    """
    Estimate cap tier from daily traded value (IDR).
    Large cap  > Rp 100B/day  (BBCA, BBRI, ASII, TLKM)
    Mid cap    > Rp 10B/day   (ADRO, PTBA, RAJA)
    Small cap  <= Rp 10B/day  (BUMI, DEWA, SUPA, WIFI)
    """
    tv_b = traded_value / 1e9  # IDR billion
    if tv_b >= 100:
        return {"label": "large",  "score_strong": 70, "score_watch": 55,
                "liquidity_min": 50e9,  "vol_ratio_min": 2.0, "foreign_net_min": 5e9}
    elif tv_b >= 10:
        return {"label": "mid",    "score_strong": 65, "score_watch": 50,
                "liquidity_min": 5e9,   "vol_ratio_min": 2.5, "foreign_net_min": 1e9}
    else:
        return {"label": "small",  "score_strong": 60, "score_watch": 45,
                "liquidity_min": 500e6, "vol_ratio_min": 3.0, "foreign_net_min": 200e6}


def run_checks(stock, signal_result, all_stocks: dict, market_ctx: dict) -> List[Check]:
    checks: List[Check] = []
    now_wib = datetime.now(WIB)
    score = signal_result.score
    tier = get_cap_tier(getattr(stock, "traded_value", 0))

    # ── FLOW SIGNAL QUALITY ──────────────────────────────────────────────

    checks.append(Check(
        id="score_threshold",
        label=f"Score >= {tier['score_strong']} ({tier['label']} cap tier)",
        kind="auto",
        passed=score >= tier["score_strong"],
        detail=f"Score: {score}/100  |  Tier: {tier['label']} cap",
    ))

    hist = list(getattr(stock, "score_history", []))
    if len(hist) >= 3:
        sustained = all(s >= 70 for s in hist[-3:])
        detail = f"Last 5 scores: {hist[-5:]}"
    else:
        sustained = False
        detail = f"Not enough history yet ({len(hist)} ticks)"
    checks.append(Check(
        id="score_sustained",
        label="Score sustained 3+ consecutive ticks",
        kind="auto",
        passed=sustained,
        detail=detail,
    ))

    fn_ticks = list(getattr(stock, "foreign_net_ticks", []))
    if len(fn_ticks) >= 3:
        recent = fn_ticks[-3:]
        growing = all(recent[i] >= recent[i - 1] for i in range(1, len(recent))) and recent[-1] > 0
        detail = "Ticks (B): " + ", ".join(f"{v/1e9:.1f}" for v in recent)
    else:
        growing = False
        detail = "Not enough ticks yet"
    checks.append(Check(
        id="foreign_growing",
        label="Foreign net buy positive and growing",
        kind="auto",
        passed=growing,
        detail=detail,
    ))

    # ── PRICE STRUCTURE ──────────────────────────────────────────────────

    low_hist = list(getattr(stock, "low_history", []))
    if len(low_hist) >= 10 and stock.last_price > 0:
        support = min(low_hist[-20:])
        pct = (stock.last_price - support) / stock.last_price * 100
        near = pct <= 3.0
        detail = f"20d low: {support:.0f} | now: {stock.last_price:.0f} ({pct:.1f}% above)"
    else:
        near = None
        detail = "Insufficient history"
    checks.append(Check(
        id="near_support",
        label="Price near key support level (20d low)",
        kind="partial",
        passed=near,
        detail=detail,
    ))

    high_hist = list(getattr(stock, "high_history", []))
    if len(high_hist) >= 3 and len(low_hist) >= 3 and stock.last_price > 0:
        range3 = max(high_hist[-3:]) - min(low_hist[-3:])
        range_pct = range3 / stock.last_price * 100
        consolidating = range_pct < 3.0
        detail = f"3d range: {range_pct:.1f}% (< 3% = consolidating)"
    else:
        consolidating = None
        detail = "Insufficient history"
    checks.append(Check(
        id="consolidating",
        label="Price consolidating 3+ days",
        kind="auto",
        passed=consolidating,
        detail=detail,
    ))

    checks.append(Check(
        id="corp_actions",
        label="No pending corporate actions",
        kind="human",
        passed=None,
        detail="Check IDX announcements at idx.co.id",
    ))

    # ── LIQUIDITY ────────────────────────────────────────────────────────

    traded_value = getattr(stock, "traded_value", 0)
    liq_min = tier["liquidity_min"]
    checks.append(Check(
        id="liquidity",
        label=f"Daily traded value >= Rp {liq_min/1e9:.0f}B ({tier['label']} cap)",
        kind="auto",
        passed=traded_value >= liq_min,
        detail=f"Value: Rp {traded_value / 1e9:.1f}B  |  Min: Rp {liq_min/1e9:.0f}B",
    ))

    # ── ENTRY TIMING ─────────────────────────────────────────────────────

    spread_pct = 0.0
    if stock.last_price > 0 and stock.offer > 0 and stock.bid > 0:
        spread_pct = (stock.offer - stock.bid) / stock.last_price * 100
    checks.append(Check(
        id="spread",
        label="Bid-ask spread tight (< 1.5%)",
        kind="auto",
        passed=spread_pct < 1.5 if spread_pct >= 0 else None,
        detail=f"Spread: {spread_pct:.3f}%",
    ))

    h, m = now_wib.hour, now_wib.minute
    in_window = (h == 9 and m >= 30) or (h == 10) or (h == 11 and m <= 30)
    checks.append(Check(
        id="entry_window",
        label="Entry window 9:30–11:30 AM WIB",
        kind="auto",
        passed=in_window,
        detail=f"Current WIB time: {now_wib.strftime('%H:%M')}",
    ))

    checks.append(Check(
        id="score_entry",
        label="Score still >= 65 at entry moment",
        kind="auto",
        passed=score >= 65,
        detail=f"Current score: {score}",
    ))

    price_ticks = list(getattr(stock, "price_ticks", []))
    tick_str = " → ".join(f"{p:.0f}" for p in price_ticks[-10:]) if price_ticks else "No data"
    checks.append(Check(
        id="pullback",
        label="Wait for pullback after alert",
        kind="human",
        passed=None,
        detail=f"Last 10 prices: {tick_str}",
    ))

    # ── RISK MANAGEMENT ──────────────────────────────────────────────────

    checks.append(Check(
        id="exit_signal",
        label="Exit: score not collapsed (>= 40)",
        kind="auto",
        passed=score >= 40,
        detail=f"Score: {score} — {'HOLD' if score >= 40 else 'EXIT TRIGGERED'}",
    ))

    checks.append(Check(
        id="risk_mgmt",
        label="Stop loss / position size / R:R",
        kind="human",
        passed=None,
        detail=f"Price: {stock.last_price:.0f}  Bid: {stock.bid:.0f}  Offer: {stock.offer:.0f}",
    ))

    # ── MARKET CONTEXT ────────────────────────────────────────────────────

    total_net = sum(
        (getattr(s, "foreign_net_ticks", [0])[-1] if getattr(s, "foreign_net_ticks", []) else 0)
        for s in all_stocks.values()
    )
    checks.append(Check(
        id="market_foreign",
        label="Foreign net positive for whole market",
        kind="auto",
        passed=total_net > 0,
        detail=f"Market net: Rp {total_net / 1e9:.1f}B",
    ))

    ihsg = market_ctx.get("ihsg", {})
    checks.append(Check(
        id="ihsg_trend",
        label="IHSG not in downtrend",
        kind="partial",
        passed=ihsg.get("above_ma20"),
        detail=ihsg.get("detail", "Fetching…"),
    ))

    usdidr = market_ctx.get("usdidr", {})
    rate = usdidr.get("rate", 0)
    checks.append(Check(
        id="usdidr",
        label="USD/IDR stable (<= 16,500)",
        kind="partial",
        passed=(rate <= 16500) if rate > 0 else None,
        detail=usdidr.get("detail", "Fetching…"),
    ))

    checks.append(Check(
        id="global_risk",
        label="No major global risk events",
        kind="human",
        passed=None,
        detail="Check economic calendar manually",
    ))

    sector = getattr(stock, "sector", "") or "Unknown"
    checks.append(Check(
        id="sector",
        label="Sector in favor",
        kind="human",
        passed=None,
        detail=f"Sector: {sector} — check sector index trend",
    ))

    return checks


def summarize(checks: List[Check]) -> dict:
    auto = [c for c in checks if c.kind == "auto" and c.passed is not None]
    passed = sum(1 for c in auto if c.passed)
    total = len(auto)
    ready = passed == total and total > 0
    return {"auto_passed": passed, "auto_total": total, "ready": ready}


# Hard gates that must pass for any signal (not score — that's tiered below)
_CRITICAL = {"liquidity", "spread", "exit_signal"}
# Conviction signals that strengthen rating
_STRONG   = {"score_threshold", "score_sustained", "foreign_growing", "entry_window", "market_foreign"}


def compute_buy_signal(stock, checks: List[Check], score: int) -> dict:  # noqa: C901
    """
    Returns a buy signal dict:
      rating  : "STRONG BUY" | "WATCH" | "NO SIGNAL"
      reason  : short explanation
      entry   : suggested entry price (offer)
      stop    : suggested stop loss
      target  : suggested target (1:2 R:R)
      rr      : risk/reward ratio (always 2.0 for STRONG BUY)
      risk_pct: % risk from entry to stop
    """
    tier  = get_cap_tier(getattr(stock, "traded_value", 0))
    by_id = {c.id: c for c in checks}

    # All hard gates must pass
    critical_pass = all(by_id.get(cid, Check(cid, "", "auto", False)).passed for cid in _CRITICAL)
    # Count conviction signals
    strong_count  = sum(1 for cid in _STRONG if by_id.get(cid, Check(cid, "", "auto", False)).passed)

    score_strong = tier["score_strong"]
    score_watch  = tier["score_watch"]

    if critical_pass and score >= score_strong and strong_count >= 3:
        rating = "STRONG BUY"
        reason = f"[{tier['label']}] Score {score} + {strong_count}/5 signals"
    elif critical_pass and score >= score_watch:
        rating = "WATCH"
        reason = f"[{tier['label']}] Score {score}, {strong_count}/5 signals"
    else:
        failed = [cid for cid in _CRITICAL if not by_id.get(cid, Check(cid,"","auto",False)).passed]
        reason_parts = failed[:]
        if score < score_watch:
            reason_parts.append(f"score {score} < {score_watch}")
        return {
            "rating": "NO SIGNAL",
            "reason": f"Failed: {', '.join(reason_parts) if reason_parts else 'insufficient signals'}",
            "entry": 0, "stop": 0, "target": 0, "rr": 0, "risk_pct": 0,
        }

    # Risk management levels
    entry = float(stock.offer) if stock.offer > 0 else float(stock.last_price)

    # Stop: below the 5-day low (with a small buffer), fallback to 2% below entry
    low_hist = list(getattr(stock, "low_history", []))
    if len(low_hist) >= 5:
        support = min(low_hist[-5:])
        # Add 0.5% buffer below support
        stop = support * 0.995
    else:
        stop = entry * 0.98   # 2% default stop

    if stop >= entry:
        stop = entry * 0.98

    risk      = entry - stop
    target    = entry + (risk * 2)   # 1:2 R:R
    rr        = round((target - entry) / risk, 1) if risk > 0 else 0
    risk_pct  = round(risk / entry * 100, 2) if entry > 0 else 0

    return {
        "rating":   rating,
        "reason":   reason,
        "entry":    round(entry, 2),
        "stop":     round(stop, 2),
        "target":   round(target, 2),
        "rr":       rr,
        "risk_pct": risk_pct,
    }

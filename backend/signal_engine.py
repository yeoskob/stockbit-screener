from collections import deque
from dataclasses import dataclass, field
from datetime import datetime

SIGNAL_ORDER = ["EXIT", "STRONG BUY", "BUY SETUP", "WATCH", "CAUTION", "QUIET", "WARMING UP"]


@dataclass
class DayTraderState:
    ticker: str
    prices:      deque = field(default_factory=lambda: deque(maxlen=60))
    volumes:     deque = field(default_factory=lambda: deque(maxlen=60))
    foreign_net: deque = field(default_factory=lambda: deque(maxlen=60))
    bids:        deque = field(default_factory=lambda: deque(maxlen=60))
    offers:      deque = field(default_factory=lambda: deque(maxlen=60))
    prev_signal: str = "WARMING UP"


class DayTraderEngine:

    def __init__(self):
        self.states: dict[str, DayTraderState] = {}
        self._last_results: dict[str, dict] = {}

    def ingest(self, ticker: str, tick: dict) -> dict:
        if ticker not in self.states:
            self.states[ticker] = DayTraderState(ticker=ticker)

        s = self.states[ticker]
        last  = tick.get("lastprice", 0)
        vol   = tick.get("volume", 0)
        bid   = tick.get("bid", 0)
        offer = tick.get("offer", 0)
        fnet  = tick.get("foreign_net", tick.get("foreignbuy", 0) - tick.get("foreignsell", 0))

        s.prices.append(last)
        s.volumes.append(vol)
        s.foreign_net.append(fnet)
        s.bids.append(bid)
        s.offers.append(offer)

        if len(s.volumes) < 12:
            result = {
                "ticker": ticker, "ready": False, "signal": "WARMING UP",
                "price": last, "change_pct": tick.get("change_pct", 0),
                "volume": vol, "bid": bid, "offer": offer,
                "ticks_collected": len(s.volumes),
                "timestamp": datetime.now().isoformat(),
            }
            self._last_results[ticker] = result
            return result

        va  = self._vol_acceleration(s)
        bp  = self._bid_pressure(s, tick)
        fv  = self._foreign_velocity(s)
        pvd = self._price_vol_divergence(s)
        ob  = self._orderbook_analysis(tick.get("orderbook", {}), last)
        ex  = self._exit_signal(va, fv, pvd, ob)
        sig = self._classify(va, bp, fv, pvd, ex, ob)

        result = {
            "ticker":        ticker,
            "ready":         True,
            "signal":        sig,
            "vol_accel":     va,
            "bid_pressure":  bp,
            "foreign_vel":   fv,
            "price_vol_div": pvd,
            "orderbook":     ob,
            "exit":          ex,
            "price":         last,
            "change_pct":    tick.get("change_pct", 0),
            "volume":        vol,
            "bid":           bid,
            "offer":         offer,
            "prices_history": list(s.prices)[-20:],
            "volumes_history": list(s.volumes)[-20:],
            "timestamp":     datetime.now().isoformat(),
        }
        self._last_results[ticker] = result
        return result

    def _vol_acceleration(self, s) -> dict:
        vols = list(s.volumes)
        recent_rate  = vols[-1] - vols[-7]  if len(vols) >= 7  else 0
        earlier_rate = vols[-7] - vols[-13] if len(vols) >= 13 else 0
        accel_ratio  = recent_rate / max(earlier_rate, 1)
        return {
            "recent_rate":  recent_rate,
            "earlier_rate": earlier_rate,
            "ratio":        round(accel_ratio, 2),
            "accelerating": accel_ratio >= 2.0,
            "decelerating": accel_ratio <= 0.4 and earlier_rate > 0,
        }

    def _bid_pressure(self, s, tick) -> dict:
        bid    = tick.get("bid", 0)
        offer  = tick.get("offer", 0)
        last   = tick.get("lastprice", 0)
        spread = offer - bid
        position = (last - bid) / spread if spread > 0 else 0.5
        spreads = [o - b for o, b in zip(list(s.offers)[-6:], list(s.bids)[-6:])]
        avg_spread = sum(spreads[:-1]) / max(len(spreads) - 1, 1)
        return {
            "position":        round(position, 2),
            "spread":          spread,
            "buyers_pushing":  position >= 0.7,
            "sellers_pushing": position <= 0.3,
            "tightening":      spread < avg_spread * 0.8,
        }

    def _foreign_velocity(self, s) -> dict:
        fn = list(s.foreign_net)
        recent_flow  = fn[-1] - fn[-7]  if len(fn) >= 7  else 0
        earlier_flow = fn[-7] - fn[-13] if len(fn) >= 13 else 0
        accel_buying  = recent_flow > 0 and recent_flow > earlier_flow * 1.5
        accel_selling = recent_flow < 0 and recent_flow < earlier_flow * 1.5
        reversing = (earlier_flow > 0 and recent_flow < 0) or \
                    (earlier_flow < 0 and recent_flow > 0)
        return {
            "recent_bil":    round(recent_flow / 1e9, 2),
            "earlier_bil":   round(earlier_flow / 1e9, 2),
            "accel_buying":  accel_buying,
            "accel_selling": accel_selling,
            "reversing":     reversing,
        }

    def _price_vol_divergence(self, s) -> dict:
        prices = list(s.prices)
        vols   = list(s.volumes)
        if len(prices) < 12:
            return {"accumulation": False, "weak_move": False, "price_chg_pct": 0, "vol_ratio": 0}
        price_chg = (prices[-1] - prices[-12]) / max(prices[-12], 1) * 100
        vol_rate  = vols[-1]  - vols[-12]
        prev_rate = vols[-12] - vols[-24] if len(vols) >= 24 else vol_rate
        vol_ratio = vol_rate / max(prev_rate, 1)
        return {
            "price_chg_pct": round(price_chg, 2),
            "vol_ratio":     round(vol_ratio, 2),
            "accumulation":  abs(price_chg) < 0.3 and vol_ratio >= 1.8,
            "weak_move":     price_chg > 0.5 and vol_ratio < 0.6,
        }

    def _orderbook_analysis(self, ob: dict, price: float) -> dict:
        """
        Analyze orderbook for support/resistance levels.

        Support/resistance from orderbook IS useful intraday because:
        - Large visible bid walls attract buyers and repel sellers
        - Large offer walls block upside until absorbed
        - Imbalance (bid_total vs offer_total) predicts near-term direction

        Limitations (caller should be aware):
        - Spoofing: walls can vanish instantly
        - Only top 10 levels visible; iceberg orders hidden
        - Use as CONFIRMATION, not primary signal
        """
        empty = {
            "available": False,
            "bid_total": 0, "offer_total": 0, "imbalance_ratio": 0,
            "bid_dominant": False, "offer_dominant": False,
            "support": None, "resistance": None,
            "at_support": False, "near_resistance": False,
            "support_pct": None, "resistance_pct": None,
        }
        if not ob or not ob.get("bids") or not ob.get("offers"):
            return empty

        bids   = ob["bids"]    # sorted high→low
        offers = ob["offers"]  # sorted low→high
        bid_total   = ob.get("bid_total", sum(l["volume"] for l in bids))
        offer_total = ob.get("offer_total", sum(l["volume"] for l in offers))

        # Imbalance: ratio of bid to offer volume
        total = bid_total + offer_total
        imbalance = bid_total / max(offer_total, 1)

        # Find the largest single level on each side (wall detection)
        biggest_bid   = max(bids,   key=lambda l: l["volume"]) if bids   else None
        biggest_offer = max(offers, key=lambda l: l["volume"]) if offers else None

        # A "wall" = single level has > 2x the average level volume
        avg_bid_vol   = bid_total   / max(len(bids), 1)
        avg_offer_vol = offer_total / max(len(offers), 1)

        support    = biggest_bid["price"]   if biggest_bid   and biggest_bid["volume"]   >= avg_bid_vol   * 2 else (bids[0]["price"]   if bids   else None)
        resistance = biggest_offer["price"] if biggest_offer and biggest_offer["volume"] >= avg_offer_vol * 2 else (offers[0]["price"] if offers else None)

        # Proximity checks
        at_support      = False
        near_resistance = False
        support_pct     = None
        resistance_pct  = None

        if price > 0 and support:
            support_pct = round((price - support) / price * 100, 2)
            at_support  = support_pct <= 0.5          # within 0.5% of support

        if price > 0 and resistance:
            resistance_pct  = round((resistance - price) / price * 100, 2)
            near_resistance = resistance_pct <= 0.5   # within 0.5% of resistance

        return {
            "available":       True,
            "bid_total":       bid_total,
            "offer_total":     offer_total,
            "imbalance_ratio": round(imbalance, 2),
            "bid_dominant":    imbalance >= 1.5,
            "offer_dominant":  imbalance <= 0.67,
            "support":         support,
            "resistance":      resistance,
            "at_support":      at_support,
            "near_resistance": near_resistance,
            "support_pct":     support_pct,
            "resistance_pct":  resistance_pct,
            "bids":            bids[:5],
            "offers":          offers[:5],
        }

    def _exit_signal(self, va, fv, pvd, ob=None) -> dict:
        reasons = []
        if va.get("decelerating"):                      reasons.append("volume dying")
        if fv.get("reversing"):                         reasons.append("foreign reversing")
        if fv.get("accel_selling"):                     reasons.append("foreign selling hard")
        if pvd.get("weak_move"):                        reasons.append("price up on low volume")
        if ob and ob.get("near_resistance") and ob.get("offer_dominant"):
            reasons.append("at resistance, sellers dominate")
        return {
            "exit_now":  len(reasons) >= 2,
            "exit_warn": len(reasons) == 1,
            "reasons":   reasons,
        }

    def _classify(self, va, bp, fv, pvd, ex, ob=None) -> str:
        ob_confirms  = ob and ob.get("available") and ob.get("bid_dominant") and ob.get("at_support")
        ob_blocks    = ob and ob.get("available") and ob.get("near_resistance") and ob.get("offer_dominant")

        if ex["exit_now"]:
            return "EXIT"
        # STRONG BUY: all 3 flow signals + optionally orderbook confirms
        if va["accelerating"] and bp["buyers_pushing"] and fv["accel_buying"]:
            return "STRONG BUY"
        # BUY SETUP: accumulation OR orderbook shows big bid wall at support
        if pvd.get("accumulation") and bp["buyers_pushing"]:
            return "BUY SETUP"
        if ob_confirms and bp["buyers_pushing"] and va.get("ratio", 0) >= 1.0:
            return "BUY SETUP"
        # WATCH: volume accelerating, not blocked by sellers
        if va["accelerating"] and not bp["sellers_pushing"] and not ob_blocks:
            return "WATCH"
        if ex["exit_warn"]:
            return "CAUTION"
        # Orderbook shows heavy supply above — flag even if quiet
        if ob_blocks:
            return "CAUTION"
        return "QUIET"

    def get_all_signals(self) -> list:
        results = list(self._last_results.values())
        results.sort(key=lambda r: r.get("ticker", ""))
        return results

    def update_all(self, ticks: dict) -> list:
        """Ingest a dict of {ticker: tick_data} and return sorted signals."""
        self._last_results = {}
        for ticker, tick in ticks.items():
            result = self.ingest(ticker, tick)
            self._last_results[ticker] = result
        return self.get_all_signals()



_engine: DayTraderEngine | None = None


def get_engine() -> DayTraderEngine:
    global _engine
    if _engine is None:
        _engine = DayTraderEngine()
    return _engine

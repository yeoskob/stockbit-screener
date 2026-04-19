"""
interceptor.py - Discovers the Stockbit quote API endpoint and captures the
auth token, then saves config.json.

Preferred usage:
    1. Close all Chrome windows.
    2. Launch Chrome with remote debugging enabled (run in cmd.exe, not PowerShell):
       "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222
    3. Log in to Stockbit in that Chrome window.
    4. python interceptor.py

Fallback (if step 1-2 skipped):
    A fresh Chromium window opens. Log in to Stockbit manually.
"""

import asyncio
import json
import os
import re
from pathlib import Path
from playwright.async_api import async_playwright

WATCHLIST = ["BBCA", "BBRI", "TLKM", "ASII", "GOTO", "BMRI", "UNVR", "ICBP", "ADRO", "BYAN"]
CONFIG_PATH = Path(__file__).parent / "config.json"

# Path to your real Chrome user profile — keeps you logged in to Stockbit.
# Change this if Chrome is installed elsewhere or you use a different profile.
CHROME_USER_DATA = Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/User Data"
CHROME_PROFILE = "Default"  # or "Profile 1", "Profile 2", etc.

# Fields that confirm a response contains stock price data
PRICE_FIELDS = {"lastprice", "last_price", "closeprice", "close_price", "price", "lastPrice"}


def looks_like_price_data(body: dict) -> bool:
    if not isinstance(body, dict):
        return False
    flat = json.dumps(body).lower()
    return any(f.lower() in flat for f in PRICE_FIELDS)


async def run():
    captured_token = None
    captured_url_template = None
    sample_response = None

    async with async_playwright() as p:
        context = None

        # 1. Try connecting to an already-running Chrome with --remote-debugging-port=9222
        try:
            import urllib.request
            urllib.request.urlopen("http://localhost:9222/json", timeout=2)
            # Port is open — connect via CDP
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            context = browser.contexts[0] if browser.contexts else await browser.new_context()
            page = context.pages[0] if context.pages else await context.new_page()
            print("[✓] Connected to existing Chrome on port 9222.")
        except Exception as e:
            print(f"  (CDP not available: {e})")

        # 2. Fall back: launch a fresh Chromium (bundled) — user must log in manually
        if context is None:
            print("Could not connect to existing Chrome.")
            print("Opening a fresh browser — please log in to Stockbit when it opens.")
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()

        navigated = False

        captured_orderbook_template = None

        ORDERBOOK_HINTS = ["orderbook", "order-book", "order_book", "bidoffer", "depth"]

        async def handle_response(response):
            nonlocal captured_token, captured_url_template, sample_response, captured_orderbook_template
            if not navigated:
                return

            url = response.url
            if "stockbit.com" not in url:
                return
            if response.status != 200:
                return
            if any(url.endswith(ext) for ext in [".js", ".css", ".png", ".svg", ".ico"]):
                return

            ticker_in_url = next(
                (t for t in WATCHLIST if f"/{t}" in url.upper() or f"={t}" in url.upper()),
                None
            )
            if ticker_in_url is None:
                return

            url_lower = url.lower()
            is_orderbook = any(h in url_lower for h in ORDERBOOK_HINTS)

            try:
                body = await response.json()
                headers = response.request.headers
                auth = headers.get("authorization", "") or headers.get("x-access-token", "")
                if not auth:
                    return

                template_url = url.replace(ticker_in_url, "{ticker}")

                # Capture orderbook endpoint
                if is_orderbook and captured_orderbook_template is None:
                    captured_orderbook_template = template_url
                    if not captured_token:
                        captured_token = auth
                    print(f"[✓] Captured orderbook endpoint: {template_url}")
                    return

                # Capture main price endpoint
                if not is_orderbook and looks_like_price_data(body) and captured_url_template is None:
                    captured_url_template = template_url
                    captured_token = auth
                    sample_response = body
                    print(f"[✓] Captured price endpoint: {template_url}")
                    print(f"[✓] Auth token: {auth[:40]}...")

            except Exception:
                pass

        page.on("response", handle_response)

        print("Opening stockbit.com — please log in...")
        await page.goto("https://stockbit.com")
        print("Waiting 10 seconds for login before navigating to stock pages...")
        await asyncio.sleep(10)

        for i, ticker in enumerate(WATCHLIST):
            if captured_token:
                break
            print(f"Navigating to {ticker}...")
            navigated = True
            await page.goto(f"https://stockbit.com/#/symbol/{ticker}")
            await asyncio.sleep(4)

        if not captured_token:
            print("[!] Could not auto-capture. Printing ALL stockbit.com API calls seen:")
            # Debug pass — show all stockbit calls so user can identify the right one
            async def debug_response(response):
                url = response.url
                if "stockbit.com" in url and response.status == 200:
                    if not any(url.endswith(e) for e in [".js", ".css", ".png", ".svg"]):
                        print(f"  {response.request.method} {url}")
            page.on("response", debug_response)
            print("Waiting 30 more seconds — navigate to a stock page in the browser...")
            await asyncio.sleep(30)

        if captured_token and captured_url_template:
            # Walk through all watchlist tickers to confirm endpoint works
            confirmed_fields = {}
            if sample_response:
                confirmed_fields = _extract_field_map(sample_response)

            config = {
                "endpoint_template": captured_url_template,
                "auth_token": captured_token,
                "field_map": confirmed_fields,
                "watchlist": WATCHLIST,
                "orderbook_template": captured_orderbook_template or "",
            }
            CONFIG_PATH.write_text(json.dumps(config, indent=2))
            print(f"\n[✓] Config saved to {CONFIG_PATH}")
            print(f"    Endpoint: {captured_url_template}")
            print(f"    Fields detected: {list(confirmed_fields.keys())}")
        else:
            print("\n[✗] Failed to capture Stockbit API details.")
            print("    Try running again and logging in within 5 seconds of the browser opening.")
            _save_fallback_config()

        await context.close()


def _extract_field_map(body: dict) -> dict:
    """
    Walk the response JSON and find where key price fields live.
    Returns a flat mapping of our canonical name -> actual JSON path.
    """
    field_map = {}
    CANONICAL = {
        "lastprice": "last_price",
        "last_price": "last_price",
        "closeprice": "last_price",
        "volume": "volume",
        "bid": "bid",
        "offer": "offer",
        "ask": "offer",
        "foreignbuy": "foreign_buy",
        "foreign_buy": "foreign_buy",
        "foreignsell": "foreign_sell",
        "foreign_sell": "foreign_sell",
        "change": "change",
        "changepct": "change_pct",
        "change_pct": "change_pct",
        "percentchange": "change_pct",
    }

    def walk(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                key_lower = k.lower()
                if key_lower in CANONICAL:
                    canonical = CANONICAL[key_lower]
                    if canonical not in field_map:
                        field_map[canonical] = f"{path}.{k}".lstrip(".")
                walk(v, f"{path}.{k}".lstrip("."))
        elif isinstance(obj, list) and obj:
            walk(obj[0], f"{path}[0]")

    walk(body)
    return field_map


def _save_fallback_config():
    """Save a config with placeholder values so poller.py can at least start."""
    config = {
        "endpoint_template": "https://api.stockbit.com/v2.4/ticker/{ticker}",
        "auth_token": "REPLACE_ME",
        "field_map": {
            "last_price": "data.lastprice",
            "volume": "data.volume",
            "bid": "data.bid",
            "offer": "data.offer",
            "foreign_buy": "data.foreignbuy",
            "foreign_sell": "data.foreignsell",
            "change": "data.change",
            "change_pct": "data.changepct",
        },
        "watchlist": WATCHLIST,
        "_note": "Interceptor could not auto-capture. Update endpoint_template and auth_token manually.",
    }
    CONFIG_PATH.write_text(json.dumps(config, indent=2))
    print(f"[!] Fallback config written to {CONFIG_PATH}")
    print("    Edit config.json and set the correct endpoint_template and auth_token.")


if __name__ == "__main__":
    asyncio.run(run())

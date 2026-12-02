"""KXBTC15M window-open price recorder — READ-ONLY, paper research only.

Built 2026-11-26 for queue item 7 (Kalshi 15-min pattern REAL-PRICE
re-score). The stage-1 PASS in RESULTS.md rests entirely on a documented
price PROXY; this recorder captures what Kalshi actually charges at the
open of each 15-minute BTC window so Rule 2 / combined can be re-scored
against real prices.

Design:
- Public Kalshi API only (api.elections.kalshi.com), no account, no API
  keys, no orders, no money. It measures; it never trades.
- Polls the open KXBTC15M market(s) every POLL_SECONDS. Every snapshot
  where the top of book changed is appended to real_prices.jsonl.
- The FIRST snapshot observed within OPEN_WINDOW_SECONDS after a
  market's open_time is also written to window_opens.jsonl — that is the
  "window-open ask" the re-score uses. A first sighting later than that
  is flagged late_first_sight and is NOT a window-open price.
- Settled results are fetched per recorded ticker after close and
  appended once to settlements.jsonl (result yes = BTC up that window,
  no = down). Directions for the pattern rules come from these results,
  which is exactly how the markets themselves settled.
- Also snapshots any open KXBTCD (daily) market's book into
  daily_markets.jsonl for the ~70% favorite test's daily pick pool.

Run:  python3 recorder.py            (loops until Ctrl-C)
      python3 recorder.py --once     (one poll, then exit)
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://api.elections.kalshi.com/trade-api/v2"
POLL_SECONDS = 15
OPEN_WINDOW_SECONDS = 120

SNAP_FILE = os.path.join(HERE, "real_prices.jsonl")
OPEN_FILE = os.path.join(HERE, "window_opens.jsonl")
SETTLE_FILE = os.path.join(HERE, "settlements.jsonl")
DAILY_FILE = os.path.join(HERE, "daily_markets.jsonl")


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def api_get(path):
    req = urllib.request.Request(BASE + path,
                                 headers={"User-Agent": "kxbtc15m-recorder/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_seen(path, key):
    seen = set()
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        seen.add(json.loads(line)[key])
                    except (ValueError, KeyError):
                        pass
    return seen


def append(path, rec):
    with open(path, "a") as f:
        f.write(json.dumps(rec) + "\n")


def snapshot_of(m, observed_at):
    return {
        "ticker": m["ticker"],
        "event_ticker": m.get("event_ticker"),
        "observed_at": observed_at,
        "open_time": m.get("open_time"),
        "close_time": m.get("close_time"),
        "floor_strike": m.get("floor_strike"),
        "yes_ask": float(m["yes_ask_dollars"]) if m.get("yes_ask_dollars") else None,
        "yes_bid": float(m["yes_bid_dollars"]) if m.get("yes_bid_dollars") else None,
        "no_ask": float(m["no_ask_dollars"]) if m.get("no_ask_dollars") else None,
        "no_bid": float(m["no_bid_dollars"]) if m.get("no_bid_dollars") else None,
        "last_price": float(m["last_price_dollars"]) if m.get("last_price_dollars") else None,
        "status": m.get("status"),
        "result": m.get("result") or "",
    }


def poll(state):
    ts = now_iso()
    now = time.time()
    markets = api_get("/markets?series_ticker=KXBTC15M&status=open&limit=10").get("markets", [])
    for m in markets:
        snap = snapshot_of(m, ts)
        state["tickers"].add(snap["ticker"])
        book_key = (snap["ticker"], snap["yes_ask"], snap["yes_bid"],
                    snap["no_ask"], snap["no_bid"])
        if book_key != state["last_book"].get(snap["ticker"]):
            state["last_book"][snap["ticker"]] = book_key
            append(SNAP_FILE, snap)
        if snap["ticker"] not in state["opens_done"]:
            open_ts = datetime.strptime(snap["open_time"], "%Y-%m-%dT%H:%M:%SZ") \
                .replace(tzinfo=timezone.utc).timestamp()
            delay = now - open_ts
            rec = dict(snap)
            rec["seconds_after_open"] = round(delay, 1)
            rec["is_window_open_price"] = 0 <= delay <= OPEN_WINDOW_SECONDS
            append(OPEN_FILE, rec)
            state["opens_done"].add(snap["ticker"])
    # Daily BTC market snapshot (favorite-test pick pool), once per poll.
    try:
        daily = api_get("/markets?series_ticker=KXBTCD&status=open&limit=20").get("markets", [])
        for m in daily:
            snap = snapshot_of(m, ts)
            book_key = (snap["ticker"], snap["yes_ask"], snap["yes_bid"],
                        snap["no_ask"], snap["no_bid"])
            if book_key != state["last_book"].get(snap["ticker"]):
                state["last_book"][snap["ticker"]] = book_key
                append(DAILY_FILE, snap)
    except Exception as e:  # daily pool is auxiliary; never kill the main loop
        print(f"{ts} daily snapshot failed: {e}", flush=True)
    # Settlement sweep: recorded 15M tickers past close with no result yet.
    for ticker in list(state["tickers"]):
        if ticker in state["settled_done"]:
            continue
        try:
            m = api_get(f"/markets/{ticker}").get("market", {})
        except Exception:
            continue
        if m.get("result") in ("yes", "no"):
            append(SETTLE_FILE, {
                "ticker": ticker,
                "event_ticker": m.get("event_ticker"),
                "open_time": m.get("open_time"),
                "close_time": m.get("close_time"),
                "floor_strike": m.get("floor_strike"),
                "result": m["result"],
                "direction": "up" if m["result"] == "yes" else "down",
                "recorded_at": ts,
            })
            state["settled_done"].add(ticker)


def main():
    once = "--once" in sys.argv
    state = {
        "opens_done": load_seen(OPEN_FILE, "ticker"),
        "settled_done": load_seen(SETTLE_FILE, "ticker"),
        "tickers": load_seen(SNAP_FILE, "ticker") | load_seen(OPEN_FILE, "ticker"),
        "last_book": {},
    }
    print(f"{now_iso()} recorder start (once={once})", flush=True)
    while True:
        try:
            poll(state)
        except Exception as e:
            print(f"{now_iso()} poll failed: {type(e).__name__}: {e}", flush=True)
            if once:
                raise
        if once:
            break
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()

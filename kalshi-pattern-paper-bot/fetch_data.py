"""Fetch public 15-minute BTC candles from the Coinbase Exchange public API.

No API key, no account. Stdlib only. Caches to data/btc_15m.json as a list of
[unix_ts, open, close] sorted ascending. Coinbase candle format is
[time, low, high, open, close, volume]; max 300 candles per request, so we
paginate in 300-candle (75-hour) chunks.
"""
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = "https://api.exchange.coinbase.com/products/BTC-USD/candles"
GRANULARITY = 900  # 15 minutes
CHUNK = 300        # max candles per request

START = datetime(2026, 7, 25, tzinfo=timezone.utc)
END = datetime(2026, 11, 25, tzinfo=timezone.utc)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "btc_15m.json")


def fetch_chunk(start, end):
    url = (f"{BASE}?granularity={GRANULARITY}"
           f"&start={start.strftime('%Y-%m-%dT%H:%M:%SZ')}"
           f"&end={end.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    req = urllib.request.Request(url, headers={"User-Agent": "kalshi-pattern-paper-bot/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    by_ts = {}
    step = timedelta(seconds=GRANULARITY * CHUNK)
    t = START
    while t < END:
        chunk_end = min(t + step, END)
        rows = fetch_chunk(t, chunk_end)
        for r in rows:
            ts, _low, _high, o, c, _vol = r
            by_ts[int(ts)] = [int(ts), float(o), float(c)]
        print(f"{t.date()} .. {chunk_end.date()}: {len(rows)} candles, total {len(by_ts)}")
        t = chunk_end
        time.sleep(0.35)  # be polite to a public endpoint
    candles = [by_ts[k] for k in sorted(by_ts)]
    with open(OUT, "w") as f:
        json.dump(candles, f)
    first = datetime.fromtimestamp(candles[0][0], tz=timezone.utc)
    last = datetime.fromtimestamp(candles[-1][0], tz=timezone.utc)
    print(f"Saved {len(candles)} candles: {first} .. {last} -> {OUT}")


if __name__ == "__main__":
    main()

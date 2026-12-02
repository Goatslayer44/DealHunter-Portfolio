"""Re-score the Kalshi 15-min pattern against REAL recorded prices.

Queue item 7. Joins three recorder logs in this folder:
- window_opens.jsonl  — the ask actually quoted at each window's open
  (only rows with is_window_open_price true are honest open prices)
- settlements.jsonl   — how each window actually settled (yes=up)

Signals use settled directions of the two prior windows, exactly the
frozen rules from GAUNTLET.md: Rule 1 (prev down -> bet DOWN), Rule 2
(prev two down -> bet UP, wins ties in combined). Scoring uses the same
stake (~$10), the recorded ask for the bet side, and the same Kalshi
taker fee (ceil to cent of 0.07 x C x P x (1-P)).

Frozen bar (GAUNTLET.md): combined net > 0 full window AND > 0 on the
most recent 25% holdout AND >= 100 signals. With fewer real-priced
signals than that, the honest verdict is INSUFFICIENT DATA — the
recorder keeps accruing windows until the bar can actually be judged.

PAPER ONLY. No account, no keys, no orders.
"""
import json
import math
import os
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
OPEN_FILE = os.path.join(HERE, "window_opens.jsonl")
SETTLE_FILE = os.path.join(HERE, "settlements.jsonl")
OUT_FILE = os.path.join(HERE, "REALPRICE-RESULTS.md")
STAKE = 10.0


def load_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    return rows


def kalshi_fee(contracts, price):
    raw = 0.07 * contracts * price * (1.0 - price)
    return math.ceil(round(raw, 10) * 100) / 100.0


def score(bets):
    """bets: list of dicts {ask, win}. Returns stats dict."""
    s = {"signals": 0, "wins": 0, "net": 0.0, "fees": 0.0, "ask_sum": 0.0}
    for b in bets:
        ask = b["ask"]
        if ask is None or ask <= 0 or ask >= 1:
            continue
        c = max(1, int(STAKE // ask))
        fee = kalshi_fee(c, ask)
        payout = float(c) if b["win"] else 0.0
        s["signals"] += 1
        s["wins"] += 1 if b["win"] else 0
        s["fees"] += fee
        s["ask_sum"] += ask
        s["net"] += payout - c * ask - fee
    return s


def main():
    opens = {r["ticker"]: r for r in load_jsonl(OPEN_FILE)
             if r.get("is_window_open_price")}
    all_opens = load_jsonl(OPEN_FILE)
    settled = load_jsonl(SETTLE_FILE)
    settled.sort(key=lambda r: r["open_time"])
    by_ticker = {r["ticker"]: r for r in settled}

    r1_bets, r2_bets, comb_bets = [], [], []
    skipped_no_price = 0
    for i, w in enumerate(settled):
        if i < 2:
            continue
        prev1, prev2 = settled[i - 1], settled[i - 2]
        # Windows must be consecutive 15-min slots to form a pattern.
        t = datetime.strptime(w["open_time"], "%Y-%m-%dT%H:%M:%SZ")
        t1 = datetime.strptime(prev1["open_time"], "%Y-%m-%dT%H:%M:%SZ")
        t2 = datetime.strptime(prev2["open_time"], "%Y-%m-%dT%H:%M:%SZ")
        if (t - t1).total_seconds() != 900 or (t1 - t2).total_seconds() != 900:
            continue
        op = opens.get(w["ticker"])
        if op is None:
            skipped_no_price += 1
            continue
        up = w["direction"] == "up"
        if prev1["direction"] == "down":
            r1_bets.append({"ask": op["no_ask"], "win": not up})
            comb = {"ask": op["no_ask"], "win": not up}
            if prev2["direction"] == "down":
                r2_bets.append({"ask": op["yes_ask"], "win": up})
                comb = {"ask": op["yes_ask"], "win": up}  # Rule 2 wins ties
            comb_bets.append(comb)
        elif prev2["direction"] == "down" and prev1["direction"] == "down":
            pass  # unreachable; kept for symmetry with GAUNTLET rules

    lines = []
    lines.append("# REAL-PRICE RE-SCORE — Kalshi 15-Minute BTC Pattern")
    lines.append("")
    lines.append(f"Run: {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} "
                 "(paper only — no account, no keys, no orders)")
    lines.append("")
    lines.append(f"Recorder coverage: {len(all_opens)} first-sightings, "
                 f"{len(opens)} true window-open prices "
                 f"(<=120s after open), {len(settled)} settled windows, "
                 f"{skipped_no_price} settled pattern windows skipped for "
                 f"lack of a recorded open price.")
    lines.append("")
    lines.append("| Strategy | Real-priced signals | Hit rate | Avg ask | Net after fees |")
    lines.append("|---|---:|---:|---:|---:|")
    results = {}
    for name, bets in [("Rule 1 — Continuation", r1_bets),
                       ("Rule 2 — The turn", r2_bets),
                       ("COMBINED (R2 wins ties)", comb_bets)]:
        s = score(bets)
        results[name] = (bets, s)
        hr = (100.0 * s["wins"] / s["signals"]) if s["signals"] else 0.0
        avg = (s["ask_sum"] / s["signals"]) if s["signals"] else 0.0
        lines.append(f"| {name} | {s['signals']} | {hr:.1f}% | {avg:.3f} | ${s['net']:,.2f} |")
    lines.append("")
    comb_bets_list, comb = results["COMBINED (R2 wins ties)"]
    n = comb["signals"]
    if n >= 100:
        cut = int(n * 0.75)
        hold = score(comb_bets_list[cut:])
        passed = comb["net"] > 0 and hold["net"] > 0
        lines.append(f"## Frozen-bar check: {n} signals, full net "
                     f"${comb['net']:,.2f}, holdout (last 25%) net "
                     f"${hold['net']:,.2f}")
        lines.append("")
        lines.append(f"## VERDICT: {'PASS — stage 1 only' if passed else 'FAIL — line dead at real prices'}")
    else:
        lines.append(f"## VERDICT: INSUFFICIENT DATA — {n} real-priced "
                     f"combined signals recorded; the frozen bar needs "
                     f">= 100 signals plus positive full-window and "
                     f"holdout nets. No verdict is claimed. The recorder "
                     f"keeps accruing windows; this file is regenerated "
                     f"each run.")
    lines.append("")
    lines.append("Reminder: the proxy stage-1 PASS (+$9,109.91) is NOT "
                 "evidence about real prices. Only this file's numbers "
                 "are real-priced, and only for the windows counted above.")
    text = "\n".join(lines) + "\n"
    with open(OUT_FILE, "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()

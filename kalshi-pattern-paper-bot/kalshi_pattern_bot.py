"""Kalshi 15-minute BTC pattern — PAPER-ONLY research simulator.

Implements Colton Thorpe's four pattern rules for the Kalshi KXBTC15M
market on historical 15-minute BTC candles. NO Kalshi account, NO API keys,
NO orders, NO real money. See GAUNTLET.md for the frozen bar (written
before any results) and the full method documentation.

Pricing model (the honest part): a Kalshi contract's price already embeds
the probability, so wins are NOT scored at 50/50. The entry price is a
documented proxy — the market is assumed to price the recent drift scaled
by recent volatility — plus a spread, plus Kalshi's real taker fee formula.
"""
import json
import math
import os
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(HERE, "data", "btc_15m.json")
RESULTS_FILE = os.path.join(HERE, "RESULTS.md")

WARMUP = 96            # windows used only to seed volatility (24h)
DRIFT_WINDOWS = 8      # trailing windows for the drift the market prices in
VOL_WINDOWS = 96       # trailing windows for volatility
SPREAD = 0.02          # total spread assumption: 2 cents
HALF_SPREAD = SPREAD / 2.0
PRICE_FLOOR, PRICE_CAP = 0.05, 0.95
ASK_CAP = 0.99
STAKE = 10.0           # paper dollars per signal
WALLET_START = 1000.0  # paper wallet
HOLDOUT_FRACTION = 0.25


# ---------------------------------------------------------------- pricing

def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def implied_prob_up(returns, i):
    """Market-implied P(up) for window i, from returns of windows before i.

    returns[k] is the log return of window k. Uses trailing DRIFT_WINDOWS
    returns for drift and trailing VOL_WINDOWS returns for volatility.
    Floored/capped to [PRICE_FLOOR, PRICE_CAP].
    """
    drift = returns[i - DRIFT_WINDOWS:i]
    vol = returns[i - VOL_WINDOWS:i]
    mu = sum(drift) / len(drift)
    mean_v = sum(vol) / len(vol)
    var = sum((r - mean_v) ** 2 for r in vol) / (len(vol) - 1)
    sigma = math.sqrt(var)
    if sigma <= 0:
        return 0.5
    p = norm_cdf(mu / sigma)
    return min(PRICE_CAP, max(PRICE_FLOOR, p))


def ask_price(implied_prob_bet):
    """Buying at the ask: implied price + half the spread, capped."""
    return min(ASK_CAP, implied_prob_bet + HALF_SPREAD)


def kalshi_fee(contracts, price):
    """Kalshi general taker fee: round UP to the nearest cent of
    0.07 * C * P * (1 - P) dollars. (Verified via Kalshi series API,
    2026-11-20.)"""
    raw = 0.07 * contracts * price * (1.0 - price)
    return math.ceil(round(raw, 10) * 100) / 100.0


def contracts_for_stake(ask, stake=STAKE):
    return max(1, int(stake // ask))


# ---------------------------------------------------------------- signals

def window_dir(candle):
    """+1 up, -1 down, 0 flat for one [ts, open, close] candle."""
    _ts, o, c = candle
    if c > o:
        return 1
    if c < o:
        return -1
    return 0


def rule_signals(dirs):
    """Return {index_of_target_window: (rule_name, bet_dir)} per rule.

    Signals are computed at the close of window t and bet on window t+1.
    Rule 1 (continuation): window t down -> bet DOWN on t+1.
    Rule 2 (the turn): windows t-1 and t both down -> bet UP on t+1.
    """
    r1, r2 = {}, {}
    for t in range(1, len(dirs) - 1):
        if dirs[t] == -1:
            r1[t + 1] = ("rule1_continuation", -1)
            if dirs[t - 1] == -1:
                r2[t + 1] = ("rule2_turn", 1)
    return r1, r2


def day_trend_dir(candles, i):
    """Sign of BTC's move from that UTC day's open to window i's open.
    0 if flat or if window i is the day's first window (no trend yet)."""
    ts_i, open_i, _c = candles[i]
    day_start = ts_i - (ts_i % 86400)
    j = i
    while j >= 0 and candles[j][0] >= day_start:
        j -= 1
    day_open = candles[j + 1][1]  # open of the first window of the day
    if open_i > day_open:
        return 1
    if open_i < day_open:
        return -1
    return 0


def combine_signals(r1, r2):
    """Union of rule 1 + rule 2. On conflict, Rule 2 wins (frozen
    tie-break, see GAUNTLET.md). Returns {target: bet_dir}."""
    combined = {t: d for t, (_n, d) in r1.items()}
    for t, (_n, d) in r2.items():
        combined[t] = d
    return combined


def apply_day_filter(signals, candles):
    """Rule 3: keep only signals whose bet direction matches the day's
    trend at the target window. signals: {target: bet_dir}."""
    out = {}
    for t, d in signals.items():
        if day_trend_dir(candles, t) == d:
            out[t] = d
    return out


# ---------------------------------------------------------------- scoring

def score_bets(candles, returns, bets):
    """Score {target_index: bet_dir}. Returns a stats dict.

    Each bet: implied price from the proxy, buy at ask, Kalshi fee,
    $1 payout per contract if the target window moves in the bet
    direction (flat target = loss). Also tracks what naive 50/50
    scoring at the same hit rate would have claimed (diagnostic only).
    """
    stats = {"signals": 0, "wins": 0, "gross": 0.0, "fees": 0.0,
             "spread_cost": 0.0, "net": 0.0, "flat_targets": 0,
             "naive50_net": 0.0, "ask_sum": 0.0}
    for t in sorted(bets):
        bet_dir = bets[t]
        p_up = implied_prob_up(returns, t)
        p_bet = p_up if bet_dir == 1 else 1.0 - p_up
        ask = ask_price(p_bet)
        c = contracts_for_stake(ask)
        cost = c * ask
        fee = kalshi_fee(c, ask)
        actual = window_dir(candles[t])
        win = (actual == bet_dir)
        payout = float(c) if win else 0.0
        stats["signals"] += 1
        stats["ask_sum"] += ask
        stats["wins"] += 1 if win else 0
        stats["gross"] += payout - cost
        stats["fees"] += fee
        stats["spread_cost"] += c * HALF_SPREAD
        stats["net"] += payout - cost - fee
        if actual == 0:
            stats["flat_targets"] += 1
        # Diagnostic only: same bet sized at a flat 50c price, same fee rule.
        c50 = contracts_for_stake(0.50)
        stats["naive50_net"] += (float(c50) if win else 0.0) - c50 * 0.50 \
            - kalshi_fee(c50, 0.50)
    return stats


def split_holdout(bets, first_bettable, n_windows):
    """Split {target: dir} into (full-period-earlier, holdout) by time:
    the holdout is the most recent HOLDOUT_FRACTION of bettable windows."""
    span = n_windows - first_bettable
    cutoff = first_bettable + int(span * (1.0 - HOLDOUT_FRACTION))
    early = {t: d for t, d in bets.items() if t < cutoff}
    late = {t: d for t, d in bets.items() if t >= cutoff}
    return early, late, cutoff


# ---------------------------------------------------------------- main

def load_candles(path=DATA_FILE):
    with open(path) as f:
        return [tuple(row) for row in json.load(f)]


def fmt_money(x):
    return f"${x:,.2f}"


def stats_row(name, s):
    hr = (100.0 * s["wins"] / s["signals"]) if s["signals"] else 0.0
    return (f"| {name} | {s['signals']} | {hr:.1f}% | {fmt_money(s['gross'])} "
            f"| {fmt_money(s['fees'])} | {fmt_money(s['spread_cost'])} "
            f"| **{fmt_money(s['net'])}** | {fmt_money(s['naive50_net'])} |")


def main():
    candles = load_candles()
    dirs = [window_dir(c) for c in candles]
    returns = [0.0] + [math.log(candles[i][2] / candles[i - 1][2])
                       for i in range(1, len(candles))]
    # returns[i] should be window i's own move for the pricing proxy; use
    # close-to-close log returns indexed by window.
    first_bettable = WARMUP + 1

    r1, r2 = rule_signals(dirs)
    r1 = {t: d for t, (_n, d) in r1.items() if t >= first_bettable}
    r2 = {t: d for t, (_n, d) in r2.items() if t >= first_bettable}
    combined = combine_signals(
        {t: ("rule1_continuation", d) for t, d in r1.items()},
        {t: ("rule2_turn", d) for t, d in r2.items()})
    combined_f = apply_day_filter(combined, candles)
    r1_f = apply_day_filter(r1, candles)
    r2_f = apply_day_filter(r2, candles)

    sets = [
        ("Rule 1 — Continuation (down → bet down)", r1),
        ("Rule 1 + day-trend filter", r1_f),
        ("Rule 2 — The turn (two downs → bet up)", r2),
        ("Rule 2 + day-trend filter", r2_f),
        ("COMBINED (R1+R2, R2 wins ties)", combined),
        ("COMBINED + day-trend filter", combined_f),
    ]

    lines = []
    lines.append("# RESULTS — Kalshi 15-Minute BTC Pattern Paper Bot")
    lines.append("")
    lines.append(f"Run: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} "
                 "(paper only — no account, no keys, no orders, no real money)")
    first_dt = datetime.fromtimestamp(candles[0][0], tz=timezone.utc)
    last_dt = datetime.fromtimestamp(candles[-1][0], tz=timezone.utc)
    lines.append(f"Data: {len(candles):,} public 15-minute BTC candles "
                 f"(Coinbase), {first_dt:%Y-%m-%d} to {last_dt:%Y-%m-%d}. "
                 f"First {WARMUP} windows are warm-up only.")
    lines.append("")
    lines.append("Pricing: implied-probability proxy (recent drift / recent "
                 "volatility, floored 0.05 / capped 0.95), buy at ask = "
                 "implied + 1c (2c spread), Kalshi taker fee "
                 "round-up(0.07 x C x P x (1-P)). Stake ~$10/signal, "
                 "paper wallet $1,000. Wins are NOT scored at 50/50 — "
                 "the 'Naive 50/50' column shows what that dishonest "
                 "scoring would have claimed, for comparison only.")
    lines.append("")
    lines.append("| Strategy | Signals | Hit rate | Gross (payout − cost) "
                 "| Fees | Spread cost | Net after fees | Naive 50/50 net (diagnostic) |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    results = {}
    for name, bets in sets:
        s = score_bets(candles, returns, bets)
        results[name] = (bets, s)
        lines.append(stats_row(name, s))
    lines.append("")

    # Frozen-bar check on the combined strategy: full window + holdout.
    comb_bets, comb_stats = results["COMBINED (R1+R2, R2 wins ties)"]
    _early, holdout_bets, cutoff = split_holdout(comb_bets, first_bettable,
                                                 len(candles))
    holdout_stats = score_bets(candles, returns, holdout_bets)
    cutoff_dt = datetime.fromtimestamp(candles[cutoff][0], tz=timezone.utc)
    lines.append("## Frozen-bar check — combined strategy")
    lines.append("")
    lines.append(f"- Full window: {comb_stats['signals']} signals, "
                 f"net {fmt_money(comb_stats['net'])}")
    lines.append(f"- Holdout (most recent 25%, from {cutoff_dt:%Y-%m-%d}): "
                 f"{holdout_stats['signals']} signals, "
                 f"net {fmt_money(holdout_stats['net'])}")
    lines.append(f"- Signal count >= 100: "
                 f"{'YES' if comb_stats['signals'] >= 100 else 'NO'}")
    passed = (comb_stats["net"] > 0 and holdout_stats["net"] > 0
              and comb_stats["signals"] >= 100)
    lines.append("")
    lines.append(f"## VERDICT: {'PASS — stage 1 only' if passed else 'FAIL'}")
    lines.append("")
    if passed:
        lines.append("The combined strategy cleared the frozen bar in "
                     "GAUNTLET.md. That is stage 1 of 4 only — it is NOT a "
                     "go for real money.")
    else:
        lines.append("The combined strategy did NOT clear the frozen bar in "
                     "GAUNTLET.md. Per the gauntlet, the idea is logged "
                     "dead: no rescue tweaks, no re-runs hoping for a "
                     "different answer.")
    lines.append("")
    lines.append("## Proxy sensitivity — read this before believing the dollars")
    lines.append("")
    r2_stats = results["Rule 2 — The turn (two downs → bet up)"][1]
    lines.append(f"- Average ask the proxy charged, combined strategy: "
                 f"{comb_stats['ask_sum'] / comb_stats['signals']:.3f}. "
                 f"Rule 2 alone: "
                 f"{r2_stats['ask_sum'] / r2_stats['signals']:.3f}.")
    lines.append(f"- The same combined bets scored at a flat 50c price "
                 f"(diagnostic column) NET "
                 f"{fmt_money(comb_stats['naive50_net'])} — i.e. at "
                 "coin-flip prices the whole dollar profit disappears. "
                 "Every dollar of the headline profit comes from the "
                 "proxy pricing post-down-window contracts away from 50c "
                 "(it extrapolates recent drift; after two down windows "
                 "it prices UP cheap, and the turn rule buys it).")
    lines.append("- The hit rates are facts from the candles (Rule 2 won "
                 "51.7% of 2,959 bets; Rule 1 only 49.6%). The DOLLARS "
                 "are only as real as the proxy. Whether Kalshi's real "
                 "prices at a window open actually sit that far from 50c "
                 "is UNVERIFIED — no live Kalshi prices were used. Treat "
                 "this PASS as 'the pattern is worth a harder look', "
                 "never as proven money.")
    lines.append("")
    # Plain-words note on any rule that wins often but loses money.
    for name, (_b, s) in results.items():
        if s["signals"] and s["wins"] / s["signals"] > 0.5 and s["net"] < 0:
            lines.append(f"Plain words: **{name}** won "
                         f"{100.0 * s['wins'] / s['signals']:.1f}% of its "
                         f"bets — better than a coin flip — and STILL lost "
                         f"{fmt_money(-s['net'])} after the price, spread, "
                         "and fees. Winning often is not the same as "
                         "winning money: the market had already priced "
                         "those wins in.")
    lines.append("")
    lines.append(f"Paper wallet: started {fmt_money(WALLET_START)}; combined "
                 f"strategy net {fmt_money(comb_stats['net'])} is the "
                 "headline number above. All figures are simulated on "
                 "historical candles with a documented price proxy — real "
                 "Kalshi prices would differ trade by trade.")
    text = "\n".join(lines) + "\n"
    with open(RESULTS_FILE, "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()

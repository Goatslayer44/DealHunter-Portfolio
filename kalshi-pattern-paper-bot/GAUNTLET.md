# GAUNTLET — Kalshi 15-Minute BTC Pattern Paper Bot

Written: 2026-11-25, BEFORE any simulation results were produced.
This bar is frozen. It does not move after the numbers come in.

## What this is

A research simulator for Colton Thorpe's own hypothesis about the Kalshi
KXBTC15M market (15-minute BTC up/down contracts). PAPER ONLY. No Kalshi
account, no API keys, no orders, no real money. Offline historical data only.

This is a NEW claim with its own gauntlet. It does NOT reopen the Kalshi
maker line, which was scored FAIL and closed on 2026-11-23 (Window A,
net −$1.61 in both scorings). It does not touch the taker-arbitrage line
(closed 2026-11-20, zero net-positive) or the parked LLM-probability bot.

## The hypothesis — Colton's four rules

Each rule is measured SEPARATELY, and the rules are also measured together.

1. **Continuation:** after a down 15-minute window, the next window stays down.
2. **The turn:** after two consecutive down windows, the next window goes up.
3. **Day-trend filter:** only take signals aligned with the day's overall
   BTC trend (an up day allows only UP bets, a down day only DOWN bets).
4. **Selectivity:** only bet when a rule's pattern shows — never every window.

Rules 1 and 2 can fire on the same window in opposite directions (two downs
in a row satisfies both). In the combined strategy, Rule 2 (the more specific
pattern) takes precedence. This tie-break is fixed here, before results.

## Pricing honesty — the part that decides everything

A Kalshi contract's market price already embeds the probability. A rule that
"wins 55% of the time" still loses money if the market charged 60¢ for those
bets. This bot therefore does NOT score wins at 50/50.

**Implied-price proxy (documented, deliberately simple):** at the open of the
target window, the market's implied probability of UP is modeled as

    P(up) = Φ( μ_recent / σ_recent )

where μ_recent is the mean log return of the trailing 8 windows (2 hours),
σ_recent is the standard deviation of log returns over the trailing 96
windows (24 hours), and Φ is the standard normal CDF. In words: the market
is assumed to price in the recent drift, scaled by recent volatility.
P is floored at 0.05 and capped at 0.95. The implied probability of the bet
direction is P(up) for an UP bet, 1 − P(up) for a DOWN bet.

**Spread:** the bot buys at the ask = implied price + half-spread.
Default spread is 2 cents, so the ask is implied + $0.01, capped at $0.99.

**Kalshi taker fee:** the general fee formula verified via Kalshi's series
API on 2026-11-20:

    fee = round UP to the nearest cent of ( 0.07 × C × P × (1 − P) ) dollars

where C = number of contracts and P = the (ask) price paid.

**Stake:** paper wallet $1,000, fixed ~$10 per signal:
C = max(1, floor(10 / ask)) whole contracts; cost = C × ask; fee as above.
A winning contract pays $1. A target window that closes exactly flat
(close == open) counts as a LOSS for either direction (documented; rare).

A naive 50/50-scored hit rate is reported in RESULTS.md ONLY as a labeled
diagnostic, to show what the dishonest scoring would have claimed. It is
never the verdict basis.

## THE FROZEN BAR

The combined strategy (Rules 1+2 with the Rule 2 tie-break, selectivity on)
is interesting ONLY if ALL of the following hold:

- Net P&L after spread + fees is **positive on the full window**, AND
- Net P&L after spread + fees is **positive on the most recent 25% holdout**, AND
- The combined strategy produced **at least 100 signals**.

If any one of those fails, the verdict is **FAIL** and the idea is logged
dead — no rescue tweaks, no re-runs hoping for a different answer.

Per-rule results (signals, hit rate, gross, fees, spread cost, net) are
reported separately regardless of the combined verdict. A rule can win
often and still lose money against the price; RESULTS.md must say so
plainly when that happens.

## Data

Public historical 15-minute BTC candles (Coinbase Exchange public API,
no key), cached under `data/`. Warm-up: the first 96 windows are used only
to seed volatility and are never bet on. The holdout is the most recent
25% of bettable windows, by time.

## ADDENDUM — Real-price re-score (item 7), written 2026-11-26 BEFORE any real price was scored

The combined strategy and Rule 2 are re-scored against REAL KXBTC15M
window-open asks recorded by recorder.py in this folder (public API,
read-only). Same stake (~$10), same fee formula, same frozen bar as
above: combined net > 0 on the full real-priced window AND > 0 on the
most recent 25% holdout AND >= 100 real-priced signals. Fewer than 100
real-priced signals = INSUFFICIENT DATA, no verdict claimed either way.
If the bar fails at real prices, the line is logged dead next to the
maker line. The proxy PASS above is not evidence about real prices.

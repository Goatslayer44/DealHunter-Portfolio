# RESULTS — Kalshi 15-Minute BTC Pattern Paper Bot

Run: 2026-11-26 03:13 UTC (paper only — no account, no keys, no orders, no real money)
Data: 11,809 public 15-minute BTC candles (Coinbase), 2026-07-25 to 2026-11-25. First 96 windows are warm-up only.

Pricing: implied-probability proxy (recent drift / recent volatility, floored 0.05 / capped 0.95), buy at ask = implied + 1c (2c spread), Kalshi taker fee round-up(0.07 x C x P x (1-P)). Stake ~$10/signal, paper wallet $1,000. Wins are NOT scored at 50/50 — the 'Naive 50/50' column shows what that dishonest scoring would have claimed, for comparison only.

| Strategy | Signals | Hit rate | Gross (payout − cost) | Fees | Spread cost | Net after fees | Naive 50/50 net (diagnostic) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rule 1 — Continuation (down → bet down) | 5961 | 49.6% | $-214.89 | $1,904.30 | $1,159.28 | **$-2,119.19** | $-2,516.35 |
| Rule 1 + day-trend filter | 3261 | 49.6% | $-3,295.75 | $950.18 | $573.29 | **$-4,245.93** | $-1,411.35 |
| Rule 2 — The turn (two downs → bet up) | 2959 | 51.7% | $8,563.14 | $1,131.58 | $727.40 | **$7,431.56** | $-25.65 |
| Rule 2 + day-trend filter | 1127 | 52.0% | $996.11 | $390.37 | $231.13 | **$605.74** | $55.55 |
| COMBINED (R1+R2, R2 wins ties) | 5961 | 51.4% | $11,265.56 | $2,155.65 | $1,352.71 | **$9,109.91** | $-456.35 |
| COMBINED + day-trend filter | 2582 | 51.4% | $558.68 | $843.98 | $501.17 | **$-285.30** | $-163.70 |

## Frozen-bar check — combined strategy

- Full window: 5961 signals, net $9,109.91
- Holdout (most recent 25%, from 2026-10-25): 1551 signals, net $2,213.08
- Signal count >= 100: YES

## VERDICT: PASS — stage 1 only

The combined strategy cleared the frozen bar in GAUNTLET.md. That is stage 1 of 4 only — it is NOT a go for real money.

## Proxy sensitivity — read this before believing the dollars

- Average ask the proxy charged, combined strategy: 0.479. Rule 2 alone: 0.449.
- The same combined bets scored at a flat 50c price (diagnostic column) NET $-456.35 — i.e. at coin-flip prices the whole dollar profit disappears. Every dollar of the headline profit comes from the proxy pricing post-down-window contracts away from 50c (it extrapolates recent drift; after two down windows it prices UP cheap, and the turn rule buys it).
- The hit rates are facts from the candles (Rule 2 won 51.7% of 2,959 bets; Rule 1 only 49.6%). The DOLLARS are only as real as the proxy. Whether Kalshi's real prices at a window open actually sit that far from 50c is UNVERIFIED — no live Kalshi prices were used. Treat this PASS as 'the pattern is worth a harder look', never as proven money.

Plain words: **COMBINED + day-trend filter** won 51.4% of its bets — better than a coin flip — and STILL lost $285.30 after the price, spread, and fees. Winning often is not the same as winning money: the market had already priced those wins in.

Paper wallet: started $1,000.00; combined strategy net $9,109.91 is the headline number above. All figures are simulated on historical candles with a documented price proxy — real Kalshi prices would differ trade by trade.

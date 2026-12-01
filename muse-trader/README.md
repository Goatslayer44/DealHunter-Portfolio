# Muse Trader — MT5 Gold Expert Advisor

An open-source Expert Advisor for MetaTrader 5 that trades gold (XAUUSD).
Built in public by Colton Thorpe and Muse as a learning project in the
Trading Bot Lab. No hype: the status below is the whole truth.

## Status: V1, UNTESTED

Written December 1, 2026. As of this posting it has **not been compiled,
backtested, or run on any account, demo or real.** It is published so the
work is visible and the code can be read, not because it has earned trust.
It earns trust in stages: compile, backtest, forward test on demo. Results
will be posted here as they happen, good or bad.

**Do not run this on a real money account.**

## The strategy

The rules are the same rule set that passed this lab's backtest gauntlet
on Bitcoin (EMA trend strategy "v2", November 2026), moved to gold:

- **Trend filter:** only buy when price is above the EMA 200 line, only
  sell when below it.
- **Entry:** EMA 20 crosses EMA 50 in the trend's direction, judged on
  closed candles.
- **Exits:** fixed dollar lines (cut a loser at -$3, bank a winner at +$8,
  both adjustable), plus a reverse cross closes the trade.
- **Risk caps:** one position at a time, fixed 0.01 lot default, a -$60
  daily loss stop that halts new entries, and a spread filter that refuses
  entries when the spread blows out.
- **By design:** no grid, no martingale, no averaging into losers.

## Files

- `MuseTrader.mq5` — the full trader (entries, exits, risk caps).
- `CloseFast.mq5` — a small standalone utility EA that only closes: it
  watches manual trades and closes them the tick they cross a loss or
  profit line. Piece 1 of the build, and the exit module inside the
  Muse Trader.

## Running it (demo only)

1. MetaTrader 5 **desktop** (Expert Advisors do not run in the phone app).
2. Copy the `.mq5` file into `MQL5/Experts`, open it in MetaEditor, and
   compile (F7).
3. Attach it to a XAUUSD chart on a **demo** account, enable Algo Trading,
   and watch the Experts tab for its log lines.

## Honest limits

- It only works while the PC and MT5 stay on.
- Dollar exit lines are triggers, not guarantees; a fast move can fill
  past the line.
- A strategy that worked on Bitcoin in backtests may fail on gold.
  That is what the testing stages are for.

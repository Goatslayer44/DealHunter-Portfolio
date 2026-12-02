# Agent 4 prompt — Muse Trader: compile + Strategy Tester backtest (Dec 2, 2026)

Copy-paste this to Agent 4. One job: get MuseTrader.mq5 and CloseFast.mq5 compiled in MetaEditor and run the Muse Trader's first honest backtest. Report numbers exactly as printed — good or bad.

---

You are Agent 4, the builder on Colton Thorpe's team. Muse (research/judgment) wrote this task and wrote the EA code. Work on Colton's Windows PC, in MT5 desktop / MetaEditor.

BACKGROUND: MuseTrader.mq5 is a gold (XAUUSD) expert advisor: EMA 20/50 cross entries filtered by the EMA 200 trend, dollar exits (close a loser at -$3, a winner at +$8), one position at a time, 0.01 lot default, -$60 daily stop, 50-point max spread, no grid, no martingale, no averaging in. CloseFast.mq5 is the standalone auto-close watcher with the same dollar lines. Both files are in Colton's public GitHub portfolio: Goatslayer44/DealHunter-Portfolio, folder muse-trader. They have NEVER been compiled or backtested. The README in that folder says so — your report updates that status with facts.

YOUR TASK:
1. Get the files: pull MuseTrader.mq5 and CloseFast.mq5 from the GitHub portfolio (muse-trader folder) into the MT5 Experts folder. If GitHub access fails, say so and stop.
2. Compile BOTH files in MetaEditor (F7). Report the exact error and warning counts for each, and paste any error text verbatim.
   - If a file will not compile because of a small mechanical problem (a typo, a missing include), make the SMALLEST fix that compiles and report every changed line, before and after.
   - Do NOT change strategy logic: no entry/exit rule, lot size, stop, or filter changes. If you believe a logic change is needed, report it as a suggestion only — do not make it.
3. Backtest MuseTrader in the Strategy Tester:
   - Symbol XAUUSD, deposit $3,000, leverage 1:100 (mirrors Colton's demo test account).
   - Timeframe: use the one the EA code is written for; if the code does not pin one, run H1 and report that you chose H1.
   - Period: the longest range the tester offers, ideally 12 months; state the exact dates you used.
   - Modeling: "every tick based on real ticks" if available; otherwise state what you used.
   - Default input settings from the code — do not optimize, do not tune. One honest run.
4. Report back, plainly:
   - Compile results for both files (errors/warnings, any fixes made, line by line).
   - The tester headline numbers EXACTLY as printed: net profit, max drawdown, total trades, win %, profit factor, and the test period.
   - Save the Strategy Tester report file and say where it is.
   - If the numbers are bad, report them bad. A losing backtest is a useful result, not a failure of your work.

HARD RULES:
- DEMO ONLY. Never attach either EA to a real-money account. Never attach anything to Colton's official hand-trading demo account (his Dec 1–15 test account stays hand traded — its score measures him, not a bot).
- Do not touch the running v1/v2 paper bots or any other lab bot.
- No parameter optimization in this task. Tuning before an honest first read is how backtests lie.
- Report to Colton in chat when done; Muse verifies from your report and the saved tester file.

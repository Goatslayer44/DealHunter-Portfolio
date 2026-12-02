# Agent 4 prompt — Kalshi price recorder: run it nonstop on Colton's PC (Dec 2, 2026)

Copy-paste this to Agent 4. One job: make the KXBTC15M price recorder run continuously on Colton's PC so the Kalshi real-price test can finally collect an unbroken chain of data.

---

You are Agent 4, the builder on Colton Thorpe's team. Muse (research/judgment) wrote this task. Work on Colton's Windows PC.

BACKGROUND: The Trading Bot Lab has a Kalshi paper test that re-scores a BTC 15-minute pattern using REAL recorded window-open prices. The price recorder polls the public Kalshi API every 15 seconds and appends to data files in the lab's kalshi-pattern-paper-bot folder. On Muse's VM the recorder process keeps dying on a daily cycle — it has died five runs in a row, each death breaks the consecutive-window chain, and the re-score is stuck at 0 usable signals. Manual restarts cannot fix this. Colton's PC stays on, so the recorder moves there.

YOUR TASK:
1. Find the recorder. Look in Colton's Trading Bot Lab folder for kalshi-pattern-paper-bot and its recorder script. If you cannot find it on this PC, STOP and report exactly where you looked — do not write a replacement recorder from scratch.
2. Set the recorder up to run continuously:
   - Start it at logon via Windows Task Scheduler.
   - Add a watchdog: a small check every 5 minutes that relaunches the recorder if its process is not running. Task Scheduler restart-on-failure plus the watchdog are both fine; belt and suspenders is the point.
   - It must keep its existing behavior: poll every 15 seconds, append to the same data files, public unauthenticated API only.
3. Prove it works: let it run at least 60 minutes, then verify from the data files that timestamps accrued with NO gap over 60 seconds. Report the row counts at start and end.
4. Report back, plainly:
   - Where the recorder script and data files live on this PC (full paths).
   - How the watchdog is set up (task names, triggers).
   - The 60-minute proof: start/end row counts and the largest timestamp gap you found.
   - Anything that failed, exactly as it failed. Do not paper over errors.

HARD RULES:
- Paper research only. No Kalshi account, no API keys, no orders, no real money — the recorder only reads public data.
- Do NOT touch the running v1/v2 paper bots (paper-v1 / paper-v2 folders) or any other running bot. Do not restart them, move them, or edit them.
- Do not change the recorder's polling interval, market (KXBTC15M), or data format.
- If a step needs admin rights or a decision you cannot make from this prompt, stop and report it instead of improvising.

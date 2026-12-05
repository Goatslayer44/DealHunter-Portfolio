//+------------------------------------------------------------------+
//| MuseTrader.mq5                                                   |
//| The Muse Trader, v1. A full gold trading robot for MT5 desktop.  |
//|                                                                  |
//| The strategy is NOT bought off a shelf. It is the lab's own      |
//| BTC v2 rule set (the one that passed the gauntlet on Nov 20)     |
//| moved to gold:                                                   |
//|   1. Trend filter: only buy when price is above the EMA 200,     |
//|      only sell when below it.                                    |
//|   2. Entry: EMA 20 crosses EMA 50 in the trend's direction.      |
//|   3. Exits: CloseFast dollar lines (bank the winner, cut the     |
//|      loser) plus a reverse cross gets out.                       |
//|   4. Risk caps: one position at a time, fixed small lot, a       |
//|      daily loss stop that halts trading for the day, and a       |
//|      spread filter so it never enters on a fat news spread.      |
//|                                                                  |
//| DEMO ONLY. Backtest it, forward test it on demo, and let the     |
//| stages decide. It runs only while the PC and MT5 stay on.        |
//+------------------------------------------------------------------+
#property strict
#include <Trade\Trade.mqh>

//--- Strategy dials
input int    FastEMA       = 20;      // fast trend line
input int    SlowEMA       = 50;      // slow trend line
input int    TrendEMA      = 200;     // the big filter: trade only with it
//--- Money dials
input double LotSize       = 0.01;    // fixed position size
input double CloseLoserAt  = -3.00;   // exit: cut a loser at this many dollars
input double CloseWinnerAt =  8.00;   // exit: bank a winner at this many dollars
input double DailyStop     = -60.00;  // halt new entries after this much lost today
input int    MaxSpreadPts  = 50;      // never enter when the spread is wider than this

CTrade trade;
int hFast, hSlow, hTrend;

//+------------------------------------------------------------------+
//| Setup: grab the three EMA lines and set our ID number            |
//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(551001);   // every Muse Trader trade wears this tag
   hFast  = iMA(_Symbol, PERIOD_CURRENT, FastEMA,  0, MODE_EMA, PRICE_CLOSE);
   hSlow  = iMA(_Symbol, PERIOD_CURRENT, SlowEMA,  0, MODE_EMA, PRICE_CLOSE);
   hTrend = iMA(_Symbol, PERIOD_CURRENT, TrendEMA, 0, MODE_EMA, PRICE_CLOSE);
   if(hFast == INVALID_HANDLE || hSlow == INVALID_HANDLE || hTrend == INVALID_HANDLE)
   {
      Print("MuseTrader: could not create the EMA lines. Stopping.");
      return(INIT_FAILED);
   }
   Print("MuseTrader v1 is live on ", _Symbol,
         " | lot ", LotSize,
         " | loser line ", CloseLoserAt,
         " | winner line ", CloseWinnerAt,
         " | daily stop ", DailyStop);
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   IndicatorRelease(hFast);
   IndicatorRelease(hSlow);
   IndicatorRelease(hTrend);
}

//+------------------------------------------------------------------+
//| Every tick: manage the open trade first, then look for an entry  |
//| on a fresh bar only (entries judged on closed candles, the      |
//| same way the lab backtests judged them).                         |
//+------------------------------------------------------------------+
void OnTick()
{
   ManageOpenPosition();
   if(IsNewBar()) LookForEntry();
}

//+------------------------------------------------------------------+
//| Exits: the CloseFast rules, applied to this bot's own trades.    |
//| A reverse cross also closes: the reason we got in is gone.       |
//+------------------------------------------------------------------+
void ManageOpenPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != 551001) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;

      double profit = PositionGetDouble(POSITION_PROFIT)
                    + PositionGetDouble(POSITION_SWAP);
      long   type   = PositionGetInteger(POSITION_TYPE);

      string why = "";
      if(profit <= CloseLoserAt)  why = "loser line";
      if(profit >= CloseWinnerAt) why = "winner line";

      double f1, f2, s1, s2;
      if(GetEMAs(f1, f2, s1, s2))
      {
         if(type == POSITION_TYPE_BUY  && f1 < s1 && f2 >= s2) why = "reverse cross";
         if(type == POSITION_TYPE_SELL && f1 > s1 && f2 <= s2) why = "reverse cross";
      }

      if(why != "")
      {
         if(trade.PositionClose(ticket))
            Print("MuseTrader closed #", ticket, " at $",
                  DoubleToString(profit, 2), " (", why, ")");
         else
            Print("MuseTrader FAILED to close #", ticket, ": ",
                  trade.ResultRetcodeDescription());
      }
   }
}

//+------------------------------------------------------------------+
//| Entry: cross in the trend's direction, all guards green.         |
//+------------------------------------------------------------------+
void LookForEntry()
{
   if(CountMyPositions() > 0) return;                 // one at a time
   if(TodayRealized() <= DailyStop) return;           // day is done, hands off

   long spread = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);
   if(spread > MaxSpreadPts) return;                  // news spread, no entry

   double f1, f2, s1, s2, t1, close1;
   if(!GetEMAs(f1, f2, s1, s2)) return;
   if(!GetTrend(t1, close1)) return;

   bool crossUp   = (f2 <= s2 && f1 > s1);
   bool crossDown = (f2 >= s2 && f1 < s1);
   bool uptrend   = (close1 > t1);
   bool downtrend = (close1 < t1);

   if(crossUp && uptrend)
   {
      if(trade.Buy(LotSize, _Symbol))
         Print("MuseTrader BUY ", LotSize, " lots (cross up, with the trend)");
      else
         Print("MuseTrader buy failed: ", trade.ResultRetcodeDescription());
   }
   else if(crossDown && downtrend)
   {
      if(trade.Sell(LotSize, _Symbol))
         Print("MuseTrader SELL ", LotSize, " lots (cross down, with the trend)");
      else
         Print("MuseTrader sell failed: ", trade.ResultRetcodeDescription());
   }
}

//+------------------------------------------------------------------+
//| Helpers                                                          |
//+------------------------------------------------------------------+
bool GetEMAs(double &f1, double &f2, double &s1, double &s2)
{
   double fb[], sb[];
   if(CopyBuffer(hFast, 0, 0, 3, fb) < 3) return false;
   if(CopyBuffer(hSlow, 0, 0, 3, sb) < 3) return false;
   ArraySetAsSeries(fb, true);   // without this, CopyBuffer fills oldest-first
   ArraySetAsSeries(sb, true);   // and fb[2] would be the still-forming bar
   f1 = fb[1]; f2 = fb[2];   // last two CLOSED bars; bar 0 is still forming
   s1 = sb[1]; s2 = sb[2];
   return true;
}

bool GetTrend(double &t1, double &close1)
{
   double tb[], px[];
   if(CopyBuffer(hTrend, 0, 0, 2, tb) < 2) return false;
   if(CopyClose(_Symbol, PERIOD_CURRENT, 0, 2, px) < 2) return false;
   ArraySetAsSeries(tb, true);   // series indexing: [1] = last CLOSED bar
   ArraySetAsSeries(px, true);
   t1 = tb[1]; close1 = px[1];
   return true;
}

int CountMyPositions()
{
   int n = 0;
   for(int i = 0; i < PositionsTotal(); i++)
   {
      if(PositionGetTicket(i) == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) == 551001 &&
         PositionGetString(POSITION_SYMBOL) == _Symbol)
         n++;
   }
   return n;
}

// Realized profit/loss from this bot's trades closed today (server time).
double TodayRealized()
{
   datetime dayStart = StringToTime(TimeToString(TimeCurrent(), TIME_DATE));
   if(!HistorySelect(dayStart, TimeCurrent())) return 0.0;
   double sum = 0.0;
   for(int i = 0; i < HistoryDealsTotal(); i++)
   {
      ulong d = HistoryDealGetTicket(i);
      if(d == 0) continue;
      if(HistoryDealGetInteger(d, DEAL_MAGIC) != 551001) continue;
      if(HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_OUT) continue;
      sum += HistoryDealGetDouble(d, DEAL_PROFIT)
           + HistoryDealGetDouble(d, DEAL_SWAP)
           + HistoryDealGetDouble(d, DEAL_COMMISSION);
   }
   return sum;
}

bool IsNewBar()
{
   static datetime lastBar = 0;
   datetime t = iTime(_Symbol, PERIOD_CURRENT, 0);
   if(t == 0 || t == lastBar) return false;
   lastBar = t;
   return true;
}
//+------------------------------------------------------------------+
//| What v1 does NOT have yet (on purpose):                          |
//|   - No averaging in, no grid, no martingale. Ever, by design.    |
//|   - No news calendar check; the spread filter is the stand-in.   |
//|   - No file log yet. Piece 3 adds one so results can be scored   |
//|     the same way the hand trading is scored.                     |
//+------------------------------------------------------------------+

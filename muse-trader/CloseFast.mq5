//+------------------------------------------------------------------+
//| CloseFast.mq5                                                    |
//| Gold EA build, Piece 1: close positions fast, in real time.      |
//|                                                                  |
//| What it does:                                                    |
//|   Watches every open position on the chart's symbol (XAUUSD).    |
//|   The moment a position's profit touches the loser line, it      |
//|   closes it. The moment one touches the winner line, it banks    |
//|   it. That is Colton's own hand rule ("sell the loser"),         |
//|   automated so it fires in a tick instead of a thumb.            |
//|                                                                  |
//| Runs in the MT5 DESKTOP app on a PC, attached to the gold chart. |
//| The phone app cannot run EAs. The PC must stay on for it to      |
//| watch. DEMO ONLY until the lab stages say otherwise.             |
//+------------------------------------------------------------------+
#property strict
#include <Trade\Trade.mqh>

//--- The two lines. Change them here, recompile, done.
input double CloseLoserAt  = -3.00;   // close when a position loses this many dollars
input double CloseWinnerAt =  8.00;   // close when a position gains this many dollars
input bool   UseAutoClose  = true;    // master switch

CTrade trade;

//+------------------------------------------------------------------+
//| Runs once when the EA is dropped on the chart                    |
//+------------------------------------------------------------------+
int OnInit()
{
   EventSetTimer(1);   // check once a second too, in case ticks go quiet
   Print("CloseFast is watching ", _Symbol,
         " | loser line ", CloseLoserAt,
         " | winner line ", CloseWinnerAt);
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   EventKillTimer();
}

//+------------------------------------------------------------------+
//| OnTick fires on every price move. That is the "real time" part.  |
//+------------------------------------------------------------------+
void OnTick()  { CheckPositions(); }
void OnTimer() { CheckPositions(); }

//+------------------------------------------------------------------+
//| Walk every open position on this symbol; close any that crossed  |
//| a line. Positions are checked newest first so a close in this    |
//| pass does not shift the list under our feet.                     |
//+------------------------------------------------------------------+
void CheckPositions()
{
   if(!UseAutoClose) return;

   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;

      double profit = PositionGetDouble(POSITION_PROFIT)
                    + PositionGetDouble(POSITION_SWAP);

      if(profit <= CloseLoserAt || profit >= CloseWinnerAt)
      {
         string why = (profit <= CloseLoserAt) ? "loser line" : "winner line";
         if(trade.PositionClose(ticket))
            Print("CloseFast closed #", ticket, " at $",
                  DoubleToString(profit, 2), " (", why, ")");
         else
            Print("CloseFast FAILED to close #", ticket, ": ",
                  trade.ResultRetcodeDescription());
      }
   }
}
//+------------------------------------------------------------------+
//| Piece 2 (later): an on-chart CLOSE ALL panic button.             |
//| Piece 3 (later): log every close to a file so Muse can score   |
//| the bot the same way History scores the hand trading.            |
//+------------------------------------------------------------------+

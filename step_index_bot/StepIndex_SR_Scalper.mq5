//+------------------------------------------------------------------+
//|                                       StepIndex_SR_Scalper.mq5   |
//|  EA de ruptura de zonas de compresion (S/R) para Step Index 500 |
//+------------------------------------------------------------------+
#property copyright "Step Index SR Scalper"
#property version   "1.00"
#property strict

#include <Trade\Trade.mqh>

CTrade trade;

//================= INPUTS =================
input group "=== Simbolo / Timeframe ==="
input string           InpSymbol            = "";            // vacio = simbolo del grafico
input ENUM_TIMEFRAMES  InpTF                = PERIOD_M1;

input group "=== Deteccion de Soportes/Resistencias ==="
input int      InpSwingLookback     = 300;    // velas hacia atras para buscar swings
input int      InpFractalWing       = 3;      // velas a cada lado para confirmar un swing
input double   InpLevelMergeDist    = 3.0;    // funde niveles a menos de esta distancia (precio)
input int      InpMaxLevels         = 60;

input group "=== Zona de compresion (caja) ==="
input int      InpBoxMinBars        = 5;
input int      InpBoxMaxBars        = 40;
input double   InpBoxMaxRangeATR    = 1.4;    // ancho maximo de la caja, en multiplos de ATR
input double   InpLevelSnapATR      = 0.5;    // distancia max (en ATR) para "pegar" la caja a un nivel S/R

input group "=== Entrada ==="
input double   InpBreakoutBodyATR   = 0.55;   // la vela de ruptura debe tener cuerpo >= X * ATR
input double   InpBreakoutBufferATR = 0.05;   // colchon extra fuera de la caja para confirmar ruptura
input int      InpATRPeriod         = 14;

input group "=== Gestion de riesgo por operacion ==="
input double   InpRiskPercent       = 1.5;    // % del balance arriesgado por operacion
input double   InpSLBufferATR       = 0.15;   // colchon extra del SL mas alla del borde opuesto de la caja
input bool     InpUseTrailing       = true;
input double   InpRR_SoftTarget     = 1.5;    // objetivo suave = SL_distancia * RR (activa el trailing)
input double   InpTrailActivateR    = 0.6;    // activa trailing al alcanzar X * distancia al objetivo suave
input double   InpTrailATRMult      = 1.0;    // distancia del trailing stop, en ATR

input group "=== Control diario ==="
input double   InpDailyTargetPct    = 8.0;    // meta diaria orientativa (% balance) - NO detiene el bot
input double   InpDailyMaxLossPct   = 12.0;   // perdida maxima diaria (% balance) - SI detiene nuevas entradas
input int      InpMagic             = 990500;
input bool     InpShowPanel         = true;

//================= ESTADO GLOBAL =================
string   g_sym;
int      g_atrHandle = INVALID_HANDLE;

double   g_levels[];
int      g_levelCount = 0;

struct SBox
{
   bool     valid;
   double   high;
   double   low;
   datetime startTime;
   int      barsUsed;
};
SBox g_box;

datetime g_lastBarTime   = 0;
datetime g_lastBoxStart  = 0;
bool     g_boxTraded     = false;

double   g_dayStartBalance = 0;
int      g_dayOfYear       = -1;

bool     g_trailActive   = false;

//+------------------------------------------------------------------+
int OnInit()
{
   g_sym = (InpSymbol == "") ? _Symbol : InpSymbol;
   if(!SymbolSelect(g_sym, true))
   {
      Print("No se pudo seleccionar el simbolo: ", g_sym);
      return(INIT_FAILED);
   }

   g_atrHandle = iATR(g_sym, InpTF, InpATRPeriod);
   if(g_atrHandle == INVALID_HANDLE)
   {
      Print("Fallo al crear el handle de ATR");
      return(INIT_FAILED);
   }

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(g_sym);

   ArrayResize(g_levels, 0);
   ZeroMemory(g_box);

   ResetDailyTracking();

   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   if(g_atrHandle != INVALID_HANDLE)
      IndicatorRelease(g_atrHandle);
   Comment("");
}

//+------------------------------------------------------------------+
double GetATR()
{
   double buf[];
   ArraySetAsSeries(buf, true);
   if(CopyBuffer(g_atrHandle, 0, 1, 1, buf) <= 0)
      return(0.0);
   return(buf[0]);
}

//+------------------------------------------------------------------+
void ResetDailyTracking()
{
   g_dayStartBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   g_dayOfYear = dt.day_of_year;
}

//+------------------------------------------------------------------+
void CheckNewDay()
{
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   if(dt.day_of_year != g_dayOfYear)
      ResetDailyTracking();
}

//+------------------------------------------------------------------+
double DailyPL()
{
   // ganancia/perdida del dia = balance actual + flotante de la posicion abierta - balance de inicio de dia
   double floating = 0.0;
   if(PositionSelectMyPosition())
      floating = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
   return(AccountInfoDouble(ACCOUNT_BALANCE) + floating - g_dayStartBalance);
}

//+------------------------------------------------------------------+
bool DailyLossLimitHit()
{
   double limit = -MathAbs(InpDailyMaxLossPct) / 100.0 * g_dayStartBalance;
   return(DailyPL() <= limit);
}

//+------------------------------------------------------------------+
bool PositionSelectMyPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == g_sym && PositionGetInteger(POSITION_MAGIC) == InpMagic)
         return(true);
   }
   return(false);
}

//+------------------------------------------------------------------+
void AddLevel(double price)
{
   for(int i = 0; i < g_levelCount; i++)
   {
      if(MathAbs(g_levels[i] - price) <= InpLevelMergeDist)
      {
         g_levels[i] = (g_levels[i] + price) / 2.0; // promedia hacia el centro del cluster
         return;
      }
   }
   if(g_levelCount >= InpMaxLevels)
      return; // se descartan niveles nuevos una vez lleno (los existentes ya capturaron lo relevante)

   ArrayResize(g_levels, g_levelCount + 1);
   g_levels[g_levelCount] = price;
   g_levelCount++;
}

//+------------------------------------------------------------------+
void UpdateLevels()
{
   int wing  = InpFractalWing;
   int total = InpSwingLookback + 2 * wing;

   MqlRates rates[];
   int copied = CopyRates(g_sym, InpTF, 1, total, rates); // shift 1: excluye la vela en formacion
   if(copied <= 2 * wing) return;
   ArraySetAsSeries(rates, false); // cronologico, indice 0 = mas antiguo

   ArrayResize(g_levels, 0);
   g_levelCount = 0;

   for(int i = wing; i < copied - wing; i++)
   {
      bool isHigh = true;
      bool isLow  = true;
      for(int k = 1; k <= wing; k++)
      {
         if(rates[i].high < rates[i-k].high || rates[i].high < rates[i+k].high) isHigh = false;
         if(rates[i].low  > rates[i-k].low  || rates[i].low  > rates[i+k].low)  isLow  = false;
      }
      if(isHigh) AddLevel(rates[i].high);
      if(isLow)  AddLevel(rates[i].low);
   }
}

//+------------------------------------------------------------------+
double NearestLevelAbove(double price, double maxDist)
{
   double best = 0; double bestDist = DBL_MAX;
   for(int i = 0; i < g_levelCount; i++)
   {
      if(g_levels[i] > price)
      {
         double d = g_levels[i] - price;
         if(d < bestDist && d <= maxDist) { bestDist = d; best = g_levels[i]; }
      }
   }
   return(best); // 0 si no hay
}

//+------------------------------------------------------------------+
double NearestLevelBelow(double price, double maxDist)
{
   double best = 0; double bestDist = DBL_MAX;
   for(int i = 0; i < g_levelCount; i++)
   {
      if(g_levels[i] < price)
      {
         double d = price - g_levels[i];
         if(d < bestDist && d <= maxDist) { bestDist = d; best = g_levels[i]; }
      }
   }
   return(best); // 0 si no hay
}

//+------------------------------------------------------------------+
// Busca, terminando en la ultima vela cerrada, la ventana de compresion
// mas amplia posible cuyo rango (high-low) siga por debajo del umbral ATR.
//+------------------------------------------------------------------+
void FindBox(double atr)
{
   g_box.valid = false;
   if(atr <= 0) return;

   MqlRates rates[];
   int copied = CopyRates(g_sym, InpTF, 1, InpBoxMaxBars, rates);
   if(copied < InpBoxMinBars) return;
   ArraySetAsSeries(rates, true); // indice 0 = ultima vela cerrada

   double threshold = InpBoxMaxRangeATR * atr;

   int bestSize = -1;
   double bestHigh = 0, bestLow = 0;

   for(int size = InpBoxMinBars; size <= copied; size++)
   {
      double hi = -DBL_MAX, lo = DBL_MAX;
      for(int i = 0; i < size; i++)
      {
         if(rates[i].high > hi) hi = rates[i].high;
         if(rates[i].low  < lo) lo = rates[i].low;
      }
      if((hi - lo) <= threshold)
      {
         bestSize = size; bestHigh = hi; bestLow = lo; // sigue creciendo mientras siga dentro del umbral
      }
      else
      {
         break; // ventanas mas grandes solo pueden ensancharse mas, se corta apenas se rompe el umbral
      }
   }

   if(bestSize < InpBoxMinBars) return;

   // intenta "pegar" la caja a niveles S/R cercanos (las lineas rojas del grafico)
   double snapTol = InpLevelSnapATR * atr;
   double lvlAbove = NearestLevelAbove(bestHigh, snapTol);
   double lvlBelow = NearestLevelBelow(bestLow, snapTol);
   if(lvlAbove > 0) bestHigh = lvlAbove;
   if(lvlBelow > 0) bestLow  = lvlBelow;

   g_box.valid     = true;
   g_box.high      = bestHigh;
   g_box.low       = bestLow;
   g_box.barsUsed  = bestSize;
   g_box.startTime = rates[bestSize-1].time;

   if(g_box.startTime != g_lastBoxStart)
   {
      g_lastBoxStart = g_box.startTime;
      g_boxTraded    = false;
   }
}

//+------------------------------------------------------------------+
double CalcLotByRisk(double slDistance)
{
   if(slDistance <= 0) return(0.0);

   double riskMoney = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0;

   double tickValue = SymbolInfoDouble(g_sym, SYMBOL_TRADE_TICK_VALUE);
   double tickSize  = SymbolInfoDouble(g_sym, SYMBOL_TRADE_TICK_SIZE);
   if(tickValue <= 0 || tickSize <= 0) return(0.0);

   double lossPerLot = slDistance / tickSize * tickValue;
   if(lossPerLot <= 0) return(0.0);

   double lots = riskMoney / lossPerLot;

   double minLot  = SymbolInfoDouble(g_sym, SYMBOL_VOLUME_MIN);
   double maxLot  = SymbolInfoDouble(g_sym, SYMBOL_VOLUME_MAX);
   double stepLot = SymbolInfoDouble(g_sym, SYMBOL_VOLUME_STEP);

   lots = MathFloor(lots / stepLot) * stepLot;
   if(lots < minLot) lots = minLot;
   if(lots > maxLot) lots = maxLot;

   return(NormalizeDouble(lots, 2));
}

//+------------------------------------------------------------------+
void TryOpenPosition(double atr)
{
   if(!g_box.valid || g_boxTraded) return;
   if(PositionSelectMyPosition()) return;
   if(DailyLossLimitHit()) return;

   double close1 = iClose(g_sym, InpTF, 1);
   double open1  = iOpen(g_sym, InpTF, 1);
   double body   = MathAbs(close1 - open1);

   if(body < InpBreakoutBodyATR * atr) return;

   double buffer = InpBreakoutBufferATR * atr;
   double slBuf  = InpSLBufferATR * atr;

   double ask = SymbolInfoDouble(g_sym, SYMBOL_ASK);
   double bid = SymbolInfoDouble(g_sym, SYMBOL_BID);
   int    stopsLevelPoints = (int)SymbolInfoInteger(g_sym, SYMBOL_TRADE_STOPS_LEVEL);
   double point = SymbolInfoDouble(g_sym, SYMBOL_POINT);
   double minStopDist = stopsLevelPoints * point;

   bool bullBreak = (close1 > g_box.high + buffer);
   bool bearBreak = (close1 < g_box.low  - buffer);

   if(bullBreak)
   {
      double sl = g_box.low - slBuf;
      double slDist = ask - sl;
      if(slDist <= MathMax(minStopDist, point)) return;

      double lots = CalcLotByRisk(slDist);
      if(lots <= 0) return;

      double tp = ask + InpRR_SoftTarget * slDist; // objetivo suave; con trailing activo puede superarse

      if(trade.Buy(lots, g_sym, ask, sl, tp, "SR breakout up"))
      {
         g_boxTraded  = true;
         g_trailActive = false;
      }
   }
   else if(bearBreak)
   {
      double sl = g_box.high + slBuf;
      double slDist = sl - bid;
      if(slDist <= MathMax(minStopDist, point)) return;

      double lots = CalcLotByRisk(slDist);
      if(lots <= 0) return;

      double tp = bid - InpRR_SoftTarget * slDist;

      if(trade.Sell(lots, g_sym, bid, sl, tp, "SR breakout down"))
      {
         g_boxTraded  = true;
         g_trailActive = false;
      }
   }
}

//+------------------------------------------------------------------+
// Deja correr la ganancia: al alcanzar una fraccion del objetivo suave,
// deja de depender del TP fijo y arrastra el SL en base a ATR.
//+------------------------------------------------------------------+
void ManageOpenPosition(double atr)
{
   if(!InpUseTrailing) return;
   if(!PositionSelectMyPosition()) { g_trailActive = false; return; }

   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != g_sym || PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;

      long   type      = PositionGetInteger(POSITION_TYPE);
      double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
      double curSL     = PositionGetDouble(POSITION_SL);
      double curTP     = PositionGetDouble(POSITION_TP);
      double bid       = SymbolInfoDouble(g_sym, SYMBOL_BID);
      double ask       = SymbolInfoDouble(g_sym, SYMBOL_ASK);

      double softTargetDist = MathAbs(curTP - openPrice);
      if(softTargetDist <= 0) continue;

      double trailDist = InpTrailATRMult * atr;
      if(trailDist <= 0) continue;

      if(type == POSITION_TYPE_BUY)
      {
         double progress = bid - openPrice;
         if(!g_trailActive && progress >= InpTrailActivateR * softTargetDist)
            g_trailActive = true;

         if(g_trailActive)
         {
            double newSL = bid - trailDist;
            if(newSL > curSL) // el SL solo se ajusta a favor, nunca se afloja
               trade.PositionModify(ticket, NormalizeDouble(newSL, (int)SymbolInfoInteger(g_sym, SYMBOL_DIGITS)), curTP);
         }
      }
      else if(type == POSITION_TYPE_SELL)
      {
         double progress = openPrice - ask;
         if(!g_trailActive && progress >= InpTrailActivateR * softTargetDist)
            g_trailActive = true;

         if(g_trailActive)
         {
            double newSL = ask + trailDist;
            if(newSL < curSL || curSL == 0)
               trade.PositionModify(ticket, NormalizeDouble(newSL, (int)SymbolInfoInteger(g_sym, SYMBOL_DIGITS)), curTP);
         }
      }
   }
}

//+------------------------------------------------------------------+
bool IsNewBar()
{
   datetime t = iTime(g_sym, InpTF, 0);
   if(t != g_lastBarTime)
   {
      g_lastBarTime = t;
      return(true);
   }
   return(false);
}

//+------------------------------------------------------------------+
void UpdatePanel(double atr)
{
   if(!InpShowPanel) return;

   double pl = DailyPL();
   double target = InpDailyTargetPct / 100.0 * g_dayStartBalance;
   double limit   = -InpDailyMaxLossPct / 100.0 * g_dayStartBalance;

   string s = StringFormat(
      "Step Index SR Scalper\n"
      "Balance inicio dia: %.2f\n"
      "P/L del dia: %.2f  (meta: %.2f | limite: %.2f)\n"
      "Niveles S/R detectados: %d\n"
      "Caja: %s  [%.2f - %.2f]  (%d velas)\n"
      "Posicion abierta: %s\n"
      "Trailing activo: %s\n"
      "ATR: %.3f",
      g_dayStartBalance, pl, target, limit,
      g_levelCount,
      g_box.valid ? "valida" : "no",
      g_box.high, g_box.low, g_box.barsUsed,
      PositionSelectMyPosition() ? "si" : "no",
      g_trailActive ? "si" : "no",
      atr
   );
   Comment(s);
}

//+------------------------------------------------------------------+
void OnTick()
{
   CheckNewDay();

   double atr = GetATR();
   if(atr <= 0) return;

   ManageOpenPosition(atr); // se gestiona en cada tick para reaccionar rapido

   if(IsNewBar())
   {
      UpdateLevels();
      FindBox(atr);
      TryOpenPosition(atr);
   }

   UpdatePanel(atr);
}
//+------------------------------------------------------------------+

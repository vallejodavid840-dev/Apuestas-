# Step Index SR Scalper (MQL5)

EA para MetaTrader 5 pensado para **Step Index 500** (Deriv), pero funciona en
cualquier simbolo/timeframe que le pongas en los inputs.

## Que hace, en criollo

1. **Dibuja soportes/resistencias solo**, buscando maximos y minimos "swing"
   (una vela mas alta/baja que las N de cada lado) en las ultimas
   `InpSwingLookback` velas. Eso reemplaza las lineas rojas que vos venias
   marcando a ojo en tus capturas.
2. **Detecta la caja azul** (zona de compresion): busca, terminando en la
   ultima vela cerrada, la ventana mas ancha posible cuyo rango siga por
   debajo de `InpBoxMaxRangeATR` veces el ATR. Si hay una linea S/R cerca de
   alguno de los bordes, "pega" la caja a esa linea.
3. **Entra en la ruptura**: cuando el cierre de una vela sale de la caja con
   un cuerpo grande (>= `InpBreakoutBodyATR` * ATR), abre en esa direccion.
   Eso es la version codificable de "vela grande confirma el movimiento",
   pero aplicada sobre una zona real, no sobre cualquier vela suelta.
4. **El SL es estructural** (el otro borde de la caja + colchon en ATR) y el
   **tamano de la posicion sale del % de riesgo** (`InpRiskPercent`) sobre el
   balance actual. Es la forma correcta de "el SL va ligado al capital": el
   volumen se ajusta a tu cuenta, no al reves.
5. **No hay TP fijo real.** Hay un TP "suave" (SL * `InpRR_SoftTarget`) que
   sirve solo como gatillo: al llegar a `InpTrailActivateR` de ese objetivo,
   el EA deja de depender del TP y empieza a mover el SL detras del precio a
   `InpTrailATRMult` * ATR, solo a favor. Si la tendencia sigue, la ganancia
   sigue corriendo; si se da vuelta, el trailing te saca con lo ganado.
6. **Una sola operacion a la vez** (por simbolo + magic number). Ni bien
   cierra, si se forma una caja nueva, puede volver a entrar sin esperas
   artificiales.
7. **Control diario**: `InpDailyTargetPct` es una meta orientativa (queda
   registrada, no frena nada). `InpDailyMaxLossPct` si es un corte duro: si
   se toca, el EA deja de abrir operaciones nuevas por el resto del dia (la
   que ya este abierta se sigue gestionando normal). Esto es lo unico que no
   negocie: es lo que te salva de una mala racha real.

## Lo que NO meti (y por que)

- **La idea de "vela roja grande despues de subir = reversion"** y **"tres
  verdes seguidas rompiendo maximos = continua subiendo"** como senales
  independientes: con 12 capturas de 3 dias no hay forma de confirmar que
  eso es una ventaja estadistica y no una racha. Lo que si tomé de ahi es el
  concepto de "vela con cuerpo grande = movimiento con fuerza", pero
  aplicado como confirmacion de una ruptura de zona, no como señal sola. Si
  despues del backtest ves que ese patron de velas realmente aporta, lo
  agregamos como filtro extra — decime y lo sumo.
- **Operar varias veces en paralelo**: vos mismo lo dijiste, es la receta
  para quemar la cuenta. El EA fuerza una sola posicion activa.
- **Un objetivo diario fijo en dolares**: usé porcentaje del balance
  (`InpDailyTargetPct` / `InpDailyMaxLossPct`) para que funcione igual con
  $40 que con $4000, en vez de un numero fijo que solo tiene sentido para un
  capital puntual.

## Inputs importantes para vos

| Input | Que hace | Default |
|---|---|---|
| `InpRiskPercent` | % del balance que arriesgas por operacion | 1.5 |
| `InpDailyMaxLossPct` | % de perdida diaria que corta nuevas entradas | 12 |
| `InpDailyTargetPct` | meta diaria orientativa (no corta) | 8 |
| `InpRR_SoftTarget` | a cuantas veces el SL se activa el trailing | 1.5 |
| `InpBreakoutBodyATR` | que tan "fuerte" tiene que ser la vela de ruptura | 0.55 |
| `InpBoxMaxRangeATR` | que tan angosta tiene que ser la caja de compresion | 1.4 |

Bajar `InpRiskPercent` y subir `InpDailyMaxLossPct`... no, al reves: si
queres ser mas conservador, bajas `InpRiskPercent` (arriesgas menos por
operacion) y bajas tambien `InpDailyMaxLossPct` (te frena mas rapido en un
mal dia).

## Como probarlo (en orden, sin saltarte pasos)

1. Compilalo en **MetaEditor** (abrir el .mq5, F7). Si tira errores de
   compilacion pegamelos tal cual salen, los corrijo.
2. Anda al **Strategy Tester** de MT5, elegi el simbolo real de Step Index
   500 en tu broker (Deriv a veces lo lista como "Step Index"), timeframe
   M1, y corré un backtest de por lo menos **2-3 meses** de datos (Step
   Index cotiza 24/7, hay data de sobra). Con 3 dias de tu propia
   experiencia no alcanza para saber si esto funciona o fue racha — el
   backtest de meses es lo que te va a sacar la duda de verdad.
3. Miralo en modo visual una vez para chequear que las cajas y las entradas
   se parezcan a lo que vos ves a ojo en tus capturas. Si no coincide,
   ajustamos `InpSwingLookback`, `InpFractalWing` o `InpBoxMaxRangeATR`.
4. Recien despues de un backtest que te convenza, pasalo a **cuenta demo**
   en real-time varios dias.
5. Nada de cuenta real hasta que el demo confirme el backtest.

## Lo que te pido a cambio

Mandame el resultado del backtest (o al menos el reporte de MT5) cuando lo
corras. Con eso ajustamos parametros en base a numeros reales en vez de "a
mi criterio me parece que funciona", que es exactamente el punto ciego que
vos mismo marcaste al principio.

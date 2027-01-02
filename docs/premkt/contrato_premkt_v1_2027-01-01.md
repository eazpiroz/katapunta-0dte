# Contrato PREMKT v1.1 — fuente normativa única

Fecha de revisión: 01-ene-2027. Sustituye la propuesta v1 adjunta; preserva abajo su auditoría y sus 22 ajustes. Las disposiciones de esta revisión prevalecen sobre el texto histórico cuando difieran. Estado: adoptado como especificación; la migración del generador y la integración de opciones requieren implementación y acreditación. Adoptar este archivo NO certifica que el pipeline actual ya cumpla todos sus requisitos.

## Disposiciones vigentes v1.1

### A. Alcance, permisos y reloj

Una edición por sesión NYSE, inicio objetivo 08:45 America/New_York (45 minutos antes de apertura regular 09:30 ET). Cierre según calendario oficial, incluidas medias sesiones. No usar CDMX fijo. Mantener el GO recurrente del 18-dic-2026: MCP TradingView directo para PREMKT, Gmail y GEXbot autorizados; publicación SFTP existente. Sin Schwab directo, Claude, delegación, inversión adicional ni modificaciones de Flight Deck. Una pausa humana posterior prevalece. No pausar ni eliminar tareas al completar una sesión.

Conservar control independiente 09:00 ET, un rescate controlado 09:05 ET y alerta explícita 09:15 ET. Mantener bloqueo por sesión, token de rescate único, calendario, controles de duplicación y límites de uso existentes. Configuración instalada no equivale a prueba de entrega futura. Equipo, app, red y sesiones siguen siendo dependencias. No reconstruir cortes pasados ni publicar automáticamente tras apertura. Calendario compartido debe ser consumido por generador/publicador/controles; hasta unificarlo, declarar deuda técnica, no afirmar que ya existe una única implementación.

### B. Nueve bloques, orden fijo

01 Nuestra lectura — párrafo ejecutivo integrado, arriba del tablero.
02 Market Pulse — SPY, QQQ, ES1!, VIX, cada uno con vigencia propia.
03 SPX Opening Map — apertura proporcional y referencias técnicas.
04 Mapa de opciones — GEXbot Next + PIN/Expected Move de Flight Deck, o ausencias explícitas.
05 Market Heatmap — Sectores vía ETF, 3 líderes y 3 rezagados; barra de amplitud; detalle en respaldo.
06 Market Drivers — hasta dos titulares, hecho/atribución separados de interpretación.
07 Calendar — macro y hasta tres earnings verificados.
08 Today's Scenarios — alcista, neutral y bajista; confirma/invalida.
09 Market Sentiment — VIX, participación, tasas y dólar, sin repetir la ficha.

Objetivo de portada 550 palabras, máximo verificable 600; respaldo desplegable fuera de ese conteo. CSS-grid/cards, cero tablas HTML. Preservar identidad oscura turquesa, formatos, espaciado, alturas y trazabilidad individual del changelog. No introducir nombres de boletines en portada: atribuir en Fuentes y límites.

### C. Mapa de opciones y límites de interpretación

GEXbot Classic, selector Next: leer zero gamma, major positive/negative y net GEX conservando su base (volumen u OI), unidades, instrumento, expiración, fecha/hora del proveedor y modo Live/Replay. Next es la etiqueta de un vencimiento: NO garantiza ser la próxima sesión ni el 0DTE de hoy. Conciliar contra fecha objetivo y calendario antes de usarlo; un vencimiento posterior solo aporta contexto explícitamente etiquetado, nunca niveles de la sesión actual por sustitución.

Los major positive/negative son picos de gamma ponderada por volumen/OI; NO equivalen automáticamente a los strikes con máximo número de contratos call/put OI. Mostrar su nombre real; usar «muro OI» solo si el origen y definición lo acreditan. Volumen en cero antes de formar sesión no es flujo nuevo; zero gamma cero en ese contexto es no disponible, no un nivel operativo.

PIN y Expected Move provienen exclusivamente de la salida existente y validada de Flight Deck, sin cadena SPX paralela en PREMKT. El archivo tools/flightdeck_recolector.py existe en GitHub; su existencia NO acredita disponibilidad, calidad ni frescura de una salida premarket. Verificar el endpoint/snapshot existente y sus campos antes de integrar; no inventar una ruta ni abrir acceso nuevo. Cada valor debe incluir instrumento, expiración, método, unidad, hora y estado de calidad; no intercambiar max pain, centro GEX y PIN como sinónimos.

La combinación de GEX y EM no define por sí sola techo/piso de spreads, tamaño ni nivel de no tocar. Hasta verificar una salida de Flight Deck que los entregue con metodología y política de riesgo aprobadas, esos campos son null con motivo explícito. No deducir tamaño sin presupuesto de riesgo y pérdida máxima por estructura. El rango EM no se denomina rango probable calibrado sin especificar método/horizonte; no inventar garantías de cobertura. Conservar análisis y escenarios, sin convertir esta adopción en autorización para ejecutar operaciones.

### D. Frescura comprobable

TTL máximo: SPY/QQQ/ETF 600 s; ES 300 s; VIX/UST2Y/UST10Y/DXY 600 s; amplitud 900 s; GEXbot Next y salida Flight Deck 900 s como política PREMKT, no como afirmación del TTL interno de Flight Deck. Noticias 24 h desde publicación, no desde apertura del correo. Macro: solo resultados publicados antes del corte; agenda futura como pendiente.

Cada dato incluye source_event_at y captured_at con fecha completa y offset UTC, fuente, sesión, unidad y estado fresh/stale/unknown/missing. La edad se calcula al validar publicación contra source_event_at, incorporando retraso conocido del feed. Capturar ahora no rejuvenece el dato. Si el proveedor no expone hora real o zona verificable, source_event_at=null y estado unknown; no repetir un corte global como si fuera hora individual del proveedor. ES retrasado 600 s excede TTL 300 s aunque la consulta sea reciente. Valores stale/unknown solo como contexto claramente rotulado, nunca como insumo vigente de apertura o niveles operativos. Datos faltantes se declaran; no se ocultan.

### E. Salidas, fórmulas y validación

Las siete piezas de la sección histórica 1 siguen obligatorias como campos presentes o ausencias explícitas. La pieza 5 se materializa en Mapa de opciones, sin exigir recolectar una cadena SPX paralela. Reporte con ausencias es «degradado», nunca «completo». VWAP cash preapertura puede estar ausente por sesión aún no formada.

Conservar fórmulas de la sección 4. La divergencia SPY/ES mayor a 0.50 pp bloquea la estimación hasta conciliar referencias/contrato/retraso; no autoriza mezclar cambios de cierre con cambios premarket. Cierres previos corresponden a la última sesión real verificada, no a «ayer» calendario.

El esquema nuevo requiere contract_version=1.1, estado_reporte, nueve bloques, siete salidas con estado/motivo, cotizaciones, heatmap, vix, drivers, nuestra_lectura, opciones y salidas_operativas, además de los campos públicos anteriores. No reemplazar números ausentes por cero. HTML y JSON pertenecen a la misma captura. Antes de publicar: comprobar estructura, estados/TTL individuales, procedencia y expiración de opciones, orden de bloques, límite de palabras, cero tablas y coherencia HTML/JSON; después, hashes públicos, CORS y acuse, conservando respaldo anterior.

La migración del renderer, el esquema ampliado y el validador analítico NO están acreditados por este documento. No declarar una corrida conforme v1.1 mientras no se hayan implementado y probado. Los controles de integridad existentes no sustituyen esa prueba. No alterar silenciosamente un reporte para hacer pasar la validación.

### F. Resultado de comprobación de acceso, 01-ene-2027

Chrome permitió abrir Classic Next. Inicialmente estaba en histórico del 28-dic; tras recarga mostró latest 04-ene, next 05-ene y actualización 01-ene-2027 06:59:58 AM, sin zona visible; métricas de volumen en cero. Acceso UI disponible, dato vigente para operar NO acreditado. No publicar perfil privado ni estas capturas. Esta comprobación no garantiza disponibilidad autónoma futura ni acceso API/Gateway. Si falta lectura válida, declarar ausencia y continuar degradado.

### G. Adopción y control de cambios

Este archivo es la autoridad normativa. preapertura-fuentes-y-variables.md y sites/premarket-demo/AUTONOMIA.md pasan a ser referencias a él; su historia queda archivada localmente. No modificar sources/. Guardar esta revisión en GitHub en documentación PREMKT, sin tocar código ni despliegue de Flight Deck. Modificaciones futuras requieren diff, autorización de Eduardo y commit. Cambios de datos de cada sesión dentro de estas reglas permanecen cubiertos por el GO recurrente.

## Propuesta v1 recibida — antecedentes, no instrucciones ejecutables

El texto siguiente conserva trazabilidad de la auditoría y los 22 ajustes. Toda contradicción con A–G queda sustituida (ocho bloques, opciones exclusivamente de Flight Deck, tamaño asumido disponible, TTL interno supuesto y ~550 palabras ambiguas).

**Por qué existe este documento:** la auditoría del 31-dic-2026 (ver hallazgo en el chat de rediseño del Flight Deck) confirmó que los ajustes del pre-market viven en instrucciones sueltas y en la memoria de la conversación, no en un archivo versionado — por eso ChatGPT los ha ido olvidando. Este contrato es la fuente única: formato, reglas, fuentes, TTL y changelog, todo en un solo lugar que el generador lee en cada corrida.

**Regla de adopción:** este documento sustituye (no complementa) las instrucciones sueltas que hoy están dispersas y contradictorias (`preapertura-fuentes-y-variables.md`, `AUTONOMIA.md`, permisos de TradingView). Al adoptarlo, esos archivos se actualizan o se retiran — no se dejan dos versiones de la verdad coexistiendo.

---

## 1. Las 7 salidas obligatorias (Output obligatorio del pre-market, Playbook)

El reporte no se publica como "completo" si cualquiera de estas 7 piezas no está presente **o declarada como ausente explícitamente** (nunca inventada, nunca omitida en silencio):

1. SPY y ES1! post y pre-market (dirección y gap)
2. Heatmap S&P 500 pre-market (fuerza/debilidad sectorial)
3. Noticias y catalizadores del día
4. VIX — nivel y dirección
5. Cadena SPX — Expected Move, muros OI, PIN probable
6. Niveles clave SPX — soporte/resistencia, VWAP, niveles psicológicos
7. Sesgo direccional — ¿tendencia o rango? ¿gap?

Y el output operativo final:
- Rango probable del día
- Nivel del PIN
- Techo y piso para spreads
- Tamaño de posición
- Nivel de NO tocar

**Decisión de arquitectura (la más importante de este contrato):** la pieza 5 (cadena SPX, Expected Move, muros OI, PIN) y el output operativo (techo/piso, tamaño, no-tocar) **no se construyen desde cero en PREMKT**. El recolector de Flight Deck (`tools/flightdeck_recolector.py`, responsabilidad de Claude) ya calcula Expected Move (straddle ATM), PIN (max pain/centro GEX) y muros (Open Interest) — acreditado y en producción. PREMKT debe **leer ese output** (vía el mismo Gateway/snapshot que ya consumen otros componentes, no un acceso directo nuevo) en vez de duplicar la lógica. Esto evita dos fuentes de verdad divergentes para el mismo número. Si por alguna razón técnica esto no es viable de inmediato, debe quedar declarado explícitamente en el reporte ("PIN/EM de Flight Deck no disponible a esta hora") — nunca sustituido por un cálculo paralelo sin avisar.

## 2. Formato (8 bloques, orden fijo)

```
01 Market Pulse          — SPY, QQQ, ES1!, VIX
02 SPX Opening Map       — apertura estimada + niveles técnicos
03 Market Heatmap        — sectores vía ETF, 3 líderes + 3 rezagados
04 Market Drivers        — observado/atribuido + interpretación
05 Calendar              — agenda del día + earnings verificados
06 Today's Scenarios     — alcista/neutral/bajista, confirma/invalida
07 Market Sentiment      — VIX, participación, tasas, dólar
08 Nuestra lectura       — párrafo integrado de análisis
```

**Cambio respecto a la versión actual:** el párrafo de "Nuestra lectura" (bloque 08) se mueve **arriba del tablero**, como ficha ejecutiva de apertura — ya se había propuesto el 28-dic y nunca se implementó. Con este contrato, se implementa.

**Límite de portada:** ~550 palabras, sin `<table>` HTML (CSS-grid/cards), identidad oscura turquesa ya acreditada (ver `claude/libertrade_design_system_v1.md`).

## 3. Fuentes y TTL (antigüedad máxima) — obligatorio, no declarativo

La debilidad más seria de la versión actual: "vigencia individual en cada dato" es una promesa de texto, no una regla que el código aplique. Este contrato la convierte en regla dura:

| Dato | Fuente | TTL máximo | Si se excede |
|---|---|---|---|
| SPY/QQQ/11 ETF premarket | TradingView MCP | 10 min | Declarar "dato con antigüedad mayor a 10 min" junto al valor, nunca ocultar |
| ES1! continuo | TradingView MCP | 5 min (no 600s fijos sin validar) | Igual — declarar, no omitir |
| VIX, UST2Y, UST10Y, DXY | TradingView MCP | 10 min | Igual |
| Amplitud S&P 500 | TradingView MCP screener | 15 min | Igual |
| Macro / calendario | Calendario económico TradingView | Solo resultados publicados antes del corte | N/A |
| Noticias | Gmail (GBM The Morning, StockMKTNewz) | 24 h | Si no hay fuente dentro de 24h, declarar ausencia — no usar una vieja sin avisar |
| PIN / EM / muros | Flight Deck (vía Gateway) | 15 min (mismo TTL que usa Flight Deck internamente) | Declarar "Flight Deck sin lectura reciente" |
| Calendario bursátil | NYSE oficial + calendario local instalado | N/A | — |

Cada dato en el JSON publicado lleva su propio timestamp individual — no un `corte_et` único repetido en todos los campos, como hace la versión actual.

## 4. Fórmulas y criterios que se conservan (ya validados, no se tocan)

- Apertura SPX estimada: `Cierre SPX previo × (SPY premarket / cierre SPY previo)`
- Control de coherencia SPY/QQQ: rechaza diferencia > 0.011 pp vs. el % recibido
- Contraste SPY/ES: rechaza diferencia absoluta > 0.50 pp
- Fuerza relativa sectorial: `% premarket del ETF − % premarket de SPY`
- Neutralidad de amplitud: entre −0.10% y +0.10% inclusive

## 5. Changelog de ajustes ya incorporados (versión vigente al 31-dic-2026)

Consolidado de los 22 ajustes que la auditoría rastreó, para que dejen de perderse:

1. 8 bloques, Drivers y Calendar separados
2. SPX como protagonista, conservando Nasdaq
3. SPY, QQQ, ES y VIX visibles en Market Pulse
4. Sectores vía 11 ETF, comparados contra SPY
5. Solo 3 líderes + 3 rezagados en portada; detalle en respaldo
6. Barra de amplitud con cobertura real
7. Neutralidad de amplitud ±0.10% inclusive
8. `premarket_change` conciliado con precio premarket y cierre previo
9. Cierres SPX/SPY/QQQ contrastados con históricos
10. Apertura SPX proporcional vía SPY, sin diferencia fija respecto a ES
11. Drivers con distinción observado/atribuido/interpretación
12. Hasta 3 earnings, solo si están verificados
13. Párrafo integrado en "Nuestra lectura" — **ahora además movido arriba (ver sección 2)**
14. Horario ET, fecha `PREMKT DD/Mon/AAAA`, pestaña "Pre Market", favicon
15. Identidad oscura turquesa y tipografías acreditadas
16. CSS-grid/cards, sin `<table>`
17. Alturas parejas entre Opening Map y Heatmap
18. Espaciado correcto entre cifras y palabras
19. Sin nombres de boletines/proveedores en portada; atribución en respaldo
20. HTML y JSON publicados juntos, con respaldo anterior y verificación CORS
21. Controles de duplicación, recuperación y publicación
22. Ausencias explícitas, sin reconstruir datos ni inventar PIN/Expected Move

## 6. Instrucciones a limpiar al adoptar este contrato

1. `preapertura-fuentes-y-variables.md`: corregir 09:00 ET / 30 min → **08:45 ET / 45 min**.
2. Retirar lenguaje de "sin automatización" — la automatización ya existe y debe documentarse como tal.
3. `AUTONOMIA.md`: eliminar texto de tareas pausadas y GO de una sola sesión; dejar solo el permiso recurrente vigente desde el 18-dic.
4. Retirar la prohibición antigua de consulta directa a TradingView y el "puente manual" — sustituida por la autorización recurrente de MCP directo.
5. Eliminar referencias a CDMX fijo; la regla vigente es ET con ajuste estacional.
6. Corregir "sin selección de operaciones" — el framework ya incluye spreads, tamaño de posición y nivel de no tocar (ver sección 1).
7. Calendario de cierres tempranos: usar el calendario único compartido del ecosistema (`calendario_mercado.py` / equivalente de GPT), no una lista de fechas codificada aparte.

## 7. Validador pre-publicación (obligatorio antes de publicar)

Antes de publicar cada corrida, el validador confirma:

- [ ] Las 7 piezas obligatorias están presentes o declaradas ausentes explícitamente (nunca omitidas en silencio).
- [ ] Cada dato publicado lleva su propio timestamp y pasó su TTL (sección 3) — o está marcado como envejecido.
- [ ] PIN/EM/muros provienen de Flight Deck (vía Gateway), o están declarados como no disponibles — nunca un cálculo paralelo sin avisar.
- [ ] El JSON publicado contiene todos los campos estructurados (heatmap, cotizaciones, VIX, drivers, "Nuestra lectura") — no solo lo que alimenta el HTML.
- [ ] Controles técnicos existentes (hashes, CORS, duplicación) siguen pasando — pero el validador también confirma completitud analítica, no solo integridad de archivo.

## 8. Procedimiento de actualización de este contrato

Este documento vive versionado en GitHub (no en memoria de conversación). Cualquier ajuste futuro se propone como diff a este archivo, se discute con Eduardo, y al aprobarse se commitea con su propio mensaje — así el historial de ajustes queda en `git log`, no en el recuerdo de ChatGPT.

---

**Siguiente paso:** Eduardo comparte este documento con ChatGPT en el chat de diseño del pre-market, para que lo revise, proponga ajustes si algo no es viable técnicamente, y lo adopte como fuente única antes de la siguiente corrida.



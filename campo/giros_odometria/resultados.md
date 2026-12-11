# Giros con odometría y tiza · resultados

Protocolo en `LEEME.md`. Una sección por prueba, apenas termina. Medidas en cm.

**Fecha:** —  · **Equipo:** EDR18N2 funcional prestado · **Log:** `herramientas/rig/logs/teleop_wasd_<fecha>.log`

## T0 · Preparación

| Qué | Valor |
|---|---|
| `odometria_log.py --prueba` | — |
| marcas I / D sobre el eje de carga, o cuánto por delante (`--adelante`) | — |
| I ↔ D en el equipo (`--ancho`) | — |
| piso (superficie, libre de cuánto) | — |

## Plantilla (copiar por prueba)

### Tn · <rueda> · <marcha> · MARCA n

| Etiqueta al parar | giro … · avance … · de lado … · medio del eje … |
|---|---|

| | 1ª | 2ª | (3ª) |
|---|---|---|---|
| I1 ↔ D1 | | | |
| I2 ↔ D2 | | | |
| I1 ↔ I2 | | | |
| D1 ↔ D2 | | | |
| I1 ↔ D2 | | | |
| D1 ↔ I2 | | | |

Lo que dio `odometria_log.py … --marca n --tiza …`:

```
```

Notas (la rueda, el piso, si patinó, si se paró a mitad):

## Resumen

| Prueba | Giro log / tiza | Medio del eje: log vs tiza | Lo que ajusta |
|---|---|---|---|
| T1a | | | centro · marcha |
| T1b | | | centro · marcha |
| T2 | | | e · giro |
| T3 | | | e · giro |
| T4 | | | **¿la vuelta con odometría sola?** |
| T5 | | | giro ×4 |
| T6 | | | escala del ángulo |

## 01-dic-2026 · notas de la mañana (recta_auto.py, placa del timón soldada)

- **El equipo centra la rueda solo al arrancar.** 5.0 s después de `OPERACIONAL` (12:51:09, 13:22:04, 13:30:43), node 4
  lleva la rueda a ~+40° (~50 °/s) y la vuelve al centro, **sin mando nuestro** (gps 0, sin objetivo). Termina en
  `ang` 0.4–0.9 (la recta del modelo es 1.20). Decía: «salto por volante acumulado» → es: la rutina de arranque
  (maje: «el equipo solo alinea la rueda al centro»). El 23-nov 13:13:48 tiene la misma forma (sin el arranque en el log).
- El sentido del timón con la placa soldada es **+1** (con el protoboard era −1).
- `recta_auto.py`: arma siempre desde cero (llave OFF + Enter), espera la vuelta de centrado y no toca el timón
  hasta arrancar. Primer intento de marcha: 4 s con `x182=003C0000 02…` y el equipo no se movió (¿pedal?, sin confirmar).

### 01-dic · rectas con `recta_auto.py` (OTRO EDR18N2, no el del 23-nov)

| Corrida | Marcha | Odometría (medio del eje) | Flexómetro (maje, a ojo) | tiza / odometría |
|---|---|---|---|---|
| 13:31 (log `recta_auto_20261201-133146`) | 60/255, tortuga, 0.04 m/s | 1.603 m, y +0.2 cm, θ +0.05° (cortó a 40 s) | ~1.45 m | ~0.905 |
| 13:48 (log `recta_auto_20261201-134745`) | 100/255, 0.13 m/s | 3.069 m, y +0.3 cm, θ +0.01° | 20–22 cm antes de los 3 m (~2.79) | ~0.91 |

- Las dos dan la escala de la marcha ~9 % alta **en este equipo**: el 7.30e-4 es del equipo del 23-nov (3.443 contra
  ~3.4). Sin confirmar con las seis distancias.
- 13:48: el **culo se corrió ~11.25 cm a la izquierda** (contra una línea de referencia) y la odometría dice recto
  (θ +0.01°). Un error de recta del `0x184` que diera eso solo con el giro haría rotar el equipo ~12° en 2.8 m, que se
  habría visto. Más probable: la línea de referencia no salió paralela al equipo (2.3° bastan). Sin resolver: lo cierra
  la tiza de I y D con las seis distancias (T1).
- `odometria_log.py` lee el log de `recta_auto.py` (MARCA 1 al arrancar, desde hoy): 13:48 → 306.9 cm, giro +0.01°,
  ang medio +1.20.

### 01-dic · escala de la marcha con 3 m de cinta, ida y vuelta (teleop, maje manejando)

Log `herramientas/rig/logs/teleop_wasd_20261201-140011.log`, `odometria_log.py`. maje llevó el culo de la marca de 3 m a
la de 0 y de vuelta: **3.00 m en punto las dos veces**.

| Tramo | Odometría (medio del eje) | Rueda recorrió | Real | Real / odometría |
|---|---|---|---|---|
| MARCA 1, atrás | 330.1 cm (giro −1.40°) | 3.302 m | 3.00 | 0.909 |
| MARCA 2, adelante | 332.7 cm (giro +2.21°) | 3.324 m | 3.00 | 0.902 |

**Escala de este equipo: 0.905 × 7.30e-4 = 6.61e-4 m/s por unidad del `0x188`** (igual que las dos rectas de antes,
~0.905 y ~0.91). Decía: 7.30e-4 (equipo del 23-nov). `recta_auto.py --escala` ahora vale 0.905 por defecto; el ESP
sigue integrando con 7.30e-4 (no se recargó). La recta del `0x184` queda pendiente: maje manejó a mano y la rueda se
corrigió en el camino (ang −2.8…+2.8).
- **Cargado al ESP (01-dic, tarde):** `teleop_wasd.ino` integra con **6.61e-4**; `recta_auto.py --escala` volvió a 1.0.
  Logs de antes de esta hora llevan 7.30e-4 (`dist` ~10 % alto); de acá en adelante, la escala de este equipo.
  Ojo: `odometria_log.py` imprime su «escala de la marcha» contra el 7.30e-4 de `odometria.py`, pero lee el `dist`
  del ESP: desde ahora el k que da es relativo a 6.61e-4.

### 01-dic 14:14 · recta con tiza en I y D (`recta_auto_20261201-141404.log`, ESP con 6.61e-4)

- Fue a **0.40 m/s** (las corridas anteriores, 0.14). Cortó a x = 3.075 a 0.38 m/s y **frenó 29 cm** (odometría 3.361).
  El culo quedó a ~3.15–3.16 de la línea de 0 (maje).
- Tiza (cm): I1-D1 120 · I2-D2 120 · I1-I2 314.5 · D1-D2 305 · I1-D2 331.5 · D1-I2 331.5. **Cierre 3.6 cm**: con los
  anchos y las diagonales iguales, I1-I2 y D1-D2 tendrían que ser iguales. Una de las cuatro largas está corrida 3–4 cm.
  Los lados dicen giro −4.5° (a la derecha); las diagonales iguales dicen sin giro. No se sabe cuál. Volver a medir.
- Avance del eje con cualquiera de las dos lecturas: ~3.09–3.10 m contra 3.361 del log → **tiza / log ≈ 0.93 con la
  escala NUEVA** (a 0.14 m/s daba 1.00). Sospechosos: el `0x188` no lineal arriba de ~0.35 m/s (el 23-nov se vio lineal
  hasta 0.35), patinaje de la motriz al arrancar o frenar fuerte. Sin confirmar.
- Recta del `0x184` según la tiza (si los lados están bien): −1.07°. No se toma hasta que cierre.

**Corrección (01-dic, misma corrida):** decía «la tiza no cierra, una medida está corrida 3–4 cm» → **es: cierra.** maje
confirmó las medidas. Ajustando las cuatro largas con los anchos en 120, el residuo es **0.3 cm** (sacando cualquiera,
las otras tres la predicen a 1.4 cm). Qué lo tumbó: el argumento «diagonales iguales = sin giro» es falso, porque un
giro con corrimiento lateral también deja las diagonales iguales. El «cierre 3.6 cm» de `odometria_log.py` no coincide
con este ajuste (la pose sí: −4.6°, eje +309.5 / −12.3): revisar cómo calcula el cierre.

- **El equipo giró −4.5° (a la derecha)** y el medio del eje se corrió **12.3 cm a la derecha** en 3.09 m; la
  odometría creyó 0°. Con la rueda en +1.25° de media, eso pide la **recta del `0x184` en −1.07°** (no en +1.20): la
  rueda iba 2.3° a la izquierda de la recta real. El modelo lo reproduce solo: −4.25° y −12.1 cm.
- Pendiente el control: una recta con `--recta -1.07`, con tortuga, tiene que terminar con I1-I2 ≈ D1-D2.

### 01-dic 15:10 · el control con `--recta -1.07`, tortuga (`recta_auto_20261201-150946.log`) — **la recta del MT 122**

**Los equipos:** el 23-nov fue el **MT 118**; hoy es el **MT 122**. Lo del 118 no se descarta: es de otro equipo.

Tiza (cm): I1-D1 120 · I2-D2 120 · I1-I2 300–302 · D1-D2 299–300 · I1-D2 323 · D1-I2 323. Odometría: cortó en 3.005
(una línea T cada 100 ms a 0.117 m/s = hasta 1.2 cm de pasada), frenó 4.6 cm, 3.051 al parar.

| | 14:14 (`--recta` +1.20, 0.40 m/s) | **15:10 (`--recta` −1.07, 0.12 m/s)** |
|---|---|---|
| giro según la tiza | −4.5° | **−0.5 a −1.0°** (lo que da ±1 cm de cinta en los lados) |
| medio del eje, de lado | −12.3 cm | **−1.2 a −2.5 cm** |
| recta del `0x184` que cierra el giro | −1.07° | **−1.31 a −1.58°** |
| tiza / log (avance) | 0.93 | **0.98–0.99** |

**La recta del MT 122 está en −1.3° (±0.3)**, contra +1.20 a ojo en el 118. `recta_auto.py --recta` vale −1.30 por
defecto. Lo que queda (≤ 1° en 3 m) está en lo que resuelve la cinta. Ojo: el centrado propio del equipo al arrancar
deja la rueda en `ang` 0.4–0.9, no en −1.3. `odometria_log.py` sigue dando «cierre» de 1.8 cm con medidas que un
ajuste propio cierra mejor: revisar.

| Parámetro | MT 118 (23-nov) | MT 122 (01-dic) |
|---|---|---|
| escala del `0x188` | 7.30e-4 (3.443 contra ~3.4) | **6.61e-4** a 0.12–0.14 m/s (a 0.40 m/s da ~7 % alto) |
| recta del `0x184` | +1.20 (a ojo) | **−1.3 ± 0.3** (tiza) |
| frenado | — | 29 cm desde 0.38 m/s · 4.6 cm desde 0.12 m/s |

### 02-dic · el «cierre» de `odometria_log.py`, corregido

| Decía | Es | Qué lo tumbó |
|---|---|---|
| cierre = cuánto le erra I2-D2 a lo que dan las otras cinco (le carga todo el error de cinta a una medida) | **cierre = el residuo máximo del ajuste por mínimos cuadrados de las seis distancias** | maje y el Claude de campo, 01-dic: 3.6 cm donde un ajuste de todas daba 0.3 |

Con las medidas del 01-dic: **14:14 → cierre 0.3 cm** (giro −4.55°, eje −12.3 cm de lado, igual que el ajuste a mano);
**15:10 → cierre 0.2 cm** (giro −0.7°, −1.9 cm). La pose casi no cambia; lo que cambia es que el cierre ya no da falsas
alarmas. Sigue delatando una medida con 5 cm de error (`--prueba`, que ahora incluye la tiza real de las 14:14).

### 09-dic · G1 desde la ventana (MT 122, `teleop_wasd_20261209-112326.log`)

Marcha 102 **sin tortuga: 0.34 m/s** (la tabla supone 0.12). Rueda +28.4 (δ +29.7). La ida soltó con el frenado fijo de
4.6 cm y se pasó: **0.800 m de rueda en vez de 0.60**. Tiza (cm): I1-D1 120 · I2-D2 120 · I1-I2 72.8 · D1-D2 48.5 ·
I1-D2 133 · D1-I2 133, cierre 0.4 cm.

| | log | tiza |
|---|---|---|
| giro | −13.12° | **−11.70°** (diferencia +1.42°, escala del giro 0.89) |
| medio del eje | (+59.8, −6.9) cm | **(+60.1, −6.2) cm** — separados 0.8 cm |

La vuelta (S los mismos metros) quedó a unos cm del inicio (maje). Arreglos en la ventana: el frenado se anticipa con la
velocidad (~2·v², mínimo 4.6 cm) y la pose ya no se pone en cero en I2. Repetir a 0.12 m/s (tortuga) antes de leer la
escala del giro: a 0.40 m/s la marcha ya daba ~7 % alta.

### 09-dic · G2 (mismo log, MARCA 4–5), tortuga, marcha 60

Rueda −30.9 (δ −29.6), 0.569 m de rueda (frenado de 4.6 cm bien a esta velocidad). Volvió sobre I1/D1 «pareciendo
perfecto» (maje). Tiza (cm): I1-D1 120 · I2-D2 120 · I1-I2 42 · D1-D2 64.9 · I1-D2 129 · D1-I2 129, cierre 0.9 cm.

| | log | tiza |
|---|---|---|
| giro | +9.51° | **+11.11°** (diferencia +1.60°) |
| medio del eje | (+54.4, +4.5) cm | **(+52.8, +5.1) cm** — separados 1.7 cm |

**G1 y G2 juntos:** el eje cae a 0.8 y 1.7 cm de la tiza. El giro del log queda **~1.5° más a la derecha que la tiza
en los dos** (G1 −13.1 contra −11.7; G2 +9.5 contra +11.1): no es una escala (sería al revés en un lado), es un
corrimiento parejo. Sospechosos, sin decidir:
1. **la marca**: 1.5° son 3 cm de error entre I y D a lo largo de 1.2 m;
2. **un corrimiento de la recta en giro**: pediría 3–5° de δ, y la recta de 3 m del 01-dic da < 1° → poco probable;
3. algo del arco que la recta no ve (cómo lee el `0x184` en curva).
Qué lo separa: G4/G5 (±15°, 1.2 m de rueda): si el corrimiento sigue en ~1.5° con el doble de recorrido, es la marca;
si crece con los metros, es del modelo.

### 09-dic · G3 dos veces (`teleop_wasd_20261209-122906.log`, MARCA 1–2 y 3–4)

Rueda +28.3 (δ +29.6), 1.17 m de rueda las dos veces. **Las dos corridas dan lo mismo en el log** (giro −19.58 / −19.62°,
eje (+88.7, −15.3) / (+88.8, −15.4)): es repetible. Volvió a ~1 cm del inicio (maje). Tiza (cm, una de las dos; anchos
supuestos 120): I1-I2 108.6 · D1-D2 69.1 · I1-D2 151 · D1-I2 142, cierre 0.7 cm.

| | log | tiza |
|---|---|---|
| giro | −19.62° | **−19.17°** (diferencia +0.44°) |
| medio del eje | (+88.8, −15.4) cm | (+86.1, −20.3) con las marcas en el eje; **(+86.9, −15.3) si las marcas quedaron ~15 cm por delante del eje** (punta de las patas) |

Con el doble de recorrido que G1/G2, la diferencia de giro **bajó** a 0.4° (era ~1.5°): no crece con los metros, así que
lo de G1/G2 apunta a la marca, no al modelo. El eje: 5.6 cm de diferencia si las marcas están en el eje, 1.9 cm si
están 15 cm adelante. Falta saber dónde se marcó y el ancho real I1-D1.
- **Las marcas del G3 eran la punta de las patas: 120 de ancho, 18 cm por delante del centro de las ruedas de carga**
  (maje). Con `--adelante 18`: eje tiza (+87.1, −14.4) contra log (+88.8, −15.4) → **2.0 cm**. G3 queda: giro a 0.44°,
  eje a 2.0 cm. La silueta de la ventana usa ahora la punta a +0.18 (era +0.25 sin medir).

### 10-dic · G8 dos veces (`teleop_wasd_20261210-112127.log`, MARCA 1–2 y 4–5), tortuga, marcas en la punta de las patas

Rueda +79.1 (tope corto), 1.17 m de rueda. **El log repite**: −38.73 / −38.67°, eje (+2.3, −0.8) cm las dos veces.
Tiza de la 2.ª (cm): I1-D1 120 · I2-D2 120 · I1-I2 38.5 · D1-D2 43.1 · I1-D2 124 · D1-I2 98.4 (cierre 1.2 cm), `--adelante 18`:

| | log | tiza |
|---|---|---|
| giro | −38.99° | **−38.49°** (+0.50°) |
| medio del eje | (−2.5, +0.9) cm | **(−2.5, +0.0) cm** — separados 0.9 cm |

**El pivote sobre el eje de carga sale como dice el modelo: el eje se corre 2.5 cm en 39° de giro.** Con `e` mal se
correría decenas de cm: **`e` = 0.325 (del 118) sirve en el 122.** Vuelta (S los mismos metros): según el log vuelve a
(0.0, 0.0) y +0.16°; la tiza la deja a 2.5 cm (I3-I1) y 3.2 cm (D3-D1). La 1.ª corrida: I3 a ~1.5 cm atrás y 1.5 a la
derecha de I1 (maje). Medidas de la vuelta en la 2.ª: I3-I2 40.1 · D3-D2 39.6.

### 10-dic · G9 (mismo log, MARCA 7–8), marcha 100 con tortuga (0.12 m/s), marcas en la punta de las patas

Rueda −100.6 (tope largo), 1.21 m de rueda. Tiza (cm): I1-D1 120 · I2-D2 120 · I1-I2 40.1 · D1-D2 42.9 · I1-D2 99 ·
D1-I2 124.2 (cierre 0.8 cm), `--adelante 18`. Vuelta: I3-I1 1.2, D3-D1 1.7.

| | log | tiza |
|---|---|---|
| giro | +40.06° | **+39.07°** (−0.99°) |
| medio del eje | (+3.1, +1.1) cm | **(+1.2, +0.9) cm** — separados 1.9 cm |

**Los dos pivotes calzan:** el eje se mueve 1–3 cm en ~39° de los dos lados → **`e` = 0.325 confirmado en el 122, por
los dos topes.** Y la escala del giro (tiza / log) sale pareja en todo lo bien marcado: **G3 0.977 · G8 0.987 · G9
0.975 → ~0.98**: la odometría cuenta ~2 % de giro de más (en 90° serían ~1.8°, y G11 acepta ±1°). Sospechosos: el
entre ejes del 122 (1.688 es del 118; 0.98 lo llevaría a ~1.72) o la escala de la marcha en giro. No se toca hasta G11.
- **10-dic, cargado al ESP: escala de la marcha 6.48e-4** (6.61e-4 × 0.98). Decía 6.61e-4 (3 m de cinta, culo a ojo,
  01-dic). Lo tumbó: la recta con tiza del 01-dic (0.98–0.99), el avance del eje en G3 (0.981) y el giro en G3/G8/G9
  (0.977/0.987/0.975) piden lo mismo; el entre ejes se deja en 1.688 (maje). **G11 lo prueba**: si se pasa, se vuelve a
  6.61e-4. Logs de antes de esta hora llevan 6.61e-4.

### 10-dic · G11, primera (`teleop_wasd_20261210-134350.log`, MARCA 1), tortuga, marcas en la punta de las patas

Retrocedió 7 cm y giró con la rueda en −97.9 (δ −96.6). Pasillo de tiza a ~2.965 m (3.5 cm angosto; línea chueca, a
ojo): **el culo pasó sobre la línea de enfrente, dentro de su grosor, sin cruzarla** (margen esperado ~4 cm con ese
pasillo; 7.5 con 3.00). Tiza (cm, anchos 120): I1-I2 70 · D1-D2 104 · I1-D2 113.3 · D1-I2 59.5, cierre 1.1 cm,
`--adelante 18`.

| | log | tiza |
|---|---|---|
| giro | −88.92° | **−88.70°** (+0.22°) ✔ (acepta ±1°) |
| medio del eje | (−20.3, +13.9) cm | **(−14.1, +10.9) cm** — separados **6.9 cm** ✘ (acepta 3) |

**El rumbo de la vuelta del pasillo sale con odometría sola; la posición del eje, no todavía** (6 cm, casi todo a lo
largo del rumbo inicial). `odometria_log.py` dice que un `e` de 0.279 (no 0.325) lo explicaría dejando 2.2 cm; pero G8 y
G9 (eje a 0.9 y 1.9 cm) apoyan 0.325. Sin decidir: repetir G11 (¿es repetible?) antes de tocar `e`. La rueda en −97.9
está a 3.6° del tope largo (−101.5).

**Nota de maje sobre la primera G11 (10-dic):** las uñas iban **raspando el piso** durante la corrida. Eso arrastra el
frente y puede explicar parte de los 6.9 cm (la odometría no ve un patinazo). Se repite con las uñas arriba.

### 10-dic · G11, segunda (`teleop_wasd_20261210-153524.log`, MARCA 1), tortuga, marcha 102 (0.12 m/s)

Mismo pasillo (11 cm a la punta de las uñas, 12 cm al culo, de casualidad). En la primera las uñas **rasparon el piso**
(maje). Vuelta: I3 y D3 a 2 cm de I1 y D1. Tiza (cm): I1-I2 77.5 · D1-D2 98.4 · I1-D2 115.5 · D1-I2 54.3, cierre 1.2 cm.

| | log | tiza |
|---|---|---|
| giro | −89.71° | **−88.89°** (+0.82°) ✔ |
| medio del eje | (−21.0, +13.8) cm | **(−11.6, +3.8) cm** — separados **13.7 cm** ✘ |

**Las dos G11 juntas:** el log se repite (eje (−20.3, +13.9) y (−21.0, +13.8)), **la tiza no**: (−14.1, +10.9) y
(−11.6, +3.8), 7 cm entre sí. El `e` que «explicaría» cada una tampoco se repite (0.279 y 0.229). Lectura: con la rueda
a −97.9 (a 3.6° del tope) **el equipo no hace dos veces lo mismo y la odometría no lo ve** (patinaje de la motriz al
pivotar; en la 1.ª, además, las uñas rozando el piso). No se toca `e` (G8/G9 lo apoyan).

**Respuesta a la pregunta de la tarea B: la vuelta del pasillo con odometría sola da el RUMBO (0.2 y 0.8°, acepta 1°)
pero NO la POSICIÓN (7–14 cm, acepta 3).** Hace falta una corrección después del giro (la línea, la marca frente a la
bahía, ArUco o la cámara de las uñas), como ya suponía la sim (`sim-gazebo/`: la marca tras el giro, uñas 1.6 → 1.1 cm).
- **Criterio de maje (10-dic), que manda sobre el «✘» de la posición:** al SALIR de la bahía no importa dónde crea la
  odometría que quedó el eje, porque la línea lo corrige; lo que importaba era el rumbo y que el culo no cruzara la cara
  de enfrente, y las dos cosas salieron. Al ENTRAR, la vuelta repite el camino a ~2 cm (I3/D3 contra I1/D1 en las dos
  corridas). **El giro de la vuelta del pasillo queda resuelto con odometría; la posición fina la da la línea.**

**Nota (11-dic, maje): las dos G11 no son una repetición.** Cambiaron dos cosas a la vez, y las dos pueden mover el eje sin
que la odometría lo vea:

| G11 | marcha (`m` en el log) | velocidad máx (log) | uñas | eje vs tiza |
|---|---|---|---|---|
| 1.ª | 60 | 0.049 m/s | raspando el piso | 6.9 cm |
| 2.ª | 102 | 0.126 m/s (2.6×) | arriba | 13.7 cm |

Con el doble de velocidad, el doble de error: eso calza con que la motriz patine más al pivotar rápido. «No se repite»
no está probado. **Falta la repetición limpia: marcha 60, uñas arriba, tiza.** Si da ≤ 3 cm, el pivote lento sale con
odometría sola. Cuesta tiempo: la motriz recorre ~2.7 m en los 90° (a 1.70 m del centro), ~55 s a 0.05 m/s contra
~21 s a 0.126. Si da ~7 cm otra vez, el error es del pivote y no de la velocidad.

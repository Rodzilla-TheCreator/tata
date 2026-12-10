# 07-dic-2026 · medidas estáticas del MT 122 (maje, flexómetro)

| Medida | Valor | Antes en el repo |
|---|---|---|
| ancho pata a pata por fuera (`W_MAX`) | **1.315 m** | 1.315 del repo, nunca medido (valor de tabla del `b1`) → **confirmado** |
| culo → eje de las ruedas de carga (`XPIV`) | **1.93 m** | 1.928 derivado (2.91 − 1.20 + 0.219, batería de 539) → **confirmado** |
| chasis → piso | **6 cm** | — |
| punto más bajo de la torre → piso | **5.5 cm** | — |

Con el entre ejes de 1.69 (MT 118, 23-nov), las dos confirman la batería de 539 también en el 122.

Pendientes para la cámara de la línea (`docs/26`, fase 0): la foto del costado izquierdo (la columna fija), del borde
delantero de la ventana de la batería a la cara del mástil, y **desde qué altura y hasta qué altura del piso** hay
columna donde atornillar un soporte (la cámara de la franja va a ~0.40 m del piso según `sim-gazebo/franja.py`).

## C3 · los topes de la rueda del MT 122 (teleop, botones «buscar tope»)

| Tope | Pico (empujando) | Queda en (reposo) | Desde la recta (−1.3) | MT 118 |
|---|---|---|---|---|
| corto | +80.6 / +80.9 | **+80.0** | δ +81.3 | +81 (23-nov) / +79.4 (24-nov) |
| largo | −103.2 | **−101.5** | δ −100.2 | −103 (23-nov) / −104.4 (24-nov) |

La rueda se pasa ~1–1.7° mientras la empuja y a los pocos segundos vuelve al valor de reposo (maje: «deja pasarse
por pocos segundos pero se regresa»). Sin explicar: ¿node 4 la devuelve a su límite, o es la elasticidad de la
dirección? Antes de este cambio el software recortaba a −100 / +78 (C3 daba −99.6 / 77.7, era el recorte).
Lo que usa el resto: la receta del pasillo pide δ −96.6 (`ang` −97.9) → 3.6° antes del tope largo; los botones y A/D
no pasan de −100 / +78. `percepcion/odometria.py` (`TOPES_184`) y la sim siguen con los del 118.

## 09-dic · tortuga y parking de la pantalla, en el bus (`herramientas/rig/logs/grabar_pantalla_20261209-121957.log`)

Con el pedal emulado pisado y el equipo quieto (`grabar_teleop.py pantalla`), 4 veces cada botón. La pantalla le escribe
al **nodo 3 (tracción)** por SDO (`0x603`, objeto **`0x5651.01`**, 4 bytes), repetido cada tanto:

| Estado (maje) | bytes 4–5 |
|---|---|
| parking, sin tortuga | `82 03` |
| parking, con tortuga | `82 83` |
| sin parking, sin tortuga | `02 03` |

**Byte 4 bit 7 = PARKING, byte 5 bit 7 = TORTUGA**, 10 de 10 pasos. Lo confirma el `0x303`: byte 4 `43` con tortuga
(`00` sin), y su trama `D0…` lleva `C1` en el byte 2 con parking (`00` sin). El análisis automático del script dio 5
candidatos falsos (el `0x303` multiplexa y el `0x604/0x584` es la pantalla leyendo valores del nodo 4).
`teleop_wasd` ya lo lee (`tortuga=` y `parking=` en la línea T, y en la ventana). **Solo se lee**: cambiarlo sería
escribir ese SDO haciéndonos pasar por la pantalla, que lo vuelve a escribir sola.

| punta de las patas → centro de las ruedas de carga (hacia las uñas) | **18 cm** (09-dic) | +25 supuesto en la silueta de la ventana |

## 09-dic · hidráulica: ¿el bus dice dónde están las uñas? (`herramientas/rig/logs/teleop_wasd_20261209-132454.log`)

Grabación guiada en el teleop (maje con el control, pedal emulado, equipo quieto), 8 movimientos dos veces cada uno,
`analizar_hidraulica.py`. **Ningún byte queda cambiado después de moverse: no hay sensor de posición de altura,
pantógrafo, desplazador ni inclinación en el bus.** Solo hay actividad mientras se mueve: `0x30A` (las válvulas: un par
de bytes por función), `0x187`/`0x387` (la bomba; en todo menos BAJAR, que baja por peso), `0x305` b0 (01 subir, 03
bajar). La posición de las uñas tiene que salir de la cámara de las uñas o de tiempos (`docs/26` fase 3).

- **Corrección de los botones de la inclinación** (maje): el **bit 2 (E) sube las puntas** y el **bit 1 (W) las baja**.
  Decía (23-nov, `multipiloto.md`): «E 02 puntas abajo, W 01 puntas arriba». Las etiquetas del teleop estaban al revés;
  corregidas (cruceta → = arriba; teclas I = arriba, K = abajo).
- **El desplazador en su tope mueve un poco las uñas** arriba/abajo (maje). El log muestra que la ventana mandaba solo el
  desplazador (y = 0): no es nuestro mando. Sin explicar; comparar con el multipiloto real.

| uña: punta → cara vertical (talón) | **1.06 m** (10-dic, MT 122) | 1.20 de RETHINK (24-ago, equipo del cliente, «punta a torre»): **son otras uñas** |

El G11 del taller se ubica **por las patas**, no por la punta de la uña: cara de la bahía a 0.95 m delante del eje de
carga (0.77 desde la punta de las patas), cara de enfrente a 2.05 m detrás. La uña del modelo (`giros.html`, punta a
0.98 del eje) está sin verificar en el 122: falta punta de uña → eje de carga con el pantógrafo recogido.
- 10-dic (maje): con uñas de 1.06 el largo total es ~2.77 (no 2.91), y con el eje donde lo pone la receta **la punta de
  la uña queda 11 cm ANTES de la cara de la bahía** (no 3 cm pasada). El giro no cambia: el margen lo pone el chasis
  (7.5 cm). La ventana dibuja las uñas del 122 (punta a 0.84 del eje) y el G11 se ubica por las patas.

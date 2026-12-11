# El line follower en el sitio: calibrar y la prueba de aceptación (preparado el 07-dic-2026)

**Para el Claude de campo (i3 en el taller; maquinon/superspeed en RETHINK).** maje en el **pedal real**, nadie a menos de
2.5 m. El programa es `sim-gazebo/campo_linea.py`, el mismo que se probó en la sim; la calibración, `sim-gazebo/calibrar_sitio.py`.
El sitio es un archivo: `sim-gazebo/sitios/taller.json` o `rethink.json`. **En el código no hay ningún número de sitio.**
Encargo: `sim-gazebo/ENCARGO_CAMPO_LINEA.md`. Resultados de la sim: `sim-gazebo/resultados_superspeed.md` (J).

## Lo que lleva

- El montaje del 01-dic: ESP con `herramientas/rig/teleop_wasd.ino`, la cadena CAN aislada al DB9, el timón emulado.
- **Dos C920** en la columna fija (x −0.45 del eje de carga, una por costado), a **h 0.40, 46° hacia abajo**, mirando
  hacia afuera. Calibradas (`percepcion/calib_c920_640x480.npz`; si es otra cámara, calibrala primero: `percepcion/CALIBRAR_CAMARA_2.md`).
  **Foco fijo**: en la i3 (DirectShow) el programa apaga el autofoco y pone `foco` del sitio (30).
- Cinta (taller): amarilla de 50 mm (la Wadfow) o negra; tiza, flexómetro, cuatro cajas naranja de cartón de 30 cm.
- En la i3: `py -m pip install pyserial opencv-python numpy scipy`.

## 0 · El piso (solo el taller)

`py campo\aula\aula.py --linea` dibuja `campo/aula/plano_linea.svg` (abrilo en el navegador) con todas las medidas:

| Qué | Dónde (y = 0 el medio del pasillo, x = 0 la primera caja) |
|---|---|
| cinta, borde INTERIOR | \|y\| = 1.42, de x −1.30 a 8.77, los dos lados |
| cara de rack virtual (tiza) | \|y\| = 1.50 |
| cajas naranja | centro en x 0.06, 2.53, 5.00, 7.47; la cara sobre la tiza de 1.50 |
| bahía de prueba | lado izquierdo, entre las cajas 1 y 2 |
| cruz de SALIDA | x −0.50, y +0.349 (el medio del eje de carga) |
| cruz de LLEGADA | x 3.207, y +0.549 |

Medí dónde quedó **de verdad** cada caja y la cinta, y escribilo en `sitios/taller.json` (cada caja tiene que estar a
± 1 cm de lo que dice el archivo: la calibración de las cámaras se apoya en ellas).

## 1 · Recta (escala y recta del `0x184`)

Es la T1 de `campo/giros_odometria/` y ya se hizo en el MT 122 (01-dic: escala `6.61e-4` en el ESP, recta **−1.3°**).
Si es el mismo equipo, **no se repite**: copiá `recta_0x184_grados` al sitio. Si es otro, hacela con
`herramientas/rig/recta_auto.py` (tiza en las dos ruedas de carga antes y después, 3 m).

## 2 · El giro de la receta (`e`)

Rueda a **−96.6°** (bahía a la izquierda), quieto; tiza en el medio del eje de carga (y una raya en la dirección de las
uñas); 90° con la odometría (`recta_auto.py` no lo hace: usá el teleop y pará cuando la odometría diga 90°); tiza otra
vez. `herramientas/rig/odometria_log.py LOG --marca n --tiza … --centro -1.3` saca `e` del corrimiento del medio del eje
(el modo de equipo de `calibrar_sitio.py` que se anunciaba no existía). En la sim: **e 0.293 contra 0.300 verdadero, residuo
0.2 cm** (tiza de ±3 mm). Anotá también el giro de verdad (la raya): si no da 90 ± 1°, la odometría del giro está mal y
se para acá.

## 3 · Las cámaras

1. **Flexómetro**: `h` (piso → centro del lente) e `y` (el eje del equipo → lente) de cada cámara. Con una sola línea
   en la imagen, la altura y el ángulo se compensan (en la sim: h 0.26 con 33.5° explica lo mismo que 0.39 con 43°): la
   altura **se mide**, no se ajusta.
2. El equipo quieto con la cámara izquierda frente a la **caja 1**, en 3 desvíos (−4, 0, +4 cm, tiza) × 3 x (−8, 0, +8 cm):
   9 poses. Lo mismo frente a la **caja 2**. Después dado vuelta (uñas hacia −x) para la derecha.
3. `py sim-gazebo\calibrar_sitio.py --camaras --sitio taller --cams 0 1` (07-dic noche; el guion paso a paso está en
   `ENSAYO.md` §2.3) ajusta el ángulo con los dos bordes de la cinta, y la x de la cámara con cada caja.
   **Si las dos cajas no dan la misma x (± 2 cm), NO CIERRA y no guarda**: una caja está mal medida o se movió.

En la sim, con las cámaras montadas mal a propósito (2 cm, ±3°, ±1 cm de altura): α a 0.2° / 0.8°, x a 2 mm, y una caja
anotada **2 cm** corrida ya da NO CIERRA.

## 4 · La prueba de aceptación (sin inserción)

```
py sim-gazebo\campo_linea.py --equipo COM6 --sitio taller --camaras 0 1 --grabar campo\linea\<fecha>_<n>
```

El ESP tiene que estar **armado y con el CAN OPERACIONAL** (como lo deja `recta_auto.py`); este programa no arma. Medio
eje de carga en la cruz de SALIDA, Enter, y el equipo: quieto 2 s → sigue la cinta → cuenta las cajas → frena en la x
del giro → rueda a la receta → 90° → endereza → 7 cm hacia la caja → FIN. **Enter = PARAR** en cualquier momento; el pedal
siempre manda; si el programa se cae, el watchdog del ESP para todo a los 200 ms.

Se para solo (PERDIDO) si: quieto no ve la cinta · 50 cm sin cinta creyendo estar encima · 30 cm o 10° fuera de la línea ·
dos cajas seguidas rechazadas · **al frenar, no ve la caja de la bahía** · sin líneas T 0.5 s o el CAN no OPERACIONAL.

Con tiza en el FIN: **x** (a lo largo del pasillo: el lateral de las uñas frente a la bahía), **y** (hacia el rack) y el
rumbo, contra la cruz de LLEGADA. Cinco corridas. Pasa con **x ± 4.5 cm y rumbo ± 1°** las cinco.

En la sim (30 corridas, el equipo mal montado y calibrado con 2–3): **30/30, x máx 0.9 cm, y 1.5 cm, rumbo 0.20°**;
sin calibrar, **0/30** (rumbo 3.6°, máx 3.8). Patinazos de ±20–40 cm: todos PERDIDO; de 10 cm hacia atrás, lo corrige.

## 5 · Después

`py sim-gazebo\campo_linea.py --repetir campo\linea\<fecha>_<n>` en superspeed tiene que dar **BIT A BIT** (cada cuadro
se graba como el JPEG que se procesó). Cada corrida de campo queda como caso de prueba. Subí las carpetas y anotá en
`campo/linea/resultados.md`.

## RETHINK

Lo mismo con `--sitio rethink`, sin el paso 0. Lo que cambia: **la franja no está medida** (`y_interior` en el archivo es
de la foto, 1.35–1.47): se mide con flexómetro desde la cara del rack antes de nada, en tres puntos por lado, y si no es
recta (± 2 cm en 10 m), se anota. Los protectores naranja hacen de cajas. La franja está gastada y tiene tramos tapados:
la calibración de cámaras se hace frente a dos protectores con la franja bien pintada.

**Por qué la franja se mide primero (11-dic, sim):** cada cm que el archivo esté corrido de la franja real pasa entero
a la profundidad con la que el equipo termina el giro (3 cm de error → 4.3 cm; con flexómetro, ±1 cm → 2.3). La prueba
de la cruz no lo ve (mide x y rumbo); el margen del giro sí.

# 09-dic-2026 · MT 122 — giros G1–G3 con la ventana, tortuga y parking en el bus, la hidráulica no tiene sensores

**Equipo: EDR18N2 MT 122** (el mismo del 01 y 07-dic). maje con el **control de juego** y el **pedal emulado**
(el paro es su interruptor). Laptop de maje, COM6 = ESP con `herramientas/rig/teleop_wasd`.
Logs: `herramientas/rig/logs/teleop_wasd_20261209-*.log` y `grabar_pantalla_20261209-121957.log`.

## Lo que se encontró

| # | Decía | Es | Cómo se supo |
|---|---|---|---|
| 1 | G1/G2: la odometría gira ~1.5° de más hacia la derecha | **era la marca**: G3 (el doble de recorrido) da 0.4° | G3 dos veces, marcas en la punta de las patas; la diferencia no crece con los metros |
| 2 | — | **la odometría deja el medio del eje a 1–2 cm de la tiza** en los tres arcos | G1 0.8 cm, G2 1.7 cm, G3 2.0 cm (seis distancias, cierre ≤ 0.9 cm) |
| 3 | — | **G3 repetible**: dos corridas, mismo giro (−19.58 / −19.62°) y mismo punto (1 mm) | `odometria_log.py`, MARCA 1 y 3 |
| 4 | la punta de las patas a +0.25 del eje (supuesto) | **+0.18**, ancho entre puntas 1.20 | flexómetro (maje) |
| 5 | no se sabía si había tortuga/parking | **la pantalla le escribe al nodo 3 el SDO `0x5651.01`: byte 4 bit 7 = parking, byte 5 bit 7 = tortuga** | `grabar_teleop.py pantalla`, 4 veces cada botón, 10 de 10 pasos; lo confirma el `0x303` |
| 6 | «¿hay sensor de altura/pantógrafo/desplazador/inclinación?» | **no en el bus**: nada queda cambiado después de moverse; solo válvulas (`0x30A`), bomba (`0x187`/`0x387`, menos al bajar) y `0x305` b0 mientras se mueve | grabación HIDRÁULICA guiada, 8 movimientos × 2, `analizar_hidraulica.py` |
| 7 | puntas: E (bit 2) abajo, W (bit 1) arriba (23-nov) | **bit 2 sube, bit 1 baja** | maje, con la cruceta |
| 8 | — | **el desplazador en su tope mueve un poco las uñas**; la ventana mandaba y = 0 | log de la grabación; sin explicar, comparar con el multipiloto real |
| 9 | — | **la tortuga no se puede poner desde el teleop**: la pantalla reescribe `0x5651.01` cada 0.2–0.4 s | el mismo log |

Detalle de cada giro: `campo/giros_odometria/resultados.md`. Medidas: `campo/2026-12-07/medidas.md`.

## Giros con la tiza (todos en el 122)

| Giro | Velocidad | Giro log / tiza | Eje log / tiza (cm) | Distancia |
|---|---|---|---|---|
| G1 | 0.34 m/s (sin tortuga; se pasó: 0.80 m de rueda en vez de 0.60) | −13.1 / −11.7° | (+59.8, −6.9) / (+60.1, −6.2) | 0.8 cm |
| G2 | tortuga, marcha 60 | +9.5 / +11.1° | (+54.4, +4.5) / (+52.8, +5.1) | 1.7 cm |
| G3 ×2 | tortuga | −19.6 / −19.2° | (+88.8, −15.4) / (+87.1, −14.4) | 2.0 cm |

## Lo que se cambió en el código (todo en `main`)

- `teleop_wasd.ino` (cargado): volcado de tramas que cambian (`D1`/`D0`); lee **tortuga** y **parking** del SDO de la
  pantalla (`tortuga=` / `parking=` en la línea T); límite del objetivo de rueda −120/+100 (07-dic).
- `teleop_wasd.py`:
  - los **11 giros** seleccionables, cada uno con su **gráfica** (grilla en metros, trayectoria prevista con el modelo y
    los datos del 122, pose en vivo); **A** = RUN / siguiente paso; el frenado se anticipa con la velocidad
    (~2·v², mínimo 4.6 cm); la pose sigue desde I1;
  - el **control**: **X** = interruptor MANDO ACTIVO/INACTIVO (arranca inactivo; LB sigue siendo el pedal); stick
    derecho por eje dominante; cruceta sin diagonales; desplazador invertido; el control entero dibujado;
  - la grabación **HIDRÁULICA guiada** (maje mueve con el control, A = empiezo/terminé);
  - TORTUGA y PARKING en pantalla; botones «buscar tope»; recetas con el ángulo que mandan; etiquetas de las puntas
    corregidas; el texto de la prueba al lado de CANCELAR.
- `mando.py`: X y A; 29 pruebas.
- Nuevos: `grabar_teleop.py` (guion `pantalla` con el pedal emulado pisado), `analizar_hidraulica.py`,
  `monitor_serie.py` (04-dic). `grabar_can.py`: guion `pantalla` (sin pedal: el parking no responde).

## Pendiente

- **G8, G9 y G11** en el 122 (lo que mide la escala del giro y el `e` de la motriz; G11 es la vuelta del pasillo), con
  tortuga y marcas en la punta de las patas (`--adelante 18`).
- Repetir G1 con tortuga (el de hoy fue a 0.34 m/s).
- La tortuga «por software» (tope de marcha) y que las pruebas no corran sin tortuga: propuesto, sin hacer.
- El desplazador que mueve las uñas en su tope: probar con el multipiloto real.
- La posición de las uñas: con la cámara de las uñas o por tiempos (el bus no la tiene).

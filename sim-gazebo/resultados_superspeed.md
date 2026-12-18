# sim-gazebo en superspeed · resultados

Lo corre el Claude Code local de superspeed (`ENCARGO_LINEA_L2.md`), solo, sin maje. Lo más nuevo arriba de cada paso.


> **✔ Driver NVIDIA arriba (07-dic, 00:59).** maje registró la llave MOK y reinició: módulo 595.112 cargado con Secure
> Boot activo, RTX 4070. Lo que estaba bloqueado ya corrió (abajo: G paso 4 y «el L2 en vivo»).
>
> ~~El driver NVIDIA sigue caído después del reinicio (06-dic, 22:18): Secure Boot rechaza el módulo, la llave de DKMS
> no está registrada (`mokutil --import /var/lib/shim-signed/mok/MOK.der`, «Enroll MOK»).~~ Antes de eso: ~~«el módulo
> cargado es 595.84 y la biblioteca 595.112»~~, lo resolvió el primer reinicio.


## L · La cámara de fábrica, la ToF de la extensión y el lector de RETHINK (17-dic-2026)

`ENCARGO_L_CAMARA_FABRICA_TOF.md`. Sin EDR funcional: todo en Gazebo y en el ciclo de `ciclo.py`.

### §1 · La cámara de las uñas como las de fábrica (asumida)

`unas_mundo.CAMS['fabrica']`, `unas_gz.pal()`, `fabrica_unas.py`, `giro_unas.py`; en `percepcion/camara_unas.py`:
`detectar(..., montaje=)`, `montaje_virtual`, `desentrelazar`, `giro_de_unas`.

**La cámara:** PAL 720 × 576 (píxel no cuadrado, fy = fx · 16/15), HFOV 50°, desde un sensor de 640 × 480 (se baja y
se vuelve a subir), dos campos rendidos a 20 ms con el equipo moviéndose y entrelazados, σ 0.8 px horizontal (el ancho
de banda del compuesto), ruido σ 2 y MJPEG ~90. **Montada sobre la uña izquierda** (y +0.235), el lente girado 10° hacia
la otra (yaw −10°), 3 cm detrás del dorso. ¿Por qué sobre una uña y no al medio? Con 10° hacia la otra uña es lo único
que cierra: desde y +0.235 y a 1.23 m los dos huecos caen entre −27° y +7° del eje de las uñas, y el campo va de −35° a
+15°. Centrada y girada 10°, el hueco izquierdo queda afuera (+18°).

**El detector con montaje:** la imagen se pasa a una cámara VIRTUAL en el mismo lugar mirando derecho a lo largo de
las uñas (rotación pura, K_v R K⁻¹, exacta en pinhole; cx corrido para no perder campo) y el lateral sale respecto del
medio de las uñas. La uña propia queda justo debajo de la cámara y tapa el medio del hueco izquierdo: el detector por
estructura lo encuentra igual.

**La tabla** (a la distancia que decide, 1.23–1.26 m; ve el par / poses, y el error máx; 15 poses por base, semilla 7):

| h sobre el fondo de la uña | cámara | galva | negro | mixta | galva claro | lateral máx | distancia máx |
|---|---|---|---|---|---|---|---|
| 0.20 | C920 (I/K) | 11/15 | 15/15 | 7/15 | 14/15 | 0.1 cm | 0.2 cm |
| 0.20 | **fábrica, cuadro** | 10/15 | 14/15 | 9/15 | 11/15 | 0.3 cm | 0.5 cm |
| 0.20 | fábrica, un campo | 10/15 | 14/15 | 9/15 | 11/15 | 0.3 cm | 0.4 cm |
| 0.25 | C920 | 14/15 | 15/15 | 7/15 | 15/15 | 0.1 cm | 0.2 cm |
| 0.25 | **fábrica, cuadro** | 14/15 | 15/15 | 9/15 | 15/15 | 0.3 cm | 0.5 cm |
| 0.25 | fábrica, un campo | 14/15 | 15/15 | 7/15 | 15/15 | 0.3 cm | 1.1 cm |

**La de fábrica mide como la C920** (altura ≤ 0.3 cm, rumbo ≤ 0.6°), y a 0.25 ve algo más que a 0.20, como dijo K.
Más cerca de 1.23 m pierde el par antes que la C920 (va sobre una uña): no importa para medir, sí para el lector (§3).

**El control del giro (§1.4):** el mundo con los 10° y el detector sin ellos: **0/15 en galva, negro y mixta; en galva
claro 3/15 con 22 cm de lateral** (lo rechaza o lo mide mal: el detector SÍ usa el montaje). Y lo que de verdad importa:
**con el giro mal 2° (8 en vez de 10), el lateral sale +4.4 cm en todas las bases** (2.2 cm por grado a 1.25 m). El 10° de
la carcasa es de un vendedor: no se puede suponer.

**Por eso, el giro MEDIDO (`camara_unas.giro_de_unas`, `--giro`):** los cantos largos de las dos uñas son paralelos al eje
de las uñas; su punto de fuga da el giro (u = cx + fx tan yaw). Canny + Hough en la mitad de abajo, RANSAC, mínimos
cuadrados; pide ≥ 5 cantos. En Gazebo (`giro_unas.py`), mundo con −6, −8, −10, −12 y −14°, sin IBC y con la galva a
1.25 y 2 m: **error ≤ 0.10° en las 30**, cabeceo ≤ 0.24°. Con las uñas metidas en la base (0.6 m) quedaban 3–4 cantos y
salía 5–14° mal: con el mínimo de 5 cantos devuelve None. **CONTROL: la misma imagen con la mitad de abajo lisa (sin
uñas) → None las 40 veces.** Se mide con el pantógrafo adentro y las uñas libres, y se usa la mediana.

**En movimiento (§1.3):** 10 poses por caso, galva y mixta, h 0.20:

| durante 20 ms | cuadro (galva / mixta) | un campo (galva / mixta) | C920 |
|---|---|---|---|
| quieto | 10/15 / 9/15 | 10/15 / 9/15 | 11/15 / 7/15 |
| pantógrafo 0.30 m/s (6 mm a lo largo) | 7/10 / 6/10 | 7/10 / 2/10 | 7/10 / 4/10 |
| desplazador 0.08 m/s (1.6 mm de lado) | 7/10 / 6/10 | 7/10 / 5/10 | 7/10 / 4/10 |
| **elevación 0.20 m/s (4 mm de alto)** | 7/10 / **0/10** | 7/10 / **5/10** | 7/10 / 4/10 |

Los errores no cambian (lateral ≤ 0.1 cm). **El cuadro entero mide igual o mejor salvo mientras sube o baja**: ahí el
peine (~2.6 px entre campos) borra los bordes horizontales de la mixta, y un campo la recupera. El campo solo pierde la
mitad de la resolución vertical, que es justo lo que la mixta necesita. En el ciclo se mide quieto (MIDE espera 0.3 s):
cuadro entero. En las grabaciones de RETHINK, con el operador subiendo y bajando, `--campo`.

`desentrelazar` interpola las filas del otro campo; el `_fuente` de antes repetía cada fila y corría la imagen media fila
(0.8 mm de altura a 1.25 m).

**Lo que queda supuesto:** el HFOV, el sensor y el giro de la de fábrica (sin datasheet: `percepcion/camara_unas_fabrica.md`);
que va sobre una uña (lo dice «para que entre la otra uña»); sin cabeceo en la carcasa (si lo tiene, `giro_de_unas` lo
mide y hoy el detector no lo usa).

### §2 · La ToF de la extensión

`sim-gazebo/tof.py` (el sensor, `--cono`, `--flexion`, `--prueba`); en `ciclo.py`: `FuenteCiclo(tof=)`,
`ProgramaCiclo(tof=)`, el catálogo (`un_ciclo(catalogo=, libres=)`), la planta que EMPUJA (`verdad=dict(empuja_panto=)`)
y `python3 sim-gazebo/ciclo.py --tof`.

**2.1 · El modelo (SUPUESTO, lo mide el banco):** σ 5 mm a 1 m (mínimo 2 mm), 25 Hz, 40 ms de retraso, 2 % inválidas,
el cero a ±3 mm. `--prueba`: 25.0 Hz, 1.8 % inválidas, σ 5.1 mm, retraso medio 69 ms (40 + la espera al tick de 50).

**2.2 · El cono** (`--cono`). La geometría de las tijeras no está medida: se supone que los brazos quedan dentro de la
envolvente del carro (una tijera horizontal va de punta a punta y se cruza: siempre hay brazo junto al borde, a
cualquier distancia). Con el cono de 15° (ROI 4 × 4), la banderita a 3 cm retraída:

| extensión | distancia | radio del cono | ToF a 5 cm de los brazos | ToF a 15 cm | banderita 6 × 6 / cono |
|---|---|---|---|---|---|
| 0 | 0.03 m | 0.8 cm | — | — | 100 % |
| 0.29 | 0.32 | 4.6 | — | — | 54 % |
| 0.39 | 0.42 | 5.9 | **brazo, desde 0.35 m** | — | 33 % |
| 0.68 | 0.71 | 9.7 | brazo | — | 12 % |
| 1.067 | 1.10 | 14.8 | brazo | — | **5 %** |

- **Para que ningún brazo entre en todo el recorrido: el eje ≥ 15 cm por fuera de la envolvente** (de lado o por encima).
- **Lo más grave no son los brazos: la banderita de 6 × 6 llena el 5 % del cono extendido.** El resto ve lo que haya
  detrás (la base, el rack, el IBC). Para llenarlo, ~30 cm de lado. Qué reporta la VL53L1X con un blanco chico y otro
  detrás no lo sé: se prueba en el banco (`rig_unas/LEEME.md`, lo agregué).

**2.3 · El ciclo con la ToF en vez del bus y el catálogo de ocupación** (20 corridas por caso, taller, bahías 0 y 2):

El programa, con la ToF: la extensión filtrada (mediana de 3), su velocidad (recta en 0.4 s) y su atraso (las últimas
0.2 s contra la recta del segundo anterior). PARADO si va a menos de la mitad de la velocidad de la ficha o se atrasa
2 cm (quieto a menos de 5 cm del tope es el tope); SIN_TOF si no llega una medida válida en 0.3 s (y sin una reciente ni
arranca). La altura, sin bus: a tiempo con la cámara cerrando el lazo (K).

| caso | resultado |
|---|---|
| A → B → A con la ToF (la altura a tiempo) | **18/20**, 0 toques, 0 empujones, IBC ≤ 1.0 cm (las 2: la cámara no ve el par / no centra; con el bus para todo, 19/20) |
| la ToF con la altura por bus, hidráulica de la ficha | 19/20, **idéntico al bus para todo** (19/20, IBC ≤ 1.0 cm) |
| catálogo **bien** (la 2 ocupada → deja en la 1) | **19/20**, 0 toques, 0 empujones, IBC ≤ 1.4 cm (la que falta: la cámara) |
| catálogo **mal**, el pantógrafo se para al tocar (lo que suponía K) | **19/19 HUECO_OCUPADO, 0 empujones**, vuelve con el IBC en las uñas |
| catálogo mal, el pantógrafo **empuja** a 0.25 de su velocidad | 19/19 HUECO_OCUPADO, pero **lo corre 1.8 cm (máx 2.3)** |
| … a 0.50 | 19/19 HUECO_OCUPADO, **lo corre 4.3 cm (máx 6.0)** |
| … a **0.75** y **0.90** | **0/19: no lo ve. Lo corre 1.05 m y el ciclo termina «bien»** |
| CONTROL: a 0.50 sin juzgar la ToF | 0/19, lo corre 104 cm (el juicio es lo que para) |
| CONTROL: la ToF muerta | 19/19 SIN_TOF, sin extender (antes de un ajuste extendía 1 tick: ahora sin medida reciente ni arranca) |

(La que falta en cada fila es la misma corrida: la cámara no ve el par en A.)

**La conclusión:** con el catálogo bien, la ToF alcanza para dejar en N1 sin tocar nada. **Con una bahía mal catalogada,
la ToF solo protege si el pantógrafo se frena a la mitad o menos al tocar el IBC.** Un cilindro de alcance corre 1 t en
el piso con poca pérdida de velocidad (no lo sé para el EDR): si es así, ni la ToF ni la cámara (tapada por el IBC que se
lleva) lo ven. Lo que falta, en orden de costo:
1. **La presión hidráulica en el bus**, si está (el manual recorta la marcha entre 44 y 116 bar: hay un sensor). En
   cada salida el pantógrafo llega al tope y la presión salta: así se encuentra el byte en el bus que se grabe en
   RETHINK (LISTEN_ONLY). Con eso, el contacto es un salto de presión, no una caída de velocidad.
2. Mirar la bahía antes de dejar: algo por encima del IBC que se lleva (una cámara arriba del carro), o un telémetro de
   haz angosto (2°, no los 15° de la VL53L1X) por el túnel de la uña de la tarima que se lleva.
3. Que el operador catalogue bien (lo que pidió maje). Esto es lo que queda si 1 y 2 no salen.

Lo que probé y no sirvió: **dejar 15 cm de holgura antes de extender al dejar** (que el contacto caiga fuera de la rampa
de la válvula, a 3 cm): APROXIMA ya está a ~7 cm del final y no da más; con eso el empuje a 0.5 empeoró (mediana 4.3 →
5.8 cm). Quedó en 0. Al probarla encontré que, sin recortarla, metía el IBC 7.5 cm de más (19/20): arreglado y anotado.

**Lo que encontré de paso (de K, no de la ToF):** con la hidráulica real distinta de la ficha, el ciclo toca **también con
el bus para todo**: ×0.7 → 11/20 limpios (12 toques), ×1.3 → 1/20 (44 toques); con la ToF, 9/20 (22) y 1/20 (47): la
ToF casi no agrega. **La causa: NIVELA va a tiempo** (de 4° a 0, sin tope): con ×0.7 las uñas quedan a **+1.2°** (lo vi
en los toques) y las puntas rozan al salir y al entrar en la toma siguiente. K solo había barrido la hidráulica sin bus.
Hace falta leer la inclinación o nivelar contra algo; ~~no lo arreglé (no es del encargo)~~ **arreglado el mismo día, abajo**.

**NIVELA con inclinómetro (17-dic, pedido de maje).** `ciclo.py`: `FuenteCiclo(imu=)`, `ProgramaCiclo._nivelar`.

| | decía | es | qué lo tumbó |
|---|---|---|---|
| NIVELA | a tiempo, 4° / la velocidad de la ficha (en 0 no hay tope) | **a lazo cerrado con un inclinómetro en la placa de las uñas**: baja cortando antes por la demora de la válvula (con la velocidad medida), asienta, mide, y pulsos cortos hasta ±0.25° (6 como mucho). Sin medida, a tiempo como antes | con la hidráulica real ×0.7 / ×1.3 las uñas quedaban a +1.37 / −0.88° (medido en la planta) y rozaban, también con el bus |

El sensor, SUPUESTO: σ 0.05° por medida a 20 Hz (media de 0.15 s), un sesgo fijo de ±0.3° (el cero con un nivel, más la
pendiente del piso). En la planta, las uñas al empezar BAJA: ×0.7 **+1.37° → −0.02 / −0.11°**; ×1.3 **−0.88° → −0.06 / −0.22°**.

20 ciclos A → B → A por caso:

| hidráulica real | a tiempo (antes) | con inclinómetro |
|---|---|---|
| ×0.7, bus | 11/20, 12 toques | **19/20, 0 toques** |
| ×1.0, bus | 19/20, 0 | 19/20, 0 |
| ×1.3, bus | 1/20, 44 toques | **18/20, 0 toques** |
| ×0.7, sin bus | — | 19/20, 0 |
| ×1.3, sin bus | — | 18/20, 0 |
| ×0.7, ToF (altura por bus) | 9/20, 22 toques | 19/20, 0 |
| ×1.3, ToF (altura por bus) | 1/20, 47 toques | 18/20, 0 |

Las que faltan: la cámara no ve el par en A (la misma corrida de siempre) y, con ×1.3, «no se pudo centrar en 6
intentos» (estaba igual a tiempo: es el desplazador, no la inclinación; ~~sin arreglar~~ **arreglado, abajo**).

**Controles:** el inclinómetro **muerto** → nivela a tiempo, **11/20 con 12 toques, idéntico a antes**; con **1.5° de
sesgo** → **0/20, 57 toques** (el lazo usa la medida, y una mala lo rompe). **El cero que hace falta** (×0.7, 12 ciclos):
sesgo 0.5° → 12/12; 0.8° → 9/12 (3 toques); 1.0° → 2/12 (19). **El cero tiene que quedar a ±0.5°**: un nivel digital sobre
las uñas sobra. Solo probé el sesgo de un signo (las puntas quedan abajo).

Hace falta el sensor: el bus no tiene la inclinación (09-dic). Dónde va y qué comprar: `herramientas/rig_unas/LEEME.md`.

**CENTRA con la hidráulica ×1.3 (18-dic, pedido de maje).** `ciclo.py`, MIDE / CORRIGE / CENTRA; `CENTRA_V2 = False` es lo
de antes. La corrida que fallaba (semilla 9, ×1.3, bus):

```
mide lat −2.6 dz −0.5 cm rb +0.70°     → CORRIGE
mide lat +1.1 dz +0.3 cm rb +0.81°     ← el desplazador se pasó ×1.4 (la ficha × 1.3 más la válvula)
mide lat −0.3 dz −0.7 cm rb +0.53°     ← la altura, ya en tolerancia, se movió igual y se pasó
mide lat −0.0 dz +0.3 cm rb +1.24°     ← centrado, pero UNA medida de rumbo (σ 0.4°) pasó 1° → ROTA
mide lat +3.1 …                        ← girar corre la cámara 3 cm de lado: vuelta a empezar; al 6.º, PARADA
```

| | decía | es |
|---|---|---|
| el desplazador | a tiempo con la velocidad de la ficha | con una **ganancia que cierra la cámara** (lo pedido contra lo que cambió el lateral medido; 0.4–1.5, se reinicia al girar y en cada toma), como `g_z` y `g_rota`. También en CENTRA al dejar |
| el rumbo para decidir ROTA | la última medida | **la mediana desde el último ROTA** (el desplazador y la elevación no lo cambian) |
| la altura, con bus | se corregía todo lo > 1.5 mm | solo si pasa la tolerancia (5 mm), como ya se hacía sin bus |

La semilla 9: centrada en 3 medidas, IBC a 0.0 / 0.4 cm. 20 ciclos por caso, con el inclinómetro:

| hidráulica | antes | ahora |
|---|---|---|
| ×0.7, bus | 19/20 | 19/20 (IBC x máx 1.7 cm; era 0.9) |
| ×1.0, bus | 19/20 | 19/20 |
| ×1.3, bus | 18/20 (no centra) | **19/20** |
| ×0.7, sin bus | 19/20 | 19/20 |
| ×1.3, sin bus | 18/20 (no centra) | **19/20** |
| K, bus, ×1.0, sin inclinómetro, 30 | 29/30 | 29/30 |
| K, sin bus, ×1.0, sin inclinómetro, 30 | 28/30 | **29/30** |

La que falta en todas: la cámara no ve el par en A (la misma corrida). **CONTROL** (×1.3, bus, `CENTRA_V2 = False`): 18/20,
vuelve «no se pudo centrar en 6 intentos» en la misma. Lo que empeoró: con ×0.7 un IBC quedó a 1.7 cm de lado al dejar
(dentro de ±2; era 0.9): CENTRA usa la ganancia aprendida al tomar, y con pocas correcciones la aprende con ruido.

**2.4 · La altura** (`--flexion`). SUPUESTO del encargo: el carro se corre 2 cm por metro de altura con 1 t, la mitad
vacío. Pantógrafo afuera; lo que la ToF ve es la extensión sobre el carro; lo que no ve es cuánto se corre el carro:

| | mástil que gira en su pie (lineal en h, el supuesto) | viga en voladizo (∝ h³, igual en N5) |
|---|---|---|
| N1 (0.08 m), cargado / vacío | **0.1 / 0.1 cm** adelante; la punta 5.0 / 2.5 cm abajo | 0 / 0 |
| N2 (2.63 m) | 5.2 / 2.6 cm; 5.0 / 2.5 abajo | 0.8 / 0.4; 1.1 / 0.6 |
| N3 (4.01 m) | **8.0 / 4.0 cm**; 5.0 / 2.5 | 2.8 / 1.4; 2.6 / 1.3 |
| N5 (6.77 m) | **13.5 / 6.8 cm**; 5.0 / 2.5 | 13.4 / 6.7; 7.5 / 3.7 |

**En N1 la extensión de la ToF es la punta** (≤ 1 mm). De N2 para arriba se equivoca de 1 a 14 cm hacia adelante, y la
punta baja de 1 a 7.5 cm (eso no lo ve la ToF en ningún modelo). Para TOMAR lo corrige la cámara de las uñas (mide la
base respecto de las uñas). Para DEJAR arriba no: la cámara está tapada por el IBC y la ArUco de la viga (I paso 3) queda
abajo del IBC que se lleva. **N2+ necesita algo más para dejar**: medir el corrimiento real del carro con carga (una
plomada y una cinta en el taller, con un IBC lleno a N3) y, si es como el supuesto, una referencia que se vea con el IBC
puesto. La meta de RETHINK es N1, donde no hace falta.

### §3 · El lector de lo que se grabe en RETHINK

`percepcion/lector_rethink.py`, `herramientas/rig_unas/grabar_unas.py`, `sim-gazebo/video_sintetico.py`.

**La prueba:** una grabación de mentira con el formato de la de verdad. Gazebo con la de fábrica (PAL, dos campos por
cuadro) y la base galva: quieto a 2.6 m, el lente tapado 1 s (la palmada), se acerca con la marcha a 0.25 m/s hasta
1.25, quieto (lateral +2 cm, rumbo +1°), el pantógrafo sale a 0.30 m/s, queda afuera, vuelve. 475 cuadros MJPEG a 25 fps;
la ToF con el modelo de `tof.py` y la hora de la laptop; la hora del cuadro 0 corrida 1.37 s de la de la ToF, la fecha
del archivo 0.4 s tarde, y la capturadora con 90 ms de demora.

**Lo que no sirvió para sincronizar** (queda escrito en el lector):

| Probado | Error de la hora | Por qué |
|---|---|---|
| la velocidad de la ToF contra el «zoom» del video (divergencia del flujo óptico), correlación en todo el video | 0.31 s, y el lector lo marcó «no confiable» | un escalón de velocidad correlaciona plano; el acercamiento con la marcha también hace zoom |
| distancia de la cámara + extensión constante mientras sale | 0.77 s, «no confiable» | la de fábrica (sobre una uña, girada) pierde el par a los pocos cm: 13 cuadros |
| los bordes lejanos (arranca a salir, termina de volver) con la fecha del archivo y ±2 s | 0.02 s | pero con la ToF de OTRA grabación corrida −6 s salió «confiable» y 1.4 s mal: tomó el acercamiento por el pantógrafo |

**La palmada no sincroniza la ToF:** la ToF mira una banderita a 3 cm y no la ve. Queda como marca del video.

**Lo que sí:** `grabar_unas.py`, un solo programa en la i3 que guarda cada cuadro y cada medida de la ToF **con el mismo
reloj** (`_cuadros.csv`). Falta solo la demora de la capturadora, constante: el lector la busca en 0–0.4 s con los bordes
lejanos del pantógrafo (el zoom contra la velocidad de la ToF, normalizados, en [−1, +1.5] s del arranque y de la vuelta;
cerca de la base el flujo óptico se rompe y la parada en el tope sale ~0.25 s antes). Resultado:

| | error de la hora | extensión − verdad, moviéndose (p95 / máx) |
|---|---|---|
| sin afinar (solo `_cuadros.csv`) | 0.094 s (la demora) | 4.4 / 5.2 cm |
| **afinada** | **−0.021 s** (medio cuadro) | **1.2 / 2.2 cm** |

El criterio de confianza salió de los controles, no a ojo: la ToF de otra grabación (corrida +0.6, −0.6, +1, +3, +5, −6
s) da costo ≥ 0.10; la buena, 0.029. **Confiable = costo < 0.06, el mínimo lejos del borde de la búsqueda, y ×1.5 a ±0.2
s.** Con la ToF corrida 0.6 s: «no confiable», no la usa. (Es un umbral de UNA grabación sintética: con la primera de
verdad se mira otra vez.) Con la fecha del archivo esto no alcanza (el −6 s pasaría): ese modo queda marcado FRÁGIL.

**La salida:** un CSV por toma (cada salida del pantógrafo de más de 15 cm), de 15 s antes a 3 s después, cuadro por
cuadro: hora, extensión (interpolada, con la edad de la medida), y la lectura de la cámara. En la prueba: antes de
extender, **lateral −2.0 cm, altura −2.3, rumbo +1.14°, distancia 1.252 m** (verdad −2.0, −2.2, +1.0, 1.250); la
distancia en 192 cuadros con par, máx 1.0 cm. El resumen dice de dónde salió la hora y si es confiable. `--bus`: la
marcha y la rueda del log de `grabar_can.py`, con la hora de la primera MARCA (±1 s; int16 little-endian supuesto).

**Tarda:** ~2.9 s por cuadro con la CPU compartida (el detector por estructura); 475 cuadros, 23 min. Caché al lado de
la salida; `--cada N` para ir más rápido.

## I paso 3 · La ArUco en el rack, como alternativa (11-dic-2026)

`unas_mundo.py` (variantes `aruco_*`), `camara_unas.detectar_marca`, `unas_gz.py --prueba`. Una ArUco DICT_4X4_50 **en el
rack** (la carga es del cliente): ¿dónde la ve la cámara de las uñas (C920, h 0.25 sobre el fondo de la uña)?

- **N2 en adelante: en la cara de la viga**, centrada bajo la posición, entre las uñas. Mide 8 cm (la viga, 11.5). A la
  distancia que decide (1.23–1.26) cae abajo del cuadro, ~40 px.
- **N1: no hay viga.** La viga de arriba queda 60° por encima del eje. Queda el poste del costado (y 0.68), sobre el
  protector, con una marca de 12 cm en una placa de 15: a 1.23 m cae fuera del cuadro; **solo se ve con el pantógrafo
  retraído** (~2.3 m, 34 px).

Lo que se arregló en el camino:

| Decía | Es | Qué lo tumbó |
|---|---|---|
| la plataforma de N3 arranca 4 cm delante de la viga | arranca **detrás** (la viga es lo más adelante del rack) | tapaba la viga y la marca. `galva_n3` con el arreglo: 13/15, lateral 0.1 cm, igual que antes |
| la pose de la marca, como la da `solvePnP` | **con refinamiento subpíxel de las esquinas** | sin él: altura máx 5.8 cm, distancia 7.4, rumbo 2.8° (N3) |
| la referencia (marca → posición) sumada con la rotación de la marca | sumada **sin** rotación (el rack paralelo a las uñas: la línea lo deja a ±1°) | en N1 la rotación sale con 15–38° de error y el brazo de 0.68 m la volvía 29 cm de lateral. En N3 da lo mismo (brazo de 8 cm) |

**La prueba** (30 poses, las mismas que la del detector sin marcas; la mitad a la distancia que decide):

| Variante | Ve la marca | Lateral máx | Altura máx | Rumbo máx | Distancia máx |
|---|---|---|---|---|---|
| **viga, N3, base galva** | **14/15** | **0.2 cm** | 0.5 cm | 0.5° | 1.7 cm (sesgo +1.2) |
| viga, N3, base mixta (y mixta clara) | 13/15 | 0.4 | — | — | — (la marca no ve la base; primera corrida, sin subpíxel) |
| CONTROL marca tapada con una tira negra | **0/15** | | | | |
| CONTROL **IBC 5 cm corrido**, marca en su lugar | 14/15 | **−5.0 (no lo ve)** | 0.5 | 0.5° | 1.7 |
| poste, N1, pantógrafo retraído (2.3 m) | 30/30 | **9.6** | 4.6 | 38° | **31.5** |
| CONTROL poste con la rotación | 30/30 | 29.3 | 17.3 | 38° | 79.0 |
| (el detector sin marcas, galva N3) | 13/15 | 0.1 | 0.2 | 0.2° | 0.2 |

- **En N2+ la marca en la viga es una alternativa buena**: lateral 0.2 cm, altura 0.5 cm, rumbo 0.5°. Como no depende de la
  base, sirve donde el detector sin marcas no llega (la mixta, 6–9 de 15 en el K paso 3). La gran angular de 120° no la
  ve: ~15 px.
- **Mide el rack, no la carga.** Con el IBC 5 cm corrido en su posición, la marca dice que está centrado. Vale para los IBC
  que deja el propio TaTa (centrados con CENTRA); para uno que dejó el operador a mano, no. Si los dos detectores ven
  algo, la diferencia de lateral dice cuánto está corrido el IBC en su posición.
- **En N1 no hay marca que sirva** con esta cámara: la del poste, de lejos y de costado, da 9 cm de lado y 30 de distancia.
  N1 depende del detector sin marcas: **la mixta al piso es el hueco que queda**, junto con la foto de verdad de una mixta
  (§6, «para maje»).
- La distancia tiene un sesgo de +1.2 cm (la marca 6 cm delante de la cara, supuesta): en el sitio se mide el
  retranqueo, viga → cara de la tarima.

## J · Lo que faltaba: RETHINK por el programa, y la aceptación en Gazebo arreglada (11-dic-2026)

**La aceptación calibrada en Gazebo, arreglada.** El defecto anotado en el K: Gazebo renderizaba las cámaras en el montaje
NOMINAL aunque la planta tuviera el de `verdad_mal()` (2 cm, ±3°, ±1 cm). Ahora `franja_mundo.main(cams=)` escribe un
mundo aparte (`franja_<variante>_mont.sdf`, no versionado) con el montaje verdadero, y `campo_linea` lo usa cuando hay
verdad. CONTROL: sin `cams` los 9 mundos versionados salen idénticos.

| `calibrar_sitio --aceptacion --gz` (taller, 2 corridas) | En la cruz | x máx | rumbo máx |
|---|---|---|---|
| antes (cámaras nominales en Gazebo) | 0/1 | 0.1 cm | **3.41°** |
| **ahora, imagen limpia** | **2/2** | 0.4 cm | **0.11°** |
| **ahora, imagen sucia (`todo`)** | **2/2** | 0.4 cm | **0.08°** |

**RETHINK por el mismo programa** (`--sitio rethink`, bahía 4; `calibrar_sitio.py` y `ciclo.py` aceptan `--sitio`):

- **La calibración en el sitio cierra igual que en el taller**, frente a dos protectores: escala ×1.0168 (1.0150), recta
  −0.73° (−0.70), `e` 0.293 (0.300), cámaras α a 0.03 / 0.7°, x a 2 mm, las dos «CIERRA».
- **Aceptación, 30 corridas** (sin inserción: sigue la franja, cuenta protectores, gira, termina en la cruz):

| | En la cruz (x ±4.5, rumbo ±1°) | x máx | y máx (hacia el rack) | rumbo máx | Protectores |
|---|---|---|---|---|---|
| **calibrado** | **30/30** | 0.9 cm | 1.5 cm | 0.11° | 5.0 |
| CONTROL sin calibrar | **0/30** (5 PERDIDO: «2 protectores seguidos rechazados») | 779 cm | 18.9 | 89.9° | 4.3 |
| franja **1 cm** más afuera que el archivo | 30/30 | 0.9 | 2.3 | 0.10° | 5.0 |
| franja **3 cm** más afuera | 30/30 | 0.9 | **4.3** | 0.08° | 5.0 |
| franja **5 cm** más adentro | 30/30 | 0.8 | **4.0** (−) | 0.08° | 5.0 |

  **Lo que cuesta no medir la franja:** cada cm de error del archivo pasa **entero** a la profundidad (y) con la que el
  equipo termina el giro; x y rumbo no se enteran. La cruz de la prueba no lo ve (mide x y rumbo), pero el giro sí: la receta
  tiene 8 cm de margen al culo y el pivote del G11 ya se come ~10 (§7). Con el flexómetro (±1 cm) queda en 2.3 cm. **La
  franja se mide antes de nada, como dice `campo/linea/LEEME.md`.** La foto deja 1.35–1.47: hasta 6 cm sin medir.

- **El ciclo A → B → A, 30 en serie** (`ciclo.py --aceptacion --sitio rethink`, bahías 4 y 6, uñas 1.067 de pantógrafo):

| | Completos y limpios | Toques | IBC fuera de ±2 cm | IBC máx | Lo que falló |
|---|---|---|---|---|---|
| **con bus** | **29/30** | 0 | 0 | 0.9 / 1.1 cm | 1 HUECO_NO_VISTO (para sin tocar) |
| **sin bus** | **30/30** | 0 | 0 | 1.0 / 1.1 cm | — |

  Igual que en el taller (29 y 28/30). Vale lo de siempre: sin bus aguanta ±15 % de velocidad hidráulica y **empuja** el IBC
  si la bahía está ocupada (K paso 4). ~15 min de sim por ciclo, 14 en paralelo.

**Falta del J (necesita el fierro):** `--i3` en la i3 de verdad con las dos C920 y `--equipo` contra el ESP en el MT 122.

## K · Distorsión real, bases de RETHINK y el ciclo completo (07-dic-2026, noche) — ✔ cerrado el 11-dic

### K paso 3 · La altura de la cámara de las uñas, con las tres bases (11-dic-2026)

`barrido_unas.py`. La C920 sobre el **fondo de la uña** (h) y **atrás del dorso** (0.03 / 0.10 / 0.20), Gazebo, detector
por estructura (§6). 30 poses por base, de las que cuentan las 15 a la distancia que decide (1.23–1.26 m, ±3 cm de alto,
±5 de lado, ±2° de rumbo). «Malas» = par visto con más de 1 cm de error de lado o 2 cm de distancia.

| h | galva | negro | mixta | galva, luz detrás | **Par visto** | Error máx (lado / dist) |
|---|---|---|---|---|---|---|
| 0.05 | 0/15 | 4/15 | 1/15 | 0/15 | 8 % | 0.1 / 0.2 cm |
| 0.10 (la de I) | 14 | 6 | **0** | 11 | 52 % | 0.4 / 0.5 |
| 0.15 (la de ahora) | 13 | 15 | 4 | 15 | 78 % | **1.9 (1 MALA, mixta)** / 0.5 |
| 0.20 | 12 | 15 | 9 | 13 | 82 % | 0.1 / 0.2 |
| **0.25** | **15** | **15** | 6 | **15** | **85 %** | 0.2 / 0.3 |

- **Atrás del dorso no cambia nada** (0.03, 0.10 y 0.20 dan lo mismo ±1 en h 0.05–0.15): se deja en 0.03.
- **Recomendación: h 0.20–0.25 sobre el fondo de la uña.** Las tres bases enteras salvo la mixta, sin malas. A 0.15 hay
  **una medida mala** (la mixta, 1.9 cm de lado): la cámara la da por buena y el desplazador corre al lado equivocado.
- **La mixta es la débil** (6–9 de 15 en el mejor caso): con la mixta el par se pierde, no miente (salvo esa de 0.15).
  Es el próximo trabajo del detector, y lo decide la foto de verdad de una mixta (§6, «para maje»).
- **Dónde no la golpea el IBC:** 3 cm detrás del dorso el IBC no llega (el carro lo para). A 0.25 sobre la uña queda por
  encima del larguero de la base (0.11) y debajo del caño de la jaula: **hay que ver en el 122 si el carro tiene lugar
  ahí** (la placa del carro está justo detrás del dorso).
- El HUECO_NO_VISTO del ciclo (1–2 de 30) y del turno (5 de 24 en I) es este 15–20 % que no ve: **subir la cámara a 0.25
  lo baja** en galva y negro; la mixta queda.

### K · La aceptación de la línea en Gazebo con la imagen sucia (11-dic-2026)

`FRANJA_SUCIA=todo FRANJA_DIST=1`, `campo_linea.una('taller', s, gz=True)` (sitio = verdad, como la de J):

| | FIN | x | y | rumbo | Protectores (rechazados) |
|---|---|---|---|---|---|
| limpia, semilla 0 | ✔ | 0.3 cm | 0.5 cm | 0.01° | 120 (0) |
| **sucia, semillas 0, 1, 2** | **3/3** | ≤ 0.3 | ≤ 0.5 | **≤ 0.13°** | 94–98 (0) |

La imagen sucia **no cambia la llegada**: se leen ~20 % menos cajas y ninguna se rechaza. Son 3 corridas (~15 min cada una
en Gazebo).

**Defecto anotado (✔ corregido el mismo día, ver J arriba):** `calibrar_sitio.py --aceptacion --gz` da **rumbo 3.4° en la limpia y en la sucia**.
No es la imagen: corre el programa con la calibración de `verdad_mal()` (las cámaras corridas 2 cm y 3°), pero Gazebo
renderiza las cámaras en el montaje NOMINAL. El programa cree un montaje que no es el que se ve. Hasta que
`franja_mundo` ponga las cámaras de la verdad, la aceptación calibrada **solo vale en `--sim`**.

### K paso 4 · El ciclo A → B → A en serie (11-dic-2026)

`ciclo.py --aceptacion / --controles / --barrido` (`--sim`, sitio taller, bahías 0 y 2, 30 ciclos; cada ciclo = toma A,
deja B, toma B, deja A, vuelve). Dos arreglos antes de la tabla, cada uno con su control:

| Qué | Decía | Es | Qué lo tumbó |
|---|---|---|---|
| al dejar, el IBC | quedaba donde lo llevaban las uñas | **CENTRA**: el desplazador vuelve al centro antes de extender (el programa sabe cuánto lo corrió al tomar) | 2 de 30 IBC devueltos a 2.2 y 2.8 cm (el corrimiento del IBC en A + el error de llegada viajaban a B). CONTROL `CICLO_CENTRA=0`: 27/30 y los mismos 2.8/2.2, bit a bit |
| la planta: el IBC cargado | seguía al dorso | sigue al dorso **y al desplazador** | mover el desplazador cargado no lo movía (sin CENTRA no se movía nunca cargado: neutro) |
| sin bus, la elevación | a tiempo, ganancia 1, corregía aunque estuviera en tolerancia | no toca si está en ±5 mm; **la ganancia la cierra la cámara** (pedido / logrado, como el rumbo en ROTA) | los pulsos chicos se pasaban ×2–3 (pedía −5 mm, movía +14): 5 de 30 «no se pudo centrar en 6 intentos» |

| | Completos y limpios | Toques | IBC fuera de ±2 cm | IBC máx | PERDIDO | Lo que falló |
|---|---|---|---|---|---|---|
| **(a) con bus** | **29/30** | 0 | 0 | 1.0 / 0.9 cm | 0 | 1 HUECO_NO_VISTO (para sin tocar) |
| CONTROL (a) sin CENTRA | 27/30 | 0 | 2 | 2.8 cm | 0 | lo de antes |
| **(b) sin bus** | **28/30** | 0 | 0 | 0.8 / 1.2 cm | 0 | 2 HUECO_NO_VISTO |
| (b) antes de los arreglos | 20/30 | 0 | 3 | 2.7 cm | 0 | 5 «no centra», 2 HUECO_NO_VISTO |

**¿Qué error de tiempo aguanta (b)?** (la velocidad real de la hidráulica × k, que el programa no conoce; 10 ciclos):

| k | 0.5 | 0.7 | 0.85 | 1.0 | 1.15 | 1.3 | 1.5 |
|---|---|---|---|---|---|---|---|
| limpios | 0 | 0 (20 toques) | **9** | **9** | **9** | 0 (24 toques) | 0 (18 toques) |

**(b) aguanta ±15 %.** Fuera de eso toca el IBC en cada ciclo (siempre en los mismos momentos: el pantógrafo a tiempo o el
AVANZA). La velocidad de la hidráulica cambia con la carga, la temperatura del aceite y la batería, así que ±15 % es poco.

**Los controles** (10 cada uno):

| Control | (a) con bus | (b) sin bus |
|---|---|---|
| cámara de las uñas apagada | 10× no extiende, PARADA ✔ | 10× ✔ |
| HUECO_OCUPADO (B con un IBC) | 10× el pantógrafo se para, deshace, PARADA con el IBC ✔ | **9× FIN con 2 toques y 1 EMPUJÓN** ✘ |
| PARO en EXTIENDE / SUBE / RETRAE / EXTIENDE 2.ª | 10× deshace y PARADA, sin toques ✔ | 9× ✔ (1 HUECO_NO_VISTO antes) |
| PERDIDO cargado (patinazo de 40 cm) | 10× PERDIDO con el IBC ✔ | 9× ✔ |

**La respuesta a la pregunta abierta de `docs/26` fase 3:** el (b) toma y deja igual de bien **mientras la hidráulica ande
a ±15 % de lo que cree y la bahía esté libre**. Con la bahía ocupada **empuja el IBC que ya estaba**: sin la lectura del
pantógrafo nada lo ve (la cámara de las uñas la tapa el IBC que se lleva). **La lectura del bus no es opcional para dejar**,
o hace falta otro sensor que vea la bahía antes (p. ej. mirarla con la cámara de las uñas al pasar vacío, o el L2).

### K paso 2 · La imagen sucia (11-dic-2026)

`sucia.py`. Los cuadros se renderizan **una vez** en Gazebo con la distorsión real (`FRANJA_DIST=1 FRANJA_GUARDAR=…
camara_franja.py --prueba`: 7 mundos × 50 poses × 2 cámaras) y cada uno pasa por `ensuciar.py` (cada variante sola y
`todo`, semilla por cuadro) y por los detectores con la `dist` calibrada. **Control de la cadena:** `limpia` da lo mismo
que la prueba en Gazebo (0 cuadros distintos en los 7 mundos, antes de tocar el detector).

**Lo que se rompió y se arregló en el detector** (no aflojando la prueba):

| Qué | Decía | Es | Arreglo |
|---|---|---|---|
| protectores con `brillo` / `todo` | x σ 2.5 mm, máx 4 | σ 9–25 mm, **máx 22–59 mm** (sin falsos: dentro de 10 cm) | el brillo cae sobre la franja, al pie del protector, y se come una punta del pie (0.165 en vez de 0.20): el medio se corre. `ajustar_pies(largo=)`: el pie tiene que medir el largo **del sitio** −3/+5 cm (protector 0.20, caja 0.30). En campo lo pasan `campo_linea` y `calibrar_sitio` desde `sitio['longitudinales']['largo']` |
| CONTROL `taller_sin` (detector negro) con `exp+1` | 0 falsas | **1 falsa**: el borde de abajo de la caja sobre un piso quemado | `bordes_px` negra: piso **más claro de los dos lados** del tramo (3–8 px afuera, +25 de gris) |
| ese filtro, solo | — | rompió el control limpio (1 falsa: una mancha de 10 columnas; la basura que se sacó hacía de denominador del 60 %) | apoyo **absoluto**: ≥ 40 puntos (las verdaderas dan ≥ 99, también sucias) |

**La tabla, con los arreglos** (franja: detectada / falsas; borde σ / máx; rumbo σ / máx; protectores σ / máx):

| Mundo · variante | Franja | Falsas (controles) | Borde mm | Rumbo ° | Protectores mm |
|---|---|---|---|---|---|
| RETHINK limpia | 41/42 | 0/56 | 1.7 / 6.0 | 0.47 / 2.2 | 2.5 / 4.1 (7) |
| RETHINK mov10 | 40/42 | 0 | 2.5 / 9.4 | 0.76 / 2.6 | 2.6 / 4.2 |
| RETHINK brillo | 41/42 | 0 | 1.5 / 4.7 | 0.44 / 1.9 | 2.1 / 4.1 (6) |
| RETHINK exp+1 | 39/42 | 0 | 1.7 / 6.1 | 0.47 / 2.2 | 2.0 / 4.1 (**4 de 7**) |
| RETHINK **todo** | **37/42** | 0 | 2.4 / 9.6 | 0.73 / 2.8 | 2.6 / 4.8 (6) |
| gastada50 **todo** | **32/41** | 0 | 2.4 / 6.6 | **1.35 / 4.7** | 2.5 / 4.4 (5) |
| taller amarilla todo | 50/50 | 0/50 | 0.2 / 1.9 | 0.04 / 0.1 | 2.9 / 5.1 (3 de 5) |
| taller amarilla exp+1 | 42/50 | 0 | 0.1 / 1.2 | 0.03 / 0.1 | **0 de 5** |
| taller negra (todas) | 48–50/50 | 0/50 | 0.1 / 1.0 | 0.02 / 0.1 | — |
| controles sin franja / sin cinta / sin protectores, **las 12 variantes** | — | **0 falsas** | | | 0 falsos |

(Las demás variantes, sombra, mov05, exp−1, sodio, fluor, ruido y JPEG, dan lo mismo que la limpia ±0.2 mm.)

- **Nada miente; lo sucio se pierde.** Con `todo` la franja de RETHINK se ve en 37 de 42 cuadros (gastada, 32 de 41), y
  el rumbo de la gastada pasa a σ 1.35°. **El borde sigue en mm.**
- **La sobreexposición (+1 paso) apaga los protectores:** el naranja quemado se va al amarillo. No da falsos, se pierden.
  La webcam real tiene exposición automática; igual, **en el taller, exposición fija y sin quemar** (anotado para
  `campo/linea/ENSAYO.md`).
- **La cinta negra del taller no se entera de nada** (48–50/50 en todas). Es la más robusta de las dos.

### K §7 · El error real del pivote (G11 del MT 122) en la planta (11-dic-2026)

`nucleo.py` (`PIVOTE`, `Planta._pivote`, `Estimador.q_piv`), `turno_carril.py` (`piv=`, `escala=`, `infla=`,
`unas_antes=`), **`pivote.py`** (las tablas). Turno por carril de RETHINK, layout F (franja + protectores), cámara de las
uñas de I (σ 0.1 cm / 0.2°, ve el par 85 %), **30 turnos por caso = 240 llegadas a bahía** (120 tomas), V_GIRO 0.3 m/s.

**1 · La planta.** Por cada giro (rueda a más de 45°) se sortea un corrimiento que la odometría no ve, en el marco del rumbo
de antes del giro (x a lo largo de las uñas, y hacia el lado al que giran), repartido según lo girado. Tres modelos,
calibrados con las dos G11 [(+6.2, −3.0) y (+9.4, −10.0) cm; rumbo +0.2 y +0.8°, giró de menos]:

| Modelo | x | y | rumbo |
|---|---|---|---|
| encargo | σ 6 cm | σ 5 cm | σ 0.5° |
| RMS de las G11, media 0 | σ 8.0 | σ 7.4 | σ 0.58° |
| **sesgo** de las G11 (las dos tienen el mismo signo) | +7.8 ± 2.3 | −6.5 ± 4.9 | 0.5 ± 0.4° de menos |

`ESCALA_VEL` 1.015 → **1.02** (la recalibración 6.61 → 6.48e-4 del 122 fue 2 %; el residuo no está medido).
**CONTROL bit a bit:** con `PIVOTE` None y la escala vieja, el turno F (3 semillas) y `Corrida` dan lo mismo que antes del
cambio, `np.array_equal` en todo.

**Lo primero que rompió: el filtro.** Con el pivote y el EKF de siempre, la franja mide 8 cm después del giro, el filtro
se cree a 1 cm y la compuerta χ² la **rechaza para siempre**: turno perdido por metros (CONTROL de la tabla: cree − real
p95 2 m, 982 marcas rechazadas). **El EKF tiene que saber del pivote:** `Estimador.q_piv` suma a P el error de pivote en
cada giro (σ² + media², isótropo). Todo lo de abajo va con eso. **Va al código de campo** (`campo_linea.py`/`ekf.py`):
sin esto, el primer giro real deja al filtro ciego.

**2 · Las llegadas** (antes de `APROXIMA`; «uñas MIDE» = la cámara de las uñas mide al terminar el giro, ver abajo):

| Caso | Tras el giro, real − plan p95 | Desplazador no alcanza | Rumbo > 1° | Punta pasa la cara del cubo antes de medir (de 120 tomas) | Giros con margen < 0 (GIRO / DESGIRA / VUELTA, de 240/240/90) | Uñas al extender, máx |
|---|---|---|---|---|---|---|
| sin pivote (antes) | 3.7 cm | 0 | 0 | 0 | 0 / 0 / 0 (p5 +1.1 cm) | 0.3 cm |
| encargo | 12.4 | 6 | 21 | 33 (máx +9.7) | 58 / 65 / 18 | 6.3 |
| RMS | 17.3 | 21 | 22 | 40 (máx +15) | 87 / 91 / 36 | 38.5 |
| sesgo | 16.5 | 4 | 48 | 28 (máx +9.5) | **142 / 144** / 39 | 3.3 |
| RMS + marca tras el giro | 17.2 | 20 | 10 | 40 | 85 / 92 / 31 | 40.3 |
| RMS, sin cámara de uñas | 17.3 | 21 | 24 | 40 | 86 / 87 / 35 | 50.6 (130/240 fuera de ±4.5) |
| **RMS + uñas MIDE** | 17.3 | 20 | 32 | **2** | 83 / **27** / 31 | 38.9 |
| **sesgo + uñas MIDE** | 16.4 | 3 | 17 | **0** | 140 / **7** / 36 | 3.7 |
| encargo + uñas MIDE | 12.1 | 7 | 20 | 1 | 58 / 15 / 20 | 6.7 |
| CONTROL RMS, el filtro NO infla P | 196 | 129 | 130 | 53 | 141 / 154 / 65 | 84 |

(`HUECO_NO_VISTO` ~40 de 240 en todos: el 85 % de I, sin cambios. «Uñas máx» de 38–50 cm son llegadas donde el lateral pasó
los ±12 del desplazador; con el sesgo, el lateral casi nunca pasa de 12.)

- **Quién corrige después del giro:** la franja y los protectores **nadie** (con el equipo de frente a la bahía la cámara
  oblicua no los ve). La marca da lo largo del pasillo y el rumbo, **pero no mueve el equipo**: baja los rumbo > 1° (22 → 10)
  y nada más. **La que corrige es la cámara de las uñas** (desplazador + rumbo), igual que antes; ahora además hace falta.
- **El desplazador alcanza** casi siempre con el sesgo (4/240, y 9.4 cm de la 2.ª G11 deja 2.6); con media 0 y σ 8 cm,
  21/240 (9 %) piden otra maniobra. **Rumbo > 1°: 17–48/240** → giro corto sobre el eje de carga antes de extender.
- **La punta:** con la receta de RETHINK (uñas 1.20) la punta queda 3 cm antes del cubo; con el pivote, **una de cada 3–4
  tomas la mete hasta 15 cm antes de que la cámara mida** (1–5 fuera de la entrada = toque). **Arreglo probado: la cámara de
  las uñas mide al terminar el giro** (la punta a ~10 cm) y esa medición entra al EKF como pose (la bahía está en el mapa):
  el arrime de `APROXIMA` fija la profundidad (punta 0–2/120) y `RETROCEDE` vuelve al punto planeado, así que **el giro de
  salida casi no choca** (DESGIRA 91 → 27, sesgo 144 → 7). Con las uñas del 122 (1.06) la punta queda 17 cm antes: sobra.
- **Lo que NO se arregla midiendo: el GIRO de entrada y la VUELTA.** El corrimiento pasa durante el giro, y nadie ve nada
  mientras gira. El plan deja ~1 cm de margen (p5 +1.1 con los soportes de las cámaras); el pivote lo baja a p5 −6.6 cm
  (RMS) / **−8.4 (sesgo)**, mín −13. **Con el sesgo, el 59 % de los giros de entrada cruza la línea** (y −6.5: el culo queda
  más cerca de la cara de ENFRENTE). **Coincide con el campo:** en las dos G11 el culo pasó sobre la línea de tiza de
  enfrente. Hace falta **~10 cm más de margen** en el giro, o un pivote que se corra menos (ver «lo que falta»).

**3 · La marca tras el giro:** **sigue siendo opcional.** El problema dejó de ser saber dónde está el equipo y pasó a ser
dónde **está**: la marca no lo mueve. Lo que pasa a ser necesario es **que la cámara de las uñas mida al terminar el giro**
(antes de `APROXIMA`, no al empezar `EXTIENDE`). CONTROL de la marca corrida 5 cm: da casi lo mismo que la buena, porque no
decide nada.

**4 · La salida** (210 salidas): al terminar el giro de vuelta, cree − real p95 15–23 cm. **La franja se come lo de lado y
los protectores lo largo en ~1 m (mediana 1.0 / 1.1 m)**, el criterio de maje se cumple. La cola (8.7 m de lado, 10–11 m
todo) es **una sola salida, la de L11b**, que va directo al cambio de carril por el hueco: lo lateral no se corrige hasta
pasar el cambio. **A mirar** (¿la cámara izquierda en reversa no lee la franja L antes del hueco?).

| Decía | Es | Qué lo tumbó |
|---|---|---|
| la planta: errores fijos (0.6° de rueda, 1.5 % de marcha) | + un corrimiento por giro de ~8 cm, con signo, que la odometría no ve | G11 × 2 del MT 122 |
| el EKF no necesita saber del giro | **sí**: sin inflar P en el pivote, la χ² rechaza la franja y el filtro se pierde | CONTROL `infla=False` |
| la cámara de las uñas mide al empezar `EXTIENDE` | **al terminar el giro**, antes de `APROXIMA` | 28–40/120 puntas pasaban la cara antes de medir |
| la marca tras el giro, opcional | sigue opcional (no mueve el equipo) | la tabla |
| la receta da 8 cm de margen | el pivote del G11 se come ~10 cm en 1 de cada 20 giros (y en la mitad, con el sesgo) | margen por giro |

**Lo que falta / dudas.** (1) El pivote de la sim va a **0.3 m/s**; las G11 fueron a 0.049 y 0.126, y maje sospecha que el
error crece con la velocidad: **la G11 limpia a marcha 60 decide** si el corrimiento es de 3 cm o de 8. Si es de la
velocidad, el GIRO lento resuelve el margen. (2) Dos corridas no calibran nada: el modelo sesgo y el RMS son los extremos
razonables. (3) La salida de L11b. (4) Lo del filtro (inflar P en el giro) y «uñas MIDE» van a `campo_linea.py`/`ciclo.py`.


**Paso 1 (la distorsión después del render, `distorsion.py`).** Se renderiza un pinhole más ancho y se deforma con
`cv2.remap` a la K/dist calibradas. Instrumento sin Gazebo (grilla de 192 puntos): **0.06 px**; CONTROL dist = 0: 2–3 px en
el borde. Con Gazebo (los 25 cuadraditos, C920): deformada + dist real 0.50 / 0.69 px; deformada + dist 0 0.64 / 0.97.

| Decía | Es | Qué lo tumbó |
|---|---|---|
| «con distorsión real, la franja sale curva» | las dos webcams calibradas mueven **≤ 3 px** (C920 2.7, GENERAL 3.1): el detector de la franja da lo mismo con la dist real que con 0 (C920 RETHINK 42/42, σ 1.8 mm ambas) | medido con undistortPoints en toda la imagen |
| `al_pixel` daba un punto a 64 px (GENERAL) | el polinomio de la GENERAL se dobla en r 0.83: puntos fuera del campo caían adentro → ahora NaN | `r_doblez` |
| cuadraditos con sesgo de −1.3 px | estaban a 2 mm del piso y se proyectaban a 0 | |
| Gazebo y OpenCV con el mismo cx | Gazebo pone el centro del píxel en i + 0.5: a Gazebo va cx + 0.5, cy + 0.5 (los dos mundos) | el borde de la base corrido 0.4–0.5 px |

**Los controles positivos del paso 1 (07-dic, noche).** La pregunta: si la distorsión fuera grande, ¿la prueba lo vería?

| Distorsión de las imágenes | Detector | Franja RETHINK | Borde σ / máx | Rumbo σ | 25 cuadraditos (px, med / máx) |
|---|---|---|---|---|---|
| C920 real (≤ 2.7 px) | con su dist | 42/42 | 1.8 / 6.2 mm | 0.47° | 0.62 / 0.81 |
| C920 real | dist 0 | 42/42 | 1.7 / 5.5 mm | 0.43° | 0.72 / 1.06 |
| C920 × 5 | con su dist | 42/42 | 1.8 / 6.2 mm | 0.47° | — |
| C920 × 5 | dist 0 | 42/42 | 1.7 / 5.5 mm | 0.43° | — |
| barril k1 −0.3 (63 px en la banda) | con su dist | 6/6 | 2.2 / 4.7 mm | 0.72° | **0.55 / 0.72** |
| barril k1 −0.3 | **dist 0** | 6/6 | 2.2 / 3.4 mm | 0.37° | **7.7 / 31.3** |

- **El instrumento de los cuadraditos ve la distorsión.** Con el barril, el modelo correcto da 0.55 px y sin modelo 31 px.
- **El detector de la franja no la ve, ni con un barril de 63 px.** La franja cruza el medio de la imagen y el arco del
  barril es simétrico, así que se cancela al ajustar la recta. Para la franja, la distorsión no importa.
- La C920 × 5 tampoco deforma la banda del medio: sus términos se cancelan ahí. Por eso el control bueno es el barril
  puro, `FRANJA_DIST_K1`.

**La ojo de pez: `calibrar_camara.py --ojo-de-pez`** (cv2.fisheye, guarda 4 coeficientes, que es lo que reconocen
`camara_unas` y `distorsion.py`). La prueba es una ojo de pez sintética de 120°, f 300, con tableros renderizados por sus
rayos. Las esquinas detectadas caen a 0.2–0.6 px de la verdad.

| Calibración | RMS | fx (300) | Campo entero, med / p95 / máx |
|---|---|---|---|
| ojo de pez, 25 vistas | 0.65 | 296.9 | 1.95 / 8.0 / 114 px |
| ojo de pez, 60 vistas | 0.43 | 298.3 | **1.04 / 1.67** / 23 px |
| CONTROL modelo normal, las mismas 60 | 0.45 | — | 2.8 / **818** / 2.7e6 px |

- **El RMS no distingue los dos modelos** (0.65 contra 0.65 con 25 vistas): donde hubo tablero, el polinomio imita la ojo
  de pez. Afuera de los tableros, el modelo normal revienta.
- Por eso la prueba mide **el campo entero**, y con `--ojo-de-pez` el mínimo de capturas sube a **60** (tablero en las
  esquinas).
- Igual, la de 120° ya quedó descartada para las uñas (I: 4/20).

**§6 (bases de RETHINK).** `unas_mundo.py`: galva / negro / mixta, con hueco oscuro o claro, válvula. El detector nuevo
(`camara_unas.detectar`) va por **estructura**: plantilla de la entrada por tipo, búsqueda gruesa por correlación (media
resolución) y fino tipo RAPiD (Gauss–Newton sobre los bordes). Solo los bordes del plano de la cara (arriba y adentro): el
de afuera y el de abajo tienen hondo sin medir (la pata se ve de costado: la distancia salía 10 cm larga). Una captura
galva: lateral 0.02 cm, altura 0.02, distancia 0.2 cm, rumbo 0.5°; ~1 s por cuadro. El detector viejo queda como
`detectar_oscuro`. **La prueba en serie (40 poses, primeras variantes) dice que NO está listo:** galva C920 16/20 a la distancia que decide
pero distancia hasta 7 cm; galva_claro 9/20, distancia hasta 11 cm; negro 7/20, altura +5 y distancia −22 cm (elige mal el
borde); la de 120° peor. La captura buena era un caso fácil. Lo que hay que mirar: la escala la dan solo arriba + la V
(ápice extrapolado), y con el negro los bordes que decide casi no tienen contraste. **No usar `detectar` en el ciclo
todavía; `detectar_oscuro` sigue siendo el probado (base rect).**

**Paso 4 (el ciclo, `ciclo.py`).** A → B → A con la hidráulica por la línea L, la cámara de las uñas, fallas de
`fsm_falla`. Una corrida con bus y una sin bus (b): **FIN, 4 tareas, 0 toques, IBC a ≤ 1.2 cm**. Arreglado: el lazo de
elevación con bus se pasaba 3 cm por la demora de la válvula (raspaba el larguero). **Falta:** las 30 de aceptación, el
barrido de k_hid (b), los controles (cámara apagada, HUECO_OCUPADO, PARO en EXTIENDE), y `--ciclo` en campo_linea.

~~**Falta del K:** paso 2, paso 3, paso 5.~~ Paso 5 hecho el 07-dic (`campo/linea/ENSAYO.md`); pasos 2 y 4 arriba
(11-dic); paso 3 abajo.


## I · La altura de la cámara sobre la uña (07-dic-2026, después de lo que dijo maje)

maje: **la cámara se mueve con las uñas; donde van las uñas va la cámara.** Así estaba modelado (el carro es un solo
cuerpo: el desplazador, la elevación y el pantógrafo mueven las dos), y por eso el detector mide el hueco respecto de las
uñas, sin pasar por la pose. Lo que cambia: **la altura de la cámara sobre la uña es una elección del montaje**, no un
límite del carro (yo lo había dejado como pregunta). Barrido en N1, 40 poses (`UNAS_H=<h> unas_gz.py --prueba 40 n1`):

| h sobre el fondo de la uña | C920, 1.23–1.26 m: el par | lateral / rumbo / distancia (máx) | 120° a 720×480 |
|---|---|---|---|
| 0.10 | 17/20 | 0.1 cm / 0.3° / 0.4 cm | 4/20 |
| **0.15** | **20/20** | **0.1 cm / 0.3° / 0.3 cm** | 1/20 |
| 0.20 | 2/20 | — | 0/20 |

**Con h 0.15 la C920 ve el par siempre, a la distancia que decide.** Lo de 0.20 **no lo creo todavía**: desde más arriba
se ve el piso del túnel, que en la sim recibe la luz directa (la sombra está pintada, no calculada) y sale gris medio; el
umbral parte el hueco en dos. En la real ese piso está en sombra. La gran angular empeora al subir (el hueco le queda
más chico y partido igual).

Y, como la cámara va con las uñas, si no ve el par **se mira de nuevo** después de mover el desplazador o la elevación
(un par de cm), en vez de `HUECO_NO_VISTO` de una. No está en el turno todavía.


## I · La cámara de las uñas: qué cámara, el detector de huecos sin marcas y la lectura antes de extender (07-dic-2026)

**1 · Qué cámara** (`camara_unas_fov.py`). En el carro, entre las uñas, h sobre el fondo de la uña, sin inclinar. Que
entren los dos huecos (supuestos 0.32 × 0.08, centros a ±0.235) con ±12 cm, ±5° y ±3 cm:

| Distancia cámara → cara | HFOV que hace falta (h 0.10) | C920 54° | GENERAL 43° | 90° | analógica 120° | 150° |
|---|---|---|---|---|---|---|
| **1.23 m** (la punta a 3 cm: la que decide) | **46.8°** | sí, 5.1 px/cm | NO | sí, 2.6 | sí, 1.7 | sí, 0.8 |
| 0.60 m | 85.5° | NO | NO | NO | sí, 3.5 | sí, 1.6 |
| 0.20 m | 146° | NO | NO | NO | NO | sí, 4.8 |

Alcanza con ver los dos huecos a 1.23 m: ahí se corrige todo, y adentro guía la uña. Foco nítido de ~0.3 a 1.5 m.

**2 · El detector, sin marcas** (`percepcion/camara_unas.py`, prueba `unas_gz.py`, mundo `unas_mundo.py`). Un IBC en
la bahía con su base y los dos huecos, la jaula y el cubo; el poste, el protector naranja y **el IBC vecino** (sus
huecos son el distractor); las uñas y dos cámaras en el carro: la **C920** y una **gran angular de 120° a 720×480** (la
analógica ya corregida; Gazebo no distorsiona). Con las uñas adentro, la uña tapa la parte de abajo del hueco: el
detector usa **el borde de arriba y los dos costados** de cada hueco, sabe dónde cae la uña en la imagen (es fija) y
ajusta distancia, lateral, altura, rumbo y la **separación** (no se supone). 40 poses por variante, la mitad en la
distancia que decide (±5 cm, ±2°, ±3 cm de alto), errores mediana / p95 / máx:

| Variante | Cámara | 1.23–1.26 m: los dos huecos | lateral | altura | rumbo | distancia |
|---|---|---|---|---|---|---|
| **N1** (al piso) | **C920** | **17/20** | +0.1 / 0.1 / 0.1 cm | +0.1 / 0.1 / 0.1 | 0.0 / 0.3 / 0.3° | +0.3 / 0.4 / 0.4 |
| N1 | 120° | 4/20 | +0.4 / 0.4 / 0.4 | +0.2 / 0.2 / 0.3 | +0.2 / 0.3 / 0.3 | +0.6 / 1.0 / 1.1 |
| **N3** (3.925, viga naranja) | C920 | 17/20 | igual que N1 | | | |
| CONTROL corrido 5 cm (el equipo va al lugar nominal) | C920 | 15/20 | +0.1 / 0.1 / 0.1 contra la verdad **con** los 5 cm | | | |
| CONTROL sin IBC (queda el vecino) | las dos | **0** (ni uno) | | | | |
| CONTROL IBC **vacío** (el hueco gris, sin sombra) | las dos | **0** | | | | |
| CONTROL una manguera cruza un hueco + una etiqueta | las dos | **0 pares**; 8/20 y 16/20 con uno | uno solo: **hasta 8 cm y 80 cm de distancia** | | | |

Más cerca, 0.60–1.23: C920 7/15, 0.1 cm; 0.20–0.60: 0/5 (la uña llena el hueco). Las 3 de 20 que la C920 pierde a
1.23 son las de +2.5 a +3 cm de alto: **la uña queda más alta que el hueco y no entraría**.

Lo que tumbé en el camino:

| Decía | Es | Qué lo tumbó |
|---|---|---|
| distancia +2–4 cm | el túnel oscuro del mundo arrancaba 1 cm adentro de la cara: el canto claro del pilar achicaba el hueco | al ras: +0.9 cm |
| distancia +0.9 cm (C920), +2 (120°) | el borde subpíxel al umbral fijo: el hueco medio píxel más angosto de cada lado | a mitad entre claro y oscuro: **+0.3 / +0.6** |
| con 120°, lateral −114 cm | eligió **los huecos del IBC vecino** | un par más corrido que 30 cm es de otra tarima |
| a 1.23 m pierde la mitad | los costados de la uña (gris 46) pasaban por hueco; y la punta de la uña, delante de la base, fallaba «encima hay base clara» | la máscara de las uñas: lo que toca la uña no es borde de hueco |
| un hueco solo da distancia | con dos esquinas, distancia y rumbo tienen una solución espejo a ~10 cm | con uno, rumbo fijo en 0 y no se usa para extender |

Los límites: el hueco oscuro **se pinta** (Gazebo headless no hace sombras). Lo que decide en la real es si el hueco se
ve oscuro: con el IBC vacío de la sim no ve nada (seguro, pero inútil). Las medidas de la base son supuestas.

**4 · Antes de extender** (`turno_carril.py`, `unas=`): al empezar `EXTIENDE`, la cámara mide el hueco con el error de
arriba (σ 0.1 cm de lado, 0.2° de rumbo, ve el par el 85 %). El desplazador corrige el lateral; si el rumbo pasa de 1°,
el equipo gira antes; sin el par, `HUECO_NO_VISTO` y no extiende. Turno de RETHINK (franja, layout F, 3 semillas):

| | Llegadas | Fuera de ±4.5 | Uñas máx | HUECO_NO_VISTO |
|---|---|---|---|---|
| franja + protectores | 24 | 0 | 3.1 cm | — |
| **+ cámara de uñas** | 19 | 0 | **0.2 cm** | 5 |
| franja sola | 24 | 0 | 2.0 cm | — |
| **franja sola + cámara de uñas** | 19 | 0 | **0.2 cm** | 5 |
| solo odometría + cámara de uñas | 20 | **13** | 36.6 cm | 4 |
| CONTROL: cámara con σ 1 cm | 19 | 0 | 2.1 cm | 5 |

**La cámara de las uñas no reemplaza a la línea** (con odometría sola, el error pasa los ±12 cm del desplazador y el
equipo choca en el camino), pero **baja las uñas de 2–3 cm a 0.2**. `HUECO_NO_VISTO` 5 de 24 es mucho para la operación:
viene de la cámara a h 0.10, con la uña tapando; un poco más alta o más angosta la uña en la imagen lo baja (no probado).

**5 · Lista para enchufar:** `percepcion/camara_unas.py --vivo` (DirectShow, `--res`, `--desentrelazar` para la
analógica, CSV) y `--video`: 40 renders de N1 → 31 con huecos; CONTROL 40 sin IBC → **0**. Los pasos para el día que
llegue, en `percepcion/LEEME.md`. **Falta:** el paso 3 (la ArUco en la viga, como alternativa; con la C920 sin marcas
ya da 0.1 cm, así que solo hace falta si la real no ve el hueco oscuro), el modelo ojo de pez si la cámara pasa de
~120°, y la cámara real.

**Para maje:** qué tan oscuros se ven los huecos de un IBC lleno y de uno vacío, con la luz del taller y de RETHINK (una
foto con el celular a la altura de las uñas, a 1.2 m, alcanza); las medidas de la base (huecos, separación, altura); y
cuánto deja subir la cámara el carro.


## J · El programa de campo del line follower, la calibración en el sitio y la aceptación (07-dic-2026)

**`campo_linea.py` es el programa que va a correr en la i3**, no otra simulación. Tres fuentes con la misma salida, y el
detector, el EKF, la FSM y el supervisor no saben cuál es:

| Fuente | Cámaras | Odometría | Mando |
|---|---|---|---|
| `--sim` | la cinta y las cajas proyectadas con el montaje VERDADERO (píxeles + 0.4 px de ruido) | la planta (`avanzar_rueda` con escala, recta y `e` verdaderos) | la planta |
| `--sim --gz` | Gazebo (`franja_mundo`, taller con cinta amarilla y cajas) | la planta | la planta |
| `--equipo COM6` | dos webcams, MJPG, cada una en su hilo | líneas T del ESP | `L m= r= e=` cada 50 ms (`teleop_wasd.ino`, como `recta_auto.py`) |
| `--repetir <carpeta>` | lo grabado (los JPEG de cada cuadro) | lo grabado | se compara |

Los detectores de H se partieron en dos etapas: **la imagen → píxeles** (`bordes_px`, `pies_px`) y **los píxeles → el
piso** (`ajustar_franja`, `ajustar_pies`, con el montaje del sitio). Sobre las 100 imágenes guardadas de H dan lo mismo
que antes (0 distintas). La sim geométrica entra por la segunda etapa: así el montaje mal puesto se puede simular.

**La prueba de aceptación del taller** (docs/26, fase 2; sin inserción): QUIETO 2 s → SIGUE la cinta contando cajas →
FRENA en la x del giro → RUEDA a la receta → GIRA 90° → ENDEREZA → APROXIMA 7 cm → FIN, sobre la cruz de tiza.

**La calibración (`calibrar_sitio.py --sim`)**, con el equipo de verdad distinto del sitio a propósito (cámaras 2 cm
corridas, ±3°, ±1 cm de altura; escala +1.5 %, recta +0.6°, `e` −2.5 cm):

| Qué | Sale | Verdad |
|---|---|---|
| 1 · recta, 3 m con tiza | escala ×1.0168, recta −0.73° | ×1.0150, −0.70° |
| 2 · giro de la receta | `e` 0.293, residuo 0.2 cm | 0.300 |
| 3 · cámara izq: α / x | 48.97° / −0.448 | 49.00° / −0.450 |
| 3 · cámara der: α / x | 42.23° / −0.449 | 43.00° / −0.450 |
| CONTROL: caja 1 anotada 5 cm corrida | **NO CIERRA** (las dos cajas dan x a 5.1 / 4.9 cm) | |
| CONTROL: 2 cm | **NO CIERRA** (izq 2.1 cm) | |

**Aceptación, 30 corridas** (salida ±5 cm / ±2 cm / ±1°, 0.1° de ruido en el `0x184`):

| | En la cruz (x ±4.5 cm, rumbo ±1°) | x máx | y máx | rumbo máx |
|---|---|---|---|---|
| **calibrado** | **30/30** | 0.9 cm | 1.5 cm | 0.20° |
| CONTROL sin calibrar (los valores corridos) | **0/30** | 4.2 | 3.2 | 3.84° |
| `--gz`, una corrida (render de Gazebo, sitio = verdad) | FIN | 0.4 | 0.5 | 0.17° |

Lo que **PERDIDO** atrapa (sitio = verdad, una corrida cada uno): sin cinta → para quieto a los 2 s; patinazo de +10,
+20, +40 o −20 cm a los 30 s → «2 cajas rechazadas»; **−40 cm → «al frenar no ve la caja de la bahía»**; −10 cm lo
corrige el EKF (llega a 0.2 cm).

**Grabar y repetir:** cada cuadro pasa por un JPEG (calidad 90) **en vivo y al repetir**, y eso es lo que se graba: la
repetición vuelve a correr la etapa 1 sobre los mismos bytes. `--sim --gz` grabando los cuadros (2498 ticks, 30 MB):
FIN y la repetición desde los JPEG **BIT A BIT**. `--sim`: 2487 ticks, **BIT A BIT**; CONTROL, un tick
corrido 1 mm → DISTINTO (2238 de 2588 iguales).

**¿Le alcanza a la i3?** (`--i3`) Un cuadro (decodificar MJPG + cinta + cajas) cuesta **4.8 ms en un núcleo** de
superspeed: 2 cámaras × 10 cps = **10 % de un núcleo**; el paso del programa, 0.04 ms (p99 0.8). Con la webcam de la
laptop, `cap.read()` **bloquea 34 ms** esperando el cuadro: dos en serie se comen los 50 ms. Por eso cada cámara va en su
hilo. **Contra un ESP falso por pty** (T cada 100 ms, como `teleop_wasd`), con la webcam y `taskset -c 0-3`: la línea L
sale cada **50.2 ms** (mediana), p99 64, **máx 100 ms** (el watchdog es de 200). Falta medirlo en la i3 de verdad (13.ª
gen., 4 núcleos), con las dos C920 en el mismo USB: `py sim-gazebo\campo_linea.py --i3 --camaras 0 1`.

Lo que encontré en el camino:

| Decía | Es | Qué lo tumbó |
|---|---|---|
| la calibración saca h, α e y de cada cámara con la línea | **h y α se compensan**: h 0.26 / α 33.5° explica la misma imagen que 0.39 / 43° | el ajuste de tres parámetros dio eso. h e y van con flexómetro (±3 mm); de la imagen, solo α |
| con una caja a la vista alcanza para la x de la cámara | una caja mal anotada corre la x **sin avisar** | el control de 5 cm pasaba. Hacen falta **dos** cajas distintas |
| llega con 2.5 cm de error en x calibrado y todo | el giro se planeaba con la `e` de serie (0.325), no con la del sitio | con la verdad exacta seguía el sesgo; ahora la x del giro y lo que pone APROXIMA salen de la `e` del sitio |
| un patinazo de −40 cm lo ve el supervisor | se mete en un tramo **sin cajas a la vista** y llega 40 cm corrido | la regla nueva: al frenar, la caja de la bahía tiene que estar a la vista y aceptada |
| la cinta del taller (mundo de Gazebo) empieza en x −0.5 | en El Aula empieza en **−1.30** | con la salida en −1.0 la cámara no veía cinta. Salida en x −0.5 |
| las cajas cuentan girando | girando, el pie se ve de costado: 2 rechazos y PERDIDO falso | las cajas solo en QUIETO/SIGUE/FRENA, con el rumbo a ±10° del pasillo |

**RETHINK por el mismo programa** (`--sitio rethink --bahia 4`, franja de 10 cm, protectores; la bahía entre los postes 4
y 5, pasando un IBC que tapa 1 m de franja y llegando junto a 1 m borrado): FIN, x 0.1 cm, rumbo 0.15°, 5 protectores
contados. Los tramos sin franja **se relevan** y van al sitio (`huecos` de cada línea): mientras la cámara pasa por uno, el
supervisor no cuenta «sin línea». CONTROL: un IBC **no relevado** que tapa 1 m → PERDIDO a los 50 cm; uno de 30 cm pasa
(FIN, x 0.1 cm). Y un error mío: en `sitios/rethink.json` el segundo tramo de postes empezaba en **9.83**, encima del
primero; es **20.07** (7 × 2.47 + 0.12 + 2.66, `linea.X2`).

**Para maje:** el plano de cinta y cajas (`py campo\aula\aula.py --linea` → `campo/aula/plano_linea.svg`) y el
procedimiento, paso a paso: **`campo/linea/LEEME.md`**. `--equipo` **no está probado contra el fierro**: habla el
protocolo de `recta_auto.py` y pasa contra el ESP falso; exige el ESP armado y el CAN OPERACIONAL (no arma), Enter para
arrancar y Enter = PARAR. Lo que no está medido y la sim supone: el ruido del `0x184` (0.1°), la tiza (±3 mm), la inercia
de la marcha (0.3 s), el timón a 50 °/s.


## H · Pasos 3–5 · La franja renderizada, la cinta negra y el detector en vivo (07-dic-2026)

`franja_mundo.py` (los mundos) y `camara_franja.py` (los detectores y las pruebas). Es un mundo aparte y chico: 6 bahías
de RETHINK y el equipo con las dos cámaras oblicuas (C920, x −0.45, ±0.68, h 0.40, 46°), con los intrínsecos calibrados.
Mundo `franja`, partición `GZ_PARTITION=tata_franja`: no choca con un Gazebo abierto (el de maje con `lanzar.sh` estaba
abierto hoy; las primeras pruebas, antes de separar la partición, pueden haber movido el equipo en esa ventana).

**El instrumento, primero (`--puntos`).** 25 cuadraditos rojos en puntos conocidos del piso: caen a **1.5 px** de la
proyección de la calibración (mediana; máx 2.0), y al piso a **1.6 mm** (máx 4.3). Gazebo aplica bien los intrínsecos.
**Pero ignora el `<distortion>`:** con y sin, la imagen es idéntica píxel a píxel. El render es un pinhole ideal; el
detector de la sim va con dist = 0, y el de verdad con la distorsión calibrada.

**`--prueba`** (50 poses por variante, las dos cámaras en cada una: en su carril ±6 cm, rumbo 0/180 ± 3°). La verdad
clasifica cada vista en: se ve (≥ 30 % de la vista pintada y sin IBC encima, dentro del piso que ve la cámara) · no hay
(< 5 %) · ambigua (no se puntúa).

| Variante | Detecta (se ve) | Falsas (no hay) | Borde interior: sesgo / σ / máx | Rumbo: σ / máx | Ancho |
|---|---|---|---|---|---|
| **rethink** (mal pintada, gastada, 1 m borrado, IBC encima, manchas, juntas, rejilla, parche verde) | **42/42** | **0/56** | +0.5 / 1.7 / 6.9 mm | 0.47° / 2.25° | 10.0 cm |
| CONTROL sin franja | — | **0/100** | | | |
| CONTROL gastada al 50 % | 41/41 | 0/56 | +2.2 / 1.1 / 4.6 mm (*) | 0.48° / 1.05° | 9.8 |
| taller, cinta amarilla de 5 cm | 50/50 | 0/50 | −0.2 / 0.0 / 0.3 mm | 0.02° / 0.11° | 5.1 |
| **taller, cinta NEGRA** (junta oscura de 1 cm a 3 cm, manchas de 10–30 cm, polvo) | **50/50** | **0/50** | +1.6 / 0.2 / 2.1 mm (*) | 0.03° / 0.11° | 5.1 |
| CONTROL taller sin cinta, detector negro | — | **0/100** | | | |
| CONTROL cinta amarilla, detector negro | 0/50 | 0/50 | | | |

(*) corrida antes de corregir la z de la pintura (abajo): lleva +1.7 mm de más.

**Protectores** (naranja; en el taller, cajas de cartón): rethink **7 vistos, 0 falsos, x ±4.6 mm**; taller **5 vistos,
0 falsos, ±6.3 mm**; CONTROL sin protectores **0**.

Lo que encontré en el camino, todo mío:

| Decía | Es | Qué lo tumbó |
|---|---|---|
| el detector pierde 47 de 88 y da 8 falsas | la **verdad** estaba mal: no sabía de los IBC que tapan, y contaba la franja de enfrente (a 1.7–1.8 m, fuera de la imagen) | mirar cada perdida |
| rumbo σ 2.2°, máx 5.4° | el **signo** del rumbo de la verdad, al revés en la cámara derecha | σ 0.47° con atan(tan(−θ)) |
| sesgo del borde +2.2 mm | la franja del mundo es una caja de 1 mm con la cara a z 1.7 mm, y se proyectaba a z 0 | proyectando a z 1.7 mm: +0.5 mm. La pintura real va al ras; la cinta Wadfow tiene 0.15 mm |
| protectores a ±15 cm, 5 de 7 falsos | (a) dibujé el **poste delante del protector**, encima de la franja, y partía el naranja en dos; (b) en la vista oblicua las aristas **verticales salen inclinadas**, y el «pie» de las columnas de los costados era la arista en el aire | (a) el poste detrás; (b) el pie es la línea del piso más cercana a la cámara (2 cm) → ±5 mm |
| las cajas del taller, 0 vistas | la cara que mira a la cámara sale en sombra, **marrón**: H 16.5, fuera del tope de 16 | tope en 21 (el amarillo de la cinta, ~24) |
| una mancha blanca en bloques de 40 px | los **focos puntuales** en ogre2 headless (la iluminación por tiles) | solo luces direccionales |

Los límites de esta prueba: sin sombras (Gazebo headless no las hace, G paso 4), sin desenfoque por movimiento, sin
brillo especular. **La cinta negra brillante bajo una luz se ve blanca: no se puede modelar acá** (el material no lo
reproduce). Comprar mate, o probarla en el banco con la lámpara encima.

**5 · `--vivo` / `--video`:** la webcam (DirectShow en Windows, MJPG, 640×480), **autofoco apagado** y `--foco` fijo; el
borde, el desvío contra `--y-esperado`, el rumbo, el ancho y los protectores, dibujados y en un CSV. Con `--video` sobre
40 cuadros de Gazebo recorriendo el carril L: **34/40** con franja (los 6 que faltan son el metro borrado y el IBC
encima) y el CONTROL sin franja **0/40**. `--vivo` en superspeed con la webcam de la laptop: abre, 20 cuadros, 0 franjas
(no había ninguna). Esa cámara no expone el foco; **la C920 sí, y eso hay que verlo en la i3**.
Capturas: `captura_franja_rethink.png`, `captura_franja_taller_negra.png`, `captura_franja_puntos.png`.

Para la i3: `py sim-gazebo\camara_franja.py --vivo --foco 30 --h 0.40 --alfa 46 --y-esperado <borde> [--cinta negra]
[--cinta-taller]`. La primera comprobación en el banco: **el ancho medido tiene que dar el de la cinta** (5.0 cm). Si no,
la altura o el ángulo que se le pasaron están mal.


## H · Pasos 1 y 2 · La franja amarilla que ya está en RETHINK (07-dic-2026)

`sim-gazebo/franja.py --ruedas | --camara | --turno | --perdido`. El layout nuevo `F` está en `turno_carril.py`.
**Nada de la franja está medido.** De la foto: el borde interior a y_f 1.35–1.47 del centro del pasillo (nominal 1.42) y
10 cm de ancho. Los protectores naranja también son supuestos: 20 cm a lo largo, 45 cm de alto, a 3 cm por fuera de la
franja.

### 1a · ¿La pisa alguna rueda? (`--ruedas`, 116 maniobras: las del turno por carril más el tránsito)

| Rueda | La que más se abre (\|y\| del borde exterior) | En qué maniobra |
|---|---|---|
| **motriz** | **1.340** (centro en 1.270 + 7 cm) | el giro a cualquier bahía del rack **de enfrente** (R1a–R7b con θ 0, la VUELTA) |
| apoyo | 1.330 | R1a θ180 |
| carga (las dos) | 1.004 | el tránsito |

- **Con y_f ≥ 1.34 no la pisa ninguna rueda.** Holgura: 8 cm con 1.42, 1 cm con 1.35. Mi cuenta a mano del encargo
  (∓1.17) estaba mal. La que se abre es la **motriz**, del lado contrario a la bahía, cuando el equipo rota sobre el eje
  de carga.
  | Decía (encargo H) | Es | Qué lo tumbó |
  |---|---|---|
  | motriz y apoyo llegan a ~∓1.17 | **1.27 el centro, 1.34 el borde** | `--ruedas` con las maniobras del turno |
- Si en RETHINK resulta y_f < 1.34, tampoco cambia mucho: la franja es **pintura**, y que la pise una rueda la gasta
  pero no la despega como a la cinta. Por eso el layout F no lleva cortes. La única falta de franja que modelo es donde
  no hay rack (el hueco y las zonas), y eso es un **supuesto**.

### 1b · La cámara oblicua (`--camara`)

En la columna fija (x −0.45, ±0.68), a una altura h, mirando hacia afuera y abajo, α bajo la horizontal. Se proyecta con
los intrínsecos **y la distorsión** de los dos `.npz` calibrados. Se acepta un montaje si los dos bordes de la franja
quedan a ≥ 15 px del borde de la imagen con ±6 cm de desvío, **en todo el rango sin medir** (y_f 1.35–1.47, ancho
8–10 cm). Para cada h tomo **el medio** de la ventana de α que sirve: la mitad de su ancho es la tolerancia de montaje.

| Cámara | h | α (ventana) | Tolerancia | px/cm | Distancia a la franja | Franja a lo largo | Protector visto (alto) |
|---|---|---|---|---|---|---|---|
| **C920** (54.3°) | **0.40** | **46°** (40–54) | **±7°** | **7.1** | 0.60 m | 0.59 m | 15 cm de abajo |
| C920 | 0.25 / 0.60 | 34° / 56° | ±8° | 6.2 / 6.8 | 0.51 / 0.74 m | 0.50 / 0.75 m | 10 / 20 cm |
| GENERAL (42.6°) | 0.40 | 44° (42–46) | **±2°** | 9.4 | 0.60 m | 0.45 m | 10 cm |
| GENERAL | 0.25–0.60 | — | ±2–4° | 8.1–9.4 | | 0.38–0.56 m | 0–15 cm |

- **Recomendación: la C920, a 0.40 m, inclinada 46°.** Aguanta ±7° de montaje y la franja sin medir entera. La GENERAL
  da 30 % más px/cm, pero con ±2° un golpe en el soporte la deja ciega. Cualquier h de 0.25 a 0.60 sirve: la altura la
  decide la columna (falta medirla).
- **El foco:** la franja queda a 0.5–0.75 m. La C920 tiene autofoco: hay que fijarlo (`--vivo` del paso 5).
- **¿Lo tapa algo?** La propia pata no: la cámara (y 0.68) ya está por fuera de la pata (0.6575) y mira hacia afuera. Un
  IBC de piso que sobresale de la cara del rack y llega a la franja la tapa **en el piso**: esa parte de la franja no
  existe para la cámara. La foto muestra bases de IBC justo al borde. Eso es el control de la franja borrada (abajo).
- Del protector se ve la parte de abajo (10–20 cm, la que toca el piso) y entero a lo largo: alcanza para la x.
- **Defecto que encontré en mi propio barrido:** al principio la GENERAL «veía» 1.2 m de franja a lo largo, más que la
  C920. Era el polinomio de distorsión (k3 −0.48), que fuera de la imagen se dobla y mete adentro puntos de afuera.
  Ahora qué se ve lo decide la proyección ideal, y la distorsión solo se usa para dónde cae lo que sí se ve.

### 1c · El sensor (`turno_carril.layout('F')`)

El punto que lee la cámara está en el centro de la franja, a y_f + w/2 − |YCAR| = **1.12 m del eje**. Brazo de palanca
(x −0.45, ±1.12), las dos cámaras, y cada una lee la franja de su lado. Ve ±25 cm de lado, no los ±8 cm de la cámara
de cinta. Lateral y rumbo como antes (σ 3 mm y 1°, **supuestos**). **Protectores:** la x del protector respecto del
centro de la imagen cuando pasa por el medio, σ **1 cm, supuesto**. Se asocia con el del mapa más cercano a lo que el
filtro cree (ventana 0.5 m) y es un update no lineal con el brazo. El soporte de la cámara se suma a la silueta en
(−0.45, ±0.68), no en el punto que lee.

### 2 · El turno (`--turno`, 3 semillas, 24 llegadas, FRENA, x_c −0.45)

| Fila | Fuera de ±4.5 | Uñas máx (mediana) | Cree vs real máx | Margen mín | Rumbo al llegar (cree vs real) |
|---|---|---|---|---|---|
| layout C (cinta con cortes), referencia | 0 | 1.3 (0.3) cm | 2.7 cm | 0.8 cm | 0.31° (0.16°) |
| **F · franja + protectores** | **0** | **3.1 (0.5)** | **3.4** | 1.0 | 0.39° (0.64°) |
| F · franja + sus puntas en el hueco | 0 | 2.0 (0.5) | 28.2 | 1.1 | 0.32° (0.38°) |
| F · **franja SOLA**, nada a lo largo | 0 | 3.7 (1.6) | 28.2 | 1.0 | 0.38° |
| F · franja + L2 | 0 | 0.0 (0.0) | 0.5 | 0.8 | 0.29° |
| F · franja + protectores + L2 | 0 | 0.1 (0.0) | 0.5 | 0.8 | 0.35° |
| y_f 1.35 / 1.47 (+ prot) | 0 / 0 | 3.1 / 2.6 | 3.5 / 3.4 | 1.0 / 0.6 | |
| **CONTROL franja 5 cm corrida** | 0 | 2.2 | 6.6 | **−4.0 (toca)** | punta 6.3 cm |
| **CONTROL protectores 5 cm corridos** | **16** | 6.2 (4.8) | 20.6 | 0.8 | |
| CONTROL 2 m de franja borrada | 0 | 3.1 | 3.4 | 0.7 | |
| **CONTROL brazo al revés** | **18** | 464 | 1767 | −1748 | |

- **La franja existente basta en el lateral, y los protectores ponen la x.** Los dos controles lo muestran: con la
  franja corrida 5 cm el equipo se corre 5 cm y toca (margen −4.0), y con los protectores corridos 5 cm, 16/24 caen
  fuera.
- **«Franja sola, nada a lo largo» sale 0/24 fuera, pero es optimista y no me lo creo para el piso.** La x mala aparece
  en el primer giro (28 cm, t 11 s). Después la franja corrige y y θ, y por la correlación que deja cada giro el EKF
  aprende la escala de la marcha y el sesgo de la rueda: a las llegadas, x cree vs real ≤ 1.2 cm. Eso funciona porque el
  error de la planta es **sistemático y tiene el mismo modelo que el EKF**. Un patinazo no se aprende así (abajo).
- **Los protectores no mejoran las llegadas en el sim** (3.1 contra 2.0 cm). Al leer la x a 1.12 m del eje, 1 cm de
  ruido equivale a 0.5° de rumbo, y el filtro reparte. Lo que hacen es hacer **observable un patinazo**.
- Los 2 m de franja borrada, sin supervisor, no hacen daño: la odometría aguanta 2 m.

### 2 · PERDIDO (`--perdido`, 3 semillas)

| Caso | Resultado |
|---|---|
| sin falla, franja + protectores + supervisor | 0 PERDIDO, 3/3 completos |
| sin falla, franja SOLA + supervisor | 0 PERDIDO, 3/3 |
| PATINA 40 cm, franja + protectores, **SIN supervisor** | 15/24 fuera, uñas 41 cm, **margen −2.5 cm**: el filtro rechaza los protectores (149) y sigue con la x mala |
| PATINA 40 cm (a los 200 s), + supervisor | para a los 36–38 cm (la punta de la franja en el hueco) |
| PATINA 40 cm (a los 100 s, después del último poste antes del hueco), + supervisor | para a los **4.5 m**, 0 llegadas después |
| **PATINA 40 cm, franja SOLA + supervisor** | **no para: 18/24 fuera, uñas 45 cm** |
| 2 m de franja BORRADA + supervisor | para a los 51 cm («no encuentra la línea») |
| 0.3 m BORRADA (gastada) + supervisor | no para (correcto: la pintura gastada no es una falla), 0/24 fuera |

- **Regla nueva del supervisor, 6 · protectores a destiempo:** dos protectores seguidos rechazados por el filtro →
  PERDIDO. Sin ella, un patinazo se come los protectores en silencio. Con ella, detectar un patinazo cuesta **hasta dos
  postes** (2.47 m cada uno, y el hueco de 2.66): en el peor caso del turno, 4.5 m.
- **Con la franja pintada, la regla 1 (corte inesperado) va apagada**, y la regla 4 cuenta como «no la ve» también
  estar sobre un hueco que el mapa no tiene. Un tramo gastado chico (30 cm) se tolera y uno largo (2 m) para a los
  0.5 m. Con `sin_bordes` (la franja sin sus puntas) también van apagadas las reglas 2 y 3: sin eso hubo un PERDIDO falso
  a los 59 s, porque el supervisor esperaba una punta que el sensor no reportaba.
- **La franja sola no ve un patinazo.** Lo longitudinal (protectores, o el L2 contando postes) no es opcional.

**Lo que falta del H:** ~~pasos 3–5~~ hechos (arriba).

**Para maje (no lo inventé, falta medirlo):** en RETHINK, de la cara del poste al borde interior de la franja; el ancho
de la franja; si es continua en el pasillo B (y qué pasa en el hueco); dónde la tapan los IBC; el tamaño de los
protectores (alto, a lo largo, cuánto salen de la cara). En el banco: a qué altura enfoca nítida cada webcam mirando al
piso. En el MT 122: la altura de la columna fija al piso.


## G · Paso 4 · La cámara de línea renderizada (07-dic-2026)

`python3 sim-gazebo/camara_linea.py --prueba` (~6 min; `--captura` guarda `captura_cam_linea.png`).
`generar_mundo.py --cam-linea normal|ninguna|gastada` escribe `mundo/pasillo_cam_<cinta>.sdf`: el mundo de siempre con
sombras del sol y dos cámaras en el equipo.

**La cámara.** Dos, en la columna fija (x −0.45, ±0.68), a **18 cm** del piso, mirando abajo, 640×480. HFOV de **70°, que es
SUPUESTO**: ve 24.5 cm a lo largo × 18.4 cm de lado. **Luz propia: un spot pegado a cada cámara**, 2 cm más arriba, mirando
abajo, blanco, cono 60°/90°, alcance 1 m.

**El detector (OpenCV).** Umbral HSV del amarillo (H 12–38, S ≥ 90, V ≥ 50). El centro de cada columna se lleva al piso
con la geometría de la cámara y se ajusta una recta. Se acepta si el ancho da 3.5–6.5 cm y se ven ≥ 4 cm de cinta. Para
los bordes, un hueco de piso de < 5 cm entre dos tramos de cinta se toma como desgaste y se rellena; es borde de corte
solo si el tramo de piso mide ≥ 5 cm entero en la imagen.

**La prueba.** 60 poses, siempre las mismas, con las dos cámaras en cada una (120 imágenes por mundo). En cada pose una
de las cámaras queda sobre una línea, con desvío de ±6 cm y rumbo de 0° o 180° ± 5°. Un tercio de las poses tiene un
borde de corte a la vista. Todo se compara con la verdad de Gazebo.

| Mundo | Detecta sobre la cinta | Falsas (sin línea a la vista) | Desvío: sesgo / σ / máx | Rumbo: σ / máx | Bordes: bien / sin ver / inventados | Borde: σ / máx |
|---|---|---|---|---|---|---|
| cinta normal | 23 / 23 | 0 / 60 | +0.18 / 0.05 / 0.29 mm | 0.007° / 0.017° | 30 / 0 / 0 | 1.0 / 1.7 mm |
| **CONTROL sin cinta** | 0 / 23 | **0 / 60** | — | — | 0 / 30 / **0** | — |
| **CONTROL cinta gastada** (huecos de 1–3 cm, amarillo sucio; 15 huecos a la vista, rellenados) | 23 / 23 | 0 / 60 | +0.18 / 0.04 / 0.25 mm | 0.006° / 0.025° | 30 / 0 / **0** | 1.0 / 1.7 mm |

- **El ruido medido es mucho menor que el supuesto**: desvío 0.05 mm contra 3 mm, rumbo 0.007° contra 1°, borde 1.0 mm
  contra 1 cm. Como no sale peor, el paso 1 no se vuelve a correr (el encargo pide re-correrlo solo si sale peor).
  **Los σ supuestos se quedan**: el render es ideal. No hay desenfoque por movimiento a 1 m/s, ni textura o manchas en
  el piso, ni cinta pisada o despegada, ni lente real. Este número dice que la geometría y el detector están bien, **no**
  cuánto va a dar en el piso del almacén.
- **Sombras: el control NO quedó probado.** El mundo tiene `<shadows>true</shadows>` y el sol con `cast_shadows`. Aun así,
  en una prueba sin el spot y con el ambiente en 0.1, el piso salió parejo (117 en las cuatro orientaciones), sin la
  sombra del chasis que tendría que caer en la cámara izquierda. Sin sombras renderizadas, «cero líneas falsas en las
  sombras» no midió nada. Queda abierto: o Gazebo headless no hace sombras de la luz direccional, o falta algo en el SDF.
- La cinta gastada al principio dio 7 bordes «inventados» y errores de hasta 17 mm. Ninguno era del detector:
  | Decía | Es | Qué lo tumbó |
  |---|---|---|
  | el detector inventa bordes con la cinta gastada | (a) el detector contaba «piso→cinta» después de cualquier hueco si la cinta que seguía medía ≥ 5 cm: **era un defecto real, corregido** (ahora rellena primero los huecos chicos); (b) el generador dejaba un hueco tocando la punta del tramo y la pintura terminaba hasta 3 cm antes del corte del mapa: el detector veía bien dónde terminaba la pintura; (c) un borde real a 0.8 mm, apenas fuera de la ventana de puntaje | listar cada borde detectado contra todos los de la verdad. Ahora los huecos van a ≥ 5 cm de las puntas, y un borde que calza con cualquier borde real no cuenta como inventado. **Ojo en el piso:** desgaste en la punta de un tramo corre el borde tanto como el hueco (hasta 3 cm) |

**Defecto viejo que destapó el control sin cinta, corregido: el chasis de Gazebo estaba mal dibujado.**
`generar_mundo.simplificar()` raleaba el contorno de 606 a 120 puntos por índice parejo y se comía las esquinas. El
costado derecho salía en diagonal, hasta y −0.639 en x −0.45, cuando es −0.532. La cámara derecha veía esa pared amarilla
y la tomaba como una línea, con un ancho de 5.1 cm. Ahora usa Douglas–Peucker a 2 mm: 24 puntos y un desvío máximo de
1.9 mm contra la ficha. **Estaba en todos los mundos de Gazebo desde el 24-nov.** Re-corridas después del arreglo:
`lidar.py --prueba-gazebo` mediana 0.1 cm, máx 19.9 (era 20.1); `correr.py --prueba-vision` mediana 1.6, máx 2.4 cm (igual).
Las pruebas geométricas (`nucleo.py`, `linea.py`, `turno_carril.py`, `lidar.py --prueba`) no usan ese contorno.

## El L2 en vivo con la nube de Gazebo (07-dic-2026) — lo que quedó del 06-dic

| Corrida | Resultado |
|---|---|
| `lidar.py --prueba-gazebo` | 30/30 poses, ICP mediana 0.1 cm / 0.01°, máx 20.1 cm (la misma pose de tránsito suelta de siempre): **reproduce** |
| `correr.py --lidar --sin-gui --modo odo --hasta 90` (nube de `gpu_lidar`) | 122 s simulados en 203 s reales · cree vs real 0.2 cm · uñas 0.1 cm, punta 1.2 cm, 0.1° · margen mínimo 1.9 cm · ICP 2014, **rechazados 159 (8 %)** (con el geométrico: 0) · postes 0/0 · supervisor OK |

Los 159 rechazos no hacen daño, pero el L2 geométrico no da ninguno: la nube 3D tiene algo que el corte 2D no tiene.
Queda por mirar. No se corrió el turno entero, ni el control `--sin-lidar-en-ekf` con la nube (con el geométrico paraba
en PERDIDO a los 265 s).


## G · Paso 7 · La cámara en la columna fija, no en la batería (06-dic-2026, noche)

Con las fotos del MT 122, x_c −1.0 cae en la ventana de la batería, que está en los dos costados. La zona nueva es la
columna fija del bastidor, x_c −0.25 a −0.65. `turno_carril.py --prueba --lay C --marca --xc X` y `--perdido --lay C
--xc X`. **x_c −0.45 queda como valor por defecto** (`--xc -1.0` reproduce lo de antes).

**7.1 · El turno** (odometría + línea, layout C, y_p 0.68, 3 semillas, 24 llegadas; con FRENA):

| x_c | Fuera de ±4.5 | Uñas máx | Cree vs real máx | Margen mín | Rumbo al llegar |
|---|---|---|---|---|---|
| −1.0 (decía) | 0 | 1.3 cm | 2.6 cm | +1.1 cm | 0.32° |
| −0.60 | 0 | 1.0 | 3.7 | +0.5 | 0.40° |
| **−0.45 (es)** | **0** | **1.3** | **2.7** | **+0.8** | **0.31°** |
| −0.30 | 0 | 0.7 | 4.7 | +0.9 | 0.41° |
| −0.45, 6 semillas | 0/48 | 1.3 | 3.2 | +0.7 | 0.33° (−1.0 con 6 semillas: 1.6 cm, 2.8, +1.0, 0.33°) |

Los controles en −0.45: línea 5 cm de lado → cree vs real 6.2 cm, margen −4.1 cm. Cortes 5 cm a lo largo → **23/24
fuera**. Brazo al revés → **22/24 fuera** (uñas 151 cm). En −0.30 y −0.60 fallan igual (22–24/24). Con LiDAR o ArUco no
cambia nada: uñas 0.0–0.6 cm. **La posición a lo largo del capó no decide.** Entre −0.30 y −0.60, el peor «cree vs real»
crece algo al acercarse a la torre (4.7 cm en −0.30). Nunca sale de ±4.5 en las uñas.

**7.2 · El brazo y los dos sentidos.** Con −0.45 la cámara queda a 1.24 m de la motriz (antes 0.69 m). Medí lo que cree vs
lo real de lado en el TRÁNSITO (|v| > 0.2 m/s), separado por sentido. Uñas adelante: la cámara va delante de la motriz.
Culo adelante: va detrás. 6 semillas:

| x_c | Uñas adelante: p95 / máx | Culo adelante: p95 / máx |
|---|---|---|
| −1.0 | 0.49 / 1.17 cm | 0.22 / 0.81 cm |
| **−0.45** | **0.38 / 1.13 cm** | **0.28 / 1.07 cm** |
| −0.30 / −0.60 (3 semillas) | 0.38 / 0.81 · 0.42 / 0.89 | 0.27 / 0.99 · 0.25 / 0.74 |
| control: línea 5 cm de lado (−0.30) | 5.32 / 6.47 | 5.25 / 5.66 |

Los dos sentidos quedan parejos y bajo 1.2 cm. Con el brazo más largo, la lectura con uñas adelante mejora un poco y la
del culo adelante empeora un poco. Nada que cambie el veredicto.

**7.3 · La marca se mueve al medio del pasillo.** Al terminar el giro, la cámara cae en y = ±(0.479 − 0.45) = **±0.03**.
Las marcas de L y de R quedan a 6 cm una de otra, casi sobre la línea central. Ninguna queda libre de huellas. Holgura
a las ruedas (todas las maniobras más el tránsito recto): −7.0 a −6.7 cm, **las 54 pisadas**. En −1.0 eran −4.8 a +4.3,
con 44 pisadas. **Hay que pintarla, como ya decía el paso 2.** En −0.30 y −0.60 caen en ±0.18 y ±0.12, igual de pisadas.

| odometría + línea, x_c −0.45 | Uñas máx | Marcas por turno (rechazadas) |
|---|---|---|
| sin marca | 1.3 cm | — |
| **con marca** | **0.6 cm** | 21 (0) |
| control: marca corrida 5 cm | 1.3 cm | 14 (43): la compuerta las rechaza |

En −0.30 / −0.60, con marca: 0.5 / 0.8 cm. **Sigue siendo opcional.** Baja el peor caso a la mitad, pero sin ella ya hay
0/24 fuera.

**7.4 · PERDIDO (`--perdido --lay C`, 3 semillas):**
- **−0.45**: sin falla, 0 PERDIDO (los tres turnos completos). Patina 40 cm: para a los **21–22 cm**. Cinta rota y cinta
  tapada: para. El LiDAR da lo mismo que antes.
- **−1.0, para comparar**: un PERDIDO falso en 1 de 3 semillas, «cortes a destiempo en la línea R (x 38.16)», a los
  221.6 s. Es el arranque frágil del paso 1.4 (o un pariente) que reapareció con FRENA. Patina 40 cm: para a los 3.3 m.
- Con 3 semillas no alcanza para decir que −0.45 curó la fragilidad. Lo dejo abierto, como en el 1.4.

**7.5 · `sim/linea.html`**: x_c −0.45 por defecto, las marcas recalculadas y la nota de la batería. Captura nueva en
`sim/captura_linea_costado.png`.

**Para maje** (sigue abierto): ¿la columna fija del costado izquierdo es igual a la del derecho? Medidas: culo → borde de
la ventana de batería → cara del mástil, y la altura de la columna al piso, para el soporte.

## G · Paso 3 · El ejecutor frena antes (06-dic-2026, noche)

`nucleo.Ejecutor.FRENA = True`; con `False` se reproduce lo de antes. **El rumbo de ~2° al llegar era del ejecutor.**
Terminaba el giro a 0.3 m/s y decidía «llegué» en marcha. Con TAU_V de 0.3 s (supuesto), la rueda seguía rodando ~9 cm
y eso daba ~3° más de giro. Ahora hace dos cosas: frena al final de cada bloque con marcha (manda a lo sumo lo que le
falta / TAU) y en el arrime descuenta la inercia (v·TAU). Solo da por llegado con el equipo parado.

| | Decía (FRENA=False) | Es (FRENA=True) |
|---|---|---|
| `nucleo.py --prueba`, odo + ArUco: rumbo al llegar máx | 2.15° | **0.37°** |
| ídem: instantes en choque / uñas máx | 174 / 0.6 cm | **4** / 0.6 cm |
| roce de la salida de la descarga (DESGIRA, x 1.9) | −4.6 cm | **+0.6 cm**: era la inercia, no el plan (el plan da ≥ 1.1 cm en todo el turno) |
| `turno_carril` C, odo + línea, 6 semillas: rumbo máx | 1.46° | **0.33°** |
| ídem: margen mín / uñas máx | −0.4 / 1.6 cm | **+1.0** / 1.6 cm |
| tiempo del turno (nucleo, odo + ArUco) | 840 s | 884 s (+5 %) |

- En `nucleo.py` todavía queda un roce de −0.2/−0.4 cm en un GIRO cerca de x 8.7. El plan ahí tiene 2.0 cm de holgura,
  así que es del seguimiento. Lo dejo abierto.
- Los controles siguen fallando como deben: en `linea.py`, cortes corridos 5 cm → 12/12 fuera; en `turno_carril`,
  cortes corridos → 17–20/24 fuera, y el brazo al revés → 24/24 fuera.
- **TAU_V de 0.3 s es supuesto: hay que medirlo en el equipo** (escalón de marcha con el log del `0x188`).
- `lidar.py --prueba` con FRENA, 3 semillas:
  - odometría + LiDAR: 0/24 fuera, uñas 0.1 cm, rumbo 0.41°; conteo de postes sin errores.
  - odometría + ArUco: 0/24 fuera, uñas 0.6 cm.
  - El control (mundo corrido 5 cm) falla como debe: 24/24 fuera.
  - «Solo LiDAR» da 4/24 fuera, uñas 16.5 cm y 19 248 conteos errados. **No es una regresión:** antes del FRENA
    daba 8/24, 14.0 cm y 8 965 (tabla del paso 3a, más abajo). Sigue sin alcanzar sin odometría, como antes.
- `percepcion/prueba_ekf_linea.py`: PASA.

## G · Paso 6 · `sim/linea.html` con la cámara al costado (06-dic-2026, noche)

- Selector «sensor de línea», que arranca en **al costado (C)**:
  - las dos cámaras dibujadas en x −1.0, ±0.68, y la que lee resaltada;
  - las líneas de C (L −33.1, R +33.1 cm) con los cortes de `turno_carril.py` (los dos sentidos);
  - las 54 marcas naranjas;
  - una fila «marca frente a la bahía» que dice cuál lee al terminar el giro;
  - el soporte de 6 cm sumado a los márgenes.
- **«En el eje»** deja la página como estaba. Es el control: da los mismos márgenes de antes (8.0 / 16.5 / 49.4 cm).
- Márgenes con C:
  - giro: 8.0 cm;
  - cambio de carril: 16.5 cm;
  - recto: 44.1 cm (el soporte le quita 5.3);
  - cinta perdida: L 60 %, R 57 %.
- Captura: `sim/captura_linea_costado.png`, al terminar el giro a L3a. **Consola sin errores** (Chromium sin pantalla).
  Playwright **no estaba** en superspeed: lo instalé en un venv descartable fuera del repo; no toqué el sistema.
- Hay una cosa para decidir en el fierro: **±0.68 queda 15 cm afuera del capó** (1.065 de ancho) y 2 cm afuera de las
  patas (1.315). El paso 1 dio margen con hasta ±0.75 (8 cm en la receta). Ver las preguntas a maje en el paso 1.

## G · Paso 5 · El L2 con un mapa que no es el mundo (06-dic-2026, noche)

`python3 sim-gazebo/lidar.py --imperfecto`. Es el L2 geométrico (sin Gazebo): odometría + LiDAR, el turno entero de
`nucleo.py` con el ejecutor que frena, 3 semillas, 24 llegadas.

**El mundo ≠ el mapa** (`mundo_imperfecto`, otro azar por semilla):
- postes corridos σ 1 cm (recortado a ±2 cm) a lo largo y σ 0.5 cm (±1 cm) de cara;
- un 20 % de los IBC de relleno quitados y otros tantos agregados en bahías vacías;
- uno corrido 10 cm.

**Personas:**
- una camina a 0.8 m/s de punta a punta por el carril de enfrente;
- otra está parada al lado del poste más cercano a x 15, lado L.

Son cuadrados de 0.4 m en el corte; el 1.7 m de alto no cuenta en un corte horizontal.

**Supuesto (anotado): cómo reparte el L2 sus 96° verticales.** La ficha dice 360° × 96° y no dice respecto de qué. Se
tomaron tres repartos, y cada uno entra como el alcance desde el que el rayo más bajo ya toca la banda de 0.5–1.5 m
(`r_min_banda`):
- centrado ±48°: 0.85 m a 2.44 de altura;
- invertido −90/+6: 0;
- derecho −6/+90: 8.9 m.

| L2 · mundo | Fuera de ±4.5 | Uñas máx | Cree vs real máx (p95 giro / resto) | ICP sin resultado | Rechazos EKF | Conteo errado | PERDIDO |
|---|---|---|---|---|---|---|---|
| **CONTROL** 2.30, ±48°, mundo = mapa (lo de hoy) | 0/24 | 0.1 cm | 0.5 (0.1 / 0.2) | 0 | 0 | 0 | 0/3 |
| 2.44, ±48°, mundo = mapa | 0/24 | 0.1 | 0.5 (0.1 / 0.2) | 0 | 0 | 0 | 0/3 |
| 2.44, ±48°, **≠ mapa** | 0/24 | **0.8** | 2.5 (0.9 / 0.8) | 0 | 17 | 4 | 0/3 |
| 2.44, ±48°, ≠ mapa **+ 2 personas** | 0/24 | 0.7 | 1.6 (0.8 / 0.8) | 0 | 15 | 4 | 0/3 |
| 2.44, invertido −90/+6, ≠ mapa + personas | 0/24 | 0.7 | 1.2 (0.9 / 0.8) | 0 | 16 | 5 | 0/3 |
| 2.44, **derecho −6/+90**, ≠ mapa + personas | 0/24 | 3.5 | **79.4** (37 / 23) | 20 737 / 26 668 | 0 | 25 315 | **3/3 a los 6 s** |
| **CONTROL** ≠ mapa + personas, mundo 5 cm corrido | **20/24** | 5.6 | 6.5 (5.6 / 5.6) | 0 | 18 | 1 043 | 2/3 (837 s) |

- **Un almacén que no es su plano cuesta poco.** Con postes a ±2 cm, IBC que faltan y sobran y uno corrido 10 cm, el error
  real pasa de 0.1 a 0.8 cm en las uñas y de 0.5 a 2.5 cm en lo que cree. Ninguna llegada sale de ±4.5 cm y no hay PERDIDO
  falso. Los 4–5 conteos errados son escaneos sueltos: el supervisor pide más de 3 seguidos.
- **Las personas no mueven nada**: son pocos puntos contra cientos de puntos de caras. El ICP descarta los puntos lejos
  del mapa (corte de 8 cm).
- **El control falla como debe.** Con el mundo corrido 5 cm, 20 de 24 quedan fuera y el conteo de postes llega a dar
  PERDIDO. Es lo único que el mapa no puede absorber: un corrimiento sistemático del todo.
- **El montaje importa más que el mapa.** Si los 96° van hacia arriba (−6/+90), el L2 no ve la banda de 0.5–1.5 m antes
  de 8.9 m y se pierde a los 6 s. Montado así habría que emparejar con lo que está por encima de 2.44 m (los postes
  siguen hasta arriba; los cubos de los niveles altos cambian), y eso no está modelado. **Pregunta para la compra:
  cómo se reparte el vertical del L2 y si se puede montar invertido o inclinado.** Centrado o invertido, da igual.

## G · Paso 2 · La marca después del giro (06-dic-2026, noche)

`turno_carril.marcas()`, `correr_turno(marca=True, marca_dx=…)`.

**Dónde cae la cámara.** Al terminar el giro, el eje queda siempre en (slot, ±0.479) mirando al rack, venga del sentido
que venga: las dos recetas terminan en el mismo punto. Las dos cámaras quedan en **slot ∓ 0.68** a lo largo del pasillo
e **y ∓0.521**, o sea a 1.0 m del eje hacia el centro. Es el mismo punto para a y b y para los dos sentidos. **Alcanza
con una marca por slot**, que la lee una de las dos cámaras: 52 en las bahías y 2 en las zonas.

**Las huellas.** Probé las dos posiciones posibles de cada marca (3 × 10 cm), con todas las maniobras posibles más el
tránsito recto. **Ninguna queda libre**: holgura entre −4.8 y +1.1 cm, contra los 2 que pide la cinta. La franja de
y ∓0.52 la barren los giros a las bahías vecinas y del otro sentido. En el **turno real**, las ruedas pasan **2 veces
sobre 1 marca** (R2a) de las 54. Recomiendo **pintarla, no hacerla de cinta**, y elegir por slot el lado menos pisado
(es lo que hace `marcas()`).

**El modelo** (supuesto): la cámara ve la marca si queda a ±5 cm a lo largo del pasillo y dentro de su largo, con el
equipo quieto (|v| < 2 cm/s) y a menos de 5° del rack. Eso pasa en la RUEDA de después del giro, antes del arrime de
7 cm. Da la x a lo largo del pasillo (σ 5 mm) y el rumbo (σ 0.5°). Entra al EKF por `update_no_lineal`, con el mismo
brazo de palanca, una vez por visita.

`turno_carril.py`, layout C, 6 semillas (48 llegadas):

| odometría + línea | Uñas máx (mediana) | Rumbo al llegar máx | Marcas leídas por turno (rechazadas) |
|---|---|---|---|
| sin marca | 1.6 cm (0.3) | 1.46° | — |
| **con marca** | **1.1 cm (0.3)** | 1.70° | 14 (0) |
| control: la marca pintada 5 cm corrida | 1.6 (0.3) | 1.67° | 13 (80): la compuerta las rechaza todas |
| control: corrida +1.5 / −1.5 cm | 1.5 (**0.7**) / 1.6 (**0.6**) | 1.45° | 16 (12) / 13 (5) |
| odometría + marca, **sin línea** | 40.3 cm, 25 de 48 fuera | 10.1° | 2: la cámara no cae sobre la marca |

- **La marca se usa**: corrida 1.5 cm, mueve las uñas (la mediana pasa de 0.3 a 0.6–0.7 cm). Corrida 5 cm, el filtro la
  rechaza y no hace daño. Un PERDIDO por «marca rechazada» sería fácil de agregar; no lo agregué.
- **Pero con la línea casi no hace falta.** La línea ya deja la x a ~1 cm justo antes del giro, y la marca baja el peor
  caso de 1.6 a 1.1 cm. **No arregla el rumbo al llegar** (1.5–1.7°): ese es del ejecutor (paso 3). Sola, sin línea, no
  sirve: el equipo llega lejos y la cámara no la ve.
- Veredicto: **opcional**. El código queda (`marca=True`); para el Pasillo 0 no la pintaría hasta ver si la línea se
  comporta como en la simulación.

## G · Paso 1 · La cámara de línea al costado (06-dic-2026, noche)

`ENCARGO_CAMARA_LINEA.md`. Sin render: `analisis/camara_linea.py`, `linea.py` (sensor con brazo de palanca),
`turno_carril.py --layouts | --prueba --lay C | --perdido --lay C`, `percepcion/prueba_ekf_linea.py`.

**1.1 · Dónde se monta.** `analisis/camara_linea.py` reproduce la tabla del encargo. Usa la receta de
`giro_opciones.py` (y_c ±0.13, retroceder 7 cm) en los 16 casos, con un bulto agregado al chasis. Sale `camara_linea.png`.

| Bulto | Encargo | Reproducido |
|---|---|---|
| sin nada | 8.0 cm | **8.0** |
| culo +3 / +5 / +10 / +15 cm | 7.2 / 5.2 / 0.2 / −4.0 | 7.4 / 5.4 / **0.4** / −4.8 |
| costado x −0.3 a −1.75, y ±0.60–0.75 | 8.0 | 8.0 (soporte de 6 × 6 cm), salvo x −1.75 · y 0.75: 4.0 |
| x −1.85, y ±0.60 / ±0.70 | 5.0 / 1.1 | 1.1 / −2.8 (con el soporte de 6 cm, que suma 3 cm hacia atrás) |

- **En la receta, sin costo**: x_c de −0.20 a −1.70 con |y_c| hasta 0.75, y a −1.75 con |y_c| ≤ 0.65.
- **En el turno por carril (pasillo del DXF) aprieta más**: el soporte es lo que manda en el margen de los giros y del
  cambio de carril recién en **x_c ≤ ~−1.5**. Con x −1.75 y |y| 0.68 queda en −0.8 cm. Hasta x −1.4, con |y| 0.75,
  sigue en ≥ 8 cm, cuando el chasis da 2.0. **Va entre x −0.2 y −1.4.** Elegí **x_c = −1.0**.
- En el recto el soporte queda a ≥ 37 cm de la cara; en el cambio de carril, a ≥ 21 cm (x −1.0).

**1.2 · El sensor con brazo de palanca.** La cámara lee el piso en (x_c, ±y_p). Su desvío lateral es
h = y + x_c·sin θ + y_p·cos θ, y el borde de un corte da x + x_c·cos θ − y_p·sin θ. Entra con
`ekf.update_no_lineal`, un EKF linealizado que usa la misma compuerta de `update_lineal`.
`percepcion/prueba_ekf_linea.py`, punto 3: con x_c −1.0, y_p 0.68 y un zigzag de ±5 cm da lateral 0.28 cm, x 1.28 cm,
100 % dentro de 3σ (el sensor del eje da 0.22 / 1.09). **Control 3, el brazo con el signo al revés: se va 7.8 m. PASA.**
Con el brazo en (0, 0) se llama a `update_lineal` como antes, y `linea.py --prueba` y el turno con el sensor del eje
reproducen idéntico.
- *Bug encontrado y corregido:* el borde usaba la x del filtro de antes de la medición lateral del mismo paso. Con el
  sensor del eje no importa; con brazo, la lateral mueve la x.
- *Lección:* el lazo cerrado amplifica el ruido numérico de 1e-16. Con `z − h + H·x` en lugar de `z`, el turno con el
  sensor del eje daba 0.9 cm en vez de 0.7. Las dos cifras están dentro del ruido entre semillas, pero «reproduce» tiene
  que ser bit a bit.

**1.3 · Las líneas.** Mismos cortes (las ruedas en todas las maniobras, cinta 5 cm + 2 cm, `TRAMO_MIN` 10 cm).
`--layouts`:

| Layout | Cámaras | Líneas (y) | Cinta perdida | Tramo mediano |
|---|---|---|---|---|
| eje (antes) | 1, en (0, 0): **no se puede montar** | ±0.349 | 59 / 61 % | 43 cm |
| **A** (encargo): una línea por carril, del lado del rack | 2 (±y_p) | ±1.029 | **85 / 83 %** | 92 / 202 cm |
| **B** (encargo): dos líneas por carril | 1 | ±1.029 y ±0.331 | 85 / 60 / 57 / 83 % | 92 / 45 / 45 / 202 cm |
| **C** (nuevo): una línea por carril, del lado del CENTRO | 2 (±y_p) | ∓0.331 | **60 / 57 %** | 45 cm |

**El lado del rack no sirve**: los giros a TODAS las bahías barren la franja de ±1.03, y quedan unos 6 m de cinta por
línea. Por eso salió el C. Con y_p 0.70, A y B dejan tiras de < 15 cm. **Elegí C con y_p 0.68.** Es lo justo para que
la rueda de carga no pise la cinta en el recto: queda a 8.55 cm de su centro y pide 8.5.

**1.4 · El turno** (3 semillas, 24 llegadas; con el soporte de 6 × 6 cm en la silueta):

| odometría + línea | Fuera de ±4.5 | Uñas máx | Cree vs real máx | Margen mín | Bordes por turno |
|---|---|---|---|---|---|
| eje (decía) | 0 | 0.7 cm | 2.0 cm | −0.2 cm | 299 |
| A | **9** | 39.5 cm | 131 cm | −83 cm | 13 |
| B | **4** | 13.9 cm | 31 cm | −19 cm | 134 |
| **C (es)** | **0** | **1.0 cm** | **2.6 cm** | −0.4 cm | 294 |
| C, control: línea 5 cm de lado | 0 | 0.9 | 6.0 | **−5.4** | |
| C, control: cortes 5 cm a lo largo | **20** | 6.4 | 11.2 | | |
| C, control: brazo al revés | **22** | 199 | 961 | | |

- Los tres controles fallan.
- Con LiDAR o ArUco, C da lo mismo que el eje: uñas 0.0–0.5 cm.
- x_c −0.5 / −1.0 / −1.4 e y_p 0.68 / 0.70 dan todos 0 fuera y uñas 0.7–1.3 cm.

**`--perdido --lay C`**:
- Sin falla, 0 PERDIDO.
- Patina 40 cm: para a los 3.3 m (con el sensor del eje, 4.3 m).
- Cinta rota: para al primer paso, igual que con el eje; cinta tapada, también.
- El LiDAR, igual que antes.

**Lo que quedó abierto: el arranque.**
- **Qué pasa.** En 30 semillas × 120 s, C deja 2 corridas con lo que cree a más de 4 cm de lo real (máx 9.7). El
  sensor del eje deja 0.
  - El filtro arranca con la escala a σ 5 %.
  - Un par de bordes con mala suerte (2.4σ, 3.1σ) la llevan a 0.963, cuando la real es 0.985.
  - La x deriva, y la compuerta (que no se reabre) rechaza los bordes que la corregirían.
- **El supervisor lo para a los ~3.6 s** («cortes a destiempo»). Probé armar esa regla recién después de 10 bordes:
  el turno sigue y deja una llegada a 9.3 cm. **No era un falso: lo volví atrás.**
- **Una duda inicial de σ 2 % no alcanza**: queda en 2 de 30, con el peor en 5.6 cm.
- **Qué falta.** Reabrir la compuerta de los bordes como la del ArUco, o arrancar sobre una marca conocida. Hay que
  decidirlo, no lo inventé.

**1.5 · El soporte en la geometría.** La caja de 6 × 6 cm en (x_c, ±y_p) entra a `nucleo.Margen` (`extra=`) en el
turno con cámara. No cambia el margen mínimo: −0.4 cm con y sin soporte. `mundo/linea.json` tiene ahora las líneas de
C, y `pasillo.sdf` y `pasillo_lidar.sdf` se regeneraron con esas cintas.

**Para maje** (no lo inventé): ¿qué hay en el costado del capó entre x −0.3 y −1.4? ¿Se saca la batería por un costado?
~~¿De qué lado sube el operador?~~ **Contestado (maje, 06-dic): por el culo.** Los costados quedan libres. ¿A qué altura
está el borde inferior del capó en ese tramo?

**Lo que decide la respuesta de la batería:** C usa las **dos** cámaras. En un mismo carril, hacia +x la línea del centro
queda a la derecha del equipo y hacia −x a la izquierda, y el turno anda en los dos sentidos. Si un costado es la tapa de
la batería, quedan dos salidas:
- **B**: una cámara y dos líneas por carril; 4/24 fuera en 1.4, no sirve así.
- **C con una cámara, y cada carril recorrido siempre en el mismo sentido**: la cámara del lado libre mira al centro en
  los dos carriles. Eso restringe el planificador y **no está probado**; es el primer experimento si la batería sale por
  un costado.

La cámara también puede ir en la tapa si el soporte se saca con ella (con una referencia mecánica que la deje en el mismo
lugar).

## Lo que faltaba · turno por carril, el L2 en `correr.py`, PERDIDO (06-dic-2026, tarde)

### (a) El turno por carril, con la línea en el lazo (`turno_carril.py`)

`python3 sim-gazebo/turno_carril.py --cortes | --plan | --prueba | --perdido`.

**El plan.** Arranca en el carril R, a la altura de R4, mirando a −x. Ocho bahías: R5a toma, descarga, vuelta en R7,
carga, **cambio R→L**, L11b deja, cambio L→R, R9b toma, vuelta, descarga, vuelta, carga, cambio R→L, L3a deja.
- Los dos sentidos de marcha, porque la VUELTA gira 90° hacia R7 con una receta y sale en reversa con la otra.
- 3 299 filas, 262 m de rueda, 583 s de plan (el turno original es de 545 s). El plan deja 2.0 cm de margen mínimo.
- Los cambios de carril, solo en la zona del hueco: la zona «entrada» de `linea.html` queda detrás de la pared en el
  pasillo del DXF.

**Los cortes salen del turno.** La regla es la de `sim/linea.html`: se corta la cinta donde pasa una rueda en cualquier
maniobra (cinta de 5 cm + 2 cm de margen). Se aplica a todas las bahías, a y b, de los dos lados y en los dos sentidos,
más la vuelta, la descarga, la carga y los cambios de carril. Ahora `mundo/linea.json` guarda los cortes del turno y
`mundo/linea_html.json` los de la regla de `linea.html`, que usa la prueba del paso 1. `pasillo.sdf` y
`pasillo_lidar.sdf` se regeneraron con las cintas nuevas.

| | Decía (paso 1, la regla de `linea.html`) | Es (el turno, los dos sentidos) | Qué lo cambió |
|---|---|---|---|
| Cinta perdida, L / R | 42 % / 45 % | **59 % / 61 %**, 30 + 31 cortes, tramo mediano de 43 cm | En los dos sentidos cada bahía se corta para las dos recetas |
| Dos cortes a menos de… | 1 cm se unían | **10 cm se unen** (`TRAMO_MIN`) | Con 1 cm quedaba una tira de 11 mm (x 20.60–20.61). A 1 m/s y 50 Hz el sensor la salta, y el supervisor la esperaba y paraba sin falla. Con 10 cm no queda ninguna tira de menos de 15 cm |

**`--prueba`, el turno completo, 3 semillas (24 llegadas):**

| Llaves | Fuera de ±4.5 | Uñas máx (mediana) | Cree vs real máx | Margen mín |
|---|---|---|---|---|
| solo odometría | 22 / 24 | 39.5 cm (22.4) | 138 cm | −130 cm |
| odometría + ArUco | 0 | 0.5 (0.1) | 5.1 | −0.4 |
| **odometría + línea** | **0** | **0.7 (0.3)** | **2.0** | −0.2 |
| odometría + LiDAR | 0 | 0.0 (0.0) | 0.4 | −0.3 |
| odometría + línea + LiDAR | 0 | 0.1 (0.0) | 0.5 | −0.3 |
| odometría + línea + LiDAR + ArUco | 0 | 0.1 (0.0) | 0.8 | −0.3 |
| CONTROL: línea corrida 5 cm de lado | 0 | 0.9 | **6.0** | **−5.3** |
| CONTROL: cortes corridos 5 cm a lo largo | **22 / 24** | **5.6 (5.2)** | 8.3 | −0.2 |

- **Con la línea sola el turno completo sale**: 0 de 24 fuera, uñas a menos de 1 cm, con cambios de carril y los dos
  sentidos. La línea da unos 300 bordes por turno; el filtro rechaza 2.
- **Los dos controles fallan donde tienen que fallar.** Correr la línea de lado mueve la profundidad: margen −5.3, punta
  7.2. Correr los cortes a lo largo mueve las uñas: 22 de 24 fuera, mediana 5.2 cm.
- El margen de −2 a −4 mm (todas las llaves) es del ejecutor, porque el plan deja 2.0 cm. Es el mismo defecto que el
  roce de −4.6 cm del turno original, pero más chico.

### (c) PERDIDO (`supervisor.py`), probado en el turno por carril

El supervisor sabe qué **tiene** que ver. Si no lo ve, para (v = 0) con la razón, y el rearme es manual. Vigila cinco
cosas:
1. un corte inesperado (ninguno a ±30 cm);
2. dos cortes seguidos que el filtro rechaza;
3. un corte del mapa que no llegó en 30 cm;
4. que no encuentra la línea durante 0.5 m creyendo estar encima;
5. que el conteo de postes del L2 no coincide con lo que cree durante más de 3 escaneos.

`--perdido`, 3 semillas cada fila:

| Caso | Sin supervisor | Con supervisor |
|---|---|---|
| **Sin falla**, odometría + línea (el control) | — | **0 PERDIDO**, 3/3 turnos, igual que sin supervisor |
| **Sin falla**, odometría + línea + LiDAR | — | **0 PERDIDO**, 3/3 |
| Patina 40 cm sin que la rueda lo mida, odometría + línea | 15/24 fuera, **uñas 40 cm** en las 5 bahías que siguen | **para** a los 20–23 s y 4.3–4.4 m («el corte de x 23.53 no llegó»); 0 bahías malas |
| Patina 40 cm, odometría + LiDAR | — | el ICP lo corrige solo; 0 PERDIDO y 0 fuera. Correcto: no se perdió |
| Patina 1.10 m (el alias del ICP), odometría + LiDAR | — | también lo recupera (cree vs real llega a 110 cm un rato); 0 fuera; el conteo no salta |
| **Patina 2.47 m (un poste)**, odometría + LiDAR | el ICP vuelve, pero en el camino **roza 12.5 cm** | **para** a los 5.5–6 s y 1.35 m: «el LiDAR contó 8 postes y lo que cree dice 7». Margen −0.3 |
| Cinta rota (hueco de 25 cm que el mapa no tiene) | — | **para** la primera vez que pasa por ahí (53 s): «corte inesperado en x 4.00» |
| Cinta tapada (un corte del mapa se volvió a tapar) | — | **para** la primera vez (110 s): «el corte de x 15.15 no llegó» |
| L2 **solo contando** (sin ICP), sin falla | — | para a los ~154 s. **No es falso**: la odometría sola ya se corrió 56 cm (4 de 6 llegadas fuera) |

- **El control pasa**: sin falla no salta nunca. Saltó una vez por la tira de 11 mm (ver la tabla de arriba) y se
  arregló en los cortes, no aflojando el supervisor.
- **La línea detecta del orden de 30 cm; los postes, del orden de un poste.** Contar sirve contra un salto grande, como
  el alias o un poste entero, no contra la deriva de ±4.5 cm. Lo fino lo da el ICP o la línea.
- **Lo que tarda en parar** depende de cuándo pasa el siguiente corte: tramos medianos de 43 cm, pero tras el patinazo
  de 40 cm tardó 4.3 m porque el primer corte cayó en el siguiente tramo largo.

### (b) El L2 en vivo en `correr.py`

- **`--lidar`**: lanza `mundo/pasillo_lidar.sdf` y se suscribe a `/tata/lidar/points`. La nube se corta a la banda de
  0.5–1.5 m y pasa por ICP contra el mapa del SDF, desde lo que creía el EKF cuando se mandó la pose a Gazebo, y se
  corre con lo que anduvo desde entonces. Entra al EKF.
- Cuenta postes con la nube cruda.
- **Tercera llave en la consola: LIDAR** (SÍ/NO, en plena corrida), y una línea con los ICP, los postes contados y los
  que da lo que cree.
- El supervisor de postes **para el equipo** (PERDIDO, en morado), y se rearma con REINICIAR.
- `Estimador.activo` ahora incluye `lidar`; se quitó el parche `EstimadorL` de `lidar.py`.
- `--lidar-geometrico` o `--sin-gazebo` usan el raycast 2D. `--sin-lidar-en-ekf` arranca con la llave en NO (solo
  cuenta).

| `correr.py --sin-gazebo --sin-gui …` | Resultado |
|---|---|
| `--modo odo --lidar` (turno entero) | cree vs real 0.0 cm, uñas 0.0 cm, 8 396 ICP, 0 rechazados, conteo 3 / 3, supervisor OK; margen −4.6 cm (el roce conocido del turno original) |
| `--modo odo --lidar --sin-lidar-en-ekf` (**control**) | **PERDIDO** a los 265 s: «el LiDAR contó 7 postes y lo que cree dice 8»; cree vs real 54 cm |
| `--modo ambos` (sin L2, el de siempre) | cree vs real 0.2 cm, uñas 0.1 cm: no cambió |
| la consola (`--sin-gazebo --lidar --auto 6`) | abre con las tres llaves, corre y cierra sin errores |

**Lo que NO se pudo correr: el L2 en vivo con la nube de Gazebo.** A las 16:37 una actualización automática de Ubuntu
subió el driver NVIDIA a 595.112 en el sistema, pero el módulo cargado sigue siendo 595.84 («Driver/library version
mismatch»). Desde entonces Gazebo no renderiza: no hay cámaras, ni `gpu_lidar`, ni capturas, y `captura_lineas.png`
sigue mostrando las cintas viejas. **Hace falta reiniciar superspeed.** No lo hice: es la máquina de maje y la sesión
corre en ella. Después del reinicio:

```bash
python3 sim-gazebo/correr.py --lidar --sin-gui --modo odo --hasta 90
python3 sim-gazebo/lidar.py --prueba-gazebo        # que siga dando mediana 0.1 cm
```

## Paso 3b · El L2 en Gazebo (`gpu_lidar`) (06-dic-2026)

`generar_mundo.py --lidar` escribe `mundo/pasillo_lidar.sdf`: el mismo mundo con un `gpu_lidar` en el equipo, 360° ×
96° (900 × 48 rayos), 30 m, ruido 2 cm, 10 Hz. Es aparte para no cargarle la GPU a `lanzar.sh`. Montaje **supuesto**:
2.3 m de alto (lo que pide el encargo) y 0.95 m detrás del eje de carga. **Ojo:** 2.3 m queda 11 cm *debajo* de la placa
del techo del modelo (2.413, VDI): «sobre la jaula» serían ≥ 2.44 m. Para la banda de 0.5–1.5 m no cambia nada (mira
hacia abajo); es `lidar.ALTURA_L2`. El reparto del vertical (±48°, `lidar.V_FOV`) también es supuesto: a 2.3 m, la cara
del rack a 1 m de alto pide −41°.

`python3 sim-gazebo/lidar.py --prueba-gazebo` (Gazebo sin ventana, ~1.5 min): pone el equipo en 30 poses (18 de tránsito
por el centro y los carriles en los dos sentidos, 4 a mitad del giro, 8 alineadas en una bahía), con **los cubos del turno
puestos como estorbo que el mapa no tiene**; toma la nube, la corta a 0.5–1.5 m, saca el propio chasis, la ralea a 3 cm
(~1 000–1 500 puntos) y hace ICP desde una pose corrida (±25 cm, ±3°). Corre a la vez que las dos cámaras: la RTX 4070
alcanza.

| Poses | ICP con la nube de Gazebo (máx) | Rumbo (máx) | El L2 geométrico, misma pose |
|---|---|---|---|
| tránsito (18) | 0.2 cm, salvo **una a 20 cm** | 0.03° | igual: la misma a 12.5 cm, y otra a 18 cm |
| a mitad del giro, 45° (4) | 0.2 cm | 0.02° | 0.2 cm |
| alineado en la bahía L / R (8) | 0.1 cm | 0.03° | 0.2 cm |
| **todas (30)** | **mediana 0.1 cm** | **mediana 0.01°** | mediana 0.1 cm |

- **El 3D de Gazebo da lo mismo que el corte geométrico**: el modelo del paso 3a no le regala nada al L2.
- **La que falla** (5.70, −0.35) está frente a la zona de descarga, donde falta el rack de un lado: desde 25 cm de
  arranque cae en un mínimo local a 20 cm (las dos versiones). En el lazo no pasa porque el EKF arranca al ICP con mm;
  es el mismo aviso del alias: el ICP necesita arrancar cerca.
- **Contar postes con la nube de verdad:** en las 30 poses, todo lo que vio es un poste real (0 falsos) y vio todos los
  postes a < 0.8 m. Hubo que arreglar dos cosas que el geométrico no mostraba: en 3D el poste se ve con sus costados
  (hasta 21 cm de ancho, se cortaba en 18) y la caja que saca al propio equipo, si llega a las uñas, corta la cara del rack
  con el equipo a 90° y deja falsos postes (ahora solo el chasis: las uñas van por debajo de la banda).

**Lo que falta del paso 3:** el L2 en el lazo de `correr.py` (la consola con la llave LIDAR, la nube de Gazebo entrando
al EKF en vivo). Las piezas están (`nube_a_corte`, `icp`, `Contador`); el turno completo se corrió con el L2 geométrico,
que la prueba de arriba muestra equivalente.

## Paso 3a · El L2 geométrico en el turno (06-dic-2026)

`sim-gazebo/lidar.py` (nuevo). Lo que hace y lo que supone:

- **El mapa sale del propio `mundo/pasillo.sdf`**: las cajas quietas que cortan z = 1.0 m (106: postes, cubos de relleno,
  paredes) → 424 segmentos. Es lo mismo que renderiza Gazebo. No entran los cubos del turno (se mueven).
- **El L2 geométrico**: un corte horizontal a 1.0 m, 720 rayos (0.5°), 30 m, ruido 2 cm, 10 Hz. Lo tapan la torre y,
  cargado, el cubo. Montaje **supuesto**: 2.3 m de alto (solo pesa en Gazebo), en el centro del techo (0.95 m detrás del
  eje de carga). Simplificación: en el pasillo las caras son verticales y un corte representa la banda.
- **Localizar**: ICP punto-a-línea (Gauss-Newton) desde lo que cree el EKF; covarianza = σ²·(JᵀJ)⁻¹ × 20 + piso de
  4 mm / 0.1°; entra como una pose con `update_aruco` (compuerta y red de seguridad). **Llave `LIDAR`**.
- **Contar postes** sin mapa ni posición: el escaneo girado con el rumbo que cree el EKF; los postes son grupos de 6–18 cm
  sobre la cara más cercana del rack (la de los IBC está 6 cm más adentro); cuenta cuando uno cruza el L2.

**Una pieza suelta antes del turno** (escaneos sueltos, ICP desde una pose corrida): converge al milímetro (≤ 0.3 cm,
0.06°) si arranca a < ~0.5 m; desde 0.8 m o más cae en un **alias de ~1.1 m** (el paso de los IBC: 1.0 + 0.117), con una
covarianza que no lo avisa. `analisis/degeneracion_l2_rethink.py` decía que la odometría tenía que llegar con
**< ~1.2 m** (media bahía): **es < ~0.5 m**, con cubos en el rack. Con odometría sobra igual (el EKF llega con mm).

**El turno completo** (`python3 sim-gazebo/lidar.py --prueba`, 3 semillas, 24 llegadas, 5 min con 15 procesos). El
ArUco y la planta usan el mismo azar que `nucleo.py`; el L2 tiene el suyo. «odometría + ArUco» reproduce `nucleo.py` exacto.

| Modo | Uñas vs hueco (máx / mediana) | Fuera de ±4.5 | Rumbo al llegar (real vs plan · cree vs real) | Cree vs real máx | p95 en giro y alineación · resto | Conteo de postes errado |
|---|---|---|---|---|---|---|
| odometría + ArUco | 0.6 / 0.1 cm | 0 de 24 | 2.15° · 0.13° | 2.0 cm | 0.6 · 0.8 cm | 0 de 25 187 escaneos |
| **odometría + LiDAR** | **0.1 / 0.0** | **0 de 24** | 1.96° · **0.01°** | **0.5** | **0.1 · 0.2** | **0 de 25 183** |
| odometría + LiDAR + ArUco | 0.1 / 0.0 | 0 de 24 | 2.02° · 0.01° | 0.8 | 0.1 · 0.2 | 0 |
| solo LiDAR (predice con el mando) | 14.0 / 0.0 | 8 de 24 | 3.82° · 0.14° | 64 | 20 · 20 | 8 965 de 26 361 |
| CONTROL: el mundo 5 cm corrido a lo largo del mapa | **5.0 / 5.0** | **24 de 24** | 2.03° · 0.01° | **5.5** | **5.1 · 5.2** | 138 |

(«conteo errado» = el conteo difiere de la verdad más de 2 escaneos seguidos; en el cruce mismo puede ir uno atrasado.)

- **Con odometría, el L2 es la mejor de las fuentes**, y sobre todo donde el encargo preguntaba: en el giro y la
  alineación el p95 de cree vs real baja de 0.6 cm (ArUco) a 0.1 cm, y el rumbo que cree de 0.13° a 0.01°. El L2 ve
  360°: no tiene tramo ciego.
- **Lo que no arregla:** el rumbo real al llegar (~2°) y el roce de −4.6 cm salen **iguales en todos los modos**. No son
  de localización (paso 1): son del ejecutor y del plan.
- **Sin odometría ninguna alcanza**: solo LiDAR 8 de 24 fuera, solo ArUco 13 de 24. Predecir con el mando se separa
  rápido de la verdad (la rueda tarda en llegar al timón mandado).
- **El conteo de postes no se equivoca nunca** con odometría (0 en 75 000 escaneos), usando solo el escaneo y el rumbo.
  En el control, el conteo «errado» (138) es contra la verdad del mapa, que está corrido 5 cm: el cruce cae 5 cm antes.
- **El control funciona:** el mundo corrido 5 cm se traslada entero al error (5.0 cm en las 24 llegadas).
- Lo que este modelo **no tiene**: el 3D, el ruido de una malla de IBC, gente y cubos fuera de lugar, un mapa que no
  coincida con el mundo. Gazebo (3b) agrega el 3D y los cubos del turno como estorbo.

Un defecto que se arregló en el camino: con `update_lineal` (sin red de seguridad) «solo LiDAR» se perdía en el primer
segundo y no volvía; como pose por `update_aruco`, se recupera.

## Paso 2 · La línea en Gazebo (06-dic-2026)

`generar_mundo.py` dibuja las dos cintas (amarillas, 5 cm, 1 mm, a z 4.5 mm sobre el piso) desde `mundo/linea.json`,
con sus 68 cortes como huecos: modelo `lineas`, 33 tramos por línea. Si no hay `linea.json`, no se dibujan. Solo se
ven: el sensor de línea sigue siendo geométrico (`linea.py`), como permite el encargo.

![las cintas](captura_lineas.png)

`captura_lineas.png`: render sin pantalla en superspeed (una cámara fija agregada a una copia del mundo, desde atrás del
principio del pasillo). Las dos cintas punteadas a ±0.349 y, en el medio, la línea del eje que ya estaba.

 La línea en el piso, en `nucleo.py` (06-dic-2026)

`sim-gazebo/linea.py` (nuevo) + `ekf.update_lineal` (nuevo, en `percepcion/ekf.py`) + `percepcion/prueba_ekf_linea.py`.

**Los cortes** (`linea.py --cortes` → `mundo/linea.json`), con la regla de `sim/linea.html` portada a Python: líneas a
**y = +0.349 / −0.349**, **35 + 33 = 68 cortes**, ancho mediana 53 / 56 cm (máx 103 / 154), se pierde el **43 / 47 %**
de cada línea en 42.3 m (la página dice 45–49 %; mismo orden, la diferencia es el tramo sobre el que se cuenta).

**El sensor**, en el medio del eje de carga: a < 8 cm de la línea, rumbo a < 30° y fuera de un corte → desvío lateral
(σ 3 mm) y rumbo (σ 1°, **supuesto**: una cámara al piso ve ~20 cm de cinta) a 10 Hz; cada borde de corte cruzado en su
línea → x conocida (σ 1 cm), asociada al borde del mapa del mismo tipo más cercano a lo que cree (ventana ±30 cm).

**La prueba del filtro** (`prueba_ekf_linea.py`, 30 semillas, 20 m por la línea con la odometría sesgada como en
`nucleo.py`): lateral máx 0.22 cm, x máx 1.09 cm, 100 % dentro de 3σ; estima el sesgo (0.60° de 0.60) y la escala
(0.9853 de 1/1.015). Control 1, sin línea: la mejor de las 30 se va 124 cm. Control 2, el desvío con el signo al revés:
el filtro rechaza (mediana 230 por corrida) y se va 380 cm. **PASA.** `prueba_ekf_rueda.py` sigue pasando.

**El recorrido** es la «prueba simple» del encargo, no el turno: el turno de `sim_datos.json` va por el carril central y
cambiarlo es otro trabajo. Ida por el carril L con la receta (rueda −96.6°, W 90°, 7 cm) a **L2a, L5b, L9a, L12b**,
vuelta en reversa; 86 m de rueda, 196 s de plan. La misma planta de `nucleo.py` (marcha ×0.92, rueda 50 °/s ±0.5°,
0x184 corrido 0.6°, 0x188 ×1.015). 3 semillas, 12 llegadas (`python3 sim-gazebo/linea.py --prueba`, 15 s):

| Modo | Uñas vs hueco, de lado (máx / mediana) | Fuera de ±4.5 cm | Punta máx | Rumbo máx | Cree vs real (máx) | Margen mín |
|---|---|---|---|---|---|---|
| solo odometría | 69.2 / 31.3 cm | 12 de 12 | 316 cm | 10.1° | 324 cm | −312 cm (choca) |
| odometría + ArUco | 0.3 / 0.1 | 0 de 12 | 2.9 | 1.33° | 2.3 | 6.2 |
| **odometría + línea** | **1.2 / 0.2** | **0 de 12** | 2.6 | 1.41° | 2.4 | 6.5 |
| odometría + línea + ArUco | 0.5 / 0.1 | 0 de 12 | 2.3 | 1.29° | 1.4 | 6.6 |
| CONTROL: línea de verdad 5 cm de lado de la del mapa | 0.9 / 0.6 | 0 de 12 | **7.1** | 1.29° | **6.0** | **−0.3** |
| CONTROL: cortes de verdad 5 cm a lo largo | **6.0 / 5.2** | **12 de 12** | 2.6 | 1.21° | **7.8** | 6.6 |

Por corrida con línea: ~760 lecturas laterales, 110 bordes, 0 sin asociar, 6–8 rechazadas por la compuerta.

- **La línea sola (con odometría) hace lo mismo que el ArUco** en este recorrido: 0 de 12 fuera, uñas ≤ 1.2 cm, cree vs
  real 2.4 cm. Lateral y rumbo los da la cinta; lo longitudinal, los bordes de corte (cada ~0.6 m en promedio).
- **Los controles mueven lo que tienen que mover.** La línea corrida de lado se va al eje del pasillo de la bahía:
  cree vs real 6.0 cm, la punta 7.1 cm y el equipo pasa 5 cm más cerca del rack (margen −0.3). Los cortes corridos a lo
  largo se van al lateral de las uñas: mediana 0.2 → 5.2 cm. El sensor sí entra al filtro.
- **Las tres juntas no ganan mucho**: con una sola fuente ya se llega a la bahía con < 1.5 cm. Lo que la línea agrega
  es que **no necesita ver nada**: las cámaras A2 son ciegas en la alineación, la línea no.

**Hallazgo de paso, y corrige al `LEEME.md`: el «rumbo al llegar, hasta 2°» no es de localización, es del ejecutor.**

| Decía (LEEME, 24-nov) | Es (06-dic) | Qué lo tumbó |
|---|---|---|
| rumbo al llegar hasta 2° porque «en la alineación ninguna cámara ve marcas» | el filtro sabe el rumbo: **cree vs real ≤ 0.13°** en las 8 llegadas del turno (odometría + ArUco, semilla 0) mientras el equipo llega hasta **1.87°** del plan; en el recorrido con línea, cree vs real 0.04° con 1.0–1.4° del plan | imprimir el rumbo que cree junto al real en cada llegada. El giro termina con la marcha a ~0.21 m/s, el arrime decide si llegó en ese instante (tolerancia 0.3°) y el equipo sigue rotando por la inercia (`TAU_V` 0.3 s): ~2° de más. Se arregla en `Ejecutor` (frenar antes de decidir), no con más sensores |

No se tocó el `Ejecutor` (no lo pide el encargo); queda anotado.

**Falta de este paso:** el turno completo por el carril de la bahía con los cambios de carril en las zonas (lo que hace
`sim/linea.html`), y la máquina de estados (PERDIDO si un corte esperado no llega en ±30 cm). Hoy un borde sin asociar
solo se descarta.

## Paso 0 · Gazebo instalado y las tres pruebas (06-dic-2026) — cierra la tarea A

superspeed: Ubuntu 22.04, RTX 4070 Laptop (8 GB), driver 595.84. `instalar.sh` terminó bien: **Gazebo Harmonic 8.15.0**,
`gz-transport13`, OpenCV 4.10.0 (contrib, `--user`). Sin pantalla (por la sesión de Claude Code, no por ssh): un aviso
`libEGL warning: egl: failed to create dri2 screen` que no impide renderizar.

| Prueba | LEEME (30-nov, contenedor, render por software) | superspeed (06-dic) | ¿Reproduce? |
|---|---|---|---|
| `nucleo.py --prueba`, odometría + ArUco | uñas máx 0.6 cm, 0 de 24 fuera, rumbo máx 2.15° | **uñas máx 0.6 / mediana 0.1 cm, 0 de 24, rumbo 2.15°, cree vs real 2.0 cm** | sí, idéntico (es determinista) |
| `nucleo.py --prueba`, solo ArUco | máx 10.6 cm, 13 de 24 fuera | **10.6 cm, 13 de 24** | sí |
| `nucleo.py --prueba`, solo odometría | 46 cm / 26, 24 de 24, cree vs real 274 | **45.6 / 25.5, 24 de 24, 274.2** | sí |
| `nucleo.py --prueba`, a ciegas | 616 / 325, 24 de 24 | **615.9 / 324.9, 24 de 24** | sí |
| `correr.py --prueba-vision` | mediana 1.8 cm, máx 2.5 | **16 lecturas, mediana 1.6 cm, máx 2.4; rumbo mediana 0.3°** | sí (otro render, otros px) |
| `correr.py --sin-gui --modo ambos --hasta 90` | cree vs real 0.7 cm, uñas 0.1, rumbo 2.2°; un roce de 1.2 cm | **cree vs real 0.5 cm, uñas 0.3 cm (punta 0.3), rumbo 1.6°; margen mínimo −3.1 cm**; ArUco aceptados 75 lateral + 346 trasera; 115 s simulados en 114 s reales | sí, salvo el roce |

**El roce sale de 3.1 cm, no de 1.2.** Está dentro de lo que el LEEME ya dice que pasa aun con las dos llaves («roces de
hasta ~4.5 cm al salir de la zona de descarga»): es el mismo defecto conocido, no una base que no reproduce. Esta corrida
no es determinista (el ArUco sale de imágenes renderizadas y del reloj de Gazebo), así que se sigue.

Falta lo que solo puede hacer maje: abrirlo con `lanzar.sh` en el escritorio de superspeed y mirarlo.

# La cámara de las uñas de fábrica (búsqueda del 17-dic-2026)

**No se encontró el datasheet oficial.** Las páginas de los vendedores no se pudieron abrir desde la sesión (la red las
bloquea); lo de abajo sale de los resúmenes de búsqueda. Cada dato dice de dónde viene.

## Jungheinrich 50434861 · «CEMOS-Gabelzinkenkamera» (la de la marca)

- **Medidas:** ~30 × 115 × 25 mm (ancho × fondo × alto). Va dentro de la uña o pegada a ella, con un tubo protector.
- **Alimentación:** 12 V, desde el monitor.
- **Protección:** IP69.
- **Cable:** 1000 mm de conexión.
- **Óptica:** el lente va **inclinado 10° dentro de la carcasa**, para que entre en la imagen la otra uña.
- **Lo que no se encontró:** el ángulo de visión, la norma de video y el sensor.

Fuente: el vendedor ackrutat-shop.de y eBay (uno usado).

## Lo que traen las del mismo tipo (sirven de referencia, no son la 50434861)

| | Orlaco CFMC (ForkView, la que se usa en reach trucks) | Toyota, cámara para la uña |
|---|---|---|
| Ángulo de visión | **51°**, lente fijo, se ven las dos uñas | **50° horizontal** |
| Video | PAL (también NTSC) | PAL 50 Hz |
| Sensor | — | CMOS de 1/4", 640 × 480 |
| Alimentación | 12 V DC | — |
| Conector / cable | macho Orlaco de 4 pines, multicable de 1 m | — |
| Robustez | 50 G de vibración, IP68/IP69K | — |
| Monitor | RLED, 18–32 V | — |

## Qué quiere decir para nosotros

- **Las de fábrica rondan los 50°.** La sim pide al menos 47° a 1.23 m (`camara_unas_fov.py`). Una de 50° sirve, con
  poco margen. **Las de 120° no sirven**: en la sim, con 120° la uña tapa el hueco (4/20).
- **Son analógicas, PAL, a 12 V**, y el cable es coaxial más alimentación: calza con el cable que tiene maje.
  - Para la i3 hace falta una **capturadora USB de video compuesto**.
  - La imagen es 720 × 576 entrelazada, con un sensor de ~640 × 480: casi lo mismo que la C920 a 640 × 480, que es
    con lo que se validó la sim.
  - Si al moverse se ven peines, se usa un solo campo (288 líneas) o se desentrelaza.
- **El lente inclinado 10°** hay que meterlo en la sim y en la calibración. La cámara no mira derecho a lo largo de la
  uña.
- **Para identificar la del cable de maje:**
  - foto del conector de las dos puntas (¿es el de 4 pines de Orlaco?);
  - foto de cualquier etiqueta;
  - preguntar al Chino o a Miguel si algún EDR de la flota tiene la cámara puesta.

## Qué comprar (18-dic, con lo que validó superspeed en L §1)

| Qué | Pedir | Por qué |
|---|---|---|
| Señal | **analógica CVBS, PAL** (o AHD con salida CVBS seleccionable), **12 V** | la de fábrica; va por el coaxial que baja por el mástil; capturadora UVC |
| Ángulo horizontal | **~50°** (sirve de 47 a 65°) | menos de 47° no ve los dos huecos a 1.23 m; **las de reversa de 120–170° no sirven** |
| Lente | sensor **1/4" con 3.6 mm** (~53°) o **1/3" con 4–5 mm** (62–51°). Las de lente M12 cambiable dejan elegir | a 1/3", el 6 mm da 44° y no alcanza |
| Resolución | sensor ≥ 640 × 480 (≥ 600 TVL) | lo que usó la sim |
| Foco | fijo, nítido de ~0.3 a 2 m | decide a 1.23 m |
| Sin LED infrarrojo | o con la opción de apagarlo | el IR rebota en la base galvanizada |
| Carcasa | metálica, compacta, IP67 o más (la de fábrica es IP69, de 30 × 115 × 25 mm) | va pegada a la uña |

**Montaje (superspeed, L §1):** encima de la **uña izquierda**, 3 cm detrás del dorso, a **0.20–0.25 m sobre el fondo de
la uña**, con el lente girado **~10° hacia la otra uña**. El giro exacto no hace falta clavarlo: se mide con
`camara_unas.py --giro` (punto de fuga de los cantos de las uñas, ≤ 0.10° en Gazebo). Lo que sí se mide con flexómetro
es la altura.

~~**Lo más rápido para tener «la misma calidad»:** el EDR de RETHINK ya trae cámara.~~ **(18-dic: no; a RETHINK solo
con el prototipo. Se compra con la tabla de arriba.)** Una foto de su etiqueta da el modelo
exacto, y su video se puede tomar con una Y.

**Calibrar (en el banco, con la capturadora):**
1. `calibrar_camara.py --nombre unas --res 720x576`, con el tablero de 22 mm **quieto** en cada toma, porque la imagen
   es entrelazada.
2. Montada en la uña: `camara_unas.py --giro` con el pantógrafo adentro y las uñas a la vista (la mediana de varias
   tomas).
3. El IBC Schütz a 1.2, 0.6 y 0.2 m, moviéndolo con regla (fase 3 de `docs/26`). Antes, medir su base: ancho y alto de
   cada entrada, separación entre centros, piso → borde de arriba, dónde está la válvula.

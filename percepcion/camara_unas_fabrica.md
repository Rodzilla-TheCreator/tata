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

# El Aula · Pasillo 0 (30-nov-2026)

Un pasillo de **3.00 m** pintado con tiza en el piso del taller, con **ArUco a la altura de las cámaras, cada 1 m de
los dos lados**, y una **bahía** para practicar el giro. Sin racks: cartón y lo que haya. Es el Pasillo 0 de
`CLAUDE.md` («nada entra al pasillo A sin haber pasado el Pasillo 0»), en versión de taller.

Sirve para lo que falta antes de RETHINK, y nada de esto necesita racks de verdad:
- la vuelta del pasillo con odometría sola (`campo/giros_odometria/`), ahora entre dos líneas a 3.00 m;
- la detección real de los ArUco desde el equipo: hasta qué distancia y con qué ángulo se ven (`PX_MIN` y `ANG_MAX`,
  hoy supuestos), y el error de pose con el equipo en movimiento;
- la fusión de odometría y ArUco contra la tiza: lo mismo que la sim de Gazebo, pero con datos de verdad.

Lo que **no** prueba: la altura (uñas en N3, cubos tapando marcas) ni la toma del IBC. Eso queda para RETHINK.

## Archivos

| Archivo | Qué es |
|---|---|
| `plano_aula.svg` / `.png` | el plano de arriba, con cotas: para marcar la tiza |
| `mapa_aula.csv` | **la lista de marcas para llenar en el piso**: id, lado, x, y, altura, y columnas para lo medido |
| `mapa_aula.json` | el mismo mapa, en el formato de `percepcion/ekf.py` (x, y, θ de cada marca) |
| `marcas/*.pdf` | las 20 marcas, una por hoja carta, a tamaño real |
| `aula.py` | lo que genera todo esto (`--largo`, `--h`, `--bahia`, `--marcas`) |

## El plano

```
          lado IZQUIERDO (mirando hacia +x)                 bahía de giro
   0     1     2     3    40│        luz 2.35 m       │41    7     8     9    10
   ■     ■     ■     ■     ■│  (piso libre 1.30 m)    │■     ■     ■     ■     ■
 ──────────────────────────────────────────────────────────────────────────────  ← tiza
                               pasillo 3.00 m
 ──────────────────────────────────────────────────────────────────────────────  ← tiza
   ■     ■     ■     ■     ■│  luz de enfrente: libre │■     ■     ■     ■     ■
  20    21    22    23    42│  (el culo entra al girar)│43   27    28    29    30
  x=0                     x=4                    x=6.35                     x=10
```

- **Largo:** 10 m con marcas, más **3 m libres antes de x = 0 y después de x = 10** para entrar y salir: unos
  **16 m** en total.
- **Ancho:** las dos líneas a 3.00 m. En la bahía, además, **1.30 m de piso libre detrás de cada línea**: 5.6 m de ancho
  ahí.
- **IDs:** lado izquierdo = el metro (0–3, 7–10); lado derecho = 20 + el metro. Los postes de la bahía: 40 y 41 a la
  izquierda, 42 y 43 a la derecha.
- **En la boca de la bahía no va ningún soporte, de ningún lado.** Por la izquierda entran las uñas; por la derecha
  barre el culo cuando gira (en el rack real entra a la luz de la bahía de enfrente). Por eso las marcas de x = 4, 5 y 6
  se cambiaron por las de los postes, como en el rack de verdad.
- Si el lugar no da para 16 m, `python campo/aula/aula.py --largo 8` (o lo que haya) y se regenera todo.

## Armarlo

**Lo que lleva:**
- tiza, flexómetro de 5 m o más (mejor 8), cinta de enmascarar, plumón;
- un nivel de burbuja o una plomada;
- las 20 hojas impresas;
- cartón grueso o foamboard;
- 20 soportes (ver el paso 3) y dos cajas angostas para los postes de la bahía.

1. **Las líneas.**
   - Una línea recta de 16 m (cuerda tensada y tiza).
   - La segunda paralela a 3.00 m: medí en tres puntos y comprobá la escuadra con el **3-4-5** (3 m sobre la línea,
     4 m perpendicular, la diagonal tiene que dar 5 m).
   - Marcá x = 0 y cada metro, en las dos líneas, con una raya corta y el número.
   - La bahía: de x = 4.00 a x = 6.35, con un cuadro de 12 × 12 cm a cada lado (los postes).
2. **Las marcas.**
   - Imprimí al **100 %, sin «ajustar a página»**.
   - Con regla, **medí el lado negro: tiene que dar 15.0 cm**. Si da otra cosa, anotalo; ese número va en el detector.
   - Pegá la hoja entera sobre cartón rígido y **plano**. Una marca curvada da mal la pose.
   - Dejá el blanco alrededor del cuadro negro: el detector lo necesita.
3. **Los soportes.** Cualquier cosa que deje la marca:
   - con **el centro del cuadro negro a 1.00 m del piso (± 1 cm)**;
   - con **la cara justo sobre la línea de tiza, mirando hacia el centro del pasillo**;
   - **vertical** (el nivel contra el cartón).

   Opciones que funcionan:
   - un tubo PVC de ½" o un palo de escoba metido en una cubeta con arena;
   - cajas de cartón apiladas con algo de peso adentro;
   - un trípode.

   **Que sea liviano y que se caiga si el equipo lo toca.** Nada duro.
4. **Postes de la bahía:** una caja angosta en cada cuadro de 12 cm, con su marca a 1.00 m en la cara que da al pasillo.
5. **Medir y anotar.** Con todo puesto, para cada marca, llenar en `mapa_aula.csv`:
   - `x_medido`: el centro de la marca, desde la de x = 0;
   - `z_medido`: la altura del centro.

   Pintá en el piso el pie de cada soporte, para devolverlo al mismo lugar si se cae. **Si una marca se mueve, el mapa
   miente**: se vuelve a medir.

## Las cámaras y la altura de las marcas

**Regla: el centro de las marcas va a la misma altura que el centro del lente.** Este plano usa **1.00 m**, la altura del
montaje A2 en todos los cálculos (`percepcion/visibilidad.py`, la sim de Gazebo):

| Cámara | Dónde, en el equipo | Hacia dónde mira |
|---|---|---|
| **lateral** | costado izquierdo de la capota (el lado del timón), **0.75 m detrás del eje de carga**, a 1.00 m | 90° a la izquierda, hacia la cara del rack |
| **trasera diagonal** | el culo, al centro, a 1.00 m | 135°: hacia atrás y a la derecha |

- **Montaje temporal y reversible:** prensas, cinchos o cinta doble cara de espuma. Nada de taladrar el equipo prestado.
- **Si en el equipo no se pueden poner a 1.00 m** (porque la capota queda más baja, por ejemplo): medí la altura real del
  lente, corré `python campo/aula/aula.py --h <esa altura> --marcas` y subí o bajá todas las marcas a ese número.
- **Antes de traer el equipo,** probá las cámaras en El Aula caminando:
  - la C920 en un palo, con el lente a 1.00 m, por el eje del pasillo, de lado como la lateral;
  - con `python percepcion/detector_aruco.py --calib calib.npz --marca 0.15 --log aula.csv`;
  - de ahí salen `PX_MIN` (hasta qué distancia detecta) y `ANG_MAX` (hasta qué ángulo), sin el equipo.
  - Ojo: el `--log` del detector anota segundos desde que arrancó, no la hora del reloj. Para juntarlo con el log del
    teleop falta que escriba la hora (pendiente).

**Lo que ven las cámaras recorriendo El Aula** (`aula.py`, con la C920 calibrada, `PX_MIN` 20 px y `ANG_MAX` 60° supuestos):

| Marcas cada | Alguna cámara ve una marca | Hueco más largo sin ver nada | Solo la lateral |
|---|---|---|---|
| **1 m (El Aula)** | **88–97 %** del recorrido | **0.3–0.5 m** | 56–83 % |
| 2 m | 82–85 % | 0.95–1.35 m | 32–52 % |
| 2.47 m (un poste por bahía, como RETHINK) | 79–86 % | 1.05–1.40 m | 31–51 % |

(Rangos: con el equipo centrado o corrido 20 cm, en los dos sentidos. La bahía sin marcas en la boca le deja a la
lateral un hueco de ~1.6 m en ese tramo; la trasera lo cubre.)

- **Con 1 m El Aula es más fácil que RETHINK.** Para probar lo que va a haber allá, **tapá marcas** hasta dejar una cada
  ~2.5 m. Es un cartón encima; no hay que mover nada.
- La trasera diagonal mira hacia atrás: en los primeros ~2.4 m del recorrido no tiene marcas detrás. No es una falla,
  es el borde del pasillo.

## La cámara de las uñas (pendiente, no está en El Aula todavía)

Para alinear las uñas al pallet con el pantógrafo hace falta una **tercera cámara en el carro, entre las uñas, mirando
al frente**. No la tenemos, ni tenemos el rig para pasar su cable por el mástil. Sí sabemos cómo hacerlo: ya arreglamos
uno de esos cables que suben por el mástil.

Ya estaba visto en `percepcion/visibilidad_v3.py`: en la alineación final y en la toma **ninguna de las dos cámaras del
montaje A2 ve marcas**. Por eso, en la sim de Gazebo, el rumbo llega con hasta 2° de error.

Cuando exista, El Aula necesita **un pallet o un IBC de cartón en la bahía** con una marca en su cara, a la altura del
agarre. Queda anotado; no se arma ahora.

## Seguridad, cuando entre el equipo

Lo mismo que en `campo/giros_odometria/LEEME.md`:
- maje en el pedal real; **nadie a menos de 2.5 m**;
- marcha lenta, vacío, uñas abajo;
- los soportes y los postes, de cartón: si el equipo roza algo, se cae el cartón y no pasa nada más;
- cada roce se anota (dónde y con qué parte del equipo): es dato.

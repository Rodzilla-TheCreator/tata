# El Aula · Pasillo 0 (30-nov-2026)

Un pasillo de **3.00 m** pintado con tiza en el piso del taller, con **ArUco a la altura de las cámaras, uno en cada
poste (cada 2.47 m, como en RETHINK), de los dos lados**, y una **bahía** para practicar el giro. Sin racks: cartón y lo que haya. Es el Pasillo 0 de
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
| `marcas/*.pdf` | las 8 marcas, una por hoja carta, a tamaño real |
| `aula.py` | lo que genera todo esto (`--largo`, `--punta`, `--h`, `--bahia`, `--marcas`) |

## El plano

```
          lado IZQUIERDO (mirando hacia +x)
        0              1    bahía de giro    2              3            ← ID (0–3 ya impresas)
        ▪              ▪│ luz 2.35, piso    │▪              ▪            ← poste 12 cm + marca
                        │ libre 1.30 m      │
 ├1.30┤──────────────────────────────────────────────────────┤1.30┤   ← tiza
                            pasillo 3.00 m
 ─────────────────────────────────────────────────────────────────    ← tiza
                        │ luz de enfrente:  │
        ▪              ▪│ libre (el culo)   │▪              ▪
       20             21                   22             23
       x=0           2.47                 4.94           7.41
 └──────────────────────────── 10.0 m ─────────────────────────────┘
```

- **10 m de largo:** postes cada **2.47 m** (2.35 de luz de bahía + 12 cm de poste, lo de RETHINK,
  `analisis/bahias.py`), 4 por lado de x = 0 a 7.41, y **1.30 m de piso antes del primero y después del último**.
- **Una marca en la cara de cada poste**, la que da al pasillo. Entre postes no va nada: por ahí entran las uñas.
- **Tres bahías. La de giro es la del medio** (entre los postes 1 y 2, x = 2.53–4.88), con una bahía de recorrido a cada
  lado: el equipo llega a la bahía desde un tramo, gira, y sale por el otro, como en RETHINK.
- **Ancho:** las dos líneas a 3.00 m. En la bahía de giro, además, **1.30 m de piso libre detrás de cada línea**: 5.6 m
  de ancho ahí. Por la izquierda entran las uñas; por la derecha el culo, que al girar entra a la luz de enfrente.
- **El equipo (2.91 m) arranca y termina adentro del pasillo**: con 1.30 m en las puntas no sale. Dejarlo encarado desde
  el principio.
- **IDs:** lado izquierdo = número de poste, **0–3 (ya impresas)**; lado derecho = 20 + número de poste, **20–23**.
- Otro largo: `python campo/aula/aula.py --largo 4.94 --punta 1.03 --marcas` (7 m, 3 por lado) y se regenera todo.

| Decía (30-nov, primera versión) | Es | Por qué |
|---|---|---|
| una marca cada 1 m, 20 marcas, bahía con marcas en sus postes (IDs 40–43) | **una en cada poste, cada 2.47 m: 10 marcas** | el «1 m» fue un número por decir (maje); lo que hay que probar es lo de RETHINK |
| 16 m: 4 bahías (x = 0–9.88) + 3 m libres en cada punta para entrar y salir | **10 m: 3 bahías (x = 0–7.41) + 1.30 m en cada punta; la de giro en el medio. 8 marcas** | el espacio del taller (maje). Se pierde poder sacar el equipo del pasillo; la cobertura casi no cambia (68 % contra 66–79 %, el mismo hueco de 1.2 m) |

## Armarlo

**Lo que lleva:**
- tiza, flexómetro de 5 m o más (mejor 8), cinta de enmascarar, plumón;
- un nivel de burbuja o una plomada;
- las 8 hojas impresas (las 0–3 ya están; faltan la 20–23);
- cartón grueso o foamboard;
- 8 soportes, que hacen de postes (ver el paso 3).

1. **Las líneas.**
   - Una línea recta de 10 m (cuerda tensada y tiza).
   - La segunda paralela a 3.00 m: medí en tres puntos y comprobá la escuadra con el **3-4-5** (3 m sobre la línea,
     4 m perpendicular, la diagonal tiene que dar 5 m).
   - Marcá x = 0 a 1.30 m de una punta. Los postes, en las dos líneas: un cuadro de 12 × 12 cm centrado en x = 0,
     2.47, 4.94 y 7.41 m, pegado a la línea por fuera del pasillo, con su número.
   - La bahía de giro es la del medio (entre los postes 1 y 2): detrás de las dos líneas, ese tramo queda libre.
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
4. **Los postes:** el soporte de cada marca va en su cuadro de 12 cm. Si querés que se vea como un poste, una caja
   angosta de 12 cm de frente; la marca, en la cara que da al pasillo.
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

| Marcas | Alguna cámara ve una marca | Hueco más largo sin ver nada | Solo la lateral |
|---|---|---|---|
| **en cada poste, cada 2.47 m (El Aula y RETHINK)** | **58–68 %** del recorrido | **1.20–1.60 m** | 26–42 % |
| en uno de cada dos postes, cada 4.94 m (lo que usa la sim de Gazebo) | ~55 % | ~1.6 m | ~15 % |

(Rangos: con el equipo centrado o corrido 20 cm, en los dos sentidos; el eje de carga de x = 0 a 7.41. Con la
**segunda cámara real** (la trasera, «GENERAL WEBCAM», FOV 42.6°, calibrada el 30-nov); antes se suponía que las dos
eran C920 (54.3°) y daba 64–72 % con hueco de 1.35 m. Intercambiarlas (la 1080p de lateral, la C920 en la trasera
diagonal) da 60–70 % y 1.50 m: casi lo mismo.)

- **La lateral sola ve una marca menos de la mitad del tiempo**: a ~1 m de la cara, su campo cubre ~1 m del rack y los
  postes están cada 2.47. La trasera diagonal, que mira lejos, es la que cubre los huecos. **Por eso van las dos.**
- Entre marca y marca manda la odometría: lo que mide `campo/giros_odometria/` dice cuánto se corre en 1.4 m sin ver.
- Para probar la densidad de la sim (cada dos postes), **tapá** las marcas 1, 3, 21 y 23 con un cartón.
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

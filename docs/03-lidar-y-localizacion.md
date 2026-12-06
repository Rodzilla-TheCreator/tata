# Localización: ArUco, cámaras y el papel del LiDAR

> **Cómo leer este archivo.** Arriba está lo que se decidió y por qué. Abajo, bajo
> «El camino que nos trajo acá», queda intacto lo que creíamos antes y qué lo tumbó.
> No se borra: si más adelante aparece un error, queremos poder volver al punto donde
> se tomó el desvío, y o retomarlo con correcciones o cambiarlo por otro.

---

# Opción evaluada — 05-dic-2026 · línea en el piso + odometría (`analisis/linea_odometria.py`)

**No es una decisión: es una opción medida.** Nunca se había evaluado (no hay rastro de que se descartara). maje la
planteó antes de las pruebas de giros con solo odometría en el MT 122.

**La idea:** una línea en el piso (cinta magnética u óptica) da lo **lateral y el rumbo** en el traslado; la odometría
hace el giro a la bahía con la receta. Monte Carlo de la entrada a la bahía (la vuelta de la G11), error de la **punta de
las uñas**:

| Caso | De lado p50 / p95 | Rumbo p95 | Dentro de ±4.5 cm | Dentro del desplazador (±12) |
|---|---|---|---|---|
| **A · línea + una marca por bahía, giro calibrado** | **2.0 / 5.7 cm** | 1.9° | **88 %** | 100 % |
| B · línea **sin** marca (lo longitudinal por odometría, 10 m) | 6.9 / 19.7 | 1.9° | 33 % | 75 % |
| C · línea + marca, giro **sin** calibrar (escala ±3 %, `e` ±5 cm) | 4.7 / 14.4 | 5.3° | 49 % | 90 % |
| D · odometría sola, 10 m + giro, calibrado | 6.2 / 18.7 | 3.9° | 39 % | 81 % |
| E · control: A sin error de planta | 0.8 / 2.4 | 0.6° | 100 % | 100 % |

**Lo que dice:**

- **La línea sola casi no gana (B ≈ D).** Después del giro de 90°, el error **a lo largo del pasillo** se vuelve error
  **de lado en la bahía**, y eso la línea no lo ve. Hace falta **una marca por bahía** (un imán, una cruz de cinta, un
  RFID, o el ArUco del poste). Con marca, A.
- **Lo que queda en A es el giro:** escala +1 % → 1.6 cm de lado y 0.9° de rumbo; `e` +2 cm → 2 cm de lado y de fondo.
  Es exactamente lo que miden las pruebas de giros (G8, G9, G11). **Sin calibrar el giro (C), la línea no alcanza.**
- **El rumbo (p95 ~2°) no lo corrige el desplazador:** a 1.2 m de uña son ~4 cm de torcido. El ajuste final sigue
  pidiendo ver el hueco (la cámara de las uñas).
- **Dónde va la línea:** la receta arranca con el medio del eje a **~35 cm del centro del pasillo, del lado de la
  bahía**. O una línea por lado, o un cambio de carril por odometría antes de cada bahía.
- **Contras de campo:** cinta en un pasillo con tráfico se gasta; la canaleta de drenaje la corta; RETHINK tiene que
  aceptar que se pegue algo en su piso; el sensor va bajo el equipo y sigue la línea con la motriz corrida (0.325).

**06-dic, la simulación del pasillo (`sim/linea.html`):** dos líneas a ±35 cm del centro. Cada giro a una bahía cruza
**las dos** líneas (la motriz barre un arco de ~1.7 m): cortando la cinta donde pasan las ruedas, quedan 68 cortes de
~50 cm y **se pierde el 45–49 % de cada línea** (28 % si se corta solo bajo la motriz al girar en el lugar). Seguirla
igual se puede (los huecos se cruzan con el rumbo de la odometría), y los cortes son marcas cada ~1 m. Márgenes: giro
8 cm, cambio de carril 16.5 cm.

**Lectura:** línea + marca por bahía + odometría calibrada en giro es una alternativa real al ArUco **en el traslado**
(88 % contra 39 % de la odometría sola), barata y probada en AGV. No reemplaza la cámara de las uñas para la entrada.
Las pruebas de giros deciden entre A y C.

# Lo vigente — 29-oct-2026 · la secuencia: odometría + EKF/ArUco ahora, LiDAR tras la formalización

> **Esto NO revierte el 19-oct.** El LiDAR/SLAM **sigue en alcance**, con todo lo de abajo intacto.
> Lo que se fija acá es el **orden**: qué va primero y qué va después, no qué se queda y qué se cae.

## La decisión

**El siguiente paso de localización es odometría fusionada con ArUco por un filtro de Kalman
(EKF). Solo cámaras + el bus del equipo — sin LiDAR.** El **LiDAR/SLAM no se descarta: se
secuencia después de la formalización** del proyecto (presupuesto y aprobación formal). Es el
paso que sigue, no un requisito de arranque.

Por qué este orden:

- **Lo de ahora es autofinanciado** (el NRE y el cómputo los pone maje; ver `docs/05` y el deck
  de Omar). El nivel de arranque corre con **cámaras + Jetson 8 GB**, que es justo lo que pide
  odometría + EKF/ArUco. No hace falta la Jetson de 16 GB ni el L2 todavía.
- **El LiDAR/SLAM agrega capacidad real** (mapa en vivo, detección de bultos, degradación
  elegante) **pero también costo y tiempo** (cómputo de 16 GB, el Unitree L2, integración de
  SLAM). Eso pertenece a **después de formalizar**, cuando haya presupuesto que no salga del
  bolsillo de maje.

## La forma técnica del siguiente paso — EKF odometría + ArUco

- **Predicción (alta tasa):** odometría por dead-reckoning del propio bus —**velocidad de tracción
  (nodo 8)** y **ángulo de dirección (nodo 4)**, modelo de bicicleta. Los sensores ya están
  adentro; se leen, no se montan (`CLAUDE.md`, sensores del bus).
- **Corrección (cuando hay marca):** pose absoluta de los **ArUco** en las cabeceras de fila,
  leídos por las cámaras. Mata la deriva de la odometría y resuelve la ambigüedad entre pasillos.
- **Oclusión de ArUco** (se tapa, se despega, motion blur): el filtro **navega con la odometría**
  hasta la próxima marca. Degradación elegante **sin** LiDAR — que es justo el trabajo #2 que
  abajo se le daba al LiDAR, cubierto por el EKF en el nivel de arranque.
- Esto hace concreto el **«marcadores primero, LiDAR de apoyo»** que ya estaba escrito abajo: el
  EKF/ArUco es el primero; el LiDAR entra después a sumar mapa en vivo y detección de bultos.

## Qué cambia en la práctica

- El `detector_aruco.py` (laptop, sin Jetson) y la captura de odometría del bus son las dos
  herramientas a construir ya — las dos corren bloqueado, sin equipo funcional dedicado.
- La pregunta de degeneración del LiDAR (`analisis/analisis_degeneracion.py`) **espera** a la
  etapa post-formalización; no bloquea el siguiente paso.
- No cambia la compra del 19-oct como **plan**: cuando se formalice, L2 + Orin NX 16 GB siguen
  siendo la elección (ver `docs/05`). Solo se corre en el tiempo.

---

# Lo vigente — 19-oct-2026 · el LiDAR vuelve a navegar: SLAM y mapeo en vivo

> **Esto revierte la decisión del 27-ago** («el LiDAR no navega»), que queda abajo, intacta,
> como parte del camino. No se borra, y no todo lo de aquel día se cae —lo de las dos cámaras
> con ArUco sigue en pie. Lo que cambia es que **el LiDAR deja de ser solo detector de bultos**.

## La decisión

**El LiDAR 3D vuelve al alcance como sensor de navegación: SLAM / mapeo en tiempo real.**
No reemplaza necesariamente a las cámaras con ArUco —por ahora **suma**, no resta. Qué pesa
más en el filtro de pose, o si una capa respalda a la otra, queda abierto (abajo).

Tres hechos de maje que lo mueven:

- **El ambiente es cerrado, y se va a cerrar más** —la meta es que no entren humanos al pasillo
  de operación. Eso cambia el cálculo de seguridad y abarata depender de un mapa en vivo.
- **El LiDAR va montado sobre la jaula de seguridad del techo del EDR**, no al nivel del chasis.
- **SLAM ya se hizo en Botoni sobre una Jetson de 2 GB, y no fue fácil.** La experiencia manda:
  8 GB «podría no alcanzar», así que el cómputo sube a **16 GB**.

## Qué lo cambió — decía / es / qué lo tumbó

| Decía (27-ago) | Es (19-oct) | Qué lo tumbó |
|---|---|---|
| El LiDAR no navega; solo ve lo que no debería estar | **El LiDAR hace SLAM / mapeo en vivo**, además de ver bultos | Decisión de maje: sí se va a hacer SLAM, con el LiDAR para mapeo en tiempo real |
| El almacén no cambia de forma, no hay nada que mapear | El pasillo **sí cambia** día a día (bultos, tambores, la rejilla, IBC fuera de línea), y un mapa en vivo lo absorbe mejor que un mapa fijo + detección de bultos | El mismo argumento de `IMG_0208/0209/0212` que ya estaba escrito, leído al revés |
| Comprar un LiDAR **2D**, ~10 m, sin intensidad | Comprar un **3D**: Unitree L2, 360°×96° | El 3D vuelve a hacer falta porque el LiDAR vuelve a localizar |
| «LiDAR montado tan alto que solo ve por encima de la estructura» = caso singular, a evitar | **Va montado alto a propósito** (techo de la jaula) | El 96° vertical del L2 mitiga el riesgo: ve hacia abajo lo suficiente para no quedarse sin caras perpendiculares. **Pero el riesgo no desaparece** (abajo) |

## La compra — decidida 19-oct

| Pieza | Elegido | ~USD | Por qué |
|---|---|---|---|
| **LiDAR 3D** | **Unitree L2** · 360°×96° | **$419** oficial (~$478 con aranceles) | El 96° vertical le gana al 59° del Mid-360 para montaje en el techo: desde arriba, 59° dejan un cono ciego grande hacia el piso del pasillo y la base de los racks —justo lo que hay que ver de cerca. Rango 30 m @90%, 15 m @10%; punto ciego 0.05 m; 2 cm; 230 g |
| **Cómputo** | **Jetson Orin NX 16 GB** | **~$999** módulo (subió de $599 en 2026); dev kit armado ~$1,480 | 16 GB por la lección de Botoni (SLAM en 2 GB fue durísimo; 8 GB podría no alcanzar). Orin y no Raspberry: CUDA + Isaac ROS, el ecosistema de SLAM con GPU |
| **Fuente** | DC-DC 39–55 V → 19 V | ~$40 | El equipo **no es de 24 V**: el pin 8 del multipiloto dio 38–48 V (ver `herramientas/componentes/LEEME.md`). Todo lo que se monte aguanta tensión de batería |

### El presupuesto no cuadra en $1,500 — y hay que decirlo

El presupuesto de **$1,500** se fijó **antes** de que NVIDIA subiera el Orin NX 16 GB de $599 a
~$999 (julio 2026). Con el precio nuevo:

```
Unitree L2                        ~$450   (oficial $419, algo más con aranceles)
Orin NX 16 GB armado (módulo +    ~$1,250 (módulo $999 + carrier + SSD + fuente)
  carrier + SSD)
DC-DC 39–55 V                     ~$40
                                  ───────
subtotal antes de importar        ~$1,740   ← ya pasa los $1,500
```

Y falta la importación a Honduras encima. **Realista: ~$1,900–2,000 puesto en el taller.**
Dos salidas, y es decisión de maje:

1. **Subir el presupuesto a ~$2,000.** Es lo que maje ya anticipó que Omar aprobaría sin
   pensarlo para la etapa de autonomía.
2. **Bajar a Jetson Orin Nano Super 8 GB** (~$249–399 el dev kit): L2 + Nano + fuente entra
   bajo $1,000 con holgura, pero maje ya juzgó 8 GB marginal para SLAM. Queda como plan B si el
   presupuesto no se mueve.

**Lo decidido sigue siendo L2 + Orin NX 16 GB.** Lo que se corrige es el número: no son $1,500,
son ~$2,000.

## La tensión que esto reactiva: la degeneración vuelve a la mesa

Mientras el LiDAR no localizaba, `analisis/analisis_degeneracion.py` estaba archivado. **Si el
LiDAR vuelve a navegar, su pregunta vuelve a ser real:** un pasillo largo y uniforme degenera el
emparejado de escaneos —la matriz de información se vuelve singular a lo largo del eje. Y el
montaje en el techo de la jaula es exactamente el caso que el propio análisis marcó como peligroso
(«LiDAR montado tan alto que solo ve por encima de la estructura»).

El 96° vertical del L2 es la razón técnica por la que el montaje alto no mata el SLAM: desde el
techo, 96° todavía alcanzan las caras de los racks y el piso, que son las features perpendiculares
que restringen el eje longitudinal. **Pero es hipótesis, no medición.** Hay que correr
`analisis_degeneracion.py` otra vez con la altura real de montaje y el FOV del L2 antes de darlo
por bueno. Sale del archivo.

## Lo que queda abierto con la reversión

- **¿SLAM reemplaza o complementa el ArUco?** Sin decidir. Lo prudente: ArUco sigue siendo la
  referencia absoluta sin deriva, SLAM da el mapa en vivo y la robustez cuando el ArUco se ocluye.
- **La altura exacta de montaje en la jaula**, que además fija el resultado de la degeneración.
- **Cómo se sella el pasillo a humanos.** Es lo que cambia el cálculo de seguridad; es diseño de
  la celda, no del sensor, y toca a `docs/04`.
- ~~Correr `analisis_degeneracion.py` con L2 + altura de jaula.~~ **Corrido en planta el 06-dic con el pasillo B de
  RETHINK** (`analisis/degeneracion_l2_rethink.py`; el viejo era la Nave Este de 5.54 m): **no degenera.** σ a lo largo
  del pasillo de **1–3 mm** en un solo escaneo, con alcance de 15 o 30 m, bahías llenas, vacías o mezcladas, y aun sin
  ver los costados de las jaulas (malla). Lo que lo sostiene: **los postes cada 2.47 m**, cuyo perfil de costado (8 cm)
  da caras perpendiculares al pasillo de los dos lados. **Es una cota inferior** (modelo ideal; en la realidad, 1–3
  cm es lo esperable) y **no ve el alias**: los postes se repiten cada 2.47 m, así que la odometría tiene que llegar con
  < ~1.2 m de error para no confundir una bahía con la de al lado (sobra). Falta la altura real de montaje en 3D.
  **Lo que cambia:** el L2 en el techo ve 360°, también **durante el giro y la alineación**, donde las cámaras A2 no
  ven marcas casi nunca (`visibilidad_v3.py`). Técnicamente, el L2 contra un mapa de postes podría **reemplazar al
  ArUco** en traslado y giro, sin obra. La cámara de las uñas sigue para el hueco del IBC. El orden de `29-oct`
  (después de formalizar, por los ~$2,000) no cambia.

---

# Lo que estuvo vigente del 27-ago al 19-oct — el LiDAR como detector, no navegador

> **Superado el 19-oct-2026** por la sección de arriba: el LiDAR vuelve a navegar. Lo de las
> **dos cámaras con ArUco sigue vigente**; lo que ya no manda es «el LiDAR no localiza» y la
> recomendación de comprar un 2D. Se conserva íntegro.

*Decidido el 27-ago-2026.*

## La decisión

**El LiDAR no navega. Localizan las cámaras con ArUco más la odometría.**

Al LiDAR le queda un solo trabajo: **ver lo que no debería estar ahí**. No es redundancia ni
respaldo — es el único sensor que hace ese trabajo, porque el mapa acierta con los racks y se
equivoca todos los días con lo que hay en el pasillo.

## Por qué el LiDAR no navega acá

El almacén **no cambia de forma**. Los racks están anclados, las posiciones son fijas, el
layout se levanta una vez. No hay nada que mapear en operación: así trabajan los AGV
industriales de verdad, siguiendo un mapa conocido, sin SLAM en vivo.

Botoni ya demostró que localizar con ArUco y odometría funciona, y nunca chocaron. El código
está en `puzzlebot_ros/poseKalman` y `nav_pkg/nav_node_pb.py`, y verificado línea por línea:
el scan **nunca entra al filtro**. Ver «Lo que hicimos en Botoni», abajo.

### Qué pasa con el análisis de degeneración

`analisis/analisis_degeneracion.py` respondía «si el LiDAR localizara, ¿qué haría falta?».
Si el LiDAR no localiza, **la pregunta deja de hacerse**. El script se archiva, no se borra.

No es que estuviera mal: es que su pregunta salió del alcance. Y de paso queda anotado que
su tabla nunca reprodujo lo que estaba escrito acá — metía paredes a 4.5 m de cada extremo
incluso en el caso «abierto», y la restricción longitudinal la da **la pared del fondo, no
los montantes**.

Lo mismo aplica a la firma de ocupación de `analisis/firma_ocupacion.py`: resolvía el
reconocimiento de lugar entre pasillos idénticos. Con un ArUco de identidad en cada cabecera,
ese problema no existe. Queda como carta guardada si algún día la identidad visual falla.

## Dos cámaras USB, y por qué

**En cada ángulo del arco hay al menos una cámara con un ArUco a la vista.**

Con el equipo avanzando por el pasillo, la frontal ve la cabecera y la lateral ve la cara del
rack. Cuando gira 90° para encarar la bahía, **intercambian papeles**: la frontal pasa a ver
la bahía y la lateral queda mirando a lo largo del pasillo. El giro de salida es simétrico.

Con una sola cámara se pierde la referencia exactamente cuando más se necesita — en el giro —
y hay que confiar en odometría ciega justo en el momento de peor deriva.

**Esto importa más acá que en Botoni.** El PuzzleBot es diferencial, con encoders calibrados
sobre piso liso. El EDR tiene rueda motriz orientable, ruedas de carga que arrastran en el
arco, piso manchado de aceite, la rejilla de drenaje que cruza la boca del pasillo
(`fotos/IMG_0208`) y 1.58 t que cambian la deformación de la llanta según vaya cargado. Entre
ArUco y ArUco se deriva más. Verlos casi continuamente deja de ser lujo.

### Regla: no fusionar imágenes para sacar pose

El *image merging* deforma la geometría en las costuras, y la pose del ArUco sale
precisamente de la geometría de sus cuatro esquinas. Una costura mete error de milímetros a
centímetros justo donde se necesitan milímetros.

- **Cada cámara calibrada por separado.** Se detecta en cada imagen cruda.
- **Se fusionan las poses, no los píxeles.** Cada detección es una estimación; el filtro las
  combina.
- El panorama sirve, pero para la pantalla del operador y para la consola. Vista para humanos
  por un lado, matemática por el otro.

### Especificación de cámara

Lo que manda a 1.5 m/s es el **desenfoque de movimiento**, no los megapíxeles. Obturador
global le gana a más resolución. Y ojo con el ancho de banda si las dos cuelgan del mismo
controlador USB: MJPEG o buses separados.

La tercera cámara —la de uña, que viene de fábrica— es la del ajuste final en la bahía. Antes
de contar con ella hay que saber **qué señal se le puede sacar**; ver `docs/11`.

> **Resuelto 23-oct-2026 (maje reparó el cable de la cámara de otro EDR):** el cable es
> **coaxial, end-to-end, sin componentes** (ni resistencias ni activos en el medio). El conector
> es combo-D con **un contacto coaxial central + 2 pines poblados** (de 4 alrededor): el coax
> lleva el **video analógico compuesto** (NTSC/PAL) y los 2 pines son **alimentación + tierra**
> de la cámara (fusible `6F9`). No va por CAN (el bus a 250 kbaud no lleva video).
>
> **Consecuencia —la cámara de fábrica es trivial de usar:** un **T-tap pasivo en el coax**
> (splitter de video 75 Ω o tap de alta impedancia, para no degradarle la imagen al display) →
> una **capturadora USB de video compuesto** (~$10–20) → stream estándar al cómputo, listo para
> ArUco. El feed de fábrica al display sigue intacto en paralelo. **No hace falta montar cámara
> propia en la uña.** Confirmar en campo que la capturadora engancha (verifica que es compuesto).

## Lo que hicimos en Botoni, verificado en el código

Repo: `github.com/MDLTE/Autonomous-Warehouse-Forklift`. Lo que arranca
`botoni_main/launch/botoni_main.launch.py`:

`poseKalman` (EKF) · `aruco_detector` · `qr_detector` · `qr_alignment_node` · `door_align` ·
`nav_node_pb.py` · `voice_node.py` · la UI · y el `botoni_fsm` como maestro.

| Hallazgo | Detalle |
|---|---|
| No arranca simulador | Ni Gazebo ni Isaac Sim. Es el launch del robot real |
| `slam_pkg` **no se usa** | Está en el repo con `MCL.py`, `slam_node.py`, mapas — el launch no lo llama. Fue exploración que no llegó al stack |
| El LiDAR no localiza | `scan_cb` solo guarda ángulos y rangos; el scan jamás entra al filtro |
| El LiDAR hace dos cosas | `_obstacle_in_arc(arc, dist)` para proximidad, y alimenta la DWA para evasión local |
| El A\* planifica sobre grid precargado | Mapa estático, con `corridor_painter.py` y `search_waypoints.json` — pasillos y waypoints a mano |
| Nadie usa `intensities` | Cero. Pura geometría |
| Wart de portabilidad | `nav_node_pb.py` y `voice_node.py` se lanzan por ruta absoluta a `/home/marcelo/ros2_ws/` |

### La solución de Marcelo para la alineación

Su cabecera lo dice textual: integra los encoders **localmente** y *no usa `/odom` global, que
frente al estante no se ubica*. O sea que **separó** la alineación de la localización global a
propósito.

1. Mide la pose del QR **desde lejos**, donde todavía se ve bien
2. Calcula un punto **G** sobre la normal a la cara del pallet, a 0.50 m de standoff
3. Maniobra hasta G con giro-avance-giro **a ciegas**, sobre odometría local de encoders
4. Ajuste visual final a 0.27 m, y 0.22 m de empuje ciego para meter las horquillas

Lo elegante no es que el QR entre al mapa. Es que **el QR se convierte en un objetivo
geométrico una sola vez**, y de ahí en adelante ya no hace falta verlo.

### Lo que de esto NO transfiere

Ese esquema descansa en que la odometría ciega aguante medio metro. En el EDR no aguanta igual,
por las razones de arriba.

**Y no hace falta que aguante.** El EDR no se alinea manejando: tiene **desplazador de ±12 cm**
y pantógrafo. La secuencia de `docs/02` ya lo dice — parar el chasis donde diga la marca,
anular el error lateral con el desplazador sin mover el chasis, subir, extender, bajar.

Botoni resolvió con maniobra lo que TaTa resuelve con actuadores. Es el ejemplo más limpio de
la regla del `CLAUDE.md`: **Botoni es mapa, no repuesto.**

## El LiDAR de navegación: qué comprar

Un LiDAR 2D ve **una sola rebanada horizontal**, a la altura donde se monte. Eso no es un
detalle de calidad: es lo que lo define.

A la altura del chasis, esa rebanada corta exactamente lo que puede golpear: la fila de IBC del
nivel de piso, **piernas de personas**, tarimas, los tambores estacionados en el pasillo
(`fotos/IMG_0212`), los IBC que sobresalen de la línea amarilla (`fotos/IMG_0209`).

Lo que **no** ve: nada por encima de ese plano. Una uña afuera a 2 m, un IBC mal puesto colgando
en el nivel 4, el mástil de otro equipo.

| Requisito | Valor | Por qué |
|---|---|---|
| Dimensión | **2D** | Las personas están en el piso, no montadas en el rack |
| Alcance | ~10 m | Es detección de bulto en un pasillo de 3 m, no localización |
| Intensidad | **no hace falta** | Sin retrorreflectivos, no hay nada que discriminar por reflectividad |
| Altura de montaje | por definir en campo | La única decisión de verdad, y se mide, no se calcula |

Cae la recomendación anterior del Livox Mid-360 de $749: era un 3D para un trabajo de
localización que ya no existe.

### Inspección en altura: no es este sensor

«Ver si un cubo quedó mal puesto» es **inspección, no navegación**, y no justifica un 3D:

- **El carro se mueve.** Un 2D montado en el carro barre verticalmente solo con el movimiento
  del mástil: nube 3D gratis.
- **La cámara de uña ya sube hasta la bahía.** La inspección sale como subproducto del ciclo.

Anotado como posible más adelante. **No es requisito de Piloto** — es de las metas que crecen
solas hasta comerse el proyecto.

## Lo que devolvería el LiDAR a la navegación

Que la oclusión de ArUco resulte frecuente: un IBC guardado chueco tapando uno, un equipo
parado enfrente. **Se mide, no se discute** — contar cuántas veces por ciclo se pierden ambas
cámaras. Si es raro, quedan las cámaras. Si es constante, vuelven los retrorreflectivos.

Un retrorreflectivo es cinta o cilindro que el LiDAR aísla **por intensidad**, sin identidad:
solo dice «punto brillante, este ángulo, esta distancia». No es un ArUco ni lo reemplaza; es
otro canal de sensado. Y se tapa igual de fácil, así que no resuelve la oclusión — resuelve la
deriva longitudinal en pasillos largos, que es otro problema.

## Lo que sigue abierto

- **La altura de montaje del LiDAR.** Se mide en campo.
- **Cuántos ArUco, a qué separación y a qué altura.** Botoni fijó los suyos mirando la cámara
  en muchos ángulos hasta decidir. Acá toca repetir ese ejercicio con la geometría del EDR.
- ~~**Qué señal sale de la cámara de uña de fábrica.**~~ **Resuelto 23-oct:** video analógico
  compuesto por coaxial, se toma con T-tap + capturadora USB (ver arriba, sección de cámara).
- **Si hay zona clasificada** en el área de mixers. Cambia sensor, precio y proveedor por
  completo. Es pregunta para el cliente.


---

# El camino que nos trajo acá

*El documento tal como estaba antes del 27-ago-2026. **No manda.** Se conserva para poder
rastrear de dónde salió cada suposición.*

## Qué cambió, y qué lo tumbó

| Decía | Es | Qué lo tumbó |
|---|---|---|
| El LiDAR localiza; los marcadores asisten | **El LiDAR no localiza.** Localizan dos cámaras con ArUco más la odometría | El almacén no cambia de forma, y Botoni ya demostró que ArUco + odometría funciona sin chocar |
| «Marcadores», «AprilTag en papel laminado» | **ArUco**, y así se dice siempre | Es el término del proyecto y viene de Botoni, donde el equipo definió cuáles y dónde iban |
| Lo que salva al SLAM son los montantes, cada 1.20 m | **La restricción longitudinal la da la pared del fondo**, no los montantes | `analisis_degeneracion.py` mete paredes a 4.5 m incluso en el caso «abierto», y por eso **nunca reprodujo la tabla de abajo** |
| Un blanco retrorreflectivo por cabecera vale más que marcadores repartidos | Sale del alcance junto con la localización por LiDAR | Es otro canal de sensado, no un sustituto del ArUco, y se tapa igual de fácil |
| La firma de ocupación resuelve los pasillos idénticos | Ese problema **no existe** si cada cabecera tiene un ArUco con identidad | Queda como carta guardada, no como mecanismo primario |
| ±4.5 cm de holgura en la bahía | El IBC presenta 1.00 m al pasillo, y la bahía de 2.35 m lleva dos con 35 cm sobrantes | Medición de campo del 24-ago-2026 |
| Comprar un Livox Mid-360 de $749 | **2D, ~10 m, sin intensidad** | El 3D servía para localizar, y ya no se localiza con LiDAR |
| «Lo que hay que probar en Isaac» | Gazebo por defecto; Isaac tiene que justificarse | Donde Isaac gana es la física de retorno contra la jaula del IBC, y esa pregunta desaparece si el LiDAR no localiza |

## El documento anterior, íntegro

### El punto de partida equivocado

La hipótesis inicial fue que un pasillo largo y uniforme degeneraría el emparejado de escaneos:
el SLAM se desliza a lo largo del eje del pasillo porque no hay geometría que lo restrinja.

**El cálculo lo desmintió.** Está en `analisis/analisis_degeneracion.py`.

| Caso | σ a lo largo | σ a lo ancho | Relación |
|---|---|---|---|
| Rack típico, relieve 8 cm | 0.20 cm | 0.07 cm | 2.7× |
| Rack casi liso, relieve 2 cm | 0.41 cm | 0.07 cm | 5.9× |
| Paredes perfectamente lisas | **singular** | 0.07 cm | ∞ |

**Lo que salva al SLAM son los montantes del rack**: cada 1.20 m hay una cara perpendicular al
pasillo. Con 17 bahías por lado hay restricción longitudinal de sobra. El eje del pasillo queda
**mal condicionado (2.7×), no indeterminado**.

La singularidad sólo aparece con paredes realmente lisas: bahía vacía sin carga que dé relieve,
carga emplayada tapando montantes, o LiDAR montado tan alto que sólo ve por encima de la estructura.

### El riesgo real es otro

**Los 10 pasillos son geométricamente idénticos entre sí.** Eso es reconocimiento de lugar, no
degeneración geométrica, y es el problema mayor.

### La salida: la ocupación como firma

Cálculo en `analisis/firma_ocupacion.py`.

Los pasillos son idénticos, pero el **patrón de bahías llenas y vacías no lo es** — y el WMS ya
sabe cuál es. No hay que aprenderlo, hay que consultarlo.

Con ocupación del 82.2%, cada bahía carga **0.68 bits**. Distinguir 10 pasillos pide 3.32 bits.
Un pasillo de un nivel, ambos lados, son 34 bahías = **23 bits**. Sobra por factor siete.

| Bahías vistas | WMS al día | 10% viejo | 20% viejo |
|---|---|---|---|
| 8 | 56% | 39% | 26% |
| 17 | 90% | 72% | 49% |
| 34 | **99.6%** | 94% | 76% |

### El discriminador

| Situación | Coincidencia esperada |
|---|---|
| Pasillo equivocado | 70.7% (azar entre dos patrones al 82%) |
| Correcto, WMS 5% viejo | 90.5% |
| Correcto, WMS 10% viejo | 86.0% |

Con 34 bahías la desviación es ~7.8%: **el umbral cae cerca del 78%**. Por debajo estás en otro
pasillo; por encima estás bien y lo que falla es el inventario.

**El mismo dato que localiza audita el inventario.** Una bahía que no coincide es error de
inventario; el patrón entero que no coincide es error de localización.

### El rol que le queda al LiDAR

En un ambiente controlado donde se pueden poner los marcadores que uno quiera, **el LiDAR deja de
ser el que sabe dónde estás**. Eso lo resuelve un AprilTag en papel laminado en la cabecera de
cada fila: posición absoluta, sin deriva, sin ambigüedad entre pasillos, por centavos.

Al LiDAR le quedan dos trabajos, y los dos son más chicos:

1. **Ver lo que no debería estar ahí** — una persona, un cubo caído, un patín cruzado, un montante
   golpeado que ya no está donde el mapa dice. Ningún marcador hace eso.
2. **Sostener la operación cuando el marcador falla** — se despega, lo tapa un maxicubo, lo raya
   un golpe. Degradación elegante, no redundancia de lujo.

**Eso cambia el requisito de compra.** Para localizar hace falta precisión y densidad. Para
detectar un bulto en un pasillo de 3 m a 8 km/h alcanza con 10 m de rango y decenas de haces.
El Livox Mid-360 de $749 sobra, y probablemente sobre bastante.

**El orden se invierte:** marcadores primero, LiDAR de apoyo. Más barato, más robusto y más fácil
de explicar.

### Lo que hay que probar en Isaac

Cuántos marcadores y a qué separación, antes de que la deriva entre uno y otro se salga de los
**±4.5 cm** que deja la bahía.

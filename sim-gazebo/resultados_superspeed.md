# sim-gazebo en superspeed · resultados

Lo corre el Claude Code local de superspeed (`ENCARGO_LINEA_L2.md`), solo, sin maje. Lo más nuevo arriba de cada paso.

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

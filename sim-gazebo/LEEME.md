# sim-gazebo — el turno del EDR18N2 en 3D, con las llaves de localización (24-nov-2026)

El mismo turno de `sim/simulacion.html` (pasillo B del DXF, 4 pedidos, rutas v4 del planificador), en **Gazebo
Harmonic**, con:

- el pasillo, los racks con sus plataformas, cubos de relleno y las zonas de carga y descarga;
- **las 16 marcas ArUco** (DICT_4X4_50, 15 cm, a 1.0 m, cada 2 bahías en las dos caras), como texturas;
- el equipo con la **geometría v4**: entre ejes 1.688, rueda motriz **corrida 0.325 bajo el timón** (gira con δ),
  culo de la ficha, uñas de 1.20, carro con pantógrafo, inclinación (4° atrás al tomar) y desplazador;
- **las dos cámaras del montaje A2** (lateral izq. + trasera diagonal), **640×480**: la lateral es la C920 (54.3°) y la
  trasera la 1080p (42.6°, desde el 30-nov; antes las dos 54.3°), a 1.0 m. Sus
  imágenes se ven en vivo en la ventana de Gazebo;
- un **fantasma azul**: dónde CREE el equipo que está.

**No es Isaac.** Gazebo corre en una gráfica común (superspeed con la RTX 4070, o lo que haya), y si no hay pantalla
corre igual sin ella. **Para dejarlo corriendo en superspeed: `ENCARGO_CAMPO.md`** (lo hace el Claude de campo desde la i3).

| | |
|---|---|
| ![el pasillo](captura_vista_inicial.png) | ![persiguiendo al equipo](captura_pasillo.png) |
| la vista de arranque: el pasillo B desde el principio | «seguir al equipo», a los 45 s; a la derecha, las dos cámaras (la trasera ve una marca) |

`captura_cubo.png`: el equipo con el cubo en las uñas. Capturas del 24-nov, sin pantalla (render por software).

## Las llaves

En la consola (botón verde START, rojo STOP, como la de Botoni):

| ODOMETRÍA | ARUCO | Qué usa el equipo para saber dónde está |
|---|---|---|
| sí | sí | el EKF de `percepcion/ekf.py` con la odometría del bus y las marcas que ven las cámaras |
| sí | no | solo odometría: el EKF predice con lo que lee el bus |
| no | sí | solo ArUco: entre marca y marca predice con lo que se le **mandó** (no con lo que leyó) |
| no | no | **a ciegas**: hace el plan sin mirar nada (el fantasma es el plan) |

Se pueden cambiar en plena corrida.

## Qué pasa en cada modo (y por qué)

El equipo «de verdad» no hace exactamente lo que se le manda. Son supuestos razonables, en `nucleo.py`:

- **Errores que la odometría ve** (del actuador): la marcha da el 92 % de lo mandado y tarda 0.3 s; la rueda gira a
  50 °/s como mucho (medido el 23-nov) y el lazo para a ±0.5°.
- **Errores que la odometría no ve** (del sensor): el 0x184 lee la rueda 0.6° corrida (el centro se marcó a ojo) y el
  0x188 lee 1.5 % de más (la escala salió de 3.19 m de flexómetro).

El ejecutor sigue la ruta **por distancia**, no por reloj. Al final de cada tramo se arrima hasta donde CREE que
llegó, baja la marcha si la rueda va atrasada, y al llegar a la bahía corre el desplazador según lo que cree.

Resultado del turno completo, sin vista (`python3 sim-gazebo/nucleo.py --prueba`, 3 semillas, 24 llegadas a bahía):

| Modo | Uñas vs hueco, de lado (máx / mediana) | Fuera de ±4.5 cm | Cree vs real (máx) |
|---|---|---|---|
| a ciegas | 616 cm / 325 | 24 de 24 | — |
| solo odometría | 46 cm / 26 | 24 de 24 | 274 cm |
| solo ArUco | 24 cm / 1.6 | 9 de 24 | 109 cm |
| **odometría + ArUco** | **0.4 cm / 0.1** | **0 de 24** | **2 cm** |

- **Ninguna de las dos sola alcanza.**
  - La odometría deriva por los errores que no ve: 0.6° de rueda son metros al cabo del turno.
  - El ArUco solo se queda a ciegas donde no hay marcas a la vista (la alineación final, las zonas), y ahí predice con
    el mando, que tiene el error del 92 %.
- **Juntas:** el EKF estima el sesgo de la rueda y la escala de la velocidad mientras ve marcas, y llega corregido a los
  tramos ciegos.
- **Lo que sigue mal aun con las dos:**
  - **rumbo al llegar, hasta 2°**: en la alineación ninguna cámara ve marcas, como ya decía `visibilidad_v3.py`;
  - **roces de hasta ~4.5 cm** contra la cara al salir de la zona de descarga, donde casi no hay marcas cerca.
  Los dos señalan lo mismo: hace falta una tercera cámara o marcas en las zonas.

**Con Gazebo de verdad** (cámaras renderizadas, OpenCV, `solvePnP`), 24-nov:

| Prueba | Resultado |
|---|---|
| visión: el equipo puesto frente a las marcas (`--prueba-vision`) | 16 lecturas, error de pose **mediana 1.9 cm, máx 5.9**; rumbo 0.2° |
| el pedido 1 completo, odometría + ArUco (`--sin-gui --hasta 90`) | 456 lecturas aceptadas; cree vs real **1.5 cm**; uñas **0.2 cm** de lado; rumbo 3.2° |

### 30-nov · con el FOV real de la segunda cámara

La trasera diagonal es una «GENERAL WEBCAM» 1080p, no otra C920: **42.6° de FOV a 640x480**
(`percepcion/calib_trasera_640x480.npz`). El mundo, el ArUco geométrico y la visión ya la usan; la lateral sigue
siendo la C920 (54.3°).

| Qué | Decía (dos C920, 54.3°) | Es (trasera 42.6°) |
|---|---|---|
| `nucleo.py --prueba`, odometría + ArUco | uñas máx 0.4 cm, 0 de 24 fuera, rumbo máx 2.06° | **uñas máx 0.6 cm, 0 de 24 fuera, rumbo máx 2.15°** |
| `nucleo.py --prueba`, solo ArUco | máx 24 cm, 9 de 24 fuera | máx 10.6 cm, 13 de 24 fuera |
| visión con Gazebo (`--prueba-vision`) | mediana 1.9 cm, máx 5.9 | **mediana 1.8 cm, máx 2.5**: la trasera, con más píxeles por marca, mide mejor de lejos |
| pedido 1 con Gazebo (`--sin-gui --hasta 90`) | cree vs real 1.5 cm, uñas 0.2, rumbo 3.2° | cree vs real 0.7 cm, uñas 0.1, rumbo 2.2°; un roce de 1.2 cm |

Ve menos, pero mide mejor: la llegada a la bahía no cambia. Lo de arriba (la tabla del 24-nov) queda como estaba.

### 06-dic · la línea en el piso (`linea.py`, el Claude local de superspeed)

La línea de carril de `sim/linea.html` (68 cortes, `mundo/linea.json`) y su sensor, como medición del EKF
(`ekf.update_lineal`). En un recorrido por el carril L con 4 bahías: **odometría + línea, 0 de 12 fuera, uñas máx 1.2 cm**
(lo mismo que odometría + ArUco); los dos controles (línea o cortes corridos 5 cm) mueven el error ~5 cm. Y el rumbo de
hasta 2° al llegar **es del ejecutor, no de la localización** (el filtro sabe el rumbo a 0.13°). Detalle y tabla:
`resultados_superspeed.md`. Las cintas se ven en Gazebo (`generar_mundo.py` las lee de `mundo/linea.json`):
`captura_lineas.png`.

### 06-dic · el LiDAR L2 (`lidar.py`)

Un L2 geométrico (corte a 1.0 m, 720 rayos, 2 cm) con ICP contra el mapa sacado de `pasillo.sdf`, llave `LIDAR`. En el
turno: **odometría + LiDAR, uñas máx 0.1 cm, cree vs real máx 0.5 cm, p95 en giro y alineación 0.1 cm** (ArUco: 0.6);
el conteo de postes nunca se equivoca. El ICP cae en un alias de ~1.1 m (el paso de los IBC) si arranca a > ~0.5 m.
Con el `gpu_lidar` de Gazebo (`generar_mundo.py --lidar`, `lidar.py --prueba-gazebo`), en 30 poses: ICP mediana
0.1 cm, 0.01°, igual que el geométrico; los postes, sin falsos. Montaje supuesto (2.3 m, `lidar.ALTURA_L2`).

### 06-dic · el turno por carril, el L2 en vivo y PERDIDO (`turno_carril.py`, `supervisor.py`)

**El turno completo por los carriles, con cambios de carril y los dos sentidos, sale con la línea sola: 0 de 24 fuera,
uñas máx 0.7 cm.** Los cortes ahora salen del turno (59 / 61 % de cinta perdida) y están en `mundo/linea.json`.
**PERDIDO** (`supervisor.py`): para cuando un corte no llega, aparece uno que no está en el mapa o el conteo de postes
no cuadra.
- Sin falla no salta nunca (es el control).
- Con un patinazo de 40 cm para en 4.3 m. Sin supervisor, las 5 bahías siguientes quedan a 40 cm.
- Con un patinazo de un poste para en 1.35 m. Sin supervisor, roza 12.5 cm.
- Con la cinta rota o tapada para la primera vez que pasa.

`correr.py --lidar` trae la llave LIDAR y el L2 en vivo, probado con el L2 geométrico. Con la nube de Gazebo falta
correrlo: el driver NVIDIA quedó desparejo y hay que reiniciar. Detalle: `resultados_superspeed.md`.

### 06-dic, noche · la cámara de línea al costado (ENCARGO_CAMARA_LINEA.md, paso 1)

El sensor del medio del eje de carga no se puede montar. **La cámara va al costado del capó (x_c −1.0, ±0.68), dos,
una por lado, y lee una línea por carril del lado del CENTRO (y ∓0.331)**; la del lado del rack pierde el 85 % de la
cinta en los giros. Turno: **0 de 24 fuera, uñas máx 1.0 cm** (antes 0.7), 57–60 % de cinta perdida. Queda abierto un
arranque frágil (2 de 30 corridas; el supervisor para). `mundo/linea.json` ya tiene esas líneas. Detalle:
`resultados_superspeed.md`, G paso 1.

## Instalar y correr

En **superspeed** (Ubuntu 22.04) o en un Ubuntu 24.04:

```bash
cd ~/tata && git pull origin main
./sim-gazebo/instalar.sh          # Gazebo Harmonic + gz-transport13 + OpenCV contrib (una vez, ~10 min)
./sim-gazebo/lanzar.sh            # genera el mundo y abre Gazebo 3D + la consola
```

`lanzar.sh` se corre **desde el escritorio** de la máquina, no por ssh. Por ssh, con la sesión gráfica abierta:
`DISPLAY=:0 ./sim-gazebo/lanzar.sh`.

- Gráfica vieja o WSL2 que se ve mal: `./sim-gazebo/lanzar.sh ogre`.
- **El piso (18-dic):** la franja amarilla de RETHINK al pie de cada cara (y 1.42–1.52, sin medir) y un protector naranja
  en cada poste: el line follower vigente (H/J). ~~Las dos cintas de carril con cortes del lado del centro (G, y
  ∓0.331)~~: eran el sensor de línea del 06-dic, superado por la franja que ya está pintada en RETHINK. Siguen con
  `./sim-gazebo/lanzar.sh --carril`. El equipo de `correr.py` navega con odometría + ArUco: la franja se ve, pero este
  programa no la sigue (el que la sigue es `campo_linea.py`).
- **Ver andar el line follower (18-dic): `./sim-gazebo/lanzar.sh --linea`.** Abre con ventana el mundo de la franja
  (`franja_mundo.py`, RETHINK sucia y mal pintada) y corre `campo_linea.py --sim --gz --ventana`: sigue la franja, cuenta
  los protectores, para frente a la bahía y gira, leyendo las dos cámaras renderizadas (se ven en los dos paneles). Va
  ~4 veces más lento que el tiempo real, porque espera cada cuadro. Al final imprime el resultado y espera un Enter para
  cerrar. `--linea taller` usa el sitio del taller; también acepta `--semilla N`, `--bahia K` y `--mal`. Corre en su
  propia partición (`tata_franja`): no se cruza con un `lanzar.sh` normal abierto, pero sí con otro `--linea`.
- **Dos Gazebo a la vez se cruzan:** si hay uno abierto con `lanzar.sh`, cualquier otra corrida de `correr.py` (por ssh,
  una prueba) usa la misma partición y mueve el equipo del otro. Correr la otra con `GZ_PARTITION=otra`.
- Si va lento: `./sim-gazebo/lanzar.sh --liviano`. No procesa las imágenes: el ArUco sale de la geometría, con el ruido
  medido en la prueba de visión.
- **«seguir al equipo»** (consola) prende y apaga una cámara 3D que va 7 m detrás del equipo y 8 m arriba, sobre el eje
  del pasillo (`correr.py --seguir` arranca con ella). No es el seguimiento de Gazebo: ese gira con el equipo y al
  entrar a una bahía mete la cámara en el rack de enfrente. Con el ratón se puede mirar libre cuando está apagada.

Pruebas sin pantalla (lo que corre el Claude de campo para validar la instalación):

```bash
python3 sim-gazebo/nucleo.py --prueba                       # la lógica, sin Gazebo (~1 min)
python3 sim-gazebo/correr.py --prueba-vision                # Gazebo sin ventana: la cámara mide bien las marcas
python3 sim-gazebo/correr.py --sin-gui --modo ambos --hasta 90
```

## Archivos

| Archivo | Qué es |
|---|---|
| `generar_mundo.py` | lee `sim/sim_datos.json` y escribe `mundo/pasillo.sdf` y las texturas `mundo/aruco/*.png`; las cintas de `mundo/linea.json`; `--lidar` → `mundo/pasillo_lidar.sdf` con el L2 |
| `nucleo.py` | la lógica sin Gazebo: plan, planta con sus errores, EKF, ejecutor, margen. `--prueba` |
| `correr.py` | Gazebo + visión (OpenCV) + consola. `--prueba-vision`, `--sin-gui`, `--aruco-geometrico`, `--lidar` (06-dic: llave LIDAR, ICP, conteo y PERDIDO) |
| `instalar.sh`, `lanzar.sh` | instalar y abrir. Buscan solos el Python que tiene los bindings de Gazebo (un venv activo no los ve) |
| `linea.py` | la línea de carril con cortes, su sensor y el recorrido de prueba (06-dic). `--cortes`, `--prueba` |
| `lidar.py` | el L2: mapa del SDF, escaneo geométrico, ICP, contar postes, el turno con la llave LIDAR (06-dic). `--prueba` |
| `turno_carril.py` | el turno por los carriles (cambios de carril, los dos sentidos), sus cortes (`mundo/linea.json`) y las corridas con las llaves y las fallas (06-dic). `--cortes`, `--plan`, `--prueba`, `--perdido` |
| `supervisor.py` | PERDIDO: el equipo para si no ve lo que tiene que ver (cortes, línea, postes). Rearme manual |
| `ENCARGO_CAMPO.md` | lo que corre el Claude de campo para dejarlo andando en superspeed |
| `mundo/` | lo que genera `generar_mundo.py` (se versiona: 300 kB) |

## Lo que NO hace (todavía)

- **Física de verdad.** El equipo se mueve con la cinemática del proyecto (`percepcion/odometria.py`). Gazebo dibuja y
  renderiza las cámaras; no simula patinar, ni la batería, ni la carga.
- **Los choques no frenan nada.** Se miden (margen a las caras, regla del Mundo v2/v3) y se avisan en rojo.
- ~~**El LiDAR (Unitree L2) no está.**~~ **06-dic:** está en `lidar.py` (geométrico, en el turno) y como `gpu_lidar` en
  `pasillo_lidar.sdf` (probado en poses sueltas). ~~Todavía no entra en vivo en `correr.py`.~~ **06-dic, tarde:** entra
  con `correr.py --lidar`, probado con el escaneo geométrico; falta correrlo con la nube de Gazebo, después de reiniciar
  superspeed por el driver NVIDIA.
- ~~No re-planifica: si el equipo se va lejos, sigue intentando la misma ruta.~~ **06-dic:** sigue sin re-planificar,
  pero con `supervisor.py` (en `turno_carril.py`, y el conteo de postes en `correr.py --lidar`) **para** en vez de seguir
  perdido.
- Los errores de la planta son supuestos: los dos del sensor se cierran con la prueba de giros con tiza
  (`campo/giros_odometria/`).

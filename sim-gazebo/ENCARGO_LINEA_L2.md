# Encargo para el Claude Code de SUPERSPEED · Gazebo con la línea y el LiDAR L2 (06-dic-2026)

**Quién lo corre:** un Claude Code **local en superspeed** (Ubuntu 22.04, RTX 4070), abierto en `~/tata`. maje lo deja
corriendo mientras descansa o está en el taller: **trabajá solo, de a pasos chicos, con commit + push a `main` al cerrar
cada paso**, y anotá todo en `sim-gazebo/resultados_superspeed.md`. Nada toca el equipo ni el rig: es solo software.

**Leé primero:** `CLAUDE.md` (sobre todo «Cómo trabajar aquí»), `sim-gazebo/LEEME.md`, `sim/linea.html` (la sim 2D de la
línea, ya hecha en la nube) y en `docs/03-lidar-y-localizacion.md` las secciones del 05-dic (línea en el piso) y el
análisis del L2 (06-dic, `analisis/degeneracion_l2_rethink.py`).

## 0 · Gazebo instalado y andando (la tarea A del CLAUDE.md, nunca se cerró)

```bash
cd ~/tata && git pull origin main
bash sim-gazebo/instalar.sh                     # una vez, ~10 min, pide sudo
python3 sim-gazebo/nucleo.py --prueba
python3 sim-gazebo/correr.py --prueba-vision
python3 sim-gazebo/correr.py --sin-gui --modo ambos --hasta 90
```

Anotá los tres resultados contra los del `LEEME.md` (24-nov y 30-nov). Si algo no coincide, **pará y anotalo**: no sigas
con lo de abajo sobre una base que no reproduce. Cerrá la tarea A del `CLAUDE.md` con «✔» y una línea.

## 1 · La línea en el piso (sin Gazebo primero, en `nucleo.py`)

Lo mismo que `sim/linea.html`, pero dentro del turno de `nucleo.py`:

- Dos líneas de carril a **±0.349 m del centro del pasillo** (donde la receta del pasillo arranca el giro), con los
  **cortes** donde pasan las ruedas (`sim/linea.html` los calcula: cinta 5 cm, margen 2 cm; ~68 cortes de ~50 cm).
  Sacá las posiciones de los cortes con la misma regla, en Python, y guardalas (p. ej. `sim-gazebo/mundo/linea.json`).
- **Un sensor de línea** en el medio del eje de carga: si está a < 8 cm de su línea, con el rumbo a < 30° de la línea y
  fuera de un corte, mide el **desvío lateral** (ruido σ 3 mm); al cruzar el borde de un corte, da una **marca de x
  conocida** (σ 1 cm). Eso entra al EKF de `percepcion/ekf.py` como medición (lateral + rumbo mientras sigue la línea;
  x en cada borde de corte). Si hace falta una función de medición nueva en `ekf.py`, agregala con su prueba y control,
  como `prueba_ekf_rueda.py`.
- **Una llave más**, `LINEA`, al lado de `ODOMETRÍA` y `ARUCO`. En `prueba()`, las combinaciones nuevas:
  odometría + línea · odometría + línea + ArUco.
- **Ojo:** el plan de hoy (`sim/sim_datos.json`) viaja por el carril central. Para que la línea sirva, el traslado tiene
  que ir por el carril del lado de la bahía (±0.349) y cambiar de carril en las zonas (ver `sim/linea.html`). Si cambiar
  el plan es mucho, hacé primero una prueba simple: ida y vuelta por un carril con entradas a 4 bahías, y comparala
  con odometría sola y con odometría + ArUco en ese mismo recorrido.

**Lo que tiene que salir:** la misma tabla del `LEEME.md` (uñas vs hueco de lado, fuera de ±4.5 cm, cree vs real) con
las filas nuevas. **Control de falsación:** con la línea corrida 5 cm de donde el mapa la cree, el error tiene que
crecer ~5 cm. Si no cambia, el sensor no está entrando al filtro.

## 2 · La línea en Gazebo (visible)

En `generar_mundo.py`: las dos cintas amarillas en el piso, con sus cortes (cajas planas de 1 mm). Solo para verlas en
3D y en las cámaras; el sensor de línea puede seguir siendo geométrico (no hace falta una cámara mirando al piso).

## 3 · El LiDAR L2 en Gazebo

- Un sensor `gpu_lidar` en el modelo del equipo: **360° horizontal, 96° vertical, alcance 30 m, ruido 2 cm**, montado
  sobre la jaula del techo. **La altura de montaje no está medida:** usá 2.3 m como supuesto, anotalo, y dejalo como
  parámetro.
- **Contar postes:** detectá los postes en el escaneo (caras perpendiculares al pasillo cada 2.47 m) y contá bahías.
  Es la «máquina de estados que no se pierde» de `sim/linea.html`.
- **Localizar contra el mapa:** emparejado de escaneos (ICP punto-a-plano, alcanza con 2D a la altura de los postes)
  contra el mapa del pasillo, como otra medición del EKF. **Llave `LIDAR`.** Comparar: odometría + LiDAR vs
  odometría + ArUco, sobre todo **en el giro y la alineación**, donde las cámaras A2 no ven marcas.
- Si el GPU no alcanza para cámaras + LiDAR a la vez: un sensor por corrida (lo de Isaac en `CLAUDE.md`).

## Al terminar cada paso

- La tabla y lo que salió, con fecha, en `sim-gazebo/resultados_superspeed.md`; una línea en `sim-gazebo/LEEME.md`.
- En `CLAUDE.md`, la tarea **F** con lo hecho («◐» parcial, «✔» completa).
- Commit + push a `main`. Si el push choca con otro commit, `git pull --rebase origin main` y de nuevo.
- **No se borra el camino:** si un resultado contradice uno anterior, la tabla de «decía / es / qué lo tumbó».

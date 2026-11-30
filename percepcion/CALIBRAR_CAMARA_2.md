# Calibrar la segunda cámara (la webcam 1080p) · 30-nov-2026

La primera cámara es la **Logitech C920**, calibrada el 03-nov en superspeed (`fx 623.4`, FOV 54.3°, RMS 0.724;
`percepcion/LEEME.md`). La segunda es **otra webcam 1080p**, sin calibrar. Hasta ahora todos los cálculos (la sim de
Gazebo, `visibilidad.py`, `campo/aula/aula.py`) suponían que las dos eran C920. **Esta calibración da el número de
verdad de la segunda.**

Se corre en **Windows, en PowerShell, no en WSL** (WSL2 no ve las webcams USB): en **maquinon** o en la **i3** da lo
mismo, la calibración depende de la cámara, no de la compu. En la i3 el repo ya está en `C:\Users\rodm_\Desktop\tata_repo`
(`git pull origin main` y seguir desde el paso 1 con `cd percepcion`). Si la corre el Claude de campo desde la i3,
la cámara va enchufada a la i3: por ssh a maquinon las ventanas no aparecen en su escritorio.

## 0 · Antes

- Enchufá la webcam 1080p a maquinon.
- Cerrá todo lo que pueda estar usando la cámara: la app Cámara, Teams, Zoom, el navegador.
- Imprimí el tablero `percepcion/marcas/tablero_9x6_22mm_carta.pdf` **al 100 %, sin «ajustar a página»**.
  - **Medí un cuadro con regla**: tiene que dar 22.0 mm. Si da otra cosa, ese número va en `--cuadro-mm`.
  - **Pegalo plano** sobre cartón duro. Un tablero curvo calibra mal.
- Buena luz, sin reflejos sobre el papel.

## 1 · El repo y Python (una vez)

```powershell
cd $HOME
git clone https://github.com/Rodzilla-TheCreator/tata.git      # si ya está: cd tata; git pull origin main
cd tata\percepcion
py -m pip install opencv-contrib-python numpy pillow
```

Tiene que ser `opencv-contrib-python`, **no la versión `-headless`**: la headless no abre ventanas.

## 2 · Cuál cámara es cuál

```powershell
py camara.py --listar
py calibrar_camara.py --camara 1 --nombre trasera --res 640x480 --solo-ver
```

- `--listar` muestra los índices que abren (0, 1, …) y a qué resolución.
- Con `--solo-ver` mirás la imagen. Si no es la 1080p, probá otro índice. **Q** sale.
- La cámara integrada de la laptop suele ser la 0.

## 3 · Calibrar

```powershell
py calibrar_camara.py --camara 1 --nombre trasera --res 640x480 --cuadro-mm 22.0
```

- **640x480 es la resolución con la que trabaja todo hoy** (la C920 también). La calibración vale **solo** para esa
  resolución. Si después se quiere usar a 1280x720, se calibra aparte con `--res 1280x720` (otro archivo).
- **ESPACIO** captura cuando el tablero sale con las esquinas de colores. **C** calibra (con 15 o más). **Q** sale.
- Los **puntos verdes** marcan dónde ya hay esquinas capturadas: **llená toda la imagen**, sobre todo las esquinas y
  los bordes. Si dos capturas son casi iguales, la segunda no se guarda.
- Variá la pose: **cerca y lejos**, **inclinado 30–45° hacia los cuatro lados**, en **las cuatro esquinas** de la imagen.
  Al apretar ESPACIO, quieto (sin imagen movida).
- Con unas **20–25 capturas** está bien.

**Qué tiene que salir:**

| | Bien | Repetir si |
|---|---|---|
| RMS | **< 0.5 px** (< 1 aceptable) | > 1 px |
| cx, cy | cerca del centro (320, 240) | corridos más de ~40 px: faltó variedad de pose (le pasó a la C920 la primera vez) |
| fx, fy | casi iguales | difieren más de ~2 % |

Guarda **`calib_trasera_640x480.npz`** y muestra el **FOV horizontal**: anotalo, es el dato nuevo.

## 4 · Comprobar con una marca (con control)

Poné una ArUco de 15 cm (las 0–3 de El Aula) a **1.00 m medido con cinta**, de frente a la cámara:

```powershell
py detector_aruco.py --camara 1 --calib calib_trasera_640x480.npz --marca 0.15
```

- Tiene que leer **1.00 m** (±2 cm).
- **Control:** con `--marca 0.30` (el doble de lo real) tiene que leer **~2.00 m**. Si no cambia, el detector no está
  usando la calibración.
- El detector abre la cámara **a la resolución de la calibración**. Si la cámara no la puede dar, avisa y no sigue.

## 5 · Subirlo

```powershell
cd $HOME\tata
git add percepcion\calib_trasera_640x480.npz
git commit -m "calibracion de la segunda camara (1080p) a 640x480"
git push origin main
```

Y en `percepcion/LEEME.md`, una línea con: la marca y modelo de la cámara, RMS, fx, fy, cx, cy, FOV horizontal, y
lo que leyó la marca a 1.00 m (y el control).

## Qué cambió en las herramientas (30-nov)

- **`camara.py`** (nuevo): abre la cámara igual en Windows (DirectShow + MJPG) y en Linux, a una resolución fija.
  `--listar`.
- **`calibrar_camara.py`:** `--res`, `--nombre` (cada cámara su archivo), `--solo-ver`, los puntos verdes, el
  rechazo de capturas repetidas, y `--prueba` (con imágenes sintéticas de cámaras conocidas: devuelve su fx con
  < 1 % de error; el control con otro foco da su propio fx). **PASA.**
- **El refinado de esquinas usaba una ventana fija de 23 px.** A 640x480, con el tablero lejos, los cuadros miden
  ~13 px, y el refinado se iba a la esquina de al lado:

  | Decía | Es | Qué lo tumbó |
  |---|---|---|
  | ventana de 11 (23 px) siempre | ventana de 0.4 × el cuadro, entre 3 y 11 | `--prueba` a 640x480: RMS 0.93 y fx 1 % corto; con la ventana adaptada, RMS 0.13 y fx exacto |

  **La C920 se calibró con la ventana vieja** (RMS 0.724). Conviene recalibrarla igual, con `--nombre lateral`.
- **`detector_aruco.py`:** abre a la resolución del `.npz` (o `--res`) y se niega a seguir si la cámara da otra.

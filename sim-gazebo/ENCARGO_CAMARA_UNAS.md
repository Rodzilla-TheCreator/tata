# Encargo para el Claude Code de SUPERSPEED · La cámara de las uñas, lista para enchufar (07-dic-2026)

**Va después de la H** (`ENCARGO_LINEA_EXISTENTE.md`). Mismas reglas: solo, de a pasos chicos, commit + push a `main` por
paso, todo en `sim-gazebo/resultados_superspeed.md`. Solo software.

## Por qué

La línea (o la odometría) lleva el equipo hasta el frente de la bahía. **Tomar** pide ver la tarima: dónde están los dos
huecos respecto de las uñas, a qué altura y con qué rumbo. Eso solo lo da **una cámara en el carro, entre las uñas, mirando
al frente**. Es esencial para el rig final y no la tenemos (`campo/aula/LEEME.md`, «La cámara de las uñas»). maje tiene el
cable; la cámara no.

**El objetivo:** que el día que llegue, sea calibrarla (10 min con `percepcion/calibrar_camara.py --nombre unas`) y
correr. Todo lo demás tiene que estar hecho y probado con una cámara de reemplazo.

Lo que se sabe:
- IBC 1200 × 1000 × 1160; presenta la cara de 1.00 m al pasillo.
- Huecos de la base de **0.32 × 0.08** (`CLAUDE.md`, «Alturas de uña»).
- Uña de 0.036 en el talón; ventana vertical de 0.044; agarre a +0.06.
- Uñas de 0.13 de ancho, borde exterior a ±0.30.
- Desplazador ±0.12; pantógrafo 1.067; inclinación 4°.
- La punta de las uñas queda a 3 cm del cubo antes de `APROXIMA` (16 cm de marcha).

## 1 · Qué cámara hace falta (para elegir cuál comprar)

La cámara va en el carro, centrada entre las uñas, a una altura h sobre la uña (0.05–0.15) y un poco atrás del dorso. Barré
el HFOV (40–120°) y calculá, con la tarima a 1.20 / 0.60 / 0.20 m de la cámara:
- ¿entran los **dos** huecos con ±12 cm de desvío (lo que corrige el desplazador) y ±5° de rumbo?
- ¿cuántos px por cm le quedan al hueco en 640×480?
- **distancia mínima de enfoque** necesaria.

Salida: una tabla y una recomendación de HFOV y enfoque, con la C920 (54.3°) y la GENERAL (42.6°) como casos. Si
ninguna sirve, decilo: es lo que define qué comprar.

## 2 · El detector de huecos, SIN marcas (en Gazebo)

Lo primero es **sin marcas en la carga**: el IBC es del cliente y no se le pega nada.
- En Gazebo, la base del IBC con sus dos huecos (oscuros, 0.32 × 0.08), la jaula encima y el cubo blanco. En el rack, en N1
  (al piso) y en N3; con el poste y el protector naranja al lado.
- La cámara en el carro (se mueve con el pantógrafo, la elevación, el desplazador y la inclinación).
- El detector (OpenCV, sin redes neuronales en esta vuelta):
  - dos rectángulos oscuros del tamaño y la separación esperados;
  - con la calibración, de su tamaño y su posición salen el **desvío lateral**, la **altura**, el **rumbo** y la
    **distancia** de los huecos respecto de las uñas.
- La prueba: 100+ poses al azar dentro de lo que deja la llegada (±5 cm de lado, ±2° de rumbo, ±3 cm de alto, 0.2–1.2 m),
  comparadas con la verdad de Gazebo. Errores p50 / p95 / máx de cada uno.
- **Controles:**
  - sin IBC en la bahía → cero huecos;
  - un IBC corrido 5 cm → mide 5 cm;
  - la tarima de un IBC **vacío** (sin el cubo oscuro detrás), por contraste;
  - un hueco tapado a medias (una manguera, una etiqueta) → no inventa el otro.

## 3 · Con una marca, como alternativa

Si el detector sin marcas no llega a ±1 cm, una **ArUco en la viga del rack** sobre cada posición. Es obra en el rack del
cliente, no en la carga. El mismo `detector_aruco.py`. La misma prueba. Comparar.

## 4 · En la FSM

La lectura entra en `APROXIMA` y `TOMA`:
- el desplazador corrige el lateral;
- la elevación, la altura;
- el rumbo, si pasa de ±1°, lo corrige el equipo antes de extender;
- la marcha pone los 16 cm.

Si la cámara no ve los huecos en `APROXIMA` → `HUECO_NO_VISTO` y no extiende (`percepcion/fsm_falla.py`). En el turno de
`nucleo.py`: ¿bajan las uñas fuera de ±4.5 a 0 aun con la línea sola?

## 5 · Lista para enchufar

`percepcion/camara_unas.py`:
- `--vivo --calib <npz>`: abre la cámara (DirectShow en Windows), dibuja los huecos detectados y da lateral, altura,
  rumbo y distancia en cm y grados, más un CSV;
- `--video <archivo>`: lo mismo sobre un video, para probarlo con renders de Gazebo. **Control:** un video sin tarima da
  cero detecciones.

Que corra con `py` en la i3. Documentá en `percepcion/LEEME.md` los pasos para el día que llegue la cámara: listar, calibrar,
`--vivo` frente a una tarima real, anotar.

## Lo que hay que pedirle a maje (anotalo, no lo inventes)

- ~~**¿Qué cámara es la del cable?**~~ **Contestado (maje, 07-dic): coaxial más dos hilos de alimentación → es ANALÓGICA**
  (CVBS o AHD, 12–24 V). Hace falta una capturadora USB: para CVBS, una de video compuesto (EasyCap y similares, 720×480
  entrelazado); para AHD, un convertidor AHD→CVBS, o pasar la cámara a CVBS si tiene ese modo. Calibrar **a través de
  la capturadora**, a la resolución que entregue, y desentrelazar. Suelen ser de 100–150° de HFOV con mucha distorsión:
  el paso 1 tiene que incluir ese caso (modelo ojo de pez de OpenCV si hace falta). Lo que preguntaba antes: ¿USB, o un kit de cámara para montacargas (analógica AHD/CVBS, 12–24 V, con monitor)?
  Si es analógica, hace falta una capturadora USB y la calibración se hace a través de ella.
- La medida real de la base del IBC: huecos, separación entre huecos, altura del piso al borde inferior del hueco.
- En el taller: ¿hay una tarima (o un IBC vacío) para probar el detector con una webcam de reemplazo?

# Encargo K para el Claude Code de SUPERSPEED · Distorsión real, imagen sucia y el ciclo completo (07-dic-2026, noche)

Mismas reglas de siempre: solo, de a pasos chicos, commit + push a `main` por paso, todo en
`sim-gazebo/resultados_superspeed.md`, controles que fallen donde tienen que fallar, tabla **decía / es** cuando algo
cambie.

## Por qué

H, I y J quedaron muy bien. La revisión desde la nube encuentra tres huecos:

1. **Gazebo ignora `<distortion>`.** El render es un pinhole ideal, y por eso:
   - en `--gz`, la etapa 1 (imagen → píxeles: `bordes_px`, `pies_px`, el detector de huecos) **nunca vio una imagen
     distorsionada**;
   - la etapa 2 sí usa la distorsión en `--sim` (`al_pixel` con `dist`), pero con píxeles que no salen de una imagen;
   - con distorsión real, una franja recta sale **curva** cerca de los bordes de la imagen. La GENERAL tiene k3 −0.48, y
     la analógica de las uñas va a tener mucha más.
2. **La imagen es demasiado limpia:** sin sombras (el headless no las hace), sin desenfoque por movimiento, sin brillo
   sobre el vinil, sin compresión ni cambios de exposición. El render ideal dio 0.05 mm, y nadie se lo cree para el piso
   de verdad.
3. **El ciclo completo (la meta, `docs/26` fase 4) no existe en el programa.** `campo_linea.py` hace seguir → girar →
   APROXIMA → FIN. `camara_unas.py` mide los huecos. Falta juntarlos con la hidráulica: tomar en A, dejar en B.

## 1 · La distorsión, aplicada después del render

- Renderizá en pinhole con **más campo** que la cámara real, y deformá cada cuadro con `cv2.remap` usando la `K` y la
  `dist` calibradas (`calib_c920_640x480.npz`, `calib_trasera_640x480.npz`). Para cada píxel de salida, `undistortPoints`
  da el rayo, y ese rayo se muestrea en el render. La imagen sale como la daría la webcam real.
- **El instrumento primero:** los 25 cuadraditos de `--puntos`, ahora en la imagen deformada, tienen que caer donde los
  pone `al_pixel` con la `dist` real (a ≤ 2 px).
- Corré otra vez con las imágenes deformadas:
  - `camara_franja.py --prueba`;
  - `campo_linea.py --sim --gz` (aceptación);
  - `camara_unas` (I).

  El detector va con la `dist` calibrada.
- **CONTROL:** las mismas imágenes deformadas con el detector en `dist = 0`. Tiene que empeorar, sobre todo con la GENERAL
  y con la franja cerca del borde de la imagen. Si no empeora, la prueba no está viendo la distorsión.
- Si la etapa 1 ajusta rectas en píxeles, que pase al piso **antes** de ajustar, o que ajuste en la imagen ya corregida.
  Decidilo con números.
- **La cámara de las uñas:** a 120° no alcanza el modelo de 5 coeficientes. Probá el modelo ojo de pez de OpenCV
  (`cv2.fisheye`) con una distorsión típica de esas cámaras analógicas (supuesta, anotala), y dejá
  `calibrar_camara.py --ojo-de-pez` listo para el día que llegue la cámara.

## 2 · La imagen sucia (lo que Gazebo no hace, en el post)

Una función de «ensuciar» aplicada al cuadro, antes del detector, con una semilla. Todas a la vez y cada una sola:
- **sombra:** un polígono oscurecido 30–60 % (la sombra del equipo o de una persona), cruzando la franja;
- **desenfoque por movimiento** a 0.5 y 1.0 m/s con la exposición típica de una webcam en interior (supuesta: 1/60–1/30 s);
- **brillo especular sobre la cinta:** una mancha casi blanca sobre parte de la cinta (el vinil bajo una luz);
- **exposición** ±1 paso, balance de blancos corrido (luz de sodio amarillenta / fluorescente), **ruido de sensor** y
  **JPEG** calidad 70.

Tabla por variante: detecta, falsas, borde (sesgo / σ / máx), rumbo, protectores. Y el turno de aceptación (30 corridas)
con la imagen sucia. **Los controles de siempre** (sin franja, sin cinta, sin IBC) tienen que seguir en **0 falsas** con
la imagen sucia. Lo que se rompa se arregla en el detector, no aflojando la prueba.

## 3 · La cámara de las uñas: bajar el HUECO_NO_VISTO

Hoy, 5 de 24 llegadas no ven el par de huecos (la uña tapa; cámara a h 0.10). Barré la altura de la cámara sobre la uña
(0.05–0.25) y su posición atrás del dorso. Medí cuántas ven el par a 1.23 m, con el ±3 cm de alto de la llegada. Ojo: la
cámara no puede quedar donde la golpee el IBC al tomar. Recomendación con números.

## 4 · El ciclo completo, en el programa de campo

`campo_linea.py --ciclo A B` en `--sim` y `--sim --gz` (sitio taller con dos bahías, y RETHINK):

QUIETO → SIGUE → FRENA → GIRA → APROXIMA (7 cm) → **MIDE_HUECOS** (cámara de las uñas) → corrige con el desplazador → si
el rumbo pasa de 1°, corrige con el equipo → **EXTIENDE** (pantógrafo) → **AVANZA** los 16 cm que faltan → **SUBE** 6 cm →
**INCLINA** 4° → **RETRAE** → retrocede → GIRA a salir → SIGUE hasta B → … → **NIVELA** → **BAJA** → RETRAE vacío → vuelve.

- **La hidráulica**, por el mismo protocolo serie que `teleop_wasd.ino` (uñas, pantógrafo, desplazador, inclinación). En
  la planta, con tiempos de la ficha (`sim/` los tiene).
- **El hueco que no está cerrado:** no sabemos si el bus da la altura del carro y la extensión del pantógrafo (`docs/26`
  fase 3). Simulá los dos casos:
  - **(a) con esa lectura;**
  - **(b) sin ella:** a tiempo, con lazo cerrado solo por la cámara de las uñas y el tope del pantógrafo.

  ¿El (b) toma 10 de 10 sin tocar el IBC? ¿Qué error de tiempo aguanta?
- Los estados de falla de `percepcion/fsm_falla.py` adentro: PARO a mitad de EXTIENDE, HUECO_NO_VISTO, HUECO_OCUPADO
  (dejar en B con un IBC ya puesto), PERDIDO en el traslado cargado. **Lo que no se reanuda no se reanuda.**
- **Aceptación en sim:** 30 ciclos A → B → A, en `--sim` y unos pocos en `--gz`, con la imagen sucia del paso 2.
  - Cuenta: ciclos completos, toques de la punta de las uñas al IBC, IBC dejado fuera de ±2 cm, PERDIDO falsos.
  - **CONTROL:** la cámara de las uñas apagada → tiene que fallar o negarse (HUECO_NO_VISTO), nunca tomar a ciegas.

## 5 · El ensayo general para el taller

Un `campo/linea/ENSAYO.md` que maje siga en el taller con la i3, en el orden de `docs/26` (fases 1 → 2), con el comando
exacto de cada paso, qué tiene que ver en pantalla, qué es un fallo y qué anotar. Que incluya:
- la primera comprobación del ancho de la cinta (5.0 cm);
- la prueba de carga de la i3 (`--i3 --camaras 0 1`);
- la medición de la inercia de la marcha (`TAU_V`, hoy supuesta en 0.3 s), con un escalón de marcha y el log del
  `0x188`, y el script que la saca.

## 6 · Agregado (07-dic, noche): las bases de los IBC de RETHINK no son una sola (fotos de maje)

`campo/rethink/IMG_0206_bahia_n1.jpg`, `IMG_0215_bases.jpg`, `IMG_0216_rack.jpg`. Lo que muestran, y que el detector de
huecos de I no contempla:
- **Hay al menos tres tipos de base:**
  - tarima de **acero galvanizado** estampado (Schütz), con patas en las puntas y en el medio;
  - tarima de **plástico negro**, algunas con marcas rojas;
  - mixtas.

  La cara que ve la cámara no son «dos rectángulos oscuros de 0.32 × 0.08»: es una tira de base con patas y aberturas, y
  **un recorte en el medio para la válvula**.
- **La válvula** (blanca o azul) sale abajo al centro de la cara, entre las dos entradas. El detector no tiene que
  confundirla con un hueco, y la planta tiene que saber que está ahí.
- **Lleno o vacío no es lo que cambia la imagen** (corrige el encargo I, que pedía «IBC vacío» como control). El hueco se
  ve oscuro por la **sombra debajo de la botella** y por **lo que hay detrás**. Si la segunda posición de la bahía está
  vacía, o en el taller el IBC está al aire libre, por el hueco **se ve luz**: el hueco sale **claro**, no oscuro.
- **Lo que sí cambia lleno o vacío es el peso:** ~1 100 kg contra ~60 kg. La velocidad se recorta por presión hidráulica
  (44–116 bar, `docs/16`), el mástil flexa y la inclinación de 4° se nota distinto. Para la visión, nada.

Qué hacer:
1. Los tres tipos de base en `unas_mundo.py`, con su válvula, a partir de las fotos. Las medidas son supuestas hasta que
   maje las tome.
2. El detector, por la **estructura** (las patas y los bordes de la base, la geometría de las dos entradas a ±0.235), no
   por «oscuro». Probarlo con el hueco oscuro **y** con el hueco claro (luz detrás).
3. Controles:
   - la válvula no da hueco;
   - una base de cada tipo corrida 5 cm se mide;
   - bahía vacía da 0.
4. La tabla de I, por tipo de base.

**Para maje:** con flexómetro, de cada tipo de base, el ancho y alto de cada entrada, la separación entre centros, la
altura del piso al borde de arriba de la entrada, y dónde está la válvula. Una foto de frente de cada tipo, a la altura
de las uñas.

## 7 · Agregado (10-dic): el giro real se corre más de lo que la planta supone

El 10-dic se corrió G11 dos veces en el MT 122 (`campo/2026-12-10/resultados.md`, `campo/giros_odometria/resultados.md`).
**El log se repite y la tiza no.** Es la vuelta del pasillo: retroceder 7 cm, la rueda a −97.9 (a 3.6° del tope) y
girar 90°.

| G11 | rumbo (tiza − log) | eje, tiza − log (x a lo largo del pasillo, y hacia la bahía) |
|---|---|---|
| 1.ª (las uñas rasparon el piso) | +0.2° | (+6.2, −3.0) cm |
| 2.ª | +0.8° | (+9.4, −10.0) cm |

**Ojo (11-dic):** la 1.ª fue a marcha 60 (0.049 m/s) y la 2.ª a 102 (0.126 m/s). El error puede crecer con la
velocidad del pivote: modelalo proporcional a la velocidad (σ ∝ v, calibrado con las dos) y probá también un pivote
lento. Una tercera corrida limpia a 60 lo va a confirmar o tumbar.

La planta de `nucleo.py` solo tiene errores **fijos** (0.6° de rueda, 1.5 % de marcha). El de verdad es **aleatorio y
grande en el pivote**, y la odometría no lo ve; lo más probable es que la motriz patine al pivotar. Hay que corregir
`nucleo.py`:

1. **La planta.** Agregá un error de pivote que el sensor no vea: por giro, un desplazamiento del eje de σ ~6 cm en x y
   ~5 cm en y, y σ ~0.5° de rumbo, calibrado contra las dos corridas de la tabla. Poné `ESCALA_VEL` a lo del 122 (la
   escala cargada es 6.48e-4). Control: con σ = 0 tiene que dar lo de antes, bit a bit.
2. **El turno con franja + protectores + cámara de las uñas**, 24 llegadas × 10 semillas. Para cada llegada a la bahía:
   - cuánto error queda después del giro y antes de `APROXIMA`;
   - quién lo corrige: la franja o el protector vistos al terminar el giro, la marca frente a la bahía, o la cámara de
     las uñas;
   - **si el desplazador (±12 cm) alcanza**. Con x = 9.4 cm sobran 2.6;
   - cuántas llegadas piden otra maniobra porque el desplazador no alcanza, o porque el rumbo pasa de 1°.
3. **La marca tras el giro** (encargo G, paso 2) era opcional con los errores viejos. Decí si con estos deja de serlo.
4. **La salida de la bahía:** el giro de vuelta al pasillo con este error, y en cuántos metros lo absorbe la franja
   (el criterio de maje: al salir, la línea corrige).

Resultados en `resultados_superspeed.md`; commit + push a `main`.

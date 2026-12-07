# Encargo para el Claude Code de SUPERSPEED · Seguir la línea amarilla que YA ESTÁ en RETHINK (07-dic-2026)

**Mismas reglas que `ENCARGO_CAMARA_LINEA.md`:** solo, de a pasos chicos, commit + push a `main` por paso, todo en
`sim-gazebo/resultados_superspeed.md` (lo nuevo arriba). Solo software.

## Por qué

maje (07-dic): el line follower se vuelve el camino al producto, porque se puede probar antes que el ArUco. Pero la regla
del proyecto es **adaptar el montacargas al almacén, no el almacén al montacargas**. Y la foto del pasillo de RETHINK
(`campo/rethink/IMG_0209_pasillo.jpg`) muestra que **el almacén ya tiene líneas**: una franja amarilla pintada, continua,
al pie de cada cara de rack, delante de los protectores naranja de los postes. Seguir **esa** línea no es obra: ya existe y
el cliente la mantiene.

**Por qué esa línea podría sobrevivir donde la cinta nueva no.** Con la cinta del lado del rack a ±1.029 (layout A), los
giros se comían el 85 % porque las ruedas pasan por ahí. La franja existente está mucho más afuera, a ~±1.40–1.45 del
centro (**estimado de la foto, no medido**). Mis cuentas a mano:
- en la receta, con el eje de carga en ±0.549 al terminar, las ruedas de carga quedan en y = ±0.549 y las patas llegan a
  ~±0.81; las uñas pasan por encima, en el aire;
- del otro lado, la motriz y la de apoyo llegan a ~∓1.17; el culo llega más lejos, pero no toca el piso.

Si eso se confirma, **ninguna rueda nuestra pisa la franja y no hay cortes**. **Verificalo con el modelo, no con mis
cuentas.**

Y lo longitudinal (lo que daban los cortes) puede salir de lo que ya está al lado de la franja: **los protectores naranja
al pie de cada poste**, uno cada 2.47 m, muy visibles. La alternativa es el L2 contando postes.

Lo que hay en el piso y molesta, en la foto:
- **juntas de losa oscuras**, una a lo largo cerca del centro y otras transversales;
- **manchas de aceite** al pie del rack, justo al lado de la franja;
- la **canaleta con rejilla** que cruza el pasillo;
- un parche verde;
- IBC del nivel de piso que en algunas bahías se acercan o sobresalen de la franja (`docs/03`).

## 1 · Geometría (sin render)

- La franja como un parámetro: `y_f` (borde interior) entre 1.35 y 1.47, ancho 8–10 cm. **Ninguno de los dos está
  medido.**
- Pasá el turno por carril (layout C, receta, FRENA) por todas las maniobras y medí **la distancia mínima de cada rueda a la
  franja**. ¿La pisa alguna? ¿En qué maniobra, y por cuánto?
- **La cámara oblicua.** Para leer la franja desde el carril (eje del equipo en ±0.349) hay que ver el piso a ~1.05–1.10
  del eje del equipo. La cámara va en la columna fija (x −0.45, ±0.68), a una altura h y con una inclinación hacia afuera.
  Barré h de 0.25 a 0.60 m y la inclinación con las dos cámaras **que ya tenemos y están calibradas**: la C920 (HFOV 54.3°)
  y la «GENERAL WEBCAM» (42.6°, `percepcion/calib_trasera_640x480.npz`). Medí qué ve:
  - ¿entra la franja completa con ±6 cm de desvío?
  - ¿cuántos px por cm le quedan a la franja?
  - ¿se ve el protector naranja del poste?
  - ¿lo tapa la propia pata o un IBC que sobresale?
  Elegí con números.
- El sensor en `linea.py` con ese brazo y la vista oblicua, **sin cortes**: lateral y rumbo de la franja, y x en cada
  protector naranja (σ supuesto 1 cm, anotalo).

## 2 · El turno

`turno_carril.py --prueba` y `--perdido` con la franja existente, comparado con el layout C. Las filas:
- odometría + franja + protectores;
- odometría + franja sola, **sin nada longitudinal**: ¿cuánto se corre a lo largo?;
- odometría + franja + L2.

Los controles:
- franja corrida 5 cm;
- protectores corridos 5 cm;
- **un tramo de 2 m de franja borrada** (pintura gastada).

El supervisor tiene que parar cuando la franja desaparece más de lo que el mapa permite.

## 3 · Render (Gazebo)

La franja amarilla y los protectores naranja en el mundo, con el piso **sucio**:
- manchas oscuras al azar al pie del rack;
- juntas de losa;
- la rejilla.

Las dos cámaras oblicuas con los parámetros reales de nuestras webcams. El detector HSV del paso 4 de G, con estos
controles:
- **cero franjas falsas** en las juntas y las manchas;
- **cero protectores falsos**;
- franja gastada al 50 %: se sigue detectando y no inventa nada.

## 4 · La cinta NEGRA del banco (lo que maje tiene hoy)

maje va a probar en el taller con **cinta negra en un piso sucio**. Es la combinación más difícil: la junta de losa, el
aceite y la sombra del equipo también son oscuros.
- Un detector «oscuro sobre claro» aparte del HSV amarillo:
  - umbral adaptativo;
  - ancho de 4.5–5.5 cm, recto y continuo en la imagen.
- En Gazebo: cinta negra mate al lado de una junta oscura de 1 cm, de manchas de 10–30 cm y de la sombra del chasis.
  Contá las falsas.
- **Ojo con la cinta negra brillante:** con el LED encima refleja y se ve blanca. Modelalo si Gazebo lo permite; si no,
  anotalo.

## 5 · El detector en vivo para el banco

`sim-gazebo/camara_linea.py --vivo --calib <npz> --cinta amarilla|negra`:
- abre la webcam (en Windows, `cv2.CAP_DSHOW`);
- **fija el foco** si la cámara lo permite (la C920 tiene autofoco: si enfoca sola, la calibración deja de valer);
- muestra la imagen con lo detectado y el desvío, el rumbo y los bordes en cm;
- guarda un CSV (tiempo, desvío, rumbo, borde).

Que corra en la i3 (Windows) con `py`. Probalo en superspeed con un video sintético de Gazebo como entrada (`--video`),
con su control: un video sin cinta, cero detecciones.

## Lo que hay que pedirle a maje (anotalo, no lo inventes)

- En RETHINK, con flexómetro:
  - de la cara del poste al borde interior de la franja amarilla;
  - el ancho de la franja;
  - si es continua en todo el pasillo B;
  - dónde la tapan los IBC.
- En el banco: la altura a la que enfoca nítido cada webcam mirando al piso.

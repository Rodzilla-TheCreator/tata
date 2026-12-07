# Encargo para el Claude Code de SUPERSPEED · La cámara de la línea al costado, el ejecutor y el mapa imperfecto (06-dic-2026)

**Quién lo corre:** el mismo Claude Code **local en superspeed** que hizo `ENCARGO_LINEA_L2.md`. Las reglas no cambian:
**trabajá solo, de a pasos chicos, commit + push a `main` al cerrar cada paso** y anotá todo en
`sim-gazebo/resultados_superspeed.md`, lo nuevo arriba. Es solo software: nada toca el equipo ni el rig.

**Leé primero:** `CLAUDE.md` («Cómo trabajar aquí»), tu propio `resultados_superspeed.md`, `sim/linea.html` y
`analisis/giro_opciones.py` (la receta del pasillo y cómo se mide el margen).

## Por qué este encargo

Tu turno por carril salió bien: con odometría + línea, **0 de 24 fuera y las uñas a menos de 1 cm**. Pero el sensor de
línea está **en el medio del eje de carga**, y ahí no se puede montar una cámara. Ahí bajan las uñas y la carga, y es zona
de golpes. Abajo del chasis hay ~5 cm de despeje: entra un sensor magnético, no una cámara.

En la nube propusimos ponerla en el **culo**, mirando al piso. **maje lo objetó: le agrega al menos 10 cm al largo.** Lo
medí con `giro_opciones.py`: la receta del pasillo (retroceder 7 cm, rueda a −96.6° / +74.9°, girar 90°) en los 16 casos,
con un bulto agregado al chasis:

| Dónde va el bulto (marco del equipo; x desde el eje de carga, culo en x −1.929) | Margen de la receta |
|---|---|
| sin nada (la base) | **8.0 cm** |
| culo, centro, +3 / +5 / **+10** / +15 cm hacia atrás | 7.2 / 5.2 / **0.2** / −4.0 cm |
| esquinas del culo (y ±0.2 a ±0.5), +5 / +10 cm | 2.4–4.1 / **−0.9 a −2.4** cm (peor que el centro) |
| **costado del capó, x −0.3 a −1.75, y ±0.60 a ±0.75** | **8.0 cm: no cuesta nada** |
| costado, x −1.85 (ya en la esquina del culo), y ±0.60 / ±0.70 | 5.0 / 1.1 cm |

**El culo queda descartado: +10 cm se comen el margen entero.** El costado del capó no cuesta nada, desde la torre hasta
unos 18 cm antes del culo, aun saliendo hasta 0.75 del eje, más que las patas (0.6575). La razón: en el giro lo que traba
es el culo contra la cara de enfrente, y un punto del costado queda más cerca del centro de giro que el culo. (El
script está en el paso 1; reproducilo antes de usarlo.)

**La cámara del costado tiene otro problema: lo que ve está al lado de la rueda de carga.** Huellas de las ruedas en el
recto (marco del equipo): carga **±0.5945** (ancho 0.08), motriz **+0.325** (0.14), apoyo **−0.325** (0.10). Con cinta de
5 cm y 2 cm de margen, **el centro de la cinta tiene que quedar a |y| ≥ ~0.68** para que la rueda de carga no la pise en el
recto. O sea: una cámara en el costado, a ~0.66–0.70 del eje, que mire abajo o apenas hacia afuera.

Y como va de un solo lado, **el sentido de marcha importa**: yendo hacia +x el costado izquierdo del equipo queda del lado
del rack, y yendo hacia −x queda el derecho. Las salidas son dos cámaras, una por costado, con una línea por carril (del
lado del rack); o una cámara con dos líneas por carril. Elegí con números, no con gusto.

## 0 · Antes de nada: ¿superspeed ya se reinició?

```bash
nvidia-smi        # si dice «Driver/library version mismatch», todavía no se reinició
```

Si no se reinició, **no lo reinicies vos** (es la máquina de maje y la sesión corre en ella). Hacé los pasos 1–3 y el 6,
que no renderizan, y anotá arriba de todo en `resultados_superspeed.md`: «falta reiniciar superspeed (driver)». Si ya se
reinició, corré primero lo que quedó pendiente:

```bash
python3 sim-gazebo/correr.py --lidar --sin-gui --modo odo --hasta 90
python3 sim-gazebo/lidar.py --prueba-gazebo        # que siga dando mediana 0.1 cm
```

## 1 · La cámara de línea al costado (sin render, en `linea.py` / `turno_carril.py`)

1. **Reproducí mi tabla** con un script nuevo, `analisis/camara_linea.py`: la receta de `giro_opciones.py` (y_c ±0.13,
   d 0.07; mirá `Caso.evaluar`), agregándole puntos al chasis (`eq.sil`, con `frente` en False). Barré la cámara en
   x ∈ [−1.85, −0.2] y |y| ∈ [0.55, 0.80], y sacá el mapa del margen: **dónde se puede montar sin costo**. Agregá también
   el margen en el recto (contra la cara de los postes) y en el cambio de carril, que con 0.75 de ancho ya podría pesar.
2. **El sensor nuevo en `linea.py`**: una o dos cámaras en (x_c, ±y_c) del marco del equipo, cada una con su punto de
   lectura en el piso (x_c, ±y_p). y_p puede diferir de y_c si la cámara mira un poco hacia afuera; parametrizalo. Mismo
   modelo de medición (desvío lateral σ 3 mm, rumbo σ 1°, borde de corte σ 1 cm). **La función de medición del EKF cambia**:
   el desvío lateral de un punto que no está en el eje depende del rumbo. Revisá `update_lineal` y su prueba
   (`percepcion/prueba_ekf_linea.py`), y agregale **un control con el brazo de palanca mal puesto** (x_c con el signo al
   revés): tiene que fallar.
3. **Las líneas nuevas**: donde las lea la cámara y fuera de las huellas de las ruedas en el recto (|y| ≥ ~0.68 del eje
   del equipo, con la cinta y el margen de siempre). Probá al menos dos layouts y elegí con números:
   - **A:** dos cámaras (izquierda y derecha) y una línea por carril, del lado del rack (con el eje del carril a ±0.349,
     cae en ~±1.03 del centro del pasillo, a ~47 cm de la cara de los postes);
   - **B:** una cámara y dos líneas por carril.
   Para cada uno, **los cortes del turno** (la misma regla que ya usás, `TRAMO_MIN` 10 cm), el **% de cinta perdida**
   (hoy 59–61 %: más de la mitad de la cinta son cortes, y eso hay que bajarlo si se puede) y el tramo mediano.
4. **`turno_carril.py --prueba` y `--perdido`** con el sensor nuevo, las mismas filas y **los dos controles** de siempre
   (línea corrida 5 cm de lado, cortes corridos 5 cm a lo largo), más el del brazo de palanca. Una tabla **decía / es**
   contra la del sensor en el eje de carga.
5. **El largo agregado, en la geometría**: sumale el soporte de la cámara (supuesto: 6 × 6 cm, en el x_c y el y_c que
   elijas) a la silueta del turno y del planificador, para que el margen mínimo del turno lo cuente.

## 2 · La marca después del giro

Con la cámara al costado en x_c, al terminar el giro a la bahía la cámara queda en el pasillo, a ~|x_c| del eje de carga
hacia el centro y a ±y_c de la bahía a lo largo del pasillo. **Una marca corta pintada ahí**, perpendicular o en L, frente a
cada bahía, la lee la misma cámara justo al terminar el giro. Da el corrimiento a lo largo del pasillo y el rumbo, que es
el error que deja la odometría en el giro.

- Calculá **dónde cae la cámara al final del giro** para cada bahía (a y b, L y R, los dos sentidos) y si es el mismo
  punto o no. Si no lo es, ¿alcanza con una marca por bahía, o hacen falta dos?
- Modelá la lectura (la posición de la marca en la imagen → x a lo largo del pasillo y el rumbo, σ supuesto 5 mm / 0.5°;
  anotalo como supuesto) y metela al EKF **antes del arrime** (los 7 cm de avance).
- `turno_carril.py --prueba` con y sin la marca: ¿baja el error de las uñas en la bahía, y el rumbo al llegar? Control: la
  marca pintada 5 cm corrida.
- Ojo: la marca también la pisan las ruedas en el giro. Que no caiga en una huella.

## 3 · El ejecutor: el rumbo al llegar y los roces

Lo encontraste vos: **el «rumbo hasta 2° al llegar» es del ejecutor, no de la localización** (decide «llegué» con la marcha
todavía a ~0.21 m/s y sigue rotando por la inercia). Y el roce de **−4.6 cm** al salir de la zona de descarga, más los −2 a
−4 mm de todas las llaves, también son del ejecutor o del plan.

- Arreglá el `Ejecutor` (frenar antes de decidir que llegó, o decidir con la rotación que queda por la inercia; la
  marcha tarda `TAU_V` 0.3 s) para que el rumbo al llegar baje de 2° a algo del orden de lo que sabe el filtro (≤ 0.3°).
- Buscá el roce de la descarga: ¿es del plan (`sim_datos.json` lo deja a 2 cm y el ejecutor se abre) o del ejecutor?
  Arreglalo donde esté.
- Regla: **corré otra vez todas las tablas clave** (`nucleo.py --prueba`, `linea.py --prueba`, `lidar.py --prueba`,
  `turno_carril.py --prueba`) y mostrá que lo que pasaba sigue pasando. Una tabla **decía / es**.

## 4 · La cámara de línea renderizada (Gazebo; solo si ya se reinició)

> **✔ Hecho (07-dic).** `camara_linea.py --prueba`: 23/23 detectadas, 0 falsas en 60 poses; desvío σ 0.05 mm, rumbo
> 0.007°, borde 1.0 mm (muy por debajo de los σ supuestos, que se quedan: el render es ideal). Sin cinta: 0 detecciones.
> Gastada: 15 huecos rellenados, 0 bordes inventados. **Las sombras no se renderizan: ese control no midió nada.** Destapó
> y se corrigió el chasis mal dibujado (`simplificar`). `resultados_superspeed.md`, paso 4.

- Una cámara en Gazebo en el costado del equipo (x_c, y_c del paso 1), a **15–20 cm del piso**, mirando abajo, de 640×480,
  con **luz propia** (un spot o una luz puntual pegada al equipo; anotá cuál).
- Un detector con OpenCV (umbral del amarillo de la cinta en HSV, línea por mínimos cuadrados o Hough) que dé el desvío,
  el rumbo y los bordes de los cortes. **Medí el ruido real contra la verdad de Gazebo** y compará con los σ supuestos
  (3 mm, 1°, 1 cm). Si salen peores, corré otra vez el paso 1 con los σ medidos.
- Controles: sin cinta en el mundo, **cero detecciones** (ni una línea falsa en el piso o en las sombras de las ruedas); y
  una cinta **gastada** (huecos chicos al azar de 1–3 cm, color más oscuro) que siga detectándose sin inventar bordes de
  corte.

## 5 · El L2 con un mapa que no es el mundo

El L2 da **0.0–0.1 cm** en todo. Es sospechoso de lo bueno: **el mapa sale del mismo SDF que renderiza Gazebo**. En el
almacén el mapa nunca va a ser el mundo. Corré `lidar.py --prueba` (geométrico; y `--prueba-gazebo` si ya se reinició) con
un mundo distinto del mapa:

- postes corridos al azar ±2 cm (σ 1 cm), caras del rack ±1 cm;
- un 20 % de los IBC del relleno sacados o agregados, y alguno corrido 10 cm;
- una persona (cilindro de 0.4 × 1.7 m) caminando por el pasillo y otra parada al lado de un poste;
- el L2 a **2.44 m** (sobre la jaula del techo, no a 2.3) y el reparto vertical en sus dos extremos razonables. Mirá la hoja
  del L2: **360° × 96°** no dice cómo se reparte el vertical. Anotá el supuesto.

Tabla: uñas fuera de ±4.5, cree vs real, rechazos del ICP, conteo de postes errado y **PERDIDO falsos** del supervisor.
**Control:** el mismo mundo perfecto tiene que reproducir lo de hoy.

## 6 · `sim/linea.html` con la cámara al costado

Cuando el paso 1 decida el layout, pasalo a `sim/linea.html` (es lo que maje mira en Pages):
- las cámaras dibujadas en el costado;
- las líneas nuevas con sus cortes;
- la marca del paso 2 frente a cada bahía, y lo que lee la cámara al terminar cada giro;
- los márgenes nuevos.

Abrila en Chromium sin pantalla (Playwright ya está), sacá una captura y revisá que no tenga errores en la consola. Commit
del HTML y de la captura.

## 7 · Corrección con fotos del MT 122: x_c −1.0 cae en la batería (06-dic, noche)

> **✔ Hecho (06-dic, 22:45).** Con x_c −0.45: 0/24 fuera, uñas 1.3 cm (−1.0: 1.3). Los dos sentidos de marcha quedan
> parejos, ≤ 1.1 cm de lado en tránsito. La marca cae en y ±0.03, toda pisada (pintada); baja las uñas a 0.6 cm.
> `resultados_superspeed.md`, paso 7.

maje mandó dos fotos: `campo/2026-12-06/mt122_costado_derecho.jpg` y `mt122_culo.jpg`.
- **La del costado es el lado DERECHO.** Las uñas quedan a la derecha de la foto, la rueda de apoyo se ve en la esquina
  del culo, abajo a la izquierda, y el timón y la laptop quedan del otro lado. La foto del culo lo confirma: la consola
  con el timón y el joystick está a la izquierda mirando hacia las uñas.
- **La del culo**: la entrada del operador está en el centro. Además, **el panel verde trasero izquierdo está sacado,
  colgando**: es una tapa de servicio.

**El costado derecho, por tramos.** Es una estimación de la foto, con el compartimento de batería (539 mm) como escala:
±10 cm, con perspectiva.

| Tramo (x desde el eje de carga) | Qué hay | ¿Cámara? |
|---|---|---|
| culo −1.93 → ~−1.25 | carcasa verde del puesto del operador; abajo, la rueda de apoyo | no: carcasa, y del lado izquierdo es una tapa que se saca |
| ~−1.25 → ~−0.71 | **la batería, a la vista en una ventana del bastidor, con su conector colgando**. Casi seguro que se cambia por este costado | **no** |
| ~−0.71 → torre (−0.22) | columna del bastidor y base del mástil: fierro fijo, sin tapas | **sí** |
| torre → +0.26 | la pata, hasta la rueda de carga | — |

**Tu x_c = −1.0 cae en la ventana de la batería.** La zona nueva es **x_c −0.25 a −0.65**: la columna del bastidor y la
base del mástil. Es estructura fija, no tiene puertas, el operador no pasa por ahí, y la pata que tiene adelante la
protege cuando va con las uñas adelante. Tu paso 1.1 ya dice que entre −0.2 y −1.4 no cuesta margen. **maje (06-dic): la ventana de la batería está en los dos costados.** El tramo de la
batería queda descartado de los dos lados, y la columna fija es el lugar de las dos cámaras del layout C, una por costado.

Qué hacer:
1. `turno_carril.py --prueba` y `--perdido` con el layout C y **x_c = −0.45**, más −0.30 y −0.60 para ver la
   sensibilidad. Una tabla decía (−1.0) / es, con los controles de siempre, incluido el del brazo al revés.
2. **El brazo cambia de lado respecto de la motriz** (x −1.688). Con −1.0 la cámara quedaba a 0.69 m de la rueda que
   dobla; con −0.45 queda a 1.24 m. Revisá el seguimiento de la línea en los dos sentidos de marcha: con las uñas adelante
   la cámara va delante; con el culo adelante, atrás.
3. **La marca del paso 2 se mueve:** al terminar el giro, la cámara queda a ~0.45 m del eje de carga hacia el centro del
   pasillo, no a 1.0. Recalculá dónde cae, si sale de las huellas y si sigue bajando las uñas.
4. `sim/linea.html`: x_c −0.45 como valor por defecto, una nota de por qué (batería), captura nueva.

## Lo que hay que preguntarle a maje (anotalo, no lo inventes)

- ~~¿De qué lado sube el operador?~~ **Contestado por maje (06-dic): el operador entra por el culo.** Es otra razón
  para no poner nada en el culo (estorbaría la entrada y se golpearía con los pies), y deja libres los costados.
- **Contestado en parte (fotos, 06-dic):** del costado derecho, ver el paso 7. ~~Falta una foto del costado izquierdo~~ **la
  ventana de batería está en los dos costados (maje)**; falta confirmar la columna fija del izquierdo y las medidas culo → borde de la
  ventana de batería → cara del mástil, más la altura de la columna al piso.
- El **costado del capó** del EDR18N2 entre x −0.3 y −1.75: ¿qué hay ahí? ¿Se saca la batería por un costado (la tapa)?
  La cámara no puede ir en una tapa que se abre para cambiar batería; si la batería sale por un lado, va del otro (y
  eso decide entre el layout A y el B del paso 1).
- La **altura del borde inferior del capó** al piso en ese tramo, para el soporte.

## Al terminar

En `CLAUDE.md`, la tarea **G** con «✔» y una línea de resultado (dónde va la cámara, cuánta cinta se pierde, uñas fuera de
±4.5 con la línea nueva, y el rumbo al llegar con el ejecutor arreglado). Commit + push a `main`.

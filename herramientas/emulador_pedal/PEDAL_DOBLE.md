# El pedal doble: los dos pedales, en el MT 122 (02-dic-2026)

**Para el Claude de campo (i3) y maje.** En el MT 122 el equipo **no se mueve si no están pisados los dos pedales**
(maje, 02-dic). El emulador de `LEEME.md` solo hace la mitad: emula el **cilindro** (`XS160` pines 1–4). La otra
mitad es la **caja** (pines 5–10), que se había dejado fuera. Este documento es para diagnosticarla. Se hace solo
**escuchando y midiendo**: no se corta ni se desenchufa nada (equipo ajeno, `docs/25`).

## Qué cambia

| Decía | Es | Qué lo tumbó |
|---|---|---|
| «La caja (pines 5–10) queda fuera: sería el sentido de marcha por pedal (`1.13`, válido en 0/0)» (`LEEME.md`, `docs/24` del 16-nov) | **la caja también es hombre muerto, o el Master la exige igual**. El emulador tiene que «pisar» los dos | maje en el MT 122: sin los dos pisados no se mueve. Ya lo había dicho Miguel el 19-oct («hay que pisar ambos», `herramientas/componentes/LEEME.md`), y se dejó de lado por una lectura del manual |

**Lo que dice el manual, releído** (`pdftotext` del manual de servicio):

- **`6.29.5`**: «El parámetro *Modelo de camión* no coincide con las entradas **"Interruptor de hombre muerto 1"** y
  **"Interruptor de hombre muerto 2"**». **El Master tiene dos entradas de hombre muerto.** Lo más probable es que
  el cilindro sea la 1 y la caja la 2.
- **`1.06`**: cada interruptor de seguridad es un **NC + NA**. Solo valen 0/1 y 1/0; con 0/0 o 1/1 durante 500 ms
  salta el evento y el equipo frena. El cilindro ya cumple esto con sus dos salidas complementarias (blanco/negro).
- **`9.18.2`**: «Prueba de encendido: interruptor de pie presionado durante el encendido → error». **Nunca encender
  con un pedal pisado.** Vale igual para el emulador: tiene que arrancar «suelto».
- **`1.13`** (sentido de marcha por pedal doble) **no se descarta del todo**: la parte de marcha de la prueba 1 lo
  contesta (si los dos pedales son presencia, el sentido lo sigue dando el multipiloto).

## El día del taller — la lista corta (03-dic)

Tres lugares, en este orden. **Todo es mirar, escuchar y medir voltajes**: no se desenchufa nada del 122 y no se
puentea nada en ningún equipo. **Nunca encender con un pedal pisado** (`9.18.2`).

**Llevar:** multímetro, agujas finas o puntas de retro-sondeo, caimanes, cinta y marcador (etiquetas A / B), **un
imán** (de refrigeradora sirve), linterna, el celular, y **el `51297587` de la casa** (cilindro + caja).

### 1 · En el 122, con el pedal que funciona (~30 min)

1. **Mirar debajo de las dos placas** con la linterna y foto de cada una: ¿qué tiene la placa frente al cilindro?
   ¿Una chapa de acero, **un imán**, un reflector, nada? Eso contesta qué detecta el cilindro, y por qué el de la
   casa no reaccionó al destornillador (16-nov). Lo mismo frente a la caja.
2. Etiquetar **A** (la placa del cilindro) y **B** (la de la caja).
3. **Escuchar el bus**: flashear `escucha_can.ino` en el ESP (después se vuelve a `teleop_wasd`), multipiloto real
   conectado, `py grabar_can.py COM6 921600 pedal_doble` (prueba 1 de abajo). Escribir en cada paso lo que dice la
   pantalla.
4. **Voltajes del `XS160`** por detrás, si se llega (prueba 2 de abajo). Si no se llega, no se fuerza.

### 2 · En el EDR del taller (el de El Aula, fuera de operación), con el `XS160` suelto (~15 min)

Es nuestro: acá sí se enchufa.

1. **Conector suelto, llave ON, sin nada enchufado:** los 10 pines contra el **negativo de batería** y contra el
   pin 3. Es el paso 1 de `LEEME.md` («En el equipo — orden») que quedó pendiente: dice qué pines alimenta el equipo
   (¿12, 24, ~40 V?) y si las salidas tienen voltaje propio (→ 47 k) o 0 V (→ directo).
2. **El `51297587` de la casa enchufado**, llave ON **sin pisar**, sin pedir movimiento: anotar los eventos de la
   pantalla. Después, el imán (o lo que tenga la placa del 122) frente al cilindro y frente a la caja: ¿cambia algo?
3. Si se puede escuchar el bus de este equipo (mismo DB9), el mismo guion `pedal_doble` usando el imán como «pie».

### 3 · El sensor de la casa, en la mano (~10 min)

Con el 122 visto, repetir la prueba alimentada del 16-nov (12 V, 100 Ω en el café, negra en el azul) **con lo que
tenga la placa del 122**: si es un imán, por los dos polos. Si el blanco y el negro se invierten, el cilindro **no
estaba roto**: le faltaba su objetivo (la placa). La caja, **solo si el paso 2.1 dijo qué pines son + y −**.

## La caja en el banco, ya (02-dic, en el escritorio de maje)

La caja tiene una tarjeta con electrónica a la vista (foto `sensor_pedal_13nov.jpg`: dos o tres integrados, sin
pulsador ni palanca). **Es un sensor sin contacto**, igual que el cilindro, no un interruptor. El manual habla de un
«bloque de seguridad doble pedal» con **canal A y canal B** (`7.02.42`): la caja puede traer dos canales.

Mismo método que el cilindro (13 a 16-nov), con los mismos topes de corriente:

**B0 · Mirar (2 min).** Foto de las dos caras. ¿Tiene LED? ¿Cuál es la cara que «mira» la placa del pedal (la lisa,
sin tarjeta)? ¿Algún imán pegado o un hueco donde iba uno?

**B1 · Ohmios, sin alimentar (15 min).** Los 15 pares de 5–10, en **las dos polaridades** (rojo del multímetro en
la fila, negro en la columna), escala 200 k; si da «1», probar en 2 M. Puntas fijas con caimanes (el 13-nov una
punta suelta tocó el pin de al lado).

| rojo ↓ · negro → | 5 café | 6 amarillo | 7 negro | 8 verde | 9 naranja | 10 rojo |
|---|---|---|---|---|---|---|
| 5 café | — | | | | | |
| 6 amarillo | | — | | | | |
| 7 negro | | | — | | | |
| 8 verde | | | | — | | |
| 9 naranja | | | | | — | |
| 10 rojo | | | | | | — |

**Qué buscar:** un pin con **la misma resistencia a otros dos** (en el cilindro fueron 47 k del café a cada salida):
ese pin es el + y los otros dos, salidas. Si aparece **dos veces**, son dos canales (A y B).

**02-dic, B1 parcial (maje), desde el 5 (café):** 5–6 **47 k**, 5–8 **47 k**, 5–9 **47 k**, 5–10 **47 k**, 5–7 **abierto**.

**Lectura (hipótesis, igual que el cilindro):** **5 café = +**, con 47 k a **cuatro salidas** (6 amarillo, 8 verde,
9 naranja, 10 rojo), y **7 negro = −** (abierto en ohmios, como el azul del cilindro con el sensor apagado). Cuatro
salidas = **dos canales de NC + NA** (el canal A y B del `7.02.42`). **Ojo:** en la caja el negro sería el −; en el
cilindro el negro es una salida. Contexto (maje, el chino): la caja funciona; lo que falla es el cilindro, al que le
falta la punta. Y cada pedal lleva uno: el cilindro bajo uno, la caja bajo el otro.

**Predicciones que la pueden tumbar:** entre dos salidas cualesquiera (6–8, 6–9, 6–10, 8–9, 8–10, 9–10) **94 k**;
el 7 contra todos, abierto en ohmios; en modo diodo **5–7** sube y se va a «1» (el capacitor).

**02-dic, B1 completo (maje): se cumplieron las tres predicciones de ohmios.** Las seis parejas de salidas dan
**94 k** (6–8, 6–9, 6–10, 8–9, 8–10, 9–10) y el 7 da abierto contra 6, 8, 9 y 10. No hay dos salidas unidas por
dentro: **cuatro salidas independientes, cada una con 47 k al café**. Falta el modo diodo 5–7 y la prueba alimentada.

| | 5 café | 6 amarillo | 7 negro | 8 verde | 9 naranja | 10 rojo |
|---|---|---|---|---|---|---|
| 5 café | — | 47 k | abierto | 47 k | 47 k | 47 k |
| 6 amarillo | | — | abierto | 94 k | 94 k | 94 k |
| 7 negro | | | — | abierto | abierto | abierto |
| 8 verde | | | | — | 94 k | 94 k |
| 9 naranja | | | | | — | 94 k |

**02-dic, B2 (maje):** continuidad 5 (rojo) → 7 (negro): **una lectura que flashea y después abierto**. Es el capacitor
de la alimentación cargándose, como el café–azul del cilindro (13-nov). **5 = +, 7 = −, todavía como hipótesis**
(maje: un solo destello puede ser un mal contacto; los colores calzan). **Controles, antes de B4:**
(1) repetir enseguida, misma polaridad → **no** tiene que destellar (el capacitor ya está cargado); (2) puentear 5 y 7
con un cable 2 s (descarga) y repetir → **vuelve** a destellar; (3) al revés (rojo en 7, negro en 5) → destella también
(descarga y carga al revés). Si destella siempre igual, o nunca más, no era un capacitor. (4) Lo que decide de verdad:
**10 kΩ en las dos polaridades** (≤ 1.2 mA, no daña): la buena consume (varios voltios en la resistencia), la
invertida casi nada o una juntura.

**B2 · Modo diodo (10 min).** Los mismos pares, las dos polaridades. Lo que importa: **una lectura que sube y se va a
«1» en un segundo** (en el cilindro, café–azul, ~1600 mV): es el capacitor de la alimentación, y marca el par + / −.
Un número fijo de 0.4–0.8 V es una juntura (salida contra − o +).

**B3 · ¿Comparte algo con el cilindro? (5 min).** Continuidad del pin 1 (+ del cilindro) y del 3 (−) contra cada pin
de 5–10. Si el − o el + es común, se ve acá.

**B4 · Alimentada, solo con un par + / − candidato.** Igual que el cilindro: fuente a 12 V, **10 kΩ en serie** en el +
(≤ 1.2 mA: no daña aunque la polaridad esté al revés), medir la caída en la resistencia; después 1 kΩ; después
100 Ω **subiendo la fuente desde ~7 V** (si la caída pasa de 3 V, bajar y parar). Con 100 Ω, cada pin que sobra
contra el −:

| Pin | Nada enfrente | Acero (destornillador) | Imán, un polo | Imán, el otro | Mano |
|---|---|---|---|---|---|
| | | | | | |

**02-dic, B4 (maje, DROK a 11.9 V, + por R al 5, − al 7):**

| R en serie | caída en R (a) | sensor 5–7 (b) | a + b | corriente | la caja «parece» | el cilindro (16-nov) |
|---|---|---|---|---|---|---|
| 10 kΩ | 9.6 V | 2.3 V | 11.9 | 0.96 mA | 2.4 kΩ | 9 V / 2.8 V, 0.9 mA |
| 1 kΩ | 5.47 V | 6.60 V | 12.07 | 5.5 mA | 1.21 kΩ | 5.3 V / 6.67 V, 5.3 mA |
| 100 Ω | 0.96 V | 11.0 V | 11.96 | 9.6 mA | 1.15 kΩ | 0.94 V / 11.22 V, 9.4 mA |

**Con 100 Ω prenden dos luces en la cara de la caja** (el cilindro prendía una). **Salidas, nada enfrente, negra en el 7:**
**8 verde 10.6 V · 10 rojo 10.6 V · 6 amarillo 0.7 V · 9 naranja 0.7 V.** Dos altas y dos bajas: un estado válido por
canal (si las parejas son una alta con una baja). Qué pin va con cuál, todavía no se sabe: lo dice el estímulo que
invierta un solo canal.

**02-dic, el estímulo (maje):** la cara **trasera** de la caja tiene **dos círculos incrustados**, uno en cada punta. Una
pinza de cromo-vanadio (acero) contra un círculo **ilumina más una luz** e invierte **un par** de salidas; contra el
otro círculo, la otra luz y el otro par. **Suelto (sin acero): 8 y 10 en 10.6 V, 6 y 9 en 0.7 V. Pisado (acero en los
dos): 6 y 9 en ~11 V, 8 y 10 en 0.7 V.** Es la caja **sana**, dos canales con salidas complementarias que detectan el
acero de la placa. Falta anotar qué dos pines invierte cada círculo (las parejas). Lo que le falta al cilindro es lo
mismo: su cara, la que ve el acero.

| Salida | Suelto | Pisado |
|---|---|---|
| 6 amarillo | bajo (0.7) | alto (~11) |
| 8 verde | alto (10.6) | bajo (0.7) |
| 9 naranja | bajo (0.7) | alto (~11) |
| 10 rojo | alto (10.6) | bajo (0.7) |

**Para el emulador:** no se puede dejar la caja «pisada» fija: el `9.18.2` da error si el pie está pisado **al
encender**. Tiene que arrancar suelta y pisar después, igual que el cilindro: **4 contactos más** (un módulo de relé
de 4 canales activo en alto), con el `IN` junto al GPIO27 del cilindro. Cada salida a su propio contacto (no unir
salidas de canales distintos). Alto por 47 k al pin 5, bajo directo al 7, como el cilindro (1 y 3).

**Alternativa sin más relés (maje): los dos módulos del cilindro mandan también la caja, por diodos.** Cada salida de
la caja con **su propia 47 k al pin 5** y un **diodo (1N4148) hacia la salida del cilindro que tiene el mismo estado**:
ánodo en la salida de la caja, cátodo (la banda) hacia el cilindro.

```
pin 5 ──[47k]──┬── pin 6  ──▶|──┐
pin 5 ──[47k]──┴── pin 9  ──▶|──┴── pin 2 (blanco: bajo suelto, alto pisado)
pin 5 ──[47k]──┬── pin 8  ──▶|──┐
pin 5 ──[47k]──┴── pin 10 ──▶|──┴── pin 4 (negro: alto suelto, bajo pisado)
```
(cada salida de la caja con su 47 k y su diodo propios; las líneas `┬┴` solo agrupan el dibujo, **6 y 9 no se unen**
entre sí antes de sus diodos.)

- Suelto: el 2 está en el − → 6 y 9 quedan en **0.7 V** (lo mismo que da la caja real); el 4 alto → 8 y 10 altos.
- Pisado: el 2 alto → los diodos de 6 y 9 no conducen, quedan altos por su 47 k; el 4 en el − → 8 y 10 a 0.7 V.
- Con el relé muerto, todo suelto (a prueba de fallas, y el `9.18.2` no salta al encender).
- **Condición: el pin 3 y el pin 7 tienen que ser el mismo − del equipo** (los bajos de la caja salen por el 3). Se
  mide en el conector suelto del EDR del taller: 3 ↔ 7 continuidad con llave OFF, y 0 V entre ellos con llave ON.
  Si no son el mismo, esto no sirve y van los 4 contactos.
- Un relé pegado deja mal el cilindro **y** la caja a la vez: el equipo ve combinación inválida y para.
- **Banco antes:** DROK + a los pines 1 y 5, − a los 3 y 7, conmutar con 5 V a mano y medir las seis salidas.

**Consume: 5 = + y 7 = − quedan medidos**, no solo deducidos. Casi igual que el cilindro en el mismo escalón.

Que dos pines se inviertan con algo = un canal NC + NA como el cilindro. Si no cambia con nada, igual que el cilindro:
el objetivo está en la placa del pedal, y lo dice mirar el 122 (paso 1.1 de abajo).

## El conector del sensor, identificado (02-dic, foto de maje)

El enchufe del lado del sensor dice **`1-965423-1`** (TE Connectivity, **Junior Power Timer**, 10 vías, 2 filas,
paso 5 mm, **macho, terminación por soldadura**). Etiqueta Jungheinrich `XS160`. Del lado del equipo va la carcasa
hembra `SAAB 6114013` (19-oct). **Para el emulador se compra el mismo `1-965423-1`**: se le sueldan los cables (o los
puentes 2–6–9 y 4–8–10) y se enchufa en el equipo sin tocar su conector. ~USD 2.7 la unidad (DigiKey, RS, Farnell);
en Honduras no aparece en tiendas locales: DigiKey/Mouser con envío, o casillero. El mate hembra de 10 vías podría ser
el `1-963214-1` (sin confirmar). Alternativas: pedir un `51297587` nuevo por Montasa (trae el conector y el cilindro
sano), o cortar los cables del sensor viejo a ~10 cm de cada sensor y usar su enchufe (irreversible para el cilindro,
que igual no sirve; la caja se puede volver a empalmar).

## Decidido (02-dic, maje): el conector del sensor viejo, con puentes

- **Detectando = pisado.** El pedal no tiene mecanismo que aleje la placa del sensor al pisar: pisar acerca el acero.
  La caja con acero sube el brillo e invierte las salidas.
- **El LED del cilindro solo prende cuando detecta** (maje, 03-dic). Prendido en el banco sin nada enfrente = trabado en «detectando».
- **El cilindro quedó trabado en «detectando»** (LED brillante; un inductivo con la bobina rota se lee como
  detectando): blanco (2) alto, negro (4) bajo = **pisado**.

| Estado | 2 blanco | 4 negro | 6, 9 | 8, 10 |
|---|---|---|---|---|
| suelto (relés sin bobina) | bajo | alto | bajo | alto |
| pisado | alto | bajo | alto | bajo |

Coincide con el emulador del cilindro tal como está (sin bobina = blanco bajo, negro alto = suelto). **Puentes:
2–6–9 y 4–8–10.** Alto «directo» del pin 1 (sin 47 k: cada nodo alimenta tres entradas), bajo al pin 3; 5 y 7 sin
conectar (3 y 7 dan continuidad al negativo de batería en el equipo). Miguel autorizó llevarse el conector: se
cortan los cables de los sensores y se usa su enchufe. **Recomendado:** los 10 hilos a una bornera y los puentes en
la bornera, para poder cambiarlos sin resoldar.

## En el MT 122, antes de los giros (~15 min, sin desenchufar nada)

Con el pedal **conectado**, midiendo por detrás del conector (aguja fina o punta de retro-sondeo pegada al hilo; el
Junior Power Timer no es sellado). Llave ON, **sin pisar al encender** (`9.18.2`). Punta negra en el **pin 3**.

| Medida | Nada pisado | Los dos pisados | Esperado |
|---|---|---|---|
| pin 1 (+) | | — | **el número que decide los relés**: ≤ 30 V → los SRD; 40–48 V → relé de 60 V DC |
| pin 5 (+) | | — | igual que el 1 |
| pin 7 | | — | 0 V (3 y 7 el mismo −) |
| pin 2 blanco | | | bajo / alto |
| pin 4 negro | | | alto / bajo |
| pin 6 y 9 | | | bajo / alto |
| pin 8 y 10 | | | alto / bajo |

Si las filas 2–10 dan eso, la tabla del emulador queda **confirmada con los sensores reales** (2–6–9 / 4–8–10 y
suelto = sin bobina). De ahí, un solo viaje a C&D con el voltaje ya sabido.

## El + del sensor: 13.8 V (dato de maje, 03-dic)

maje: **13.8 V** (el + que da el equipo al sensor; de una medición anterior, con llave ON). Falta anotar en qué equipo,
qué pines exactos y si fue con el sensor conectado. **Con 13.8 V los módulos SRD (30 V DC) sirven tal cual**; la 15 k
deja pasar < 1 mA. Se confirma en el 122 de pasada (pin 1 contra 3), pero ya no bloquea nada.

## ⚠ El voltaje del equipo NO está medido (03-dic)

| Decía | Es | Qué lo tumbó |
|---|---|---|
| «el equipo da 12 V máx» al sensor | **12 V es lo que elegimos para el banco** (13-nov, `docs/24`: «café a +12 V por 100 Ω»), dentro del rango típico de estos sensores (10–30 V). Nunca se midió en el equipo; la sección C de `campo/2026-11-21/EQUIPO_HOY.md` quedó sin llenar | maje preguntó de dónde salía el 12 |

**Primero en el EDR del taller, antes de enchufar el emulador:** conector suelto, llave ON, punta negra en el pin 3:
pin 1 (y 5) = el + del sensor; 2, 4, 6, 8, 9, 10 = ¿0 V o voltaje propio?; 7 = 0 V. Si el 1 da ~40 V (batería), los
módulos SRD (30 V DC) quedan fuera de especificación: cambiar de relé antes de enchufar. Con 12 o 24 V sirve lo armado.

## Lo que hay que saber

1. ¿Qué placa es la del **cilindro** (A) y cuál la de la **caja** (B)? Foto de cada una desde arriba y desde abajo.
2. ¿El equipo deja **algo** con un solo pedal (elevación, marcha)? ¿Qué aviso sale con A solo y con B solo?
3. ¿Qué tramas del bus cambian con A, con B y con los dos? (el 23-nov se pisaban juntos: `207` b0 bit `08`).
4. **Los pines 5–10**: cuál es +, cuál es −, cuáles son salidas y qué hacen con B suelto y pisado.

## Prueba 1 · el bus (escuchar, no se toca el pedal)

El montaje del **23-nov**: la cadena CAN aislada al DB9 con **`escucha_can.ino`** (LISTEN_ONLY) y el **multipiloto
real conectado normal**. El teleop no hace falta: maje maneja con el multipiloto real.

```
llave ON (sin pisar nada mientras arranca) → esperar a que la pantalla esté lista
cd C:\Users\rodm_\Desktop\tata_repo\herramientas\can
py grabar_can.py COM6 921600 pedal_doble
```

- Son 19 pasos, con Enter al empezar y Enter al terminar. **En cada paso, escribí lo que dice la pantalla** (texto +
  Enter = marca libre): el aviso de hombre muerto (`E1903`), `E0106`, `E0113`, o nada.
- Los pasos «MARCHA» y «ELEVACION» son **toques de 1 s en tortuga**, rueda recta y nadie a menos de 2.5 m. Sirven para
  saber si un solo pedal habilita algo.
- Después: `py descifrar.py logs\escucha_equipo_<fecha>.log` y anotar qué bits cambian con A solo, con B solo y con
  los dos.

**Control:** el paso «referencia final» tiene que dar las mismas tramas que «referencia nada». Si no, algo quedó
enganchado: anotalo antes de seguir.

## Prueba 2 · los pines del `XS160`, con el pedal conectado

**Solo si se llega a los pines por detrás sin desenchufar** (puntas de retro-sondeo o una aguja fina por el sello).
Si no se llega, no se hace: la prueba 1 ya contesta lo principal. Llave en ON, sin pedir marcha.

- **Punta negra en el pin 3 (azul)**. Antes, una vez: **pin 3 contra el negativo de batería** (tiene que dar ~0 V).
- Pisar recién con la pantalla lista: nunca encender pisando (`9.18.2`).

| Pin | Color | Nada pisado | Solo A | Solo B | A + B | Lectura |
|---|---|---|---|---|---|---|
| 1 | café | | | | | + del cilindro |
| 2 | blanco | | | | | salida del cilindro |
| 4 | negro | | | | | salida del cilindro |
| 5 | café | | | | | |
| 6 | amarillo | | | | | |
| 7 | negro | | | | | |
| 8 | verde | | | | | |
| 9 | naranja | | | | | |
| 10 | rojo | | | | | |

**Cómo se lee:**

- Un pin **fijo, igual al pin 1**, en los cuatro estados: es el + de la caja.
- Un pin **fijo en ~0 V**: es el − de la caja. Comprobar con continuidad al pin 3, llave OFF.
- **Dos pines que se invierten con B** (uno alto y el otro bajo, y al revés): es el mismo esquema que el cilindro (NC
  + NA). Es lo más probable por `6.29.5`.
- **Pines que cambian con A**: entonces la caja también lee la placa A, o los dos sensores comparten algo.
- Un pin que no cambia con nada y no es + ni −: anotarlo. Puede ser un tercer canal o una salida muerta.

**Control:** en los pines 2 y 4 (el cilindro) tiene que salir lo que ya se sabe: uno alto y el otro bajo, y se
invierten con A. Si no se invierten, la punta no está haciendo contacto y las lecturas de la caja no valen.

## Qué decide

| Si sale | El emulador |
|---|---|
| La caja es **otro NC + NA** (dos salidas que se invierten con B) | **Dos módulos de relé más**, con el mismo cableado que el cilindro, a los pines de la caja. Los cuatro `IN` juntos al GPIO27: el mismo latido, paro y watchdog. Sin bobina = los dos «sueltos». Es lo más barato |
| La caja tiene **una sola salida** | Un módulo más. El `1.06` no aplicaría a ella: confirmar en el equipo que no salte |
| La caja **es sentido de marcha** (A + B mueve en un solo sentido, o cambia el sentido) | Se replantea: el sentido sale hoy del multipiloto y del nodo 2 falso, y el `1.13.2` salta con dos fuentes |
| Con un solo pedal **eleva pero no anda** | Anotarlo: no cambia el emulador, pero sí qué se puede probar con un pedal |

**Lo que no se hace:** puentear la caja ni el cilindro «para ver si anda». Un puente sin el diagrama da 0/0 o 1/1, y el
`1.06` del cilindro solo se borra reiniciando. En un equipo ajeno, eso es una falla enganchada.

**El banco va después, no antes:** maje tiene en casa el `51297587` que se sacó del equipo canibalizado, con su caja.
Con los pines 5–10 identificados en el 122, la caja se prueba en el banco igual que el cilindro (`LEEME.md`,
«Pruebas en el banco»). Sin el pinout no se alimenta nada.

## Resultados

*(llenar el día de la prueba: equipo, fecha, qué placa es A, la tabla, los bits de `descifrar.py`)*

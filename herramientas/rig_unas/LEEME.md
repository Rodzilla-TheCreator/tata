# Opciones de montaje (27-dic): `OPCIONES_MONTAJE.md`

Cada sensor tiene 2–3 lugares y todos montan con rosca de 1/4" en bases magnéticas, brazos y pinzas. Se elige en el
sitio en minutos. **El pod va en el respaldo** (maje: las uñas cambian, 1.06 en el 122 y 1.20 en RETHINK).

# Diagrama (23-dic): `donde_va_cada_sensor.png`

Costado, arriba, y quién manda y quién corta. **La regla:** el pod le habla directo al ESP del rig; los lazos de la
hidráulica se cierran en el ESP; un dato de más de 100 ms pone la hidráulica en neutro, con rearme manual. Detalle en
`herramientas/rig/tarea_firmware.md`, «Agregado (23-dic)».

# DECISIÓN v3 (23-dic-2026, maje: «el mástil es un vergueo»): ningún cable nuevo por el mástil

**Ajusta la v2 en DÓNDE van las cosas.** Los sensores siguen siendo los mismos (láser, ToF, MPU, cámara + LED). Lo que
cambia: **nada nuestro viaja por el mástil ni por las tijeras**, salvo lo que ya va por el arnés de la cámara.

```
            carro (sube)  ── banderita lateral, por fuera del perfil del mástil
                 │                  ▲
   pantógrafo ───┤                  │ haz del láser, vertical, por FUERA del mástil
                 │                  │
   [pod en la uña]                  │
   cámara+LED+MPU+ToF+ESP32-C3      │
     │  (arnés de cámara: video + 12 V, el que ya trae el equipo)
     │                              │
  ───┴──────── chasis ──────── [láser mirando ARRIBA] ── [caja del rig]
```

| Qué | Dónde | Cables |
|---|---|---|
| **Altura** | **el láser en el CHASIS, al pie del mástil, mirando hacia ARRIBA** a una banderita lateral del carro (unos 15 × 15 cm, blanca mate), por fuera del perfil del mástil | **un cable corto en el chasis**, hasta la caja del rig. Nada sube |
| Extensión, inclinación, alineación | el pod de las uñas (ToF + MPU + cámara + LED + ESP32-C3) | **solo el arnés de la cámara**: video + 12 V. Los datos de la ToF y del MPU van por ESP-NOW |

- **Por qué hacia arriba:** el láser no se mueve, y el carro sube derecho porque en el EDR el mástil no se inclina (se
  inclina solo la placa de las uñas). Con carga arriba el mástil flexa unos cm: por eso la banderita es de 15 cm y no de
  5. **A verificar:** que haya una línea libre del chasis al carro, por fuera del mástil, en todo el recorrido (sin
  mangueras ni cadenas en el camino), y dónde se pega la banderita. Una foto del costado del mástil y del carro lo
  resuelve.
- **Si el equipo no trae el arnés de la cámara:** el pod va con batería propia (18650, se cambia a diario) y el video
  sin cable (transmisor analógico de 5.8 GHz, el que se usa en drones, con su receptor a la capturadora). Igual no
  cruza ningún cable. Más riesgo: interferencia entre racks y la carga de la batería. Es el plan B.

---

# DECISIÓN v2 (23-dic-2026, maje): se mide todo, nada «hasta el tope»

**Manda sobre la DECISIÓN de abajo, que queda tachada.** maje: «mover hasta tope» y «la altura no importa» no son
profesionales ni robustos. Se mide la posición de verdad, siempre.

| Qué | Sensor | Dónde | Por qué así |
|---|---|---|---|
| **Altura de las uñas** | **láser de distancia de haz angosto** (módulo UART de ~40 m, del tipo telémetro; ±1–3 mm según el fabricante, **a verificar en el banco**) | en el **carro de elevación**, mirando **hacia abajo, a lo largo del mástil**, a una placa blanca mate en el chasis, al pie del mástil | mide la altura del carro directo, de 0 a 7 m, sin importar el pantógrafo ni la carga, y sin el piso de por medio (que cambia: patas, rack, IBC) |
| **Extensión del pantógrafo** | **ToF VL53L1X** | en el pod de las uñas, mirando hacia atrás a una banderita de ~30 cm en el carro, por fuera de las tijeras | 0–1.07 m directo, a 25 Hz |
| **Inclinación** | **MPU6050** | en el pod de las uñas | nivelar a ±0.25° |
| **Alineación con el IBC** | cámara + LED | en el pod de las uñas | lateral, altura y distancia contra los huecos |

**Cómo encajan:**
- **Las dos medidas de altura se cruzan.** El láser es la medida. La bomba integrada (`0x187`, como lo hace el
  Maestro) y el interruptor de elevación libre son el control. Si no coinciden, para y avisa.
- **Dejar:** baja hasta la altura del nivel (catálogo + rack) más unos cm, y el último tramo despacio hasta que el
  láser deja de bajar: ahí apoyó. No es «hasta abajo y ya».
- **Pantógrafo:** se manda a la extensión que se quiere y se corta por la ToF. **El tope mecánico no se usa como
  medida.**
- **Lo que el láser del carro no ve:** cuánto se doblan las uñas y el mástil con carga. Eso lo corrige la cámara al
  tomar, y al dejar en N2+ queda por medir (superspeed estimó 3–8 cm en N3).

**Para ponerlo y sacarlo como el resto del rig:** el láser va en una caja con imanes en el carro, y la placa con imanes
en el chasis. El cable sigue al de la cámara por el mástil. La ToF y el MPU van dentro del pod.

**Alternativa del láser, si en el banco no da la precisión:** un encoder de hilo de 8 m, del chasis al carro. Es el
estándar industrial para altura de elevación, pero el hilo queda expuesto.

---

~~DECISIÓN (23-dic-2026): los sensores del pantógrafo y las uñas~~ *(tumbada por la v2)*

**Manda sobre todo lo de abajo**, que queda como el camino que llevó acá.

| Pieza | Qué es | Para qué |
|---|---|---|
| **El pod de las uñas** | una carcasa con imanes sobre la uña izquierda, con un cable (el de la cámara) que va por el mazo del pantógrafo | todo lo de abajo va adentro |
| Cámara | analógica PAL, 12 V, ~50° (`percepcion/camara_unas_fabrica.md`) | alinear con los huecos antes de entrar |
| LED | blanco difuso, 12 V, en paralelo con la cámara | la misma imagen siempre; ver adentro de la base |
| **MPU6050** | con un ESP32-C3 adentro del pod, alimentado de los 12 V de la cámara; manda por ESP-NOW al ESP del rig | (1) **la inclinación**, para nivelar, con el equipo quieto; (2) **el pantógrafo: arrancó, para qué lado, y el golpe del tope** |

**Nada más en el pantógrafo.**
- El pantógrafo siempre va a un extremo: se manda extender o retraer hasta que el MPU ve el golpe del tope, con un
  tiempo máximo de respaldo.
- **La altura no hace falta en N1**: para dejar se baja hasta el piso.
- **La ocupación la dice el catálogo.**
- Afuera: la ToF, el giroscopio en el brazo, el AS5600 y el encoder de hilo.

**La única prueba que puede cambiar esto** (en el taller, cuando haya un EDR): 10 extensiones y 10 retracciones. Si
el golpe del tope se distingue de la vibración de la bomba en las 20, queda así. Si no, se suma **la ToF (VL53L1X) en
la placa, mirando atrás a una banderita de ~30 cm en el carro**, y nada más.

---

# El rig de las uñas: cámara + ToF → la laptop (17-dic-2026)

> **18-dic: a RETHINK no se va a grabar** (`docs/26`, «Regla»). Donde abajo dice «en RETHINK», léase **«en el
> taller, con un EDR del taller»**: el rig, la grabación y el lector son los mismos. Lo de tomar el video de la cámara
> de fábrica de RETHINK con una Y queda descartado.

~~Para ir a **RETHINK con lo que hay**:~~ se monta en un equipo del cliente sin tocar nada (`docs/25`, nivel «escuchar»), el
operador trabaja normal, y nosotros **grabamos**: el video de la cámara de las uñas, la extensión del pantógrafo (ToF)
y, si se puede, el bus en LISTEN_ONLY. Todo se analiza después en superspeed. **No se manda nada al equipo. No se toma
energía del equipo**: todo va con batería propia.

## Qué lleva

| Pieza | Cuál | Para qué |
|---|---|---|
| Cámara de las uñas | analógica PAL a 12 V, **~50° horizontal** (como la Jungheinrich 50434861 o la Orlaco CFMC, `percepcion/camara_unas_fabrica.md`). Si es genérica: lente de **3.6–4 mm en 1/3"** (~60°). **No una de reversa de 120°+** | ver los huecos y la viga |
| Capturadora | USB de video compuesto (RCA amarillo) **que aparezca como webcam (UVC)**, sin driver: así la abren OpenCV y ffmpeg igual que la C920 | video a la laptop |
| 12 V para la cámara | power bank USB-C PD + **disparador PD a 12 V** (cable «PD trigger 12V»), o un pack de 3 celdas 18650 con su BMS | no tocar la batería del cliente |
| ToF | **VL53L1X** (Pololu o clon con regulador), en el **carro** (ver abajo) | la extensión del pantógrafo |
| ESP32 | uno suelto, con `tof_unas/tof_unas.ino` | lee la ToF y la manda por USB |
| Montaje | imanes de neodimio con gancho, abrazaderas plásticas y cinta VHB. **Sin taladro, sin quitar nada** | reversible |
| Cables | coaxial RCA con alimentación (el de maje, o uno de cámara de reversa de 10 m), USB de 5 m activo para el ESP | |

```
cámara (12 V) ──coax video──► capturadora USB ──► laptop (ffmpeg graba)
     ▲
     └── 12 V ◄── disparador PD ◄── power bank
ToF VL53L1X ──I2C── ESP32 ──USB 5 m──► laptop (tof_leer.py graba)
```

## El inclinómetro de las uñas (17-dic, para el rig de producto; no hace falta para grabar)

**NIVELA a tiempo no sirve** (`sim-gazebo/resultados_superspeed.md`, L, NIVELA): de 4° a 0 no hay tope, y con la
hidráulica real ×0.7 / ×1.3 de la ficha las uñas quedan a ±1.2° y rozan, **también con el bus** (el bus no tiene la
inclinación, 09-dic). Con un acelerómetro en lo que se inclina, NIVELA cierra el lazo.

- **Dónde:** en la **placa de las uñas** (la que se inclina), no en el carro: el carro no se inclina. Va junto a la cámara
  de las uñas y su cable sigue al coaxial.
- **Qué:** un MPU-6050 o ICM-42688 (I2C), 100 kHz con cable corto; si el cable pasa de ~1 m, un ESP32 chico al lado con
  su batería, por ESP-NOW al del carro.
- **El cero:** con un nivel digital sobre las uñas, en el piso donde se trabaja (el sesgo y la pendiente del piso
  entran juntos; la sim supone que quedan ±0.3°).
- **Para grabar en RETHINK (17-dic, sí conviene llevarlo):** un inclinómetro **con batería y Bluetooth propios**
  (tipo WitMotion BWT901CL o similar, ~0.05° en reposo según el fabricante), pegado con imán a la placa de las uñas. No
  cruza ningún cable por el pantógrafo, y la laptop lo graba junto con el video. Lo que mide allá **reemplaza los
  supuestos de la sim**:
  - cuánto tarda de verdad en ir de 4° a 0, y si se repite de una vez a otra (la sim supone que puede ser ×0.7 o ×1.3
    de la ficha);
  - dónde lo deja el operador al nivelar;
  - **cuánto flexan las uñas con un IBC lleno**. El inclinómetro mide la placa, no la punta: si se puede, un segundo
    pegado al costado de la uña cerca del talón, vacío y con carga.
- **Ojo:** la lectura vale **quieto**. Con el equipo frenando o arrancando, el acelerómetro marca la aceleración como si
  fuera inclinación. La sim ya mide solo después de asentar; en el campo, lo mismo.
- **Pendiente:** el firmware (hoy `tof_unas.ino` solo lee la ToF) y probar en el banco que con el carro vibrando la
  media de 0.15 s queda a ±0.1°.

## Dónde va la ToF (y por qué no en el mástil)

**En el EDR el pantógrafo va montado en el carro, y el carro sube por el mástil.** Una ToF en el mástil fijo mirando hacia
adelante mide bien al piso, pero a 7 m el pantógrafo está 7 m más arriba y no lo ve. Lo que no cambia con la altura es la
distancia **carro → placa de las uñas**: eso es la extensión. Por eso la ToF va **en el carro, y sube con él**:

- **En el costado del carro, por fuera de las tijeras**, mirando hacia adelante, paralela a la marcha.
- **El blanco es una banderita** (una L de lámina de unos 6 × 6 cm, blanca mate) **pegada al costado de la placa de las
  uñas**, en línea con la ToF. Va con imán o VHB.
- **¿Por qué al costado?** El cono de la VL53L1X es de ~27°; con el ROI reducido, ~15°. A 1.2 m el cono ya mide unos
  30 cm, y si apunta por el medio ve los brazos de las tijeras, que se mueven, no la placa. Al costado, por fuera de las
  tijeras, solo ve la banderita.
- **Rango:** retraído quedan unos cm a la banderita, y extendido se suman los 1.067 m. La VL53L1X en modo largo llega a
  ~4 m bajo techo: sobra.
- **A 7 m cambia otra cosa:** el mástil flexa y la carga cuelga más adelante. La extensión medida sobre el carro sigue
  siendo la misma medida, pero la punta de la uña ya no está donde la geometría dice. Eso lo corrige la cámara de las
  uñas para tomar. Para dejar arriba (N2+) habrá que medirlo; la meta es N1.
- **Lo que dijo la sim (17-dic, encargo L, `sim-gazebo/tof.py --cono`):**
  - Con el ROI de 4 × 4 el cono es de 15°: extendido (1.10 m) mide **30 cm de diámetro**. Una banderita de 6 × 6 llena
    solo el **5 %** del cono; el resto ve lo que haya detrás (la base, el rack). **La banderita tiene que ser grande:
    ~25–30 cm de lado** (o un costado de la placa entero), o la lectura es de cualquier cosa.
  - Para que **ningún brazo** entre al cono en todo el recorrido, el eje de la ToF tiene que quedar **≥ 15 cm por fuera
    de la envolvente de las tijeras** (de lado o por encima). Con 5 cm, los brazos entran desde los 35 cm de extensión.
  - Las dos cosas se prueban en el banco (abajo), no se suponen.
  - **Lo que la ToF NO ve:** si el pantógrafo, al tocar un IBC que no debía estar, lo **empuja sin frenarse**. La ToF
    solo ve la velocidad; con un cilindro que corre 1 t casi sin perder velocidad, no hay nada que ver. En el bus puede
    estar la **presión hidráulica** (el manual recorta la marcha entre 44 y 116 bar): en cada salida el pantógrafo
    llega al tope y la presión salta; así se encuentra el byte en lo que se grabe. Detalle en
    `sim-gazebo/resultados_superspeed.md` (L).
- **Plan B, si la luz o los brazos dan lata:** un encoder de hilo (string pot) de 1.5 m entre el carro y la placa. Es más
  exacto y no es óptico, pero hay que fijar el hilo a la placa.

**Para la primera visita, solo N1 y N2.** El coaxial y el USB tienen que seguir al carro con holgura; a 7 m habría que
pasarlos por la cadena de mangueras, y en un equipo del cliente eso no se hace. Si hace falta más alto, la versión
siguiente pone el ESP en el carro con su propia batería y manda por WiFi.

## Qué se graba en RETHINK

1. **La franja y los protectores** con las dos webcams en la columna (eso ya está en `campo/linea/LEEME.md`, RETHINK),
   y la franja **medida con flexómetro primero**.
2. **La cámara de las uñas y la ToF, juntas, con el mismo reloj** (17-dic, encargo L):
   ```
   py herramientas\rig_unas\grabar_unas.py --listar
   py herramientas\rig_unas\grabar_unas.py --cam <N> --tof COM7 --salida campo\rethink\<fecha>\toma_<n>
   ```
   Escribe `toma_<n>.avi`, `toma_<n>_cuadros.csv` (la hora de la laptop de cada cuadro) y `toma_<n>_tof.csv`.
   ~~ffmpeg para el video y `tof_leer.py` para la ToF, por separado~~: el .avi de ffmpeg no trae la hora de la laptop y
   hubo que adivinarla por el contenido; en la sim eso se confundió **1.4 s** cuando el equipo se acercaba con la marcha
   justo antes de sacar el pantógrafo. `tof_leer.py` queda para el control de la ToF (punto 6).
3. **Medir el giro del lente**, antes de grabar y cada vez que se toque la cámara: el pantógrafo adentro, las uñas libres
   y contra el piso, 5 s de `py percepcion\camara_unas.py --vivo --cam <N> --res 720x576 --hfov 50 --giro`. Anotar la
   mediana. **1° mal = 2.2 cm de lateral** a 1.25 m; el 10° de la carcasa no se supone (en la sim, el punto de fuga de
   las uñas da el giro a ≤ 0.1°).
4. **Al empezar: tapar el lente 1 s, y después sacar y meter el pantógrafo una vez, quieto, frente a una base.** Lo
   primero lo ve solo el video (la ToF mira una banderita a 3 cm: no se entera); lo segundo lo ven los dos, y es con lo
   que el lector afina la demora de la capturadora (en la sim, a 21 ms).
5. Por cada toma y cada dejada: nivel, tipo de base (galva / negra / mixta), y si la bahía de al lado estaba ocupada.
   A mano, en `campo/rethink/<fecha>/tomas.md`.
6. **El control de la ToF, antes de todo:** con el equipo apagado, la banderita a 0.30 y a 1.00 m con flexómetro. Tiene
   que leer eso a ±1 cm. Si no, no se graba.

Después, en superspeed: `python3 percepcion/lector_rethink.py --video toma_<n>.avi --tof toma_<n>_tof.csv --salida
<carpeta>/toma_<n> --calib <la de la cámara> --h <medida> --montaje-y <medida> --yaw <la del punto 3>`: un CSV por
toma (cada salida del pantógrafo) con la extensión y lo que lee la cámara cuadro por cuadro, y un resumen. ~~`camara_unas.py
--video ... --desentrelazar`~~: con la cámara quieta o a las velocidades del pantógrafo y el desplazador, el cuadro
entero mide igual o mejor que un campo (el campo pierde la base mixta); ver `resultados_superspeed.md` (L).

## Antes de ir (en el banco)

- [ ] La capturadora abre como webcam en la i3 (`camara_unas.py --vivo --cam N --res 720x576 --desentrelazar`).
- [ ] La cámara calibrada con el tablero de 22 mm (`calibrar_camara.py --nombre unas`). **El lente puede venir inclinado
      10°** (como la 50434861): la calibración no lo ve, se mide aparte con el montaje.
- [ ] La ToF contra el flexómetro a 0.10 / 0.30 / 0.60 / 1.00 / 1.20 m, con la luz del taller y con linterna encima.
- [ ] La ToF con la banderita a 1.10 m **y algo detrás** (una pared o un IBC a 1.3–2 m): con la de 6 × 6 y con una de
      25–30 cm. ¿Lee la banderita o lo de atrás? Y una barra (un brazo) a 5 y a 15 cm del eje a 0.5 m: ¿la ve?
- [ ] `grabar_unas.py` en la i3: 10 min de video + ToF; que `_cuadros.csv` vaya a ~25 por segundo sin huecos.
- [ ] El inclinómetro en el banco: el cero con un nivel digital, y lo que marca con 0, 2 y 4° de cuña; que dé lo mismo
      a ±0.1° con el banco vibrando (un taladro apoyado).
- [ ] Una hora con todo prendido de la power bank: ¿cuánto dura?
- [ ] El IBC Schütz en el banco, a 1.2 / 0.6 / 0.2 m (fase 3 de `docs/26`): que el detector lo vea con esta cámara.

## 17-dic, maje: un solo cable a las uñas, y el EDR de RETHINK ya trae cámara

**La ToF y el inclinómetro, juntos en la placa de las uñas.** La ToF también puede ir en la placa **mirando hacia
atrás**, a una banderita pegada al carro. Mide la misma distancia carro ↔ placa, y así los dos sensores quedan del mismo
lado del pantógrafo. Vale lo mismo de la banderita (`resultados_superspeed.md` L §2: unos 30 cm para llenar el cono
extendido, y el eje ≥ 15 cm fuera de las tijeras), ahora del lado del carro.

**Cómo cruzar el pantógrafo:**
- **Para grabar en RETHINK: sin cable.** Un ESP32 chico (C3 o S3 mini) con la ToF y el MPU en la placa, con batería
  propia, manda por ESP-NOW o WiFi. No hay nada que se pueda trabar.
- **Para el producto: un solo cable de 4 hilos**: alimentación, tierra y un par de datos (UART o CAN; el I2C no aguanta
  metros de cable). Va **atado al mazo que ya cruza el pantógrafo**, las mangueras de la inclinación y el desplazador y
  el cable de la cámara de fábrica:
  - con los mismos puntos de amarre y la misma curva;
  - cable flexible de cadena portacables (PUR, 4 × 0.25 mm²), no uno rígido;
  - no se amarra entre dos piezas que se mueven una respecto de la otra si el mazo original no lo hace ahí;
  - la prueba: extender y retraer despacio, con la inclinación y el desplazador a los dos topes, y alguien mirando.

**Ir al tope de la inclinación como referencia** no reemplaza al MPU: desde el tope, volver a 0 sigue siendo a tiempo,
y es lo mismo que la sim ya mostró que falla con ×0.7/×1.3. Llegar al tope un momento es normal: lo hacen los
operadores, y lo aguanta la válvula de alivio. Quedarse apretado ahí calienta el aceite y gasta batería.

**Si el EDR de RETHINK ya tiene cámara:**
- **Tomar su video con un divisor (una Y en el RCA)** en vez de montar la nuestra. Es pasivo y se saca igual. Es la
  cámara y el montaje de fábrica, que es lo que se quiere medir. Puede oscurecer un poco el monitor del operador; si
  pasa, va un amplificador distribuidor de video.
- **Ver qué otras opciones trae, sin transmitir nada:**
  - si la pantalla muestra la **altura** o el **peso de la carga**. En el manual son las opciones `0x23BA` (indicador o
    preselector de altura) y `0x23D1` (peso, que sale de un sensor de presión);
  - **fotos del mástil y del pantógrafo**: un encoder o un hilo junto a las cadenas, sensores de proximidad, un sensor
    de ángulo en el pivote de la inclinación;
  - **el bus en LISTEN_ONLY**, subiendo, inclinando y extendiendo, para comparar con el 122. Si hay sensor, aparece un
    ID o un byte que el 122 no tenía y que cambia con eso.
  - Leer los parámetros por SDO es **transmitir**: en un equipo del cliente no se hace en esta visita (`docs/25`).

## 17-dic, maje: el pantógrafo solo va a los extremos → basta saber «ya paró»

El pantógrafo se mueve solo con el equipo quieto, y para la meta (N1) solo va a los extremos: todo afuera para tomar y
para dejar, todo adentro para andar. **No hace falta saber la posición a medio camino: hace falta saber cuándo llegó.**
Se extiende o se retrae hasta que el sensor dice que paró.

- **El acelerómetro de la placa no sirve para eso.** Avanzando a velocidad constante marca 0, igual que parado.
- **Lo que sirve es un giroscopio en un brazo de las tijeras.** Mientras el pantógrafo se mueve, el brazo gira y el
  giroscopio marca; al llegar al tope marca 0. Es una señal limpia. De yapa, integrando una vez da el ángulo
  aproximado, o sea cuánto se extendió. Con eso se ve si paró antes de tiempo.
- **Las reglas:**
  - si «paró» llega mucho antes del tiempo esperado, o el ángulo integrado no llega, es que se trabó: hay que parar y
    avisar;
  - si no para pasado un tiempo máximo, es una falla.
- ~~Lo que no resuelve, igual que la ToF: si el pantógrafo empuja un IBC ajeno sin frenarse, no se ve.~~ **Fuera de la
  meta (maje, 17-dic): el catálogo manda.** Anotado en `docs/26`, «Fuera de la meta».
- **Hardware:** un MPU en el brazo (giroscopio) y otro en la placa (inclinación), en el mismo I2C (0x68 y 0x69) y con
  el mismo ESP, porque el brazo se articula en la placa y el cable es corto. **La ToF queda como plan B.**
- **Alternativa industrial:** dos sensores inductivos, uno en cada extremo. Es lo más confiable, pero lleva dos montajes
  en el fierro.
- **En RETHINK se graban las dos cosas** (el giroscopio en el brazo y la ToF), para comparar.

## 17-dic, maje: un solo MPU6050 en la placa también da «arrancó / paró» (vigente)

Lo que se escribió arriba («el acelerómetro de la placa no sirve, marca 0 a velocidad constante») es cierto, pero
**para la meta no importa el medio del recorrido, solo los dos eventos**:
- al arrancar, un empujón hacia un lado: el signo dice si se extiende o se retrae;
- al llegar al tope mecánico, un golpe hacia el otro lado. Es más fuerte que el arranque, porque el tope es duro.

Con el pantógrafo solo a los extremos y el catálogo mandando, la regla es: **mandar extender (o retraer) hasta ver el
golpe del tope**, con un tiempo máximo como respaldo. **Un solo MPU6050 en la placa** hace eso y además la
inclinación. Sin ToF, sin giroscopio en el brazo.

Lo que no da: **cuánto se extendió si paró a medio camino** (solo un estimado por tiempo o integrando, con error de
varios cm). Para la meta no hace falta.

**Lo que hay que ver en la grabación de RETHINK** (con la ToF de referencia, solo para comprobar):
- que el golpe del tope se distinga de la vibración de la bomba y de la válvula de alivio;
- que el empujón del arranque se vea, aunque la válvula abra suave;
- cuántos m/s² dan los dos, en 10 extensiones y 10 retracciones.

Si el golpe se ve claro en las 20, la ToF sale del rig de producto.

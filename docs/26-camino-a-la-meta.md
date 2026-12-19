# El camino a la meta: el TaTa de línea (07-dic-2026)

**La meta (maje, 07-dic):** «drag and drop en el pasillo, el TaTa de línea». El equipo **sigue la línea** por el pasillo,
**gira** a una bahía, **toma** un IBC, lo **lleva** a otra bahía y lo **deja**. Solo, con maje en el pedal real y el paro
a mano. Primero en el taller (Pasillo 0), después en RETHINK.

Cada fase cierra con una **prueba de aceptación**, y no se pasa a la siguiente sin cerrarla. Lo que corre en superspeed
está marcado **[SS]**, lo de maje en el equipo **[EQ]**, lo de maje en el banco o comprando **[BC]**. Se marca con ✔ y una
línea de resultado, como en el `CLAUDE.md`.

**Máquinas:** para las pruebas en el taller, **la i3** (sola, con el ESP y las dos cámaras). Para RETHINK, **maquinon y
superspeed** (el mismo fierro, RTX 4070). Gazebo corre siempre en superspeed.

---

## Regla (18-dic, maje): a RETHINK se va con un prototipo, no con preguntas ni medidas

No hay «visita a RETHINK para averiguar» y no la va a haber. Todo lo que se iba a medir o grabar allá se resuelve
**antes, en el taller o en el banco**. Lo que de verdad depende del sitio (dónde está la franja, los extrínsecos de las
cámaras, el catálogo de ocupación) **lo mide el propio prototipo al instalarse**, con `calibrar_sitio.py`, como parte
de su puesta en marcha. El prototipo no depende de opciones que traiga o no el EDR de RETHINK (su cámara, sensor de
altura, peso): **lleva lo suyo**.

| Lo que se había mandado «a RETHINK» | Dónde se resuelve ahora |
|---|---|
| Comparar la ToF con el MPU (el golpe del tope del pantógrafo) | en el taller, cuando haya un EDR |
| Cómo vuelve a nivel la inclinación de verdad, y la flexión de las uñas con carga | en el taller, con un IBC con agua |
| El bus: el bit de la elevación libre, la bomba, la altura | en el taller (subir de 0 a 3 m, solo escuchando) |
| El modelo de la cámara de fábrica | no hace falta: se compra con las specs de `percepcion/camara_unas_fabrica.md` |
| Medir la franja con flexómetro | lo hace el prototipo al instalarse (`calibrar_sitio.py`; `campo/linea/LEEME.md`) |
| Las bases de los IBC | el Schütz que ya hay, en el banco; las fotos de RETHINK que ya están (`campo/rethink/`) |

~~Meta nueva (17-dic, maje): ir a RETHINK con lo que hay~~ **Tumbada el 18-dic por la regla de arriba.** Lo que decía:

Grabar en un equipo del cliente sin mandarle nada (`docs/25`, nivel «escuchar»), con batería propia. Se graba:
- la cámara de las uñas;
- la ToF de la extensión;
- las dos webcams en la franja;
- el bus en LISTEN_ONLY, si se puede.

Antes de grabar, medir la franja con flexómetro.

- [ ] **[BC]** El rig de las uñas: `herramientas/rig_unas/LEEME.md` (la cámara analógica de ~50°, la capturadora
  UVC, 12 V de una power bank, la VL53L1X en el carro con `tof_unas.ino`), con todos sus pasos de banco.
- [x] **[SS]** Encargo **L** (`sim-gazebo/ENCARGO_L_CAMARA_FABRICA_TOF.md`): la cámara de fábrica asumida, la ToF en
  el carro, el ciclo con catálogo de ocupación, y el lector de lo que se grabe. **✔ 17-dic** (`sim-gazebo/resultados_superspeed.md`, L):
  la de fábrica mide como la C920 si el giro del lente se MIDE (`camara_unas.py --giro`; 1° = 2.2 cm); la ToF deja en N1
  con el catálogo bien, pero **una bahía mal catalogada solo la para si el pantógrafo se frena a la mitad al tocar** (si
  empuja a 0.75 de su velocidad, corre el IBC ajeno ~1 m): buscar la presión hidráulica en el bus; la banderita de 6 cm
  llena el 5 % del cono (≥ 25–30 cm); se graba con **`grabar_unas.py`** (un solo reloj) y se lee con `lector_rethink.py`.
- [ ] ~~El permiso del cliente para la visita.~~ **Ya no: la visita es con el prototipo (fase 5).**

## ⚠ 16-dic: sin EDR funcional hasta nuevo aviso

Todo lo **[EQ]** queda en pausa. Lo que avanza sin equipo, en orden:

1. **[BC] El Pasillo 0 en el piso.** Cinta, tiza, las cajas naranja y las cruces, con `campo/aula/donde_va_la_cinta.png`.
   Después, medir dónde quedó cada cosa y anotarlo en `sitios/taller.json`. No necesita el equipo, y el día que vuelva
   un EDR ya está listo.
2. **[BC] La fase 1 entera, en el banco.**
   - Una webcam en un soporte a h 0.40 y 46°, mirando la cinta del Pasillo 0: el desvío contra la regla y las líneas
     falsas (junta, mancha, sombra).
   - Las dos webcams y el ESP en la i3 durante 10 minutos.
   - `camara_franja.py --vivo` con la cinta. Se puede hacer empujando la webcam en un carrito a lo largo de la cinta y
     grabando con `--video`.
3. **[BC] La cámara de las uñas.**
   - La capturadora de video compuesto, calibrar la cámara analógica (`calibrar_camara.py --nombre unas`).
   - El detector frente al IBC Schütz que apareció, a 1.2, 0.6 y 0.2 m, moviendo el IBC con regla (fase 3).
   - Medir la base del Schütz, que es la que va a ver el detector.
4. **[BC] Cómo saber dónde están las uñas sin el bus.** La sim del 11-dic dice que sin la lectura del pantógrafo el
   equipo **empuja el IBC** si la bahía está ocupada, y el 09-dic quedó claro que el bus no la tiene. Elegir un sensor
   enchufable y probarlo en el banco: para el pantógrafo, una distancia (ToF tipo VL53L1X, o encoder de hilo); para la
   altura, encoder de hilo o la cámara de las uñas. Pedido aparte a superspeed.
   **16-dic, maje:** sin LiDAR no se detecta qué bahía está ocupada: **se cataloga a mano** (mapa de ocupación que se
   le da al programa). Con el catálogo bien hecho, el caso «empuja el IBC» de la sim no se da. Para la meta (N1, al piso):
   - **una ToF para la extensión**, en el mástil fijo mirando al carro (0–1.07 m; VL53L1X o similar, al ESP);
   - **la altura no hace falta en N1**: la cámara de las uñas alinea con el hueco y para dejar se baja al piso;
   - para N2 en adelante hace falta la altura: la opción de fábrica `0x23BA` (indicador o preselector de altura;
     leerla por SDO, solo lectura, cuando vuelva un EDR), un láser de distancia o un encoder de hilo.

   **La cámara de las uñas no ve nada cuando lleva un IBC**, porque la tapa el propio cubo. Por eso no sirve para dejar,
   y la extensión hay que medirla aparte.
5. **[BC] El rig de producto en el banco:**
   - la toma de alimentación: el DC-DC de 18–75 V probado con la fuente, portafusible y relé;
   - `rig.ino` compilado y probado contra el ESP falso;
   - el pedal doble (E) si quedó algo.
6. **[SS] superspeed sigue solo.** Lo que queda en sim:
   - la FSM con falla y reanudación en el programa de campo (fase 4);
   - el §7 con el pivote lento;
   - el sensor de las uñas del punto 4.
7. **RETHINK sin equipo, si el cliente deja entrar:** medir la franja con flexómetro (tres puntos por lado), las bases
   y los protectores. Es lo primero que pide la sim (`campo/linea/LEEME.md`, RETHINK).

**Lo que queda esperando un EDR:**
- la G11 lenta (marcha 60, uñas arriba);
- el frenado;
- los voltajes del pedal doble;
- las medidas de la columna;
- poner la toma de alimentación;
- y las fases 2, 3 (toma) y 4 en el equipo.

## Fase 0 · Mañana, 08-dic (taller + superspeed en paralelo)

- [x] **[EQ]** ✔ 10-dic: **rumbo a 0.2 y 0.8°, el culo sin cruzar la cara de enfrente**; la posición se corre
  7–14 cm (no se repite) y la corrige la línea al salir (criterio de maje). `campo/2026-12-10/resultados.md`.
  Lo que se pidió: **[EQ]** El giro de 90° con odometría sola en el MT 122: G11 de `campo/giros_odometria/LEEME.md`, con tiza.
  **Acepta:** el eje de carga termina en la cruz a ±4.5 cm de lado, con el rumbo a ±1°. Si no, anotar cuánto y seguir:
  la línea y la marca lo corrigen.
  **◐ 10-dic, una corrida:** rumbo a **0.2°** ✔; eje a **6.9 cm** ✘ (de lado frente a la bahía). El culo no cruzó la
  línea. Según este criterio, se anota y se sigue: el rumbo sale con odometría sola, y lo de lado lo corrigen la línea,
  la marca y la cámara de las uñas. Una repetición diría si los 6.9 cm son sistemáticos (`e`, o el cero de la rueda a
  ~1.5°) o ruido; sin repetirla, `e` no se toca. `campo/giros_odometria/resultados.md`.
- [ ] **[EQ]** Distancia de frenado (`campo/frenado/LEEME.md`), al menos en tortuga.
- [x] **[EQ]** ✔ 07-dic: **el emulador del pedal y el mando funcionaron perfecto** en el 122 (`campo/2026-12-07/LEEME.md`).
- [x] **[BC]** ✔ 07-dic: 3 rollos de cinta amarilla Wadfow de 50 mm.
- [x] **[EQ]** ◐ 07-dic: la columna de las cámaras, fotografiada. Hay agujeros ya hechos a ~35–37 cm, que dan h ≈ 0.40, como
  pide la sim. El conector de la batería está a ~29–32 cm en un costado. Falta el ancho de la columna.
- [ ] **[EQ]** Medir para la cámara de línea:
  - foto del costado izquierdo (la columna fija);
  - distancia del borde delantero de la ventana de la batería a la cara del mástil;
  - altura de la columna al piso.
- [ ] **[EQ]** El pedal doble: voltajes de los pines 1, 3, 5 y 7 del conector del 122 (`PEDAL_DOBLE.md`).
- [x] **[SS]** ✔ 07-dic: H, I y J hechos (franja de RETHINK, cámara de las uñas, `campo_linea.py`, `calibrar_sitio.py`).
  Sigue el **K** (`ENCARGO_K_REALISMO_Y_CICLO.md`): distorsión real, imagen sucia, el ciclo completo.
- [ ] ~~**[SS]** Encargo **H** (`sim-gazebo/ENCARGO_LINEA_EXISTENTE.md`) y, después, el **J**
  (`ENCARGO_CAMPO_LINEA.md`). superspeed queda prendido.~~

## Fase 1 · Banco, esta semana: ver la línea de verdad

- [ ] **[BC]** **Comprar:**
  - cinta amarilla de demarcación de piso, de vinil, 48–50 mm, 2 rollos de ~33 m. **Encontrada (07-dic):** Wadfow, «cinta
    de señalización 30 m × 50 mm amarillo», 0.15 mm, código 144500, **L 71** en La Mundial. Comprar **4**: dos franjas
    de 10 m, y con dos tiras lado a lado se hace una franja de 10 cm como la de RETHINK (ancho estimado, sin medir);
  - una caja de cartón o un cono naranja por poste (4);
  - la capturadora USB de video compuesto (para la cámara de las uñas).
- [ ] **[SS]** `camara_linea.py --vivo` listo para la i3 (J, paso 6).
- [ ] **[BC]** La webcam en un soporte, a la altura que enfoca, mirando la cinta pegada en el piso del taller.
  **Acepta:** desvío medido contra la regla a ±5 mm en 0, ±2, ±4 y ±6 cm; **cero líneas falsas** sobre una junta, una
  mancha y la sombra del equipo sin cinta. Con la cinta negra **y** con la amarilla.
- [ ] **[BC]** La i3 con las dos webcams a la vez, en MJPG, más el ESP. **Acepta:** 15 fps sostenidos por cámara y la
  línea de mando al ESP cada 50 ms sin huecos, durante 10 min.
- [ ] **[BC]** Dos soportes para las cámaras, en la columna fija, a la altura que dé el paso anterior. Atornillados o con
  abrazadera, **sin perforar el equipo**.

## Fase 2 · Equipo: recorrido y giro con la línea (Pasillo 0)

- [ ] **[EQ]** El Pasillo 0 en el piso, con la geometría de RETHINK:
  - cinta amarilla donde va la franja;
  - las cajas naranja donde van los postes, cada 2.47 m;
  - la bahía con su cruz de tiza;
  - el plano lo da `campo/aula/aula.py` (J, paso 1).
- [ ] **[EQ]** Cámaras montadas. Programa con el equipo **quieto**: ve la línea con las dos y la pose no se mueve.
- [ ] **[EQ]** `calibrar_sitio.py`: escala, recta, `e` y los extrínsecos de las dos cámaras. Commit del
  `sitios/taller.json`.
- [ ] **[EQ]** Seguir 7–10 m de cinta en tortuga, maje en el pedal. **Acepta:** a ±3 cm de la línea todo el trayecto, en
  los dos sentidos.
- [ ] **[EQ]** **La prueba de aceptación del recorrido:** seguir la línea → contar las cajas → parar frente a la bahía →
  girar 90° → el eje de carga en la cruz. **Acepta:** 10 de 10 a ±4.5 cm de lado y ±1° de rumbo, cada corrida grabada
  (`--grabar`) y repetida en superspeed.

## Fase 3 · Las uñas: ver y tomar

- [ ] **[BC]** La cámara de las uñas (analógica) + la capturadora en la i3. Calibrarla
  (`calibrar_camara.py --nombre unas`), con ojo de pez si hace falta.
- [ ] **[BC]** **Conseguir un IBC vacío** (o dos). Sin eso no hay toma.
- [ ] **[SS]** Encargo **I** (`ENCARGO_CAMARA_UNAS.md`): el detector de huecos y `camara_unas.py --vivo`.
- [ ] **[BC]** El detector frente al IBC vacío, a 1.2 / 0.6 / 0.2 m, moviendo el IBC con regla. **Acepta:** lateral y
  altura a ±1 cm; cero detecciones sin IBC.
- [x] **[EQ]** ✔ 09-dic: **el bus no lo tiene** (grabación guiada, 8 movimientos × 2: ningún byte queda cambiado; solo
  válvulas `0x30A` y bomba `0x187`/`0x387` mientras se mueve). Queda la cámara de las uñas y los tiempos.
  `campo/2026-12-09/resultados.md`. Lo que se pidió:
- [ ] **[EQ]** **Lo que falta saber del equipo:** ¿cuánto subió el carro y cuánto se extendió el pantógrafo? Buscarlo en
  el bus (grabar con `grabar_can.py` subiendo, bajando, extendiendo y retrayendo). Si no está, la cámara de las uñas y
  los tiempos lo suplen. **Es el hueco más grande que queda** y hay que cerrarlo antes de automatizar la toma.
- [ ] **[EQ]** Montar la cámara en el carro y pasar el cable por el mástil.
- [ ] **[EQ]** **Toma por teleop con la cámara de guía** (maje manejando, la pantalla diciendo cuánto corregir), con el
  IBC al piso (N1-A). Después, la toma automática: `APROXIMA` → `TOMA` (extender, subir 6 cm, inclinar 4°) → `RETRAE`.
  **Acepta:** 10 de 10 tomas y 10 de 10 dejadas sin tocar el IBC con la punta de las uñas.

## Fase 4 · La meta en el taller: drag and drop

- [ ] **[SS]** La FSM completa, con falla y reanudación (`percepcion/fsm_falla.py`), en el programa del J: seguir → girar
  → tomar → salir → seguir → girar → dejar → volver. Probada en Gazebo con las dos bahías del Pasillo 0.
- [ ] **[EQ]** **El ciclo completo en el Pasillo 0:** tomar el IBC de la bahía A y dejarlo en la B. **Acepta:** 5 ciclos
  seguidos sin que maje tenga que intervenir. Cada corrida grabada.
- [ ] Un video de eso. **Es lo que se le muestra a Omar.**

## Fase 5 · RETHINK

**19-dic, maje: la instalación es parte de la demostración** (`docs/27`): el rig en ≤ 30 min, y mientras maje habla, superspeed
recalibra con las fotos y arma el sitio con las medidas de la franja. Lo de abajo se hace **ese día**, no en una visita
previa.

- [ ] La aprobación de Omar y el permiso del cliente.
- [ ] **[EQ]** Medir la franja amarilla:
  - distancia de la cara del poste a la franja y su ancho;
  - si es continua en el pasillo B;
  - dónde la tapan los IBC;
  - foto de cada tramo raro.
- [ ] **[SS]** `sitios/rethink.json` con lo medido, y el turno en Gazebo con la franja sucia.
- [ ] **[EQ]** En RETHINK con maquinon/superspeed: `calibrar_sitio.py`, el programa quieto, seguir la franja en tortuga,
  una bahía vacía, después una con IBC. Las mismas pruebas de aceptación que en el Pasillo 0.

## Fuera de la meta, anotado para después

- **Detectar un IBC donde el catálogo dice que no hay** (maje, 17-dic). En la meta el catálogo de ocupación manda. Lo
  que se sabe para cuando vuelva: ni la ToF ni el giroscopio lo ven si el pantógrafo empuja sin frenarse; la pista es
  la presión hidráulica del bus (sensor de la opción de peso `0x23D1`). `resultados_superspeed.md` L §2.

- Emular el pedal (D/E) y el paro remoto con el control, para que nadie vaya en el equipo. **La meta es con maje en el
  pedal.**
- La cámara de las uñas a más altura (N2–N5); la meta es N1, al piso.
- El L2 y el ArUco: quedan como respaldo si la franja o la cinta no alcanzan.

# TaTa — contexto para Claude Code

Kit de retrofit que vuelve autónomos, por etapas, los montacargas que un almacén ya opera.
Proyecto interno de **Montasa** (distribuidor de montacargas en San Pedro Sula, Honduras).

**Los detalles completos están en `docs/`.** Este archivo es el mapa; ahí está el territorio.

| Documento | Qué contiene |
|---|---|
| `docs/01-hallazgos-rethink.md` | Lo que encontramos en el almacén del cliente |
| `docs/02-maquina-y-geometria.md` | El EDR18N2 y si cabe el giro en 3 m |
| `docs/03-lidar-y-localizacion.md` | Localizan las cámaras con ArUco. **19-oct: el LiDAR vuelve a navegar (SLAM); se compra Unitree L2 + Orin NX 16 GB** |
| `docs/04-seguridad-y-normativa.md` | Por qué la capa de seguridad va aparte |
| `docs/05-producto-y-negocio.md` | Escala de madurez, costos, retorno |
| `docs/06-simuladores.md` | Los dos simuladores y cómo se usan |
| `docs/07-estado-y-siguientes-pasos.md` | Qué falta, en orden, con puertas de decisión |
| `docs/08-setup-git-agente.md` | Cómo dejar la máquina lista para empujar y cómo trabajar con git |
| `docs/09-briefing-secuencia.md` | La simulación de secuencia: qué es y qué falta |
| `docs/10-intervencion-electrica.md` | Los tres planes de intervención: freno, tracción, dirección. **Y el watchdog de 200 ms** |
| `docs/11-plan-de-diagnostico.md` | **La visita de medición. Va ANTES del doc 10** |
| `docs/12-medicion-de-la-sombra.md` | **Una hora con flexómetro y papel. Cierra el bloqueo 1** |
| `docs/13-timeline-antes-de-la-semana.md` | **Todo lo que va antes, por dependencia. El bloque 0 corre desde hoy** |
| `docs/14-maquinas-y-entorno.md` | **i3, maquinon y superspeed: cómo están armadas y las trampas** |
| `docs/15-viaje-al-taller.md` | **El plan del viaje, la placa de datos y todo lo del puerto de servicio** |
| `docs/16-manual-de-servicio.md` | **El manual de servicio: el equipo es un Jungheinrich, el bus es CANopen, y existe el APM+** |
| `docs/17-hito-teleop.md` | **El plan de acción del hito del teleop, por bloques. El bloque 1 se puede empezar hoy** |
| `docs/18-runbook-de-campo.md` | **El día del puerto, paso a paso, para seguirlo con la máquina enfrente. Windows/i3** |
| `docs/19-control-teleop.md` | **El control del teleop: cualquier control sirve, qué funciones y en qué orden, y las reglas del mando** |
| `docs/20-simular-mandos.md` | **Cómo simular pedal, timón y multipiloto sin que el equipo lo note: las reglas de plausibilidad del manual, y arneses enchufables** |
| `docs/21-gameplan-intervencion.md` | **El gameplan en cuatro secciones: leer sensores, multipiloto (primero, en el banco con el repuesto), pedal y timón. Y lo que dijo el chino el 02-oct** |
| `docs/24-rig-completo.md` | **El rig completo: DB9 (CAN) + timón en un solo rig, para probar marcha y dirección en un equipo que funcione.** Las dos mitades ya validadas por separado; acá se juntan. El tema de las dos tierras (amarillo aislado): primera prueba con dos rigs independientes; integrado con transceptor CAN aislado. BOM, cableado, orden de prueba. **Se arma y valida en el banco YA, sin montacargas.** **02-nov: el rig integrado es UN solo ESP** (CAN aislado + timón + watchdog, GND=amarillo); el USB-CAN a la laptop se descartó porque el watchdog va en el micro. Esquema del sistema en `herramientas/rig_completo.svg` |
| `docs/23-runbook-mt118.md` | **El protocolo del MT 118 (Agrolibano, equipo de CLIENTE) durante su mantenimiento preventivo.** Todo enchufable y reversible. Track A (multipiloto/marcha) sí en el 118; Track B (timón) solo si se resuelve cómo borrar la falla del nodo 4 — si no, va al 122. El riesgo real es la falla enganchada que no se puede borrar |
| `docs/25-protocolo-equipo-ajeno.md` | **Cómo trabajar en cualquier equipo ajeno (prestado, de cliente, en mantenimiento): nada irreversible.** El DB9 se adapta a cada equipo (medir, confirmar, repinear la bornera, escuchar). Tres niveles: escuchar · mandar quieto (pedal sin puentear) · movimiento (solo con cadena de paro). Generaliza `docs/23` |
| `docs/26-camino-a-la-meta.md` | **La lista de tareas hasta la meta (07-dic): el TaTa de línea toma un IBC de una bahía y lo deja en otra, en el Pasillo 0 del taller y después en RETHINK.** Fases 0–5, cada una con su prueba de aceptación. Pruebas en el taller con la i3; RETHINK con maquinon/superspeed |
| `docs/27-instalar-en-minutos.md` | **(19-dic) Instalar el rig en ≤ 30 min y sacarlo en ≤ 15: que se vea limpio y rápido le da credibilidad («ya lo instalé, probemos»).** Módulos con imanes, velcro y un conector con llave; el pod de las uñas (cámara + MPU) por el mazo del pantógrafo; en RETHINK, fotos y medidas de la franja → superspeed recalibra mientras maje habla (encargo M), y la i3 sola si no hay red |
| `docs/28-hacia-donde-va.md` | **(30-dic) Hacia dónde va el proyecto: cuatro opciones con precio.** 1 · TaTa Remoto (consola con el almacén 3D en vivo, video, botones de asistencia, un operador para 2–3 equipos; ~$2,300 de piezas por equipo; venta $7–9k + sitio, o $450–700/mes) **recomendada**; 2 · autonomía directa; 3 · asistencia de toma en el equipo ($1.2–1.8k, venta rápida para la flota de renta); 4 · inventario confirmado. Precios estimados |
| `docs/22-busqueda-transceptor-can.md` | **La búsqueda del transceptor para transmitir al bus.** **Resuelto 14-oct:** el TJA1050 viejo era una unidad mala; el nuevo (misma marca) sube en 0.42 µs y pasa `prueba_can` 20/20 con control. MCP2515 de C&D en mano, sin probar |

| Carpeta | Qué contiene |
|---|---|
| `herramientas/serie/` | **Los sketches y el banco de pruebas del puerto de servicio.** Ver la sección del DE-9. `tabla_fusibles_de9*.jpg` son las fotos del conector en su lugar con la tabla de fusibles; `tabla_fusibles_de9.md` las lee. **El fusible que falta alimentaba el pin 6 del DE-9**; se puso el 30-sep y **no era la causa**: ~~**ningún pin del DB9 tiene tierra**~~ **corregido 23-nov: el pin 2 es la tierra del CAN, aislada del negativo de batería** (por eso no daba continuidad; ver `herramientas/can/LEEME.md`). Tarjeta **Littelfuse 852-023**, y una **placa Jungheinrich en el fierro** (`F.Nr 51540777`, `KD Medi CO 250K Jr.`). `manual_fusibles_p14*.jpg` es la tabla del manual: **el pin 6 cuelga del `4F15`, «autorización de acceso», 2 A**, y hay **tres posiciones de 2 A con fusible de 10 A** |
| `herramientas/manual_operacion/` | **El índice del manual impreso de operador** (`04.17 US_ES`, familia ESR N2). `indice.md` lo transcribe y dice qué páginas fotografiar: **101–109, acceso sin llave**, que es de donde cuelga el pin 6 del DB9 |
| `herramientas/pendientes.md` | **Dónde quedó el puerto y qué falta, en banco y en el equipo. Empezar por acá** |
| `herramientas/componentes/` | **Dónde está cada controlador**, del manual de servicio. El cerebro es el **Maestro `1U16`**, nodo 1; los sensores van a su controlador y la pantalla los pide por el bus |
| `herramientas/can/` | **La cadena de escucha CAN.** **Leer `LEEME.md` primero.** Plano vigente: **`armado_escucha.svg`** (sin conversor, TX al aire, CANH→8, CANL→3, sin GND). Los SVG viejos están superados: **el pin 6 es +24 V, no tierra**. `escucha_can.ino` escucha en LISTEN_ONLY; **validada para escuchar el 05-oct** con `diagnostico/`. `prueba_can.ino` **pasa 20/20 con el TJA nuevo (14-oct)**; el viejo queda solo para escuchar. **Pines: TX 22, RX 21.** `sdo_lee/` lee objetos por SDO (solo lectura, todavía sin probar en banco). **El manual pide 60 Ω en el bus; el equipo tiene 120.** `armado_aislado.svg` es el CAN **aislado** (ADuM1201 + TJA1050 + DC-DC B0505S) para correr CAN y timón con una sola tierra; ver `docs/24` |
| `herramientas/emulador_timon/` | **El emulador del sensor del volante (dirección).** La dirección NO es CAN: se comanda emulando el sensor **seno/coseno** (`Vo=2.47`, `Va=1.98`, círculo, absoluto). Circuito, BOM y sketches (caracterizador + emulador ESP32). **Leer `LEEME.md`.** Ver `docs/21` §4 |
| `herramientas/emulador_pedal/` | **El emulador del pedal de hombre muerto (16-nov).** El pedal es el cilindro del `51297587`: sensor activo de 4 hilos (1 café +, 2 blanco salida, 3 azul −, 4 negro salida), salidas complementarias todo o nada. Un relé DPDT lleva cada salida al + o al − **del propio equipo**; alto por **47 k fija** (un Dupont en su lugar solo si en el equipo el alto sale bajo); dos módulos de relé de 1 canal activos en alto. Qué estado es «suelto» se decide en el equipo. **Leer `LEEME.md`**. **02-dic: el equipo pide los DOS pedales; la caja (pines 5–10) falta emular: `PEDAL_DOBLE.md`** |
| `herramientas/rig/` | **El rig integrado (21-nov): `rig/rig.ino` (CAN nodo 2 + timón sen/cos + pie, un latido, watchdog de 200 ms), `rig_gui.py` (timón arrastrable o a ángulo exacto, multipiloto, pedal), `master_falso_can.py` (Master de mentira en el SH-C30G), `prueba_host/` (23/23 de lógica, con dos controles). 21-nov: CAN y timón obedecen solo con el pie ARMADO (el paro y el watchdog también paran la hidráulica).** Pendiente: compilar con el core del ESP32 y el banco con el hardware. Leer `LEEME.md` |
| `herramientas/fichas/` | **Las fichas técnicas (Mitsubishi EDR18N2 y Jungheinrich ETR 335d).** Leer `LEEME.md`: empuje **1,067** (no 0.61), `l2` 1,582, `x` 219 → `XPIV` ≈ 1.80 en la ficha estándar (~~= `Wa`~~: el culo tiene esquinas de ~0.17, no es un arco; con el 2.91 medido, **1.93**), y la fórmula de pasillo VDI comprobada: el IBC necesita **2,902 mm sin margen**. **09-nov, escaneo completo (`escaneo_fichas.py`):** el culo de Mitsubishi calza con el de Jungheinrich (0–4 mm); el `l1` 2,999 de la tabla está mal (el dibujo da 2,658); **el compartimento de batería se suma al entre ejes** (+51 → +51), y el 2.91 medido pide el de 539: entre ejes **1.688** y `XPIV` **1.928** si se confirma |
| `herramientas/Codigos de error reach color_*.pdf` | **El manual de servicio completo, 259 pág.** Leerlo con `pdftotext -layout`. Ver `docs/16` |
| `almacen-nuevo/` | **Otro almacén, NO es RETHINK.** Pasillo **3.18 m**, 20 bahías de 2.35 m por lado, postes de 6", 4 niveles. Planificador de giro **con uñas** y animación. Ver `LEEME.md` |
| `analisis/` | El cálculo detrás de casi todo lo de `docs/`. Si vas a contradecir un número, corré el script. **Rutas entre bahías con uñas (05-nov):** `bahias.py` (direcciones `x y s` + `a`/`b`), `planificador_rutas.py` (Hybrid A* de cualquier pose a cualquier bahía), resultados en **`rutas_resultados.md`**. **Con uñas, el 90° solo existe metiendo las uñas a la luz de la bahía** (ancho a rumbo 3.04 m > 3.00); a la posición `a` se entra con las uñas hacia adentro y a la `b` hacia la descarga. **v2 (05-nov, tarde, con el video):** postes cada 2.47 m y 6 cm de retranqueo en los dos lados; el giro **sin reversa** del operador **solo existe con δmax ≥ ~83° (XPIV ≥ 1.58)**: con los 78° derivados no sale. Margen: 2 cm vacío, **1 cm cargado**; retranqueo mínimo 4–5 cm. **06-nov: el manual de servicio tiene modo de dirección 180°/360° → δmax ≥ 90°**, y `XPIV` sale de `Wa` y la forma del culo (1.72–1.80), ver el final de `rutas_resultados.md`. **v3 (06-nov, fichas): 2.91 + culo de 0.17 + δmax 90° → el giro es una rotación sobre el eje de carga y solo manda el ancho** (3.005 vacío, 3.042 cargado): margen 5 / 3 cm por lado con 6 cm de retranqueo; cargado pide > 2 cm de retranqueo; `XPIV` (1.93, derivado) ya no decide si gira. Lo que más pesa medir: el radio del culo. **07-nov: el culo sale exacto de los vectores de la ficha (arco de 1.747): vacío 2.967 (cabe en 3.00 sin retranqueo), cargado 3.005 (3 mm por lado)**; `herramientas/fichas/LEEME.md`. **v3b (07-nov, en el planificador): lo confirma; margen 7 / 5 cm por lado, cargado pide 1 cm de retranqueo**; el cambio de carril sale con ~20 000 expansiones. **24-nov, v4 (`--v4`): motriz corrida ~0.325, entre ejes 1.688, topes −104.4/+79.4. Los dos topes son la misma línea de rueda, la de rotar sobre el medio del eje, si la motriz está del lado del tope corto (H1): 24/24 giros, 6 / 5 cm, igual que centrada. Del otro lado (H2) no sale ningún giro hacia el tope corto. **H1 confirmada por maje (la motriz bajo el timón).** El sentido de giro lo da el multipiloto (adelante o atrás), así que los topes pesan poco: el costo es cambiar de sentido (equipo detenido). `odometria.py` hecho. **Todas las formas de girar (`giro_opciones.py`): cualquier centro de giro sobre el eje de carga es alcanzable; receta única para los 16 casos: retroceder 7 cm, rueda a −96.6° / +74.9°, girar 90° → 8 cm de margen vacío y cargado sin acercar las uñas al cubo. Sin retroceder, cargado, no hay giro que no arrime las uñas. El «6 / 5 cm» de antes era una métrica sesgada** |
| `sim/` | **La simulación del pasillo (09-nov): `simulacion.html`, un turno de 4 pedidos (2 entradas desde la zona de carga del fondo, 2 salidas al principio) en el pasillo B del DXF: 7 + hueco de 2.66 + 6 bahías por lado, 3.05 m al fondo** (`bahias.geometria('dxf')`; sin eso todo da lo de siempre), con las rutas v3b del planificador, las etapas de la FSM, el mástil y el pantógrafo con los tiempos de la ficha, el margen a postes en cada instante, lo que ven las cámaras A2 y el rig (latido, watchdog de 200 ms, pie, paro, rearme). `exportar.py` + `build.py`. Ver `LEEME.md`. **24-nov: regenerada en v4 (motriz corrida 0.325, 1.688, topes −104.4/+79.4), con la rueda de apoyo y el centro de giro dibujados; turno de 437 s (v3b: 430), holgura mínima 1.1 cm. La del 09-nov queda en `simulacion_v3b.html`. Ese mismo día: uñas dibujadas enteras, INCLINA/NIVELA (4° atrás al tomar), y la rueda a 50 °/s (medido): junto al rack se detiene a girarla, en el tránsito gira en marcha. Turno 545 s. **El planificador hace la rueda a saltos en el traslado (30–170°): pendiente un cierre con curvatura continua**, ver `sim/LEEME.md`** |
| `sim-gazebo/` | **El turno del pasillo en 3D, en Gazebo Harmonic (24-nov).** El mismo turno de `sim/` (v4, pasillo B del DXF) con las 16 ArUco puestas, las dos cámaras de A2 (640×480, 54.3°) renderizadas y leídas con OpenCV, el EKF de `percepcion/`, y **llaves de ODOMETRÍA y ARUCO** (las dos, una, ninguna). Turno completo, 24 llegadas: **las dos → 0 fuera de ±4.5 cm (uñas máx 0.4 cm); solo odometría 24/24 fuera (46 cm); solo ArUco 9/24 (24 cm)**. Quedan: rumbo hasta 2° al llegar (nadie ve marcas en la alineación) y roces de ~4 cm al salir de la zona de descarga. La planta tiene errores **supuestos** (0.6° de rueda, 1.5 % de marcha) que mide `campo/giros_odometria/`. **Corre en superspeed: `ENCARGO_CAMPO.md`**. Leer `LEEME.md` |
| `campo/aula/` | **El Aula / Pasillo 0 de taller (30-nov):** pasillo de 3.00 m con tiza, **10 m de largo**: postes cada 2.47 m como en RETHINK (3 bahías, x = 0–7.41, 1.30 m de sobra en cada punta) con **un ArUco de 15 cm en cada poste, el centro a la altura de las cámaras (1.00 m, montaje A2)**, de los dos lados (IDs 0–3 izquierda, 20–23 derecha), y la **bahía del medio** de giro con piso libre detrás de las dos líneas. ~~Cada 1 m, 16 m~~ (corregidos el mismo día). `aula.py` genera plano, mapa (formato `ekf.py`) y las 8 hojas, y la cobertura: alguna cámara ve marca el 58–68 % del recorrido, hueco máx 1.6 m (con el FOV real de la segunda cámara, 42.6°); la lateral sola, 26–42 %. Falta la cámara de las uñas. Leer `LEEME.md` |
| `percepcion/` | **El stack de percepción/localización que corre en maquinón, SIN montacargas.** `detector_aruco.py` mide ArUco en vivo con una webcam (el par de campo de `analisis/aruco_precision.py`). **EKF odometría+ArUco HECHO y validado en sintético (02-nov, 31/31 con control)**, y la **FSM de coordinación A/B** (reserva, deadlock, falla; `sim_coordinacion.py`): `ekf.py` estima también el sesgo de dirección y la escala de velocidad; la colocación de marcas se trata como error correlacionado. Clase interactiva de lo que falló y funcionó: `clases/ekf.html`. Sigue el lazo en Isaac. Ver `LEEME.md`. **El fierro solo bloquea marcha/dirección y capturar odometría real**. **Visibilidad de ArUco por montaje (05-nov, `visibilidad.py`):** con marcas solo en las caras, lateral + trasera **en diagonal** llega a ±4.5 cm con marcas cada 3 bahías; la trasera recta no ve nada en el tránsito; la frontal de `docs/03` es el peor montaje; en la alineación final ninguna cámara ve marcas ~90 % del tiempo. Depende de `PX_MIN`/`ANG_MAX`, que mide maje. **Con las rutas v2 (por el eje, giro casi en el lugar) baja: A2 cada 2 bahías, B cada 1** (cada 2 alternando las marcas entre caras); cada 1 bahía cumplen los dos. **09-nov (`visibilidad_v3.py`, turno v3b del DXF): los pares a 90° no ganan (A y D, de los peores); A2 sigue siendo el mejor balance; ningún par ve marcas en la alineación ni en la toma (0 %): solo una tercera cámara gran angular en la torre ve el 25 % de la toma. Y `ekf.py`/`odometria.py` usaban tan(δ): con el timón a 90° no integran.** **Hecho el mismo día: `rueda=True` (velocidad de la rueda motriz), validado con controles (`prueba_ekf_rueda.py`); `sim_sintetico.py` da idéntico. Con eso, al llegar a la bahía todos los montajes cumplen ±4.5 cm con marcas cada 1 o 2 bahías (A2 máx 2.8 cm; control con una marca por cara: 25 cm). El montaje deja de decidir la precisión**. **24-nov: `odometria.py` y `ekf.py` con `WB` 1.688 y la motriz corrida 0.325 (rota en el lugar con 79.1°, no 90°), y `de_bus()` para los crudos del 0x188/0x184. Ignorar el corrimiento cuesta 46 cm por giro. `LADO_MOTRIZ` +1 (timón a la izquierda mirando hacia las uñas), confirmado por maje** |

## Tarea nueva (24-nov-2026; C del 30-nov) — Gazebo en superspeed, giros con tiza, calibrar la segunda cámara

Si te dicen «tenés un nuevo task en el CLAUDE.md», es esto. Son **tres, independientes**; la A y la C no necesitan el equipo.

- **✔ A (06-dic, por el Claude local de superspeed) · Gazebo Harmonic 8.15 instalado; las tres pruebas reproducen (`nucleo.py --prueba` idéntico: 0/24 fuera, uñas 0.6 cm; visión mediana 1.6 / máx 2.4 cm; pedido 1 cree vs real 0.5 cm, uñas 0.3, con un roce de 3.1 cm, el defecto conocido). Falta que maje lo mire con `lanzar.sh`. `sim-gazebo/resultados_superspeed.md`.** Lo que se pidió: **A · Gazebo en superspeed (sin equipo, cualquier momento).** Seguí **`sim-gazebo/ENCARGO_CAMPO.md`**: por ssh desde la
  i3, `instalar.sh`, las tres pruebas sin pantalla, y que maje lo abra con `lanzar.sh` en el escritorio de superspeed.
  Anotá en `sim-gazebo/resultados_superspeed.md`.
- **B · Giros con solo la odometría (en el equipo funcional, piso abierto, tiza).** Seguí
  **`campo/giros_odometria/LEEME.md`** con maje: T0–T6 (la recta, los dos topes, la receta del pasillo, una vuelta entera,
  un arco), cada una con tiza antes y después y seis distancias, comparadas con `herramientas/rig/odometria_log.py`.
  Mide la recta del `0x184`, la escala de la marcha y el corrimiento `e` de la motriz, y contesta si la vuelta del
  pasillo sale con odometría sola. **maje en el pedal real; nadie a menos de 2.5 m.** Anotá en `resultados.md`.
  **◐ 01-dic, en el MT 122 (el 23-nov fue el MT 118):** T1 hecha con `herramientas/rig/recta_auto.py` (recta con
  corrección por odometría): escala del `0x188` **6.61e-4** (no 7.30e-4) y recta del `0x184` en **−1.3°** (no +1.20); con
  eso 3 m terminan con < 1° de giro. Faltan T2–T6 (los giros). Detalle en `campo/giros_odometria/resultados.md`.
  **02-dic, mismo MT 122: T2 primero** (tope corto +78, W hasta −90° en la ventana del teleop, M antes y después,
  tiza I/D y seis distancias), después T3. Resumen del 01-dic: `campo/2026-12-01/resultados.md`.
  **◐ 07/09-dic, MT 122:** C3 (topes +80.0 / −101.5). Giros desde la ventana del teleop (`teleop_wasd.py`, selector
  G1–G11 con gráfica, A = RUN): G1 0.8 cm, G2 1.7 cm, G3 2.0 cm de eje contra la tiza; G3 repetible, giro a 0.4°.
  Marcas en la punta de las patas (`--adelante 18`). **✔ 10-dic: G8 0.9 cm / 0.5°, G9 1.9 cm / 1.0° (`e` 0.325 confirmado
  por los dos topes; escala de la marcha 6.48e-4); G11, la vuelta del pasillo: rumbo a 0.2° ✔, eje a 6.9 cm ✘ (casi
  todo a lo largo del rumbo inicial, o sea de lado frente a la bahía); el culo no cruzó la línea. G11 segunda: rumbo a
  0.8° ✔, eje a 13.7 cm ✘; el log se repite y la tiza no → la vuelta del pasillo da el RUMBO con odometría sola, la
  POSICIÓN no (7–14 cm): pide corrección después del giro.** `campo/giros_odometria/resultados.md`.

- **D · El pedal doble (02-dic, en el equipo funcional, sin tocar nada).** El 122 no se mueve sin **los dos** pedales
  pisados; el emulador solo hace el cilindro (`XS160` 1–4). Seguí **`herramientas/emulador_pedal/PEDAL_DOBLE.md`**:
  `grabar_can.py COM6 921600 pedal_doble` (A solo, B solo, los dos; toques de marcha en tortuga) y, si se llega por
  detrás, los voltajes de los pines 5–10. El manual: dos entradas de hombre muerto (`6.29.5`), NC + NA (`1.06`), y
  nunca encender pisando (`9.18.2`).

- **E · El emulador del pedal doble, en el banco (04-dic, sin equipo).** maje lo armó (dos relés, conector del sensor
  viejo con puentes 2–6–9 y 4–8–10, interruptor, divisor al GPIO35). Seguí **`campo/2026-12-04/PEDAL_BANCO.md`**: cargar
  `herramientas/rig/pedal_n` en el ESP, las 9 pruebas con la DROK a 12–13.8 V, anotar en `campo/2026-12-04/resultados.md`
  y **volver a cargar `teleop_wasd`** al terminar.

- **F · Gazebo con la línea y el LiDAR L2 (06-dic, en SUPERSPEED, sin equipo).** Para un Claude Code **local en
  superspeed** que trabaja solo mientras maje no está. Seguí **`sim-gazebo/ENCARGO_LINEA_L2.md`**: (0) Gazebo instalado y
  las tres pruebas (cierra la A); (1) la línea de carril con cortes y su sensor en `nucleo.py` + EKF, llave `LINEA`;
  (2) la línea visible en Gazebo; (3) el L2 como `gpu_lidar`, contar postes y emparejar contra el mapa, llave `LIDAR`.
  Resultados en `sim-gazebo/resultados_superspeed.md`; commit + push a `main` al cerrar cada paso.
  **◐ 06-dic: paso 0 hecho (Gazebo 8.15 en superspeed, las tres pruebas reproducen). Paso 1 hecho en recorrido simple
  (`sim-gazebo/linea.py`, carril L, 4 bahías): odometría + línea 0/12 fuera, uñas máx 1.2 cm, igual que con ArUco;
  controles OK. El rumbo de hasta 2° al llegar es del ejecutor (el filtro lo sabe a 0.13°). Falta el turno completo por carril. Paso 2 hecho: las cintas en el mundo de Gazebo. Paso 3a: L2 geométrico +
  ICP (`sim-gazebo/lidar.py`), turno completo: odometría + LiDAR uñas máx 0.1 cm, p95 en giro/alineación 0.1 cm (ArUco 0.6),
  conteo de postes 0 errores; alias del ICP a ~1.1 m, no 1.2. Paso 3b: `gpu_lidar` en Gazebo (`pasillo_lidar.sdf`), 30
  poses con cubos de estorbo: ICP mediana 0.1 cm / 0.01°, igual que el geométrico; postes sin falsos. Falta: el turno
  completo por carril con la línea, el L2 en vivo en `correr.py`, y la máquina de estados PERDIDO.** **06-dic, tarde,
  lo que faltaba (`turno_carril.py`, `supervisor.py`):** turno completo por carril (cambios de carril, los dos sentidos)
  con la línea sola **0/24 fuera, uñas máx 0.7 cm**; cortes del turno 59/61 % de cinta perdida; PERDIDO sin falsos sin
  falla, y para con patinazo de 40 cm (4.3 m), de un poste (1.35 m; sin él roza 12.5 cm), cinta rota o tapada (al
  primer paso); `correr.py --lidar` con llave LIDAR, probado con el L2 geométrico. **Falta solo correr `correr.py
  --lidar` con la nube de Gazebo: reiniciar superspeed (driver NVIDIA desparejo desde el update de las 16:37).**

- **✔ G (06-dic, noche, por el Claude local de superspeed) · La cámara de la línea va AL COSTADO del capó: x −1.0,
  ±0.68, dos cámaras, una línea por carril del lado del centro (∓0.331); se pierde el 57–60 % de la cinta. Turno 0/24
  fuera de ±4.5 cm, uñas 1.0 cm. Con el ejecutor que frena antes, rumbo al llegar 0.33° (era 1.5–2.2°) y el roce de
  −4.6 cm de la descarga desaparece. La marca tras el giro: opcional (uñas 1.6 → 1.1 cm), pintada. L2 con mapa ≠
  mundo: uñas 0.8 cm, sin PERDIDO falso. `sim/linea.html` actualizada. **Paso 7 (06-dic, 22:45): x −1.0 caía en la ventana de
  la batería (los dos costados); la cámara va en la columna fija, **x −0.45**: 0/24 fuera, uñas 1.3 cm, los dos sentidos
  ≤ 1.1 cm de lado; la marca cae en y ±0.03, toda pisada, baja uñas a 0.6.** **Paso 4 (07-dic, con el driver arriba): cámara
  renderizada + OpenCV (`camara_linea.py`), 0 falsas, desvío σ 0.05 mm, borde 1.0 mm (render ideal: los σ supuestos se
  quedan); sin cinta 0, gastada 0 bordes inventados; las sombras no se renderizan (control sin medir). Arregló el chasis
  mal dibujado en todos los mundos (`simplificar`). L2 en vivo con la nube de Gazebo: uñas 0.1 cm, 8 % de ICP
  rechazados.** `sim-gazebo/resultados_superspeed.md`.** Lo que se pidió:
  **G · La cámara de la línea al costado, el ejecutor y el mapa imperfecto (06-dic, en SUPERSPEED, sin equipo).**
  Seguí **`sim-gazebo/ENCARGO_CAMARA_LINEA.md`**. El sensor de línea en el medio del eje de carga no se puede montar, y
  en el culo **+10 cm se comen los 8 cm de margen de la receta** (0.2 cm); al costado del capó (x −0.3 a −1.75, |y| hasta
  0.75) **no cuesta nada**. Pasos: (1) la cámara al costado, líneas fuera de las huellas (|y| ≥ ~0.68), cortes y turno;
  (2) la marca frente a cada bahía leída al terminar el giro; (3) el ejecutor (rumbo de 2° al llegar, roce de −4.6 cm);
  (4) la cámara renderizada + OpenCV (tras reiniciar superspeed); (5) el L2 con mapa ≠ mundo; (6) `sim/linea.html`.
  **◐ 06-dic, noche (superspeed sin reiniciar: sin el paso 4):** paso 1 hecho. **Cámara al costado en x −1.0, ±0.68,
  dos, línea del lado del CENTRO (∓0.331)** (la del rack pierde el 85 % de la cinta): turno 0/24 fuera, uñas 1.0 cm,
  57–60 % de cinta perdida; arranque frágil en 2/30 (abierto). Paso 2: la marca tras el giro (slot ∓0.68, y ∓0.52)
  baja uñas 1.6 → 1.1 cm, no toca el rumbo; ninguna posición libre de huellas (pintarla); opcional. Paso 3: el ejecutor
  frena antes (inercia TAU_V): rumbo al llegar 2.15° → 0.37°, el roce de −4.6 cm de la descarga → +0.6. Paso 5: L2 con mapa ≠
  mundo (postes ±2 cm, 20 % de IBC, personas): uñas 0.1 → 0.8 cm, 0/24 fuera, sin PERDIDO falso; montado «hacia arriba»
  (−6/+90) no ve la banda y se pierde. Faltan: paso 6 (`sim/linea.html`), paso 4 (tras reiniciar). `resultados_superspeed.md`.
  **06-dic, noche · paso 7 nuevo (fotos del MT 122 en `campo/2026-12-06/`):** con x_c −1.0 la cámara cae en la ventana de
  la batería, en el costado derecho, y la batería casi seguro sale de lado. Va en la columna fija entre la batería y el
  mástil, **x_c −0.25 a −0.65**: hay que correr el turno con −0.45. La ventana de la batería está en **los dos costados** (maje): la columna es
  el lugar de las dos cámaras.
- **H · Seguir la línea amarilla que YA ESTÁ en RETHINK (07-dic, en SUPERSPEED, sin equipo).** El line follower pasa a
  ser el camino al producto (maje). La foto del pasillo (`campo/rethink/IMG_0209_pasillo.jpg`) muestra una franja amarilla
  pintada al pie de cada cara de rack: seguirla **no es obra**. Si está a ~±1.45 (sin medir), ninguna rueda la pisa:
  sin cortes. Lo longitudinal lo darían los protectores naranja de los postes. Seguí
  **`sim-gazebo/ENCARGO_LINEA_EXISTENTE.md`**: geometría y cámara oblicua con las dos webcams calibradas, el turno, el
  render con piso sucio, la cinta negra del banco y un detector en vivo (`--vivo`) para la i3.
  **◐ 07-dic, pasos 1–2 (`sim-gazebo/franja.py`, layout `F`):** ninguna rueda la pisa si y_f ≥ 1.34 (la motriz llega a
  1.34, no a 1.17); cámara **C920 a h 0.40, 46°** (±7° de montaje con todo el rango sin medir; la GENERAL solo ±2°).
  Turno franja + protectores **0/24 fuera, uñas 3.1 cm**; con la franja sola también 0/24, pero un patinazo de 40 cm
  pasa sin verse (18/24 fuera): los protectores (regla 6 nueva del supervisor) o el L2 no son opcionales. 2 m borrados
  paran a los 0.5 m; 30 cm gastados no. **✔ Pasos 3–5 (`franja_mundo.py`, `camara_franja.py`):** render con piso sucio:
  franja mal pintada 42/42, 0 falsas de 56, borde σ 1.7 mm, rumbo σ 0.47°; **cinta negra junto a una junta oscura
  50/50, 0 falsas**; protectores ±5 mm, 0 falsos. Gazebo **ignora el `<distortion>`** (pinhole ideal). `--vivo`/`--video`
  listos para la i3 (foco fijo, CSV). `sim-gazebo/resultados_superspeed.md`.
- **I · La cámara de las uñas, lista para enchufar (07-dic, en SUPERSPEED, después de la H).** Es esencial para tomar y no
  la tenemos; maje tiene el cable. Seguí **`sim-gazebo/ENCARGO_CAMARA_UNAS.md`**:
  (1) qué HFOV y qué enfoque hacen falta, para elegir cuál comprar;
  (2) un detector de los huecos de la tarima sin marcas, en Gazebo, con controles;
  (3) la ArUco en la viga como alternativa;
  (4) la lectura en `APROXIMA`/`TOMA`;
  (5) `percepcion/camara_unas.py --vivo`. Cuando llegue la cámara: calibrar y correr.
  **◐ 07-dic (`camara_unas_fov.py`, `unas_mundo.py`, `unas_gz.py`, `percepcion/camara_unas.py`):** a 1.23 m hacen
  falta 47° de HFOV (la C920 sí, la GENERAL no). Detector sin marcas (borde de arriba y costados de cada hueco; sabe
  dónde cae la uña), en Gazebo N1 y N3: **C920 17/20 a la distancia que decide, lateral 0.1 cm, rumbo 0.3°, distancia
  0.4 cm**; la de 120° 4/20 (la uña tapa el hueco). Controles: sin IBC 0, IBC vacío 0, IBC corrido 5 cm lo mide;
  con un hueco tapado no da par (uno solo no se usa). En el turno: **uñas 3.1 → 0.2 cm**; con odometría sola no alcanza.
  Falta: la ArUco en la viga (paso 3), ojo de pez, y la cámara real (`percepcion/LEEME.md`).
  **✔ 11-dic, paso 3 (`camara_unas.detectar_marca`):** una ArUco de 8 cm en la cara de la viga (N2+), en Gazebo con la
  C920 a h 0.25: 14/15, **lateral 0.2 cm, altura 0.5, rumbo 0.5°**, con cualquier base (sirve para la mixta). **Mide el
  rack, no la carga** (IBC 5 cm corrido → dice 0). En N1 no hay viga y la del poste no sirve (9 cm). Ojo de pez hecho en
  el K. **Falta solo la cámara real.**
  **maje: la cámara va con las uñas** (así está modelado); la altura es del montaje: **con h 0.15 sobre el fondo de la
  uña, la C920 ve el par 20/20** (0.10: 17/20).
- **J · El software de campo del line follower, con Gazebo como banco (07-dic, en SUPERSPEED, después de la H).** No es
  otra simulación: es el programa que va a correr en la i3, con tres fuentes intercambiables (Gazebo, el equipo, la
  repetición de lo grabado). Dos sitios como configuración:
  - **taller**: cinta en la geometría de RETHINK y cajas naranja de cartón donde irían los postes;
  - **RETHINK**: la franja existente, sucia y mal pintada.

  Además: la calibración en el sitio (escala, recta, `e` y los extrínsecos de las cámaras contra la línea), la prueba de
  aceptación del taller (seguir, contar, parar, girar a la cruz de tiza; **sin inserción**) y si le alcanza a la i3.
  Seguí **`sim-gazebo/ENCARGO_CAMPO_LINEA.md`**.
  **◐ 07-dic (`sim-gazebo/campo_linea.py`, `calibrar_sitio.py`; procedimiento `campo/linea/LEEME.md`, plano
  `aula.py --linea`):** el programa con tres fuentes (sim / Gazebo / ESP + webcams) y `--repetir` **bit a bit** (control:
  1 mm en un tick → distinto). Calibración con las cámaras mal montadas a propósito: α a 0.03–0.8°, `e` a 7 mm; **una caja
  anotada 2 cm corrida → NO CIERRA**; h e y van con flexómetro (con una línea, h y α se compensan). Aceptación del taller,
  30 corridas: **calibrado 30/30 (x 0.9 cm, rumbo 0.20°), sin calibrar 0/30**; con Gazebo, x 0.4 cm. i3: 10 % de un
  núcleo; L cada 50 ms (máx 100) contra un ESP falso. **Falta:** el sitio RETHINK por el programa, `--i3` en la i3 de
  verdad, y `--equipo` contra el fierro.
  **✔ 11-dic, RETHINK:** calibración en el sitio cierra; aceptación **30/30 calibrado, 0/30 sin calibrar**; la franja sin
  medir pasa entera a la profundidad al terminar el giro (3 cm → 4.3 cm): **se mide primero**. Ciclo A → B → A en
  RETHINK **29/30 con bus, 30/30 sin bus**. Gazebo ahora renderiza las cámaras en su montaje verdadero (la aceptación
  calibrada en Gazebo: rumbo 3.4° → 0.1°, limpia y sucia). **Falta solo lo del fierro:** `--i3` y `--equipo`.
- **✔ K · Distorsión real, imagen sucia y el ciclo completo (07-dic, noche, en SUPERSPEED; cerrado el 11-dic).** Revisión de H/I/J:
  - Gazebo ignora `<distortion>`: la etapa imagen → píxeles nunca vio una imagen deformada. Se aplica con `cv2.remap`
    después del render, con la calibración real, y se controla con `dist = 0`.
  - La imagen es demasiado limpia: sombras, desenfoque, brillo del vinil, exposición y JPEG, aplicados en el post.
  - El HUECO_NO_VISTO de las uñas (5/24) se baja moviendo la cámara.
  - **El ciclo completo, tomar en A y dejar en B** (`docs/26` fase 4), en `campo_linea.py`, con y sin la lectura de la
    altura y el pantógrafo del bus.
  - El ensayo general para el taller.

  Seguí **`sim-gazebo/ENCARGO_K_REALISMO_Y_CICLO.md`**.
  **◐ 07-dic, noche:** paso 1 hecho (`distorsion.py`; la distorsión calibrada mueve ≤ 3 px: no cambia la franja; Gazebo
  pone el píxel en i + 0.5). §6: bases galva/negro/mixta y detector por estructura (`camara_unas.detectar`). Paso 4:
  `ciclo.py` hace A → B → A sin toques con y sin bus (una corrida). Faltan: pasos 2, 3, 5 y las pruebas en serie.
  **✔ 11-dic, el resto (`sim-gazebo/resultados_superspeed.md`, K):** paso 2 (`sucia.py`): la imagen sucia no inventa
  nada (0 falsas en las 12 variantes) tras dos arreglos del detector (el largo del pie del protector; la cinta negra con
  piso claro de los dos lados); RETHINK con todo junto 37/42; en Gazebo la llegada no cambia (3/3, rumbo ≤ 0.13°). Paso 3
  (`barrido_unas.py`): **la cámara de las uñas a 0.20–0.25 sobre el fondo de la uña** (85 % del par; a 0.15, una medida
  mala con la base mixta); la mixta es la débil. Paso 4: 30 ciclos **29/30 con bus, 28/30 sin bus** (CENTRA al dejar;
  ganancia de la elevación cerrada con la cámara); **sin bus aguanta ±15 % de velocidad y EMPUJA el IBC si la bahía está
  ocupada: la lectura del pantógrafo hace falta para dejar.** Paso 5 ya estaba (`campo/linea/ENSAYO.md`).
  **◐ 11-dic, §7 (el pivote del G11, `sim-gazebo/pivote.py`):** la planta con un corrimiento por giro que la odometría no
  ve (σ ~8 cm, con el signo de las dos G11); control bit a bit OK. **El EKF tiene que inflar P en cada giro** (si no, la
  χ² rechaza la franja y se pierde). Tras el giro nadie lo ve salvo la cámara de las uñas: desplazador no alcanza 4–21/240,
  rumbo > 1° 17–48/240; **la cámara de las uñas tiene que medir al terminar el giro** (si no, 1 de cada 3–4 tomas mete la
  punta antes de medir; así 0–2/120 y la salida casi no choca). La marca sigue opcional. **El giro de entrada pierde ~10 cm
  de margen** (con el sesgo, la mitad cruza: como el culo en la tiza del G11) → la G11 lenta decide. Salida: ~1 m.
- **✔ L (17-dic, en SUPERSPEED) · La cámara de fábrica, la ToF y el lector de RETHINK** (`sim-gazebo/ENCARGO_L_CAMARA_FABRICA_TOF.md`,
  `resultados_superspeed.md` L). **§1:** la de fábrica asumida (PAL entrelazada, 50°, **sobre la uña izquierda, lente
  girado 10°**) mide como la C920 (lateral ≤ 0.3 cm) con `detectar(montaje=)`; control sin el giro: 0/15 o 22 cm; **con el
  giro 2° mal, +4.4 cm → se MIDE** por el punto de fuga de las uñas (`camara_unas.py --giro`, ≤ 0.10° en Gazebo, control
  sin uñas None 40/40). Cuadro entero salvo al subir/bajar (ahí un campo: la mixta 0/10 → 5/10). **§2:** banderita de 6 cm
  = 5 % del cono extendido (hace falta ~30 cm) y el eje ≥ 15 cm fuera de las tijeras; con el catálogo bien deja en N1 sin
  tocar (19/20, la otra es la cámara); **catálogo mal: la ToF para solo si el pantógrafo se frena a ≤ 0.5 al tocar
  (corre el IBC ajeno 4–6 cm); a 0.75 no lo ve y lo corre ~1 m** → buscar la presión hidráulica en el bus. Flexión
  supuesta: N1 nada, N3 3–8 cm, N5 ~14 cm: N2+ necesita otra referencia para dejar. De paso: **NIVELA a tiempo deja las uñas
  a ±1.2° con la hidráulica ×0.7/×1.3 y rozan, también con bus** (defecto de K); ~~sin arreglar~~ **arreglado: NIVELA a lazo
  cerrado con un inclinómetro en la placa de las uñas: ×0.7 11/20 → 19/20, ×1.3 1/20 → 18/20, 0 toques; muerto = como antes;
  el cero a ±0.5° (1.0° → 2/12)**. **18-dic: el «no centra en 6 intentos» con ×1.3 también: la ganancia del
  desplazador la cierra la cámara, el rumbo por mediana; ×1.3 18/20 → 19/20, K sin bus 28/30 → 29/30; control OK**. **§3:** la palmada no la ve
  la ToF; **se graba con `herramientas/rig_unas/grabar_unas.py` (un solo reloj)** y `percepcion/lector_rethink.py` afina la
  demora con los arranques del pantógrafo: hora a 21 ms, extensión p95 1.2 cm por cuadro, control con la ToF ajena «no
  confiable». Sin `_cuadros.csv` (ffmpeg) se confundió 1.4 s en un control.
- **✔ C (30-nov) · «GENERAL WEBCAM» 1080p a 640x480: RMS 0.151, fx 820.7 / fy 824.9, cx 355.9 / cy 220.3, FOV
  horizontal 42.6° (no los 54.3° de la C920); lee 1.00 m a 1.00 m. Control `--marca 0.30` no hecho: maje la da por
  buena. Ya lo usan El Aula, `sim-gazebo/` y `visibilidad_v3.py`: el tramo ciego de A2 crece de 2.4 a 3.7 m y la llegada casi no cambia (EKF máx 1.6 cm; Gazebo 0/24 fuera, uñas máx 0.6 cm).** Lo que se pidió:
  **`percepcion/CALIBRAR_CAMARA_2.md`** con maje: en Windows (la i3 sirve igual que maquinon: la calibración depende
  de la cámara, no de la compu; **no en WSL**), tablero de 22 mm (el de la C920), `--nombre trasera --res 640x480`,
  comprobación con una ArUco a 1.00 m y su control (`--marca 0.30` → ~2.00 m). Subí el `.npz` y anotá RMS, fx, fy,
  cx, cy, **FOV horizontal** y las dos lecturas en `percepcion/LEEME.md`.
  **◐ 30-nov, maquinon, falta el control:** «GENERAL WEBCAM» (USB `1B3F:2247`), `calib_trasera_640x480.npz`, RMS
  0.151, fx 820.7 / fy 824.9, cx 355.9 / cy 220.3, **FOV h 42.6°** (no 54.3°); ArUco de 15 cm a 1.00 m lee 1.00 m.
  **Control `--marca 0.30` pendiente** (se subió sin él a pedido de maje).

Al terminar cada una: esta sección con «✔» y una línea de resultado, commit + push a `main`.

## ✔ Hecha (23-nov-2026) — diagnóstico de tramas en el equipo funcional (MT 118)

**Resultado (`campo/2026-11-23/resultados.md`):** 33 pasos grabados y descifrados (joystick Y = elevación, X =
marcha; testigo del pedal `207` b0); odometría con escala (velocidad `188` × 7.30e-4 m/s, confirmada 3.443 contra
~3.4 m; ángulo `184` × 0.01°, cero = recta, topes −103 / +81); entre ejes **1.69** medido (batería de 539); timón con
lazo cerrado y **teleop por teclado en un ESP** (`herramientas/rig/teleop_wasd`) funcionando con maje en el pedal.
Pendiente: distancia de frenado, ~~odometría con giro (`percepcion/odometria.py` con `WB` 1.688 y el corrimiento de
0.325 de la motriz)~~ **hecho en código el 24-nov (`odometria.py`, `ekf.py`, `de_bus`; `LADO_MOTRIZ` confirmado; falta probarla en una curva real)**, palanca trasera atrás sin pedal.


Si te dicen «tenés un nuevo task en el CLAUDE.md», es esto. **Leé `campo/2026-11-23/DIAGNOSTICO.md`** y
guiá a maje: `grabar_can.py COM6 921600 diagnostico` (Enter = empiezo, acción, Enter = terminé; 33 pasos,
sin pedal y con pedal), después `descifrar.py` sobre el log, y commit + push del log y el resultado.
**Solo se escucha** (LISTEN_ONLY); el multipiloto real conectado normal. Qué es cada cosa del bus:
`campo/2026-11-23/QUE_ES_EL_BUS.md`.

## Tarea anterior (21-nov-2026) — banco del rig / equipo

Si te dicen «tenés un nuevo task en el CLAUDE.md», es esto. **Leé `campo/2026-11-21/CLAUDE_CAMPO.md`** y
guiá las 4 pruebas de `campo/2026-11-21/LEEME.md` (pedal, timón, CAN aislado, los tres juntos con
`herramientas/rig/rig_gui.py`), una a la vez, anotando en `campo/2026-11-21/resultados.md`. Sin montacargas.
**Cambio: maje está en el EQUIPO con la i3 → seguí `campo/2026-11-21/EQUIPO_HOY.md` (solo medir y mirar; el rig NO se conecta).**
Al terminar: esta sección a «✔ Hecha» con una línea de resultado, commit + push a `main`.

## Tarea anterior para la i3 (19-nov-2026) — en el banco, con maje (parcial: ver `emulador_pedal/LEEME.md`)

Si te dicen «tenés un nuevo task en el CLAUDE.md», es esto:

1. Actualizá (en la raíz del repo): `git pull origin main`
2. Hacé **`herramientas/rig/tarea_banco_19nov.md`** con maje enfrente, una prueba a la vez:
   (1) las pruebas de banco del **emulador del pedal** (`herramientas/emulador_pedal/`);
   (2) el **firmware del pie** (watchdog de 200 ms, rearme manual) y `pie.py`, probados contra el emulador;
   (3) el **CAN aislado** (ADuM1201 + B0505S + TJA1050) en protoboard, por etapas y con su dibujo.
3. Al terminar: **cambiá el título de esta sección a «✔ Hecha»** con una línea de resultado (o qué
   quedó pendiente de banco), y commit + push a `main`.

**Sigue pendiente (09-nov):** `herramientas/rig/tarea_firmware.md`, el `rig.ino` completo (CAN, timón y
pie en un ESP). El pie y el CAN aislado de esta tarea son sus dos primeras piezas.

**Anteriores:** ✔ 07-nov, rutas v3b (`analisis/tarea_rutas_v3b.md`): el planificador confirma el culo
de la ficha; vacío gira sin retranqueo, cargado con ≥ 1 cm, margen 7 / 5 cm.

> **21-nov-2026 · EL EQUIPO SE MOVIÓ CON NUESTRO MANDO.** En un EDR18N2 funcional prestado, por la cadena
> CAN aislada, el nodo 2 falso (`multipiloto_campo` + `multipiloto_gui.py`) movió el equipo con maje en el pedal
> real; el multipiloto real sin CAN no lo movió (control). Falta timón y pedal emulados (lunes). `docs/17`.

> **23-nov-2026 · TELEOP POR TECLADO.** Un ESP (`herramientas/rig/teleop_wasd.ino` + `teleop_wasd.py`): marcha,
> uñas, pantógrafo, desplazador e inclinación por el nodo 2 falso, y el **timón con lazo cerrado** sobre el ángulo
> real de la rueda (`0x184`). maje en el pedal real, marcha lenta: todo respondió. Odometría con escala. `docs/17`.

> **01-dic-2026 · MT 122 CALIBRADO Y RECTA CON ODOMETRÍA.** (El 21/23-nov fue el **MT 118**; el 122 es otro equipo.)
> Placa del timón soldada en el equipo (signo +1); el equipo centra la rueda solo 5 s después de arrancar; escala del
> `0x188` **6.61e-4** y recta del `0x184` **−1.3°** en el 122 (tiza); `herramientas/rig/recta_auto.py` hace 3 m con
> < 1° de giro. **02-dic: giros (T2–T6) en el mismo 122.** `campo/2026-12-01/resultados.md`.

> **09-dic-2026 · MT 122: GIROS CON LA VENTANA Y LO QUE EL BUS NO TIENE.** Los 11 giros se corren desde el teleop
> con el control (A = RUN, X = mando activo/inactivo); G1–G3 con tiza: **el eje a 1–2 cm**, G3 repetible y a 0.4°.
> **Tortuga y parking** se leen del SDO `0x5651.01` que la pantalla le escribe al nodo 3 (no se pueden poner: la
> pantalla lo reescribe). **No hay sensor de posición de las uñas en el bus** (solo válvulas y bomba mientras se
> mueve). Faltan G8, G9, G11. `campo/2026-12-09/resultados.md`.

> **10-dic-2026 · MT 122: LA VUELTA DEL PASILLO SALE.** G8/G9 (pivotes) a 0.9/1.9 cm de la tiza: `e` = 0.325
> confirmado. Escala de la marcha **6.48e-4** (×0.98). **G11 dos veces: rumbo a 0.2/0.8° y el culo pasó pegado a
> la cara de enfrente sin cruzarla**; la posición se corre 7–14 cm (patina al pivotar), y al salir de la bahía eso
> lo corrige la línea (criterio de maje). Uñas del 122: **1.06** (RETHINK 1.20). `campo/2026-12-10/resultados.md`.

> **16-dic-2026 · SIN EDR FUNCIONAL HASTA NUEVO AVISO.** Todo lo del equipo queda en pausa. Qué avanza sin él
> (Pasillo 0 en el piso, fase 1 en el banco, cámara de las uñas con el IBC Schütz, un sensor para el pantógrafo,
> el rig de producto en el banco, superspeed solo): `docs/26`, al principio.

> **18-dic-2026 · A RETHINK SOLO CON UN PROTOTIPO.** Nada de visitas para medir o preguntar: lo que dependía del sitio
> lo mide el prototipo al instalarse; lo demás se resuelve en el taller o el banco. `docs/26`, «Regla (18-dic)».

> ~~**17-dic-2026 · META NUEVA: IR A RETHINK A GRABAR.**~~ *(tumbada el 18-dic)* Sin mandar nada al equipo, con batería propia: cámara de las
> uñas (analógica de ~50°, como la de fábrica), ToF de la extensión **en el carro** (el pantógrafo sube con él), las
> webcams en la franja. Rig: `herramientas/rig_unas/`. Sim: encargo **L**. `docs/26`, arriba.

> **Aviso a quien lea `docs/01` a `docs/07`:** se escribieron antes de la medición de campo
> del 24-ago-2026 y varios números quedaron desmentidos. La sección «Corregido en campo» de
> abajo manda sobre ellos. Todavía no se reescribieron uno por uno.

---

## Lo mínimo para no meter la pata

**Máquina objetivo:** Mitsubishi **EDR18N2**, reach truck pantográfico de operador parado.
Entre ejes 1.562, radio de giro 1.797, ~~pantógrafo 0.61~~ **pantógrafo 1.067 (doble profundidad, ETR 335d; 06-nov, fichas en `herramientas/fichas/`)**, desplazador ±0.12.
Velocidad de trabajo **7.9 km/h**, no los 12 de catálogo. Sobre de velocidad: **1.5 m/s**.

**El pasillo mide 3.00 m** y no cambia. Es dato de campo, no de plano.

**La unidad de carga es un IBC de 1000 L**, jaula galvanizada sobre base de tarima:
**1200 × 1000 × 1160 mm**. En el rack presenta su cara de **1.00 m al pasillo** y entra
**1.20 m al fondo** — lo fija la bahía de 2.35 m, donde entran dos con 35 cm sobrantes.

**Las uñas entran el 1.20 entero, siempre, y al tomar se inclinan hacia atrás.** El IBC es de químicos: no se
puede sacudir ni tirar. El pantógrafo da 1.067 y la punta queda a 3 cm del cubo, así que **los 16 cm que faltan
los pone la marcha** (`APROXIMA`): no son opcionales. Con el cubo tomado, **inclinar atrás** (4°, la bahía tiene luz
arriba) lo asienta contra el carro y la curva de las uñas; con media uña adentro quedaría a un ángulo raro. Para
dejar, **nivelar** antes de bajar. Se puede andar con el pantógrafo extendido y retraerlo con carga (maje, 24-nov).

**Se dice ArUco.** No "marcadores", no "etiquetas", no "AprilTag". Es el término del proyecto
y viene de Botoni, donde el equipo definió cuáles y dónde iban.

**Se dice DB9**, y cuando importa, **DB9 macho** o **DB9 hembra**. En el montacargas es
hembra; el cable de Judit es macho. `DE-9` es el nombre formal (la letra del medio es el
tamaño de carcasa, no el género) pero acá no se usa, y **DB9 no es un error a corregir**.

**Localizan dos cámaras USB con ArUco más la odometría** — eso sigue firme. ~~El LiDAR no
navega~~ **revertido el 19-oct-2026: el LiDAR 3D vuelve al alcance para SLAM / mapeo en vivo**
(no reemplaza al ArUco, suma). El ambiente es cerrado y se va a sellar a humanos, y el LiDAR va
sobre la jaula del techo. Se compra **Unitree L2 (360°×96°) + Jetson Orin NX 16 GB**. Reactiva
la pregunta de degeneración de `analisis/analisis_degeneracion.py`. Detalle y la reversión
completa (decía/es/qué lo tumbó) en `docs/03`.

**La seguridad va aparte por norma**, no por recorte. ISO 3691-4 exige que la capa
certificada esté aislada de la navegación.

**Nunca llamar "freno automático" a nada en hardware de nivel Ingenio.** Es asistencia de
frenado en modo demostración, teleoperado con un dedo sobre un paro físico.

**El watchdog de 200 ms lo cuenta el ESP32, nunca la Jetson.** Linux no garantiza tiempo. Si
pasan 200 ms sin latido, el ESP32 corta el hombre-presente y cae el freno de resorte. El rearme
es **manual**. Y **no es la capa de seguridad certificada** — es supervisión de disponibilidad.
Detalle en `docs/10`.

**Dónde se trabaja: el taller Las Palmas de Montasa, sobre un EDR18N2 que está fuera de
operación.** Montasa no pierde dinero prestándolo — ya estaba en cero. Eso baja el costo de
equivocarse, pero **no cambia las reglas cuando se toque el equipo del cliente.**

**El Aula** es el laboratorio que se va a construir ahí — un pasillo con estantes, dentro del
taller. El nombre honra al mismo maestro que le da nombre al proyecto. **Va después del hito
del teleop**, no antes.

**Pasillo 0** es el pasillo de adentro de El Aula, y es **variable de operación**: los sectores
reales del cliente son A y B, y este es el que va antes. Nada entra al pasillo A sin haber
pasado el Pasillo 0.

**Piezas y ingeniería son cosas distintas.** El NRE es descubrir qué señal es cada cable, y
eso se paga una vez para todo el modelo, no por unidad.

---

## Corregido en campo — 24-ago-2026

Todo esto contradice lo que estaba escrito antes. **Manda esta sección.**

### Geometría del equipo

| Cota | Decía | Es | Cómo se supo |
|---|---|---|---|
| `XPIV` culo → eje de ruedas de carga | 1.91 | **1.50** | con 1.91 la esquina trasera queda más lejos del centro de giro que el propio radio de ficha (1.797). Imposible |
| Ancho | 1.054 | **1.315** en el punto más ancho | medido. Los 1.054 eran el capó |
| Silueta | rectángulo | **forma de L** | el 1.315 son las **patas portantes**, cortas y adelante. El capó atrás mide ~1.065 |
| `FLEN` uña útil | 1.21 | **1.20** | punta a torre |
| `XPIV` (06-nov) | 1.50 derivado; 1.60 supuesto del video (v2) | **1.93**, derivado: 2.91 − 1.20 + 0.219 | largo medido + ficha VDI (`x` = 0.219, eje de carga → dorso de uñas). Barrido 1.80–1.95: no cambia si gira |
| δmax (06-nov) | 78° derivado de la ficha; ≥ ~83° pedido por el video | **90°** | manual de servicio, modo de dirección 180°/360° (eventos `1.71`/`1.72`) |
| Pantógrafo (06-nov) | 0.61 | **1.067** (doble profundidad) | ficha EDR18N2 / ETR 335d |
| Esquina del culo (06-nov) | ángulo recto | **radio ~0.17** (±3 cm, no medido) | dibujo de la ficha VDI |
| Culo (07-nov) | esquinas de radio 0.17 | **cara en arco de R 1.747** (centro 5 cm detrás del eje de carga) con esquinas de transición; todo dentro del círculo de `Wa` 1.801 | **vectores** de la hoja VDI, a escala (0.1 %): `herramientas/fichas/culo_de_la_ficha.py`. Ancho a rumbo **2.967 vacío / 3.005 cargado** |
| Culo → rueda motriz (07-nov) | — | **0.240** (cota del dibujo); de serie culo → eje de carga = 0.240 + 1.562 = 1.802 | hoja VDI, dibujo de costado |
| Entre ejes (23-nov) | 1.562 (ficha de serie); 1.688 deducido del largo de 2.91 | **1.69, medido** → batería de 539, `XPIV` **1.928** | flexómetro, motriz → línea de las ruedas de carga en perpendicular (EDR18N2 funcional prestado). La motriz va en la esquina bajo el timón, con una rueda de apoyo en la otra esquina |
| `W_MAX` y `XPIV` (07-dic, MT 122) | 1.315 de tabla, nunca medido; `XPIV` 1.928 derivado | **1.315 y 1.93, medidos** | flexómetro, maje. Chasis a 6 cm del piso, punto más bajo de la torre a 5.5 cm. `campo/2026-12-07/medidas.md` |
| `FLEN` en el MT 122 (10-dic) | 1.20 (RETHINK, 24-ago) | **1.06** en el 122: otras uñas. RETHINK sigue en 1.20 | flexómetro, maje, punta → cara vertical de la uña. `campo/2026-12-07/medidas.md` |

> **Superado el 06-nov** por las filas de arriba (`analisis/rutas_resultados.md`, v3): δmax es 90° y `XPIV` sale del largo.

`XPIV = 1.50` da δmax **78°**, coherente con la ficha y con el 76° que ya usaba el visor web
por dos caminos independientes. **Sigue siendo derivado, no medido.**

### El giro

**La carga nunca es la restricción.** El IBC mide 1.00 de ancho y el equipo 1.315: retraído
queda *dentro* de la silueta. En todas las corridas el punto que traba fue el chasis, jamás
el cubo. **Girar cargado es igual que girar vacío**, tal como se observó en campo.

Eso deja sin efecto todo lo que se había planteado de sideshift activo durante el arco y de
maniobra multipunto por culpa de la carga. Eran problemas inventados por un modelo malo.

> **Matizado el 05-nov-2026 (`analisis/rutas_resultados.md`):** lo de arriba vale **para el
> chasis**, que era lo único modelado. Con las uñas en la silueta, el IBC (1.00 de ancho contra
> 0.73 de las uñas) suma 4 cm al ancho a rumbo: **3.078 m cargado contra 3.036 vacío**, los dos por
> encima de los 3.00 del pasillo. Ni vacío ni cargado gira 90° con todo el equipo dentro del
> pasillo: **las uñas (y el cubo) pasan la cara del rack, dentro de la luz de la bahía**, y cuánto
> (`PROF_BAHIA`, ≥ 15 cm según la búsqueda) **no está medido**. Se filma al operador para cerrarlo.

**El planificador correcto es Hybrid A\***, no un barrido de arcos. El equipo es no holónomo
con radio mínimo; los caminos óptimos son curvas de Reeds-Shepp. Un PuzzleBot de eje
diferencial gira en el sitio y por eso planificar ahí es trivial — acá no. Está en
`analisis/planificador_giro.py`.

Resultado con la silueta corregida, girando desde el **carril del rack opuesto**:

| Desde el rack opuesto | Completa 90° | Cambios de sentido |
|---|---|---|
| 75 cm — la línea que usa el operador | sí | **1** |
| 90 a 150 cm | sí | 0 |

La maniobra de dos tiempos que hace el operador sale sola del planificador, sin programarla.
La línea recomendada es **85 cm**: sigue en un movimiento y deja 20 cm de holgura en vez de
los 10 justos.

### El rack

De las medidas de maje: luz de 2.43 m en N1 con dos cubos apilados, plataforma del 2° a
2.545, plataforma del 3° a 1.495 del techo de N1.

```
grosor de plataforma      0.115 m
paso entre plataformas    1.380 m   (del 2° en adelante)
luz libre por nivel       1.265 m
altura del cubo           1.160 m   ← DEDUCIDA, no medida
```

La altura del cubo sale del propio dato: con 1.20 quedarían 3 cm de juego en N1 y nadie
estiba así; con 1.16 quedan 11. Es el IBC estándar.

**Alturas de uña**, medidas al fondo de la uña. Hueco del IBC 0.32 × 0.08, uña 0.036 en el
talón → ventana vertical de 0.044, centro en **0.022**. Agarre a **+0.06**, que es lo que
sube el operador.

| Posición | Base | Entrada | Agarre |
|---|---|---|---|
| N1-A al piso | 0.000 | 0.022 | 0.082 |
| N1-B sobre cubo | 1.160 | 1.182 | 1.242 |
| N2 | 2.545 | 2.567 | 2.627 |
| N3 | 3.925 | 3.947 | 4.007 |
| N4 | 5.305 | 5.327 | 5.387 |
| N5 | 6.685 | 6.707 | 6.767 |

**Elevación necesaria hasta N5: 6.77 m.** Ese es el `h3` que se le pide a Fabrizio.

### Los pasillos que dábamos por perdidos

Los dos pasillos que usa la secuencia separan filas por **4.10 y 4.20 m entre centros**, o
sea **3.00 y 3.10 m libres** con racks de 1.10 de fondo. El análisis viejo los descartó
porque comparaba contra el `Ast` de 3.82 del Baoli contrabalanceado — máquina que ya no es
la nuestra. Con el reach truck que el cliente ya opera, entran.

Su topología calza exacto con la simulación de secuencia sin que nadie la forzara:

```
-817.1 │ pasillo 3.10 │ -812.9 ‖ -811.5 │ pasillo 3.00 │ -807.4
 rojo  │      A       │ amarillo‖verde  │      B       │  azul
```

### Localización

**Lo que restringe el eje del pasillo es la pared del fondo, no los montantes del rack.**
Con las tapas a la vista el relieve casi no importa: de 15 cm a 0 cm el sigma longitudinal
apenas va de 0.14 a 0.18 cm. Sin tapas y con relieve bajo, la matriz de información se
vuelve **singular**.

`analisis/analisis_degeneracion.py` mete paredes a 4.5 m de cada extremo incluso en el caso
"abierto", y por eso **no reproduce la tabla que quedó escrita en `docs/03`**.

**El precipicio está entre 15 y 12 m de alcance efectivo.** Arriba de 15 m no pasa nada con
ningún relieve.

> **Superado el 27-ago-2026.** Todo este análisis contestaba «si el LiDAR localizara, qué haría
> falta». Se decidió que **el LiDAR no localiza**, así que la pregunta salió del alcance. Con
> ella se va también la recomendación de blancos retrorreflectivos: son otro canal de sensado,
> no un sustituto del ArUco, y se tapan igual de fácil. Se archiva, no se borra — vuelve a la
> mesa sólo si la oclusión de ArUco resulta frecuente en campo. Ver `docs/03`.

### Eléctrica

- El **EDR es EPS** (steer-by-wire): la dirección se puede interceptar eléctricamente.
  Los contrabalanceados de renta son **hidráulicos** y ahí no hay nada que interceptar.
- **El EDR no tiene pedal de acelerador.** Hay pedal de **hombre-presente** que habilita
  pero no dosifica; la velocidad sale de un **mando de mano**.
- El freno de servicio es **regenerativo por el controlador**. La capa que sí frena siempre
  es cortar el hombre-presente con un relé y dejar caer el freno electromagnético de resorte.
- Los controladores esperan **doble señal Hall redundante**. Inyectar una sola dispara falla
  y bloquea la marcha. De ahí que el DAC sea de cuatro canales.
- Mapeo del control: **RT y LT dosifican, B/O alterna sentido**, y el cambio de sentido solo
  se acepta con ambos gatillos en cero y el equipo detenido.

### Isaac Sim

| Decía | Es |
|---|---|
| ~30 GB | zip de **10.6 GB** |
| driver 535+ | **595.97** en Windows |
| RTX con 8 GB VRAM mínimo | **RTX 4080 · 16 GB VRAM · 32 GB RAM** |

La máquina de maje tiene 8 GB — la mitad del mínimo. **Correr headless y un LiDAR por
corrida, nunca varios simultáneos.** Se va a instalar en **Linux**; la descarga en Windows
se abortó y se borró.

Bug corregido en `sim-isaac/`: las 513 `PhysicsCollisionAPI` estaban aplicadas al `Xform` y
no al Gprim. UsdPhysics construye el collider a partir de la geometría, así que **piso, muros
y racks eran atravesables**. No afectaba al LiDAR RTX, que traza geometría de render.

---

## Corregido y aprendido — 18-sep-2026 · el taller y el puerto

Sesión larga. Dos frentes: se **midió la sombra** en un EDR parado en el taller de
Montasa Las Palmas, y se abrió el **puerto de servicio DE-9**. Manda sobre lo anterior.

### La sombra, medida — Las Palmas

Se midió **un solo lado** y se asumió simetría. No se pudo mover el equipo ni marcar el
piso. Estaciones tomadas desde el culo hacia la torre.

| Cota | Decía (repo) | Se midió | Veredicto |
|---|---|---|---|
| `W_RESTO` ancho del capó | 1.065 | **1.065** | confirmado |
| escalón capó → patas | 0.25 | **0.25** | confirmado |
| `L_ANCHO` largo del tramo ancho | 0.20 | **0.48** | **desmentido**, más del doble |
| `W_MAX` ancho pata a pata | 1.315 | *no se midió* | sigue siendo del repo, nunca verificado |

**Lo que ancla toda la escala lateral es `W_MAX`, y sigue sin medirse.** Con un solo lado
medido, la simetría da forma pero no da ancho. Esa medida es la número uno del próximo viaje.

**Cota dura que salió de la ficha más el ancho:**

```
XPIV < sqrt(Wa² − (W/2)²) = sqrt(1.797² − 0.6575²) = 1.6724 m
```

Si `XPIV` fuera mayor, la esquina trasera quedaría más lejos del centro de giro que el propio
radio de ficha. Imposible, igual que el 1.91 que se tumbó en agosto.

**Y hay una contradicción viva, sin resolver:** la rueda de carga cayó en la estación 282; con
`WB = 1.562` eso implica `XPIV = 1.862`, que viola la cota de arriba. Una de tres está mal:
el `Wa = 1.797` de ficha, la identificación de esa rueda, o la alineación de la cinta.
**No se resolvió. Es la pregunta que va con flexómetro al próximo viaje.**

> **09-nov (fichas):** la cota de 1.6724 **suponía esquinas en ángulo recto**. El culo de la ficha cabe
> entero en el círculo de `Wa`, así que `XPIV` = `Wa` y la cota no existe: 1.862 ya no contradice nada.
> Queda entre 1.80 (de serie) y 1.93 (batería de 539). Se cierra midiendo el entre ejes (1.56 o 1.69).

### El giro, con la silueta medida

Se corrió `analisis/planificador_giro.py` con el `L_ANCHO = 0.48` medido, barriendo `XPIV`
entre 1.30 y 1.60 para cubrir la incertidumbre:

| | Resultado |
|---|---|
| Ventana de carriles para 90° | **75–150 cm, estable en todo el rango de `XPIV`** |

**La forma domina al pivote.** Eso baja la urgencia del bloqueo 1 *para factibilidad* — el
giro entra sea cual sea el `XPIV` dentro del rango. No la baja para **control fino**: el
controlador sí necesita el número real.

**El 180° en el pasillo:**

| Caso | Ancho barrido | ¿Entra en 3.00 m? |
|---|---|---|
| Solo chasis, peor caso | 2.31 m | sí, 69 cm de sobra |
| Chasis **+ uñas**, a 75°/105° | 3.14 m | **no, faltan 14 cm** |

Lo que lo mata es el **largo**, no el ancho de las uñas. Conclusión: el 180° en pasillo **no
es confiable, y tampoco hace falta** — el reach truck maneja igual en ambos sentidos.

> **Defecto conocido, anotado y NO corregido:** `silueta()` en `planificador_giro.py`
> **no modela las uñas**. Abarca ~2.02 m (culo a cara de torre) cuando el equipo real mide
> 2.91 m con uñas. Por eso sus resultados de 90° y 180° son **solo chasis**. El 3.14 de
> arriba se calculó aparte, por geometría directa, no con el planificador.

---

## El puerto de servicio DE-9

El chino encontró un **DE-9 hembra en la tabla de fusibles** del EDR. Dice que por ahí
controlaba el equipo con **Judit**: veía sensores y movía parámetros. Se le venció la licencia.
Ese es el camino que se tomó.

### Medido, con multímetro, en el equipo

```
Óhmetro, apagado, sin adaptador:
  pin 2 ↔ pin 7   ABIERTO       → no es un bus CAN *terminado*

Voltímetro DC, encendido, negra a chasis, sin adaptador:
  1, 4, 5, 7, 9   0 V firme
  6               +0.1 V   flotante
  8               −0.1 V   flotante
  2               −5 a −12 V     VARIABLE
  3               −14.6 V estable, luego −5 a −9 V   VARIABLE
```

**Pines 2 y 3 vivos, a niveles RS-232, con actividad.** Un puerto muerto no transmite. Es la
evidencia más fuerte que ha producido cualquier punto de entrada en esta investigación.

> **Corregido el 01-oct-2026:** el razonamiento de abajo sobre el 2↔7 está mal. Los
> terminadores están en las puntas del bus: en cualquier punto de un bus CAN terminado,
> CANH↔CANL da ≈ 60 Ω. El 2↔7 abierto **sí** decía que ahí no hay CAN. Y el **pin 6 no es
> masa: es +24 V por el `4F15`** (medido 30-sep). Ver `herramientas/can/LEEME.md`.

**Por qué no es CAN:** por el **−14.6 V**, no por el 2↔7 abierto. Un stub de diagnóstico
normalmente **no lleva terminador**, así que el 2↔7 abierto no descarta nada. CAN diferencial
nunca llega a −14.6 V. *(Esto corrige un razonamiento previo de esta misma sesión.)*

**Por qué el multímetro da valores variables:** un multímetro DC promedia. Una línea que está
transmitiendo tiene su promedio corrido hacia cero desde el nivel de marca (−5 a −15 V).
El −14.6 V estable es la línea **en reposo**; el −5/−9 V es la misma línea **hablando**.

### Descartado, y por qué

| Hipótesis | Qué la tumbó |
|---|---|
| Bus CAN terminado | −14.6 V en pin 3 |
| Adaptador roto (CH340) | **loopback 37/37 perfecto** en banco. Está bueno |
| VGA / video | 9 pines en 2 filas (5+4), no 15 en 3 |

### La causa del silencio, y cómo se arregló

El cable USB-serie es **DTE**. El puerto del equipo, si es de servicio, también es **DTE**.
DTE↔DTE **directo no habla**: TX contra TX, RX contra RX. Hace falta un **null-modem**, que
cruza 2↔3.

Se compró. **Al null-modem le falta el pin 9 del lado macho — no importa**: el pin 9 es RI,
no se usa en este enlace.

### Lo que NUNCA se probó de verdad, en el equipo

- Cualquier velocidad **arriba de 14400**
- Cualquier encuadre que **no sea 8N1**

El barrido de `escucha_edr.ino` cubre 9 velocidades × 6 encuadres = **54 combinaciones**,
~3 min por pasada. Eso es lo que va al próximo viaje.

### El cable de fábrica que apareció en el taller

Un cable ethernet-a-DB9, 4 conductores, mapeo por continuidad:

```
amarillo → pin 6      café   → pin 9
naranja  → pin 2      rojo   → pin 7
```

Eso es **exactamente el pinout CiA-303 de CAN sobre DE-9** (2=CAN_L, 6=GND, 7=CAN_H, 9=V+).
**Su procedencia no está confirmada** — puede no ser de esta máquina. Es dato en tensión con
lo medido, **no una conclusión**. Se conserva. Si mañana el DE-9 resulta ser CAN después de
todo, este cable es la pista que lo anticipó.

### El cable de solo-escucha — especificación correcta

Para escuchar sin transmitir nunca:

```
equipo pin 3  →  adaptador pin 2      (su TX a nuestro RX)
equipo pin 5  →  adaptador pin 5      (tierra de señal)
adaptador pin 3   SIN CONECTAR        (nuestro TX al aire)
```

Una versión anterior decía "solo pines 2 y 5" — **está mal**, eso deja nuestro RX contra su RX.

### Judit, y de dónde salen los manuales

**Judit = JETI JUDIT**, herramienta de concesionario **Jungheinrich**, que entra por la
**Incado Box** con cable de 9 pines. Parece contradicción con una máquina Mitsubishi, y no lo
es: **MCFA distribuye Mitsubishi, Cat y Jungheinrich**. El chino tenía Judit legítimamente.
*(Esto le dio la razón al chino contra una objeción mía. Ver la regla de abajo.)*

| Manual | Qué es | Cómo se consigue |
|---|---|---|
| O&M ESR20N2 · ESR23N2 · **EDR18N2**, 01/2022 | operador | MCF Parts Client vía Montasa |
| **WENBM8550-01** | taller: códigos de falla y parámetros | igual, y es el que de verdad sirve |

**Pendientes los dos.** Ninguno se ha conseguido.

### ¿Es el DE-9 el puerto correcto?

**Sí, hasta donde se sabe.** Lo sostienen: actividad RS-232 real en 2 y 3; el testimonio del
chino; Judit entrando por 9 pines; y su ubicación en la tabla de fusibles, colgado del bus de
control y no de un periférico.

**La única sombra:** el único conector de servicio Mitsubishi/Cat documentado públicamente es
el **GSE**, un plug **cuadrado** bajo el portavasos — y eso en montacargas de combustión, no en
reach trucks. Ningún documento público muestra un DE-9 en un ESR/EDR.

**Lo que lo cierra, barato, con los paneles ya abiertos:** seguir **a dónde va el mazo del
DE-9**. El arnés es **TE 1-965484-1** (AMP Timer, automotriz wire-to-device). Si llega al
controlador de tracción, el DE-9 es el puerto de servicio y se acabó. Si llega solo al
tablero, es un puerto de display y el bus bueno está más adentro. Candidatos de reserva, en
orden: detrás del display; el puerto propio del controlador de tracción (ZAPI o Curtis, cada
uno con su consola); el puerto del cargador.

### Reglas del puerto — no negociables

- **La primera visita solo se escucha. Nunca se transmite.**
- **Jumper fuera antes de conectar al equipo.** Puentear pin 2 con pin 3 en el equipo es
  cortocircuitar dos líneas manejadas por el controlador.
- No se corta ni un cable. Es equipo de un cliente en un taller ajeno. **Nada irreversible.**

### RESUELTO — 25-sep-2026 · el cable apareció y el chino lo confirmó

Apareció en una caja del taller un **cable DB9 macho → USB, chip FTDI**, capuchón delgado.
Se le mandó foto al chino por WhatsApp y contestó: **«si ese es»**.

**Es el cable que usaba con Judit. No había caja de por medio.** Su memoria era literal —
«del montacargas directo al USB de la compu»— y yo construí encima una teoría entera de una
Incado Box perdida que nunca existió. Las Incado ni siquiera tienen RJ45.

### Lo que esto reconcilia

Durante semanas hubo dos evidencias que se contradecían: el **−14.6 V** que dice serie, y el
**nodo 30 «PC de servicio»** del manual, que dice CANopen. Con el cable confirmado, la lectura
que las deja a las dos en pie:

> **El DE-9 del equipo es un puerto SERIE.** Adentro hay una pasarela que traduce a CANopen.
> Judit habla serie con esa pasarela; la pasarela aparece en el bus como el **nodo 30**.

Con eso encajan todas las mediciones, sin descartar ninguna:

| Medición | Antes era | Ahora |
|---|---|---|
| −14.6 V en pin 3 | «raro, contradice el manual» | **es RS-232 en reposo. Correcto** |
| actividad en pines 2 y 3 | evidencia suelta | **es el par TX/RX del enlace serie** |
| pin 2 ↔ 7 **abierto** | «difícil de explicar si es CAN» | **no es CAN. Por eso está abierto** |
| nodo 30 = PC de servicio | «el puerto tiene que ser CAN» | **es cómo aparece la pasarela en el bus** |

**Ninguna medición estaba mal. El modelo estaba mal.** Otra vez.

### Qué cambia en la práctica

- **El camino es SERIE, no CAN.** El instrumento es **`escucha_edr.py`** en la laptop: el
  cable va directo al USB y el ESP32 sale del camino. El sketch queda de respaldo
- **No lleva null-modem.** El chino lo enchufaba directo y funcionaba. Se prueba así primero;
  el null-modem solo si no sale nada
- **Se levanta el techo de 14400.** El CH340 topaba ahí; un FT232 llega a 3 Mbaud. Las 54
  combinaciones del barrido se pueden correr completas por primera vez
- **El capuchón entra en la ranura** del DE-9, que está hundido entre fusibles. El DB9 de
  bornera probablemente no
- **La cadena CAN (ESP32 + TJA1050) no se tira.** Queda como segundo instrumento y para el
  bus interno, si algún día se llega al APM+

### El cable RJ45, cerrado

**No era el de Judit.** Es un cable **CANopen genérico**: CiA-303 define pinout de CAN tanto
sobre DE-9 como sobre RJ45, y este tiene las dos puntas del mismo estándar. Se vende de
estante. Su presencia en el taller no prueba nada del montacargas. Se archiva.

---

## RESUELTO — 03-oct-2026 · el DB9 es CAN, y se sabe qué pin es qué

Medido por maje en el equipo, llave OFF, óhmetro. **Manda sobre todo lo de arriba del DB9.**

| DB9 hembra | Ficha del multipiloto | Señal |
|---|---|---|
| **8** | **2** | **CAN_H** |
| **3** | **3** | **CAN_L** |
| — | **7** | **negativo de batería** (continuidad) |
| — | **8** | **+39.2 V, tensión de batería** — el equipo **no es de 24 V de batería** |

- DB9 3 ↔ 8 ≈ **120 Ω**; DB9 ↔ multipiloto 0.1–0.2 Ω por hilo: **el mismo bus**
- **Un solo terminador** (120, no 60): falta uno, probablemente en algo canibalizado
- **La carcasa del DB9 no es masa.** ~~La masa se toma del negativo de batería~~ **23-nov: la referencia del CAN es el pin 2 del DB9 (tierra del CAN, aislada de batería −); GND_bus va ahí**
- El pinout `X200` dejó de ser hipótesis en los pines 3 y 8
- **En tensión, sin resolver:** el chino usaba un cable FTDI serie en los EDR18N2

Detalle en `herramientas/can/LEEME.md` y `herramientas/componentes/LEEME.md`.

---

## El instrumento, validado antes de viajar

Primer instrumento de todo este hilo que se verificó **antes** de usarlo en el equipo.

**Cadena:** ESP32-WROOM → módulo **T132 (SP3232)** → null-modem → DB9. El SP3232 se alimenta a
**3.3 V, nunca 5 V**: su swing RS-232 sigue al VCC. UART2 en **GPIO16 (RX) / GPIO17 (TX)** para
dejar libre el USB.

| Prueba | Resultado |
|---|---|
| `prueba_cadena.ino`, 6 casos (1200/9600/38400/115200 8N1, más 9600 8E1 y 7E1) | **6 de 6 eco perfecto** |
| Control de falsación: se quita el puente | **SIN ECO en los 6** |

Los dos controles pasaron. La cadena mide lo que dice medir.

### Herramientas nuevas en el repo

| Archivo | Qué hace |
|---|---|
| `herramientas/serie/prueba_cadena.ino` | valida la cadena ESP32+T132 contra sí misma, con auto-reintento RX/TX cruzados |
| `herramientas/serie/escucha_edr.ino` | barrido pasivo 9 bauds × 6 encuadres. Tiene `MODO_FIJO` para clavar una combinación |
| `herramientas/serie/probador.py` | banco tkinter azul retro para calificar un cable USB-serie: velocidad, paridad, loopback |
| `herramientas/serie/escucha_edr.py` | **el instrumento del cable FTDI.** Barrido de 54, `--fijo`, y `--estimulo` con guion de acciones marcadas a mano. Solo lee y deja DTR/RTS en bajo. Validado contra un pty con control de falsación |
| `herramientas/serie/lineas_edr.py` | levanta DTR/RTS por fases y escucha. Pone tensión en los pines 4 y 7 |
| `herramientas/serie/saludo_edr.py` | **transmite** saludos y lecturas CiA 309-3, nunca escrituras. `--seco`, `--banco`, y separa eco deformado de respuesta |

> **(Arreglado el 11-dic: ahora exige loopback.)** **Defecto conocido de `probador.py`:** el veredicto «ESTE SIRVE» solo exige velocidad y
> paridad, y ninguna de esas dos toca los pines del DB9. Un cable puede aprobar y fallar
> loopback completo — **pasó exactamente eso** con el CH340 de reemplazo. **Solo el loopback
> prueba que el conector pasa datos.** Arreglar el veredicto o leerlo con esa advertencia.


## El manual de servicio — 18-sep-2026

Apareció el **manual de servicio Jungheinrich completo**, 259 páginas, traducido a máquina por
Google. Está en `herramientas/`. **Todo el detalle en `docs/16`.** Lo que manda desde ya:

**El EDR18N2 es un Jungheinrich ETR 335d/340/345 con placa de Mitsubishi.** La portada dice
ESR20N2/ESR23N2/EDR18N2 y el cuerpo habla de ETR. Son la misma máquina. Por eso el chino tenía
Judit: **es la herramienta nativa del equipo**, no una prestada de otra marca. Y por eso toda la
documentación Jungheinrich de la familia ETR aplica.

**El bus es CANopen a 250 kbaud.** Tabla «Sistemas de BUS utilizados», sin ambigüedad.

**El «PC de servicio» es el nodo CAN 30.** Judit habla CANopen, no serie.

**Existe el nodo 31, APM+, «Interfaz de automatización (PLC)».** El fabricante reservó un ID de
nodo para que algo externo maneje el equipo por el bus. **Eso no estaba en ningún supuesto del
proyecto** — todo `docs/10` se escribió asumiendo que la única entrada era cortar cables. No es
una solución todavía: hay que confirmar si está implementado acá y si su protocolo se puede
obtener. Pero la pregunta dejó de ser especulación y **tiene nombre**.

**Los parámetros vienen con su índice del diccionario de objetos CANopen** (`0x2100`, `0x2414`,
…), que es exactamente lo que un maestro CANopen necesita para leerlos y escribirlos por SDO.

### Lo que desmiente

| Decía | Es | Qué lo tumbó |
|---|---|---|
| El control Obed: **2.6 vueltas** de volante tope a tope | parámetro `0x2414`, fábrica **5.5**, rango 4–8 | El simulador tiene el timón **más del doble de rápido** que el real. Verificar contando a mano |
| Los 7.9 km/h de campo contradicen los 12 de catálogo | **no se contradicen.** 7.9 ≈ programa 1 (fábrica 9), 12.9 = programa 3 | `0x2108`/`0x2128` |
| Cargado y vacío se mueven igual | **solo en geometría de giro.** La velocidad se recorta por **presión hidráulica** entre 44 y 116 bar | Parámetros de desarrollo |
| «Es imposible que sea CAN» (por el −14.6 V) | **abierto otra vez** | El PC de servicio es nodo CANopen |

### La tensión con el DE-9, y la medición que la resuelve

El manual dice CANopen. La medición dijo −14.6 V, que CAN no da. **No se resuelve adivinando ni
tirando una de las dos.** La hipótesis más barata: **el chasis no es el negativo de batería**, y
todo lo medido con la punta negra a chasis está corrido.

**Va antes que cualquier otra cosa en el equipo, y son cinco minutos:**

```
1.  negativo de batería  ↔  chasis        ¿mismo punto, o hay voltaje entre ellos?
2.  pin 6  ↔  negativo de batería
3.  pin 3  ↔  negativo de batería         ← el −14.6 V, bien referido
4.  pin 2 y pin 7  ↔  negativo de batería ← CAN_L y CAN_H en reposo ≈ 2.5 V
```

Si 2 y 7 dan ~2.5 V contra el negativo de batería, **es CAN y se acabó la duda.**

Y el **cable ethernet-a-DB9 del taller sube de categoría**: mapeaba a pines 2/6/7/9, que es
**CiA-303 exacto**. Con el bus confirmado como CANopen, ahora parece justo lo que aparenta ser.

**Si resulta CAN, el ESP32 solo no basta:** hace falta un transceptor (SN65HVD230 con TWAI, o
MCP2515). Se pone en **modo listen-only**, que no manda ni los bits de reconocimiento. La regla
no cambia: **solo se escucha**.

### Lo que el manual no trae

**Los esquemas eléctricos no están.** Solo su número de dibujo. **Pedir el `99515375`**
(eléctrico) y el `99520170` (hidráulico) por Montasa. Sin el 99515375 no se sabe qué es cada
pin del DE-9, y esa es la pregunta abierta más cara del proyecto.

**Y `b1`, el ancho entre patas, tampoco:** es **opción de pedido**, de 838 a 1524 mm en pasos de
media pulgada. Dos cosas se ganan igual: el **1.315 del repo es un valor válido de tabla**
(51.75" = 1314.45 mm), y los valores son **discretos**, así que al medir basta con acercarse y
ajustar al valor de tabla. El camino limpio es el **número de serie por MCF Parts Client**.

---

## Qué se construyó — sesiones de agosto

| Qué | Dónde |
|---|---|
| Repositorio público con Pages | `github.com/Rodzilla-TheCreator/tata` |
| Índice de visuales | `index.html` → `rodzilla-thecreator.github.io/tata/` |
| **Visor del sector A** con FSM, control Obed y consola de flota | `sim-web/actual_tpl.html` → `build_actual.py` |
| Datos del sector A filtrados | `datos/sectorA.json` |
| Planificador de giro Hybrid A\* | `analisis/planificador_giro.py` |
| Medidas de campo en la secuencia | `sec/sec_tpl.html` |
| Tres planes de intervención + plan de diagnóstico | `docs/10`, `docs/11` |
| Arreglos de Isaac Sim | `sim-isaac/` |

**Control Obed:** el timón acumula y **se queda donde se deja**, como el volante real —
2.6 vueltas de tope a tope. El ángulo útil se recorta hasta 45% con la velocidad; el sobre
de 1.5 m/s dejó de ser texto y es código.

**Botoni** es el proyecto de graduación de maje, Marcelo y Pato: cuatro meses sobre un
PuzzleBot. Lo único que cruzó a TaTa es la **consola de visualización**, traída a propósito
porque es a prueba de tontos — un botón verde grande que dice START, uno rojo que dice STOP,
y así. Esa parte se queda. Nada más de Botoni entra por defecto; ver la regla de abajo.

**Consola de flota:** rediseñada sobre la consola de Botoni. El mapa domina, la FSM es un
**anillo** (el ciclo es un lazo, no una tira con scroll), la cámara bajó a miniatura, y se
agregó tiempo:
ciclos, ciclo medio, tiempo en estado, % bloqueada y ocupación del cuello de botella de A.
La barra del cuello queda gris hasta tener 25 s de muestra — 100% a los tres segundos no es
un cuello, es no haber medido.

---

## Lo que falta, en orden

### 1 · Lo que falta de la silueta ← ya no bloquea la factibilidad

**Bajó de prioridad.** El barrido de `XPIV` entre 1.30 y 1.60 dejó la ventana de carriles
quieta en 75–150 cm: el giro entra sea cual sea el valor. Sigue haciendo falta para **control
fino**, no para saber si se puede.

Queda por medir, con flexómetro:

1. **`W_MAX`, ancho pata a pata.** Nunca se midió. Ancla toda la escala lateral
2. **`XPIV`**, culo → centro de las ruedas de carga, **con plomada** para el culo. Y resolver
   la contradicción: la rueda en la estación 282 implica 1.862, que viola la cota de 1.6724
3. La dispersión de parada: **tiza en el piso donde el operador para de verdad, cinco veces.**
   Esa dispersión es literalmente el requisito de precisión que el kit debe superar

Y en el planificador: **modelar las uñas en `silueta()`**, que hoy no existen.

> **Hecho el 05-nov-2026 en `analisis/planificador_rutas.py`** (el viejo se deja como está). Y
> cambió dos cosas de esta sección:
> - **Con uñas, la forma ya no domina al pivote.** `XPIV` 1.30 → 3 cambios de sentido por giro;
>   1.50 → 0; 1.60 → desaparece la asimetría a/b. Medirlo vuelve a importar para planificar
> - **Se suman dos cosas para medir:** filmar al operador girando hacia una bahía en N1 y en N3
>   (altura de las uñas al girar, cuánto pasan la cara, qué hay en la luz a esa altura) y el
>   **radio del culo**
>
> Ver `analisis/rutas_resultados.md`.
>
> **05-nov, tarde (v2, con el video del operador):** el giro sin reversa que hace el operador
> **no existe en el modelo con δmax 78° (XPIV 1.50)**; aparece con δmax ≥ ~83° (XPIV ≥ 1.58). El
> video es evidencia de que el tope de dirección es mayor que lo derivado. **Medir el ángulo de
> tope de la rueda de dirección** pasa a ser lo primero de esta lista, junto con el retranqueo
> poste → cara del cubo de N1 (con menos de 5 cm el giro cargado no sale).
>
> **06-nov (v3, fichas y manual):** δmax es **90°** (manual), así que el tope ya no se mide para saber
> si gira. Lo primero pasa a ser **el radio de las esquinas del culo** (ficha: ~0.17) y el retranqueo:
> con 0.17, cargado pide más de 2 cm por lado. Ver `analisis/rutas_resultados.md`, v3.
>
> **07-nov (vectores de la ficha):** el culo no tiene esquinas de 0.17: la cara es un arco de 1.747 y todo
> cabe en `Wa`. Vacío **2.967** (gira sin retranqueo), cargado **3.005** (3 mm por lado). Lo que pesa
> medir pasa a ser **el retranqueo** y **culo → rueda motriz / entre ejes** (¿batería larga?).

### 2 · El puerto de servicio ← esto es lo urgente

El plan completo está en `docs/15`, actualizado por `docs/16`. Falta el viaje:

- **Primero: las cuatro mediciones contra el negativo de batería.** Deciden si el puerto es CAN
  y por lo tanto qué instrumento sirve. Cinco minutos, antes que nada más
- Seguir **a dónde va el mazo del DE-9**. Es lo que decide si es el puerto o no
- Preguntarle al chino por el **APM+**, por nombre. ¿Lo conoce? ¿Judit lo muestra? ¿Lo trae?
- Contar a mano las **vueltas de volante tope a tope**. Corrige el 2.6 del control Obed
- Sacar el **número de serie** de la placa, y pedir la configuración por MCF Parts Client
- Las **tres pasadas de escucha** con `escucha_edr.ino`. Nunca se probó arriba de 14400 ni
  fuera de 8N1
- Buscar físicamente **otro conector** con los paneles abiertos. Foto de cada uno
- Pines **5 y 6 a chasis**, que quedó pendiente
- Conseguir **WENBM8550-01** por MCF Parts Client vía Montasa

### 2b · La visita de diagnóstico al cliente

`docs/11`, doce preguntas. No se corta ni un cable. La herramienta que decide si sirve son
las **puntas de retro-sondeo**. La pregunta que todos olvidan es **cómo se borran los códigos
de falla** — sin eso el equipo queda bloqueado y se acaba el día.

> **Si el puerto habla, el `docs/10` se abarata entero.** La retroalimentación de velocidad,
> ángulo de dirección y altura que hoy se planea sacar cortando cables de Hall podría salir
> leída del bus, sin tocar un solo conductor.

### 3 · Estados de bloqueo y deadlock en la FSM

> **Hecho en modelo de referencia (02-nov-2026, `percepcion/fsm_estados.py`, `reserva.py`, `sim_coordinacion.py`):** estados de espera de verdad, reserva todo-o-nada antes de tocar el cubo, y la prueba que intenta romperla (carrera, deadlock de la línea 40, operación al azar) con sus controles. Falta integrarlo a `sim-web/` y al fierro. Lo de abajo queda como el planteo original.

Hoy `LIBRE` hace de comodín. Faltan `ESPERA_TRASBORDO`, `ESPERA_HUECO`, `ESPERA_PEDIDO` como
estados de verdad, y un **protocolo de reserva** con una prueba que intente romperlo: si A y
B reservan la última posición de trasbordo a la vez, hoy nada lo impide.

### 4 · Estados de falla y reanudación

> **Hecho en modelo de referencia (02-nov-2026, `percepcion/fsm_falla.py`):** EXTIENDE/TOMA/RETRAE no reanudables; el deshacer va en orden (deshace la micro-toma, retrae, retrocede, baja) y la FSM no cede el control antes. PARO, ARUCO_PERDIDO y HUECO_OCUPADO probados. Falta integrarlo.

Qué pasa si el ArUco no se ve, si el hueco estaba ocupado, si entra un paro a mitad de una
extensión. Hay pasos que **no se pueden reanudar a la mitad** — pantógrafo extendido en
altura. En el fierro esto es la mitad del código y hoy no existe.

### 5 · Isaac Sim en Linux

Los arreglos ya están en el repo. Clonar y arrancar con `--sin-sensores`. Primera vez compila
shaders 10–40 min con la ventana aparentemente colgada; **no matarlo**.

### 6 · Deuda menor, anotada para que no se pierda

- ~~`sim-web/build.py` tiene **el mismo bug de encoding** que se corrigió en `build_sec.py`:
  abre sin declarar utf-8 y revienta en Windows. No se tocó porque no se pidió.~~ **Arreglado el 11-dic:** además
  abría `tpl.html` relativo a la carpeta, así que desde la raíz no corría en ninguna máquina. Los cuatro builds toman
  three.js de `node_modules` o, si no está, del que trae `sim-web/dist/` (`sim-web/_three.py`); los cuatro HTML salen
  idénticos byte a byte a los versionados.
- ~~`sim-isaac/tata_sim.py` usa `--nivel scrappy|industrial|produccion|maximo`. El CLI
  **contradice la regla de este archivo** de no usar "scrappy".~~ **Hecho el 11-dic:** `--nivel ingenio`; el nombre viejo se acepta y se traduce.
- `docs/01` a `docs/07` no se reescribieron tras la medición de campo.
- El build `TaTa_Secuencia.html` **se versiona** porque lo sirve Pages: hay que reconstruir
  y commitear tras tocar `sec/sec_tpl.html`, o Pages muestra lo viejo.
- La canaleta de drenaje con rejilla que cruza el pasillo (foto IMG_0208) no está en ningún
  modelo. Para un humano es un bache; para navegación autónoma es un salto de rueda y una
  discontinuidad de odometría.
- `analisis/planificador_giro.py` → `silueta()` **no modela las uñas**. Sus números de 90° y
  180° son solo chasis. Detallado arriba. *(05-nov: `planificador_rutas.py` sí las modela; el
  viejo queda como referencia de lo que se calculó el 18-sep.)*
- ~~`herramientas/serie/probador.py` da «ESTE SIRVE» sin exigir loopback. Detallado arriba.~~ **Arreglado el 11-dic:**
  la PRUEBA COMPLETA corre el loopback (con el puente 2-3) y exige las 4 velocidades.
- El menú de servicio del display (`Settings → Menu → lift / drive / steer`) se encontró pero
  **no se documentó cómo se entra ni qué hay adentro**. Vale fotos si sobra tiempo; no es la
  prioridad, el conector sí.

---

## Cómo trabajar aquí

- Responder en **español**, directo y conciso. Máximo **400 palabras** de prosa salvo que se
  pida más; tablas, código y listas de archivos no cuentan.
- No adular ni rellenar. Si algo está mal, decirlo de frente.
- **Verificar antes de afirmar.** Casi todo lo de `docs/` tiene su cálculo en `analisis/`.
  Si vas a contradecir un número, corré el script primero.
- Cuando un cálculo contradiga algo escrito antes, **corregirlo explícitamente**.
- **Y cuando la realidad contradiga al cálculo, gana la realidad.** Pasó tres veces en esta
  sesión: el modelo decía que el giro con carga no existía y la máquina lo hace todos los
  días. Las tres veces el error estaba en el modelo, y encontrarlo mejoró el resultado.
  Antes de declarar algo imposible, preguntar si alguien ya lo está haciendo.
- **No se borra el camino.** Cuando una conclusión reemplaza a otra, la vieja **se conserva**
  junto con qué la tumbó — como hace la sección «Corregido en campo» de este archivo. Nunca
  reescribir un documento dejando sólo la versión buena: si después aparece un error, hay que
  poder volver al punto donde se tomó el desvío y decidir si se retoma con correcciones o se
  cambia por otro. Lo vigente arriba, el historial abajo, y una tabla de *decía / es / qué lo
  tumbó* en medio. `docs/03` es el modelo.
- **Botoni es mapa, no repuesto.** Sus decisiones se tomaron para un PuzzleBot de eje
  diferencial que gira en el sitio; esta máquina es no holónoma con radio mínimo. Copiar una
  decisión de allá es heredar una restricción que acá no aplica. Las huellas sirven para
  saber la dirección, no para pisarlas encima. Antes de traer algo de Botoni, decir **qué
  problema resolvía allá** y si ese problema existe acá. El caso ya pagado está más arriba,
  en el planificador: en Botoni girar en el sitio hacía trivial la planificación, y acá esa
  suposición no existe.
- **Un dato nuevo no revienta el modelo.** Cuando algo no calza, lo primero es el bloqueo
  obvio, no «todo lo que sabía ya no vale». Pasó con el cable ethernet-a-DB9: un mapeo raro
  de procedencia no confirmada no borra un voltaje medido. Se guarda como **dato en tensión**
  y se sigue con lo que sí se sabe. *Only a Sith deals in absolutes.*
- **Verificar antes de contradecir a quien lo hizo con las manos.** Se objetó que Judit no
  podía aplicar a un Mitsubishi. El chino tenía razón: MCFA distribuye las tres marcas. Quien
  operó el equipo tiene evidencia que ningún catálogo tiene.
- **Y el testimonio se verifica midiendo, en paralelo, no después.** El chino confirmó el
  cable FTDI serie dos veces — la segunda el 02-oct, **cuando la ruta serie ya se había
  agotado** — y el DB9 de este equipo resultó ser CAN (03-oct). No se sabe si recordó mal, si
  sus EDR18N2 estaban configurados distinto, o si el módulo que alimentaba esa ruta se
  canibalizó acá; sigue **en tensión**. La lección no es desconfiar de él: es que **una
  medición pasiva no compite con el testimonio, lo acompaña**. Frente a un conector
  desconocido, antes de cualquier hipótesis:
  1. **matriz completa en ohmios con la batería fuera** (en un DB9, 36 pares, cinco minutos;
     no tiene riesgo y no depende de ninguna teoría — habría mostrado el 120 Ω entre 3 y 8)
  2. **voltajes contra el negativo de batería**, llave en ON
  3. recién ahí las hipótesis, y conectar instrumentos activos
- **Verificar antes de decir que algo no existe.** Antes de afirmar que un archivo no está en
  el repo: `git fetch`. Se declaró inexistente un `docs/14` que sí estaba.
- **Consultar el CLI y los docs antes de adivinar.** Cuatro adivinanzas seguidas sobre Remote
  Control costaron más que `claude rc --help`.
- **Validar el instrumento antes de viajar.** Toda medición trae su control de falsación: si
  la prueba no puede fallar, no midió nada. El eco 6/6 solo vale porque quitar el puente dio
  SIN ECO.
- **Este proyecto no arranca resuelto.** Tratar a Botoni como una solución que solo hay que
  comprar y adaptar convierte la adaptación en el trabajo más caro del proyecto, y encima
  invisible en el presupuesto. Es el supuesto que infla o desinfla el nivel Piloto de
  `docs/05`.

## Quién es quién

**El equipo TaTa es maje, más el Chino en lo mecánico y eléctrico.** Todo lo que sigue son personas reales
con relaciones reales al proyecto, pero **ninguna de ellas está en el equipo**. Escribir o
hablar como si lo estuvieran infla el proyecto y compromete tiempo ajeno que nadie prometió.

- **maje** — el equipo. Lidera, construye todo, habla con operadores y mecánicos

**Consultables — no son equipo, no tienen tareas asignadas acá:**

- **Pato** — meses de LiDAR y SLAM en Botoni. **No es parte del equipo TaTa.** Lo valioso
  no son sus parámetros sino **por qué llegó a ellos**: qué probó, qué descartó y contra
  qué. Se le llama y se le pregunta. No se importa su stack
- **Marcelo** — localización y alineación en Botoni. Su matemática es adaptable y señala
  dónde están los problemas y dónde las soluciones. Igual que Pato: consultable, no copiable

**Equipo de ingeniería — asignado a maje:**

- **el Chino** — técnico, mecánico y sub-jefe de taller bajo Miguel, pero opera y comanda.
  **Asignado a maje**: se le puede llamar en cualquier momento. Tiene un EDR en su taller, así
  que sirve para ir a ver la máquina antes del diagnóstico. Traduce lo mecánico del montacargas
  y apoya en lo eléctrico y electrónico. **Va a la visita de diagnóstico de `docs/11`.**
  Es apodo, así se presenta él y así se le dice.

**Montasa:**

- **Omar** — dirige Montasa. **Todavía no es parte del proyecto.** Se le va a pedir
  aprobación en algún punto cercano, y ese es el momento en que entra, no antes. Perfil
  financiero, poco contexto técnico
- **Christian** — captura y medición en campo
- **Fabrizio** — mediador y cara comercial

## Reconstruir los entregables

```bash
python build_sec.py                  # simulación de secuencia
python build_actual.py               # visor del sector A
python3 sim-web/build.py             # simulador completo  (11-dic: ya no falla en Windows)
python3 sim-web/build_operador.py    # vista de operador
python3 datos/extract3d.py           # re-extraer geometría del DXF (necesita el .dxf)
python3 sim-isaac/export_usd.py      # regenerar la escena USD
node presentaciones/deck_o2.js       # deck de Omar
node presentaciones/deck_r.js        # deck de RETHINK
```

`build_sec.py` y `build_actual.py` necesitan `node_modules/three/build/three.min.js`, que no
se versiona. Si no está, se extrae del `sim-web/dist/Almacen_RETHINK_3D.html` ya construido,
que lo trae inyectado — así se garantiza la misma revisión (r13x) que usa el resto.

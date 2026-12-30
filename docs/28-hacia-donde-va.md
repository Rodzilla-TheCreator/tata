# Hacia dónde va el proyecto: opciones, qué necesita cada una y a qué precio (30-dic-2026)

**Para maje.** Con todo lo que ya hay (rig CAN + timón + pedal, line follower, cámara de las uñas, el almacén 3D de
RETHINK en `sim-web/`, Gazebo), hay cuatro caminos que se pueden vender. No se excluyen: **se recomienda el 1 como
camino principal y el 3 como venta rápida que usa el mismo hardware.**

Los precios son **estimados de orden de magnitud**, para decidir hacia dónde ir. Antes de cotizar hay que cerrarlos con
proveedores. Los números de base salen de `docs/05`: operador cargado a **$10,309/año**, Piloto en **$8,458 de piezas**,
RETHINK con dos Piloto a **$20,000**.

---

## Opción 1 · TaTa Remoto: el MT manejado desde una consola, con asistencia (recomendada)

**Qué es.** El operador se sienta en una estación fuera del pasillo (RETHINK va a sellar el área a personas) y maneja
el EDR desde una pantalla: el **almacén 3D en vivo** con el equipo ubicado por la franja y la odometría, el video de
las cámaras, y **botones de asistencia** en vez de palancas:
- «llevame a la bahía 04B22» (sigue la franja, cuenta los protectores, para y gira);
- «alinear y tomar» (cámara de las uñas: lateral, altura y extensión);
- «dejar en N1».

El operador **aprueba cada paso** y puede tomar el mando directo en cualquier momento. **Es la escalera hacia la
autonomía sin saltarse peldaños:** primero manual remoto, después asistido y después autónomo por tarea, con alguien
que supervisa.

**Por qué es la mejor apuesta:**
- **Se vende antes.** No hace falta resolver el 100 % de la autonomía: lo que el software no sabe hacer, lo hace el
  operador desde la consola.
- **El argumento de venta no es solo el salario**, que en Honduras es débil (`docs/05`, «La parte honesta»):
  - **la gente fuera del área de químicos**;
  - **un operador para 2–3 equipos** (mientras uno sigue la franja solo, maneja otro);
  - y el registro de cada toma y cada dejada, que es inventario confirmado.
- **Cada hora de operación remota graba datos** (video, sensores, decisiones del operador). Con eso se entrena y se
  valida la autonomía de verdad, con casos reales de RETHINK.
- **La seguridad se cuenta más fácil**: hay una persona en el lazo, el paro remoto y el local, y el watchdog del ESP.
  **No es la capa certificada** (`docs/04`); se dice tal cual.

**Lo que necesita (y qué ya existe):**

| Pieza | Estado | Para qué |
|---|---|---|
| Rig CAN + timón + pedal + watchdog | ✔ probado en el 122 y el 118 | manejar el equipo |
| Line follower (franja + protectores) y su calibración en el sitio | ✔ en sim, falta el fierro | ubicar el equipo en el pasillo |
| Pod de las uñas (cámara + LED + MPU + ToF + láser) | diseñado | tomar y dejar |
| **Cámaras de conducción** (ver abajo) | nuevo | que el operador vea |
| **Enlace inalámbrico industrial** (5 GHz, APs en el pasillo, cliente en el equipo) | nuevo | video + mando |
| **Paro remoto por radio propia**, independiente del WiFi | nuevo | seguridad |
| **Latido de la consola al ESP**: sin latido, para | adaptar el watchdog de 200 ms | seguridad |
| **Consola**: almacén 3D en vivo + video + botones + joystick | base en `sim-web/` (consola de flota) | la interfaz |
| Cómputo en el equipo (mini PC tipo i3, o Jetson si entra el LiDAR) | la i3 ya corre el line follower | video y percepción |

**Las cámaras para el remoto** (además de las dos de la franja y la de las uñas):

| Cámara | Dónde | Para qué |
|---|---|---|
| **Delantera gran angular** (120°) | arriba del techo protector, mirando a las uñas | ver la bahía, la carga y el pasillo adelante |
| **Trasera gran angular** | en el culo, mirando atrás y al piso | el giro: **el culo pasa a 8 cm de la cara de enfrente** |
| **Cenital del mástil** (opcional) | en el carro, mirando abajo | ver las uñas desde arriba en N2+ |
| **Fijas en el almacén** (opcional) | una por punta de pasillo | ver el equipo desde afuera; también sirven para el gemelo digital |

**En la consola, la imagen y el modelo juntos:** el 3D muestra **el margen real al poste en cada instante** (el
planificador ya lo calcula) y **no deja mandar un movimiento que choque**. Eso es lo que ningún teleop simple tiene.

**Costo estimado por equipo (piezas):**

| | USD |
|---|---|
| Rig (CAN, timón, pedal, caja, mazos) | ~300 |
| Pod de las uñas | ~200 |
| 4 cámaras de conducción + 2 de franja | ~400 |
| Cómputo en el equipo (mini PC) | ~500 |
| Cliente WiFi industrial + antenas | ~250 |
| Paro remoto por radio | ~400 |
| Alimentación, soportes, conectores | ~250 |
| **Total por equipo** | **~2,300** (con Jetson + L2, +~2,000) |

**Infraestructura por sitio, una sola vez:**

| | USD |
|---|---|
| APs industriales para el pasillo (3–4) | 2,000–4,000 |
| Estación del operador (PC, 2 monitores, joystick) | 1,500–2,500 |
| **Total** | **3,500–6,500** |

**Ingeniería por hacer** (NRE, una vez para todo el modelo): consola, video de baja demora, latido remoto, asistencias.
Del orden de **3–5 meses-persona** sobre lo que ya hay.

**Precio sugerido:**

| Forma | Precio | Notas |
|---|---|---|
| Venta | **$7,000–9,000 por equipo + $8,000–12,000 por sitio** (consola, red, instalación, calibración) | ~3× piezas en el equipo; el sitio paga la red y la puesta en marcha |
| Servicio mensual | **$450–700 por equipo al mes**, mínimo 12 meses, con mantenimiento y actualizaciones | encaja con Montasa, que ya renta |

**El retorno para RETHINK** (2 equipos, 2 turnos; 1 operador remoto por 2 equipos):
- **Ahorro: unos 2 operadores**, ~$20,600/año.
- **Inversión: ~$24,000–30,000** → se paga en **~1.2–1.5 años**.
- Lo que más pesa y no está en la cuenta: **la gente fuera del área sellada**.

---

## Opción 2 · Autonomía directa (el plan actual, `docs/26`)

TaTa toma un IBC y lo deja en otra bahía sin nadie. Ya está costeado: **Piloto $8,458 de piezas; dos por $20,000**, con
la ingeniería regalada.
- **Ventaja:** es el producto completo.
- **Riesgo:** se vende cuando el 100 % funciona. Cada caso raro (una bahía mal catalogada, la franja tapada, un IBC
  torcido) es un día perdido.
- **Bien hecho, es la Opción 1 con el operador quitándose de a poco.** Por eso conviene llegar por ahí.

---

## Opción 3 · Asistencia de toma para el operador sentado en el equipo (venta rápida)

**El pod de las uñas + una pantalla en el equipo** que le dice al operador: «2 cm a la izquierda, sube 1 cm, entra».
- Es lo mismo que la cámara de fábrica, **pero midiendo**, con línea guía y luz.
- **Sin tocar el CAN ni el manejo.** Se instala en 15 minutos en cualquier reach truck, también de otras marcas.
- **Piezas:** ~$250 (pod + pantalla de 7" + ESP).
- **Precio:** **$1,200–1,800 instalado**, o $60–90/mes.
- **Para qué sirve:** factura desde ya, prueba la cámara de las uñas con cientos de tomas reales, y le muestra el
  sistema al cliente sin riesgo. **Montasa lo puede ofrecer en toda su flota de renta.**

---

## Opción 4 · Inventario confirmado (gemelo digital)

Con el equipo ubicado (franja + odometría) y la cámara de las uñas, **cada toma y cada dejada quedan registradas con
bahía, nivel, hora y foto del IBC**. Eso es:
- un almacén 3D que dice qué hay en cada posición, actualizado solo;
- conciliación con el WMS del cliente.

- **Se vende encima de la Opción 1 o de la 3.** Precio: **$150–300/mes por sitio**.
- **Ventaja:** el argumento que `docs/05` dice que es el de verdad, la exactitud de inventario.

---

## Cómo encajan, en el tiempo

| Paso | Qué | Ingreso | Lo que aprende el proyecto |
|---|---|---|---|
| 1 | **Opción 3** en equipos de renta de Montasa | piezas + margen, mensual | la cámara de las uñas con datos reales |
| 2 | **Opción 1, manual remoto** en RETHINK (consola + cámaras + red + rig) | el primer contrato grande | la red, la demora, la consola |
| 3 | Opción 1 **con asistencias** (franja, giro, alinear y tomar) | el mismo contrato, más equipos por operador | la autonomía por partes, con un humano que corrige |
| 4 | **Opción 4** encima | mensual | inventario |
| 5 | **Opción 2**: el operador supervisa en vez de manejar | el salto de precio (+ escáner de seguridad, `docs/05`) | — |

## Lo que hay que decidir

1. **Si el próximo prototipo es remoto (Opción 1) en vez de autónomo puro.** Cambia poco del hardware (+ cámaras de
   conducción, red y paro remoto) y mucho del software: la consola pasa a ser lo principal.
2. **El precio de RETHINK.** Los $20,000 de `docs/05` regalan la ingeniería. Con el remoto se puede cotizar distinto:
   venta o mensual.
3. **Hablar con Omar** (es el momento de pedir aprobación, `CLAUDE.md`, «Quién es quién»): la Opción 3 es la que más
   le habla a un perfil financiero. Es barata, factura ya y sirve para toda la flota de renta.

## Los riesgos que hay que decir de frente

- **La red en un almacén de racks metálicos** es lo más incierto de la Opción 1: demora, cortes, sombras entre racks.
  Se mide antes con un AP de prueba. **El diseño tiene que parar solo si se corta**: latido al ESP y paro por radio
  aparte.
- **La norma no cubre bien la operación remota** de equipos industriales. Hace falta un análisis de riesgos escrito, y
  **no se dice que esté certificado** (`docs/04`, `docs/05`).
- **Garantía y responsabilidad** de intervenir equipos de clientes: Montasa es el distribuidor, y eso hay que hablarlo.
- Los precios de esta hoja son **estimados**. Se cierran con cotizaciones de cámaras, red y radio.

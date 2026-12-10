# 10-dic-2026 · MT 122: de dónde sacar la alimentación (continuidad con la batería desenchufada)

Foto `consola_puntos_bateria.jpg`, con los puntos marcados por maje:
- **negro**: negativo de batería;
- **verde**: positivo, después de unos módulos, en el mismo módulo donde llega el negativo;
- **rojo**: positivo de batería, abajo.

| Prueba | Resultado (maje) | Lectura |
|---|---|---|
| 1 · pin 6 DB9 ↔ negativo (negro) | el valor sube y sube | **capacitores cargándose**: el pin 6 alimenta circuitos con filtros hacia el negativo. Normal |
| 1 · pin 6 ↔ positivo de batería (rojo) | **abierto** | entre el pin 6 y la batería hay algo abierto con todo apagado: llave, contactor o el módulo de acceso |
| 1 · pin 6 ↔ positivo después de los módulos (verde) | **217 Ω** | el mismo ~216 Ω del 30-sep. Con todo apagado es un camino **a través de módulos**, no una conexión directa: no se sabe si con el equipo prendido hay un camino directo |
| 2 · cada pin del DB9 ↔ negativo | **ninguno pita** | confirmado: **el DB9 no tiene tierra de potencia**; el pin 2 es la tierra del CAN, aislada |
| 3 · amarillo del timón ↔ negativo | **pita** (ya se había visto) | **el amarillo ES el negativo de batería**. La tierra del rig y la de la batería son el mismo punto |
| 4 · chasis ↔ negativo | **no pita en ningún lado** | **el chasis NO es el negativo de batería**: está aislado, como es común en montacargas eléctricos. Confirma lo que decía el `CLAUDE.md` |

## Qué se concluye

- **El pin 6 no se puede usar como fuente** sin saber más: con el equipo apagado solo se ve un camino de 217 Ω a
  través de módulos, y el «acceso» (`4F15`) puede ser un módulo electrónico. **Sirve como señal** de «equipo prendido»,
  con una entrada de alta impedancia (optoacoplador), pero no para alimentar.
- **La alimentación va de los bornes de batería**, con terminales de ojo debajo de las tuercas que ya existen, sin
  cortar:
  - **negativo**: el punto negro;
  - **positivo**: el **rojo**, antes del contactor. Así el **hongo de emergencia no le corta la energía de golpe a la
    Jetson** (se corrompe el disco). Con su fusible propio y un relé o interruptor para que no descargue la batería con
    el equipo apagado.
  - el **verde** queda después del contactor: se apaga con el hongo. Sirve para lo que **debe** apagarse con el paro
    (un ESP de solo potencia), no para la Jetson.

## Lo que falta medir (con la batería desenchufada, sin riesgo)

- **verde ↔ rojo**: ¿hay un contactor o un fusible entre los dos? Si da abierto, el verde está después del contactor.
- **¿Qué son las piezas del rojo?** Una foto de cerca: el fusible principal, el contactor y sus pernos.

## La toma (10-dic, tarde · `fusibles_principales.jpg`)

**verde ↔ rojo: ABIERTO** (maje). Entre los dos hay un contactor o un fusible: el verde queda **después** del contactor y
se apaga con el hongo.

En la foto, el cable que viene de la batería (línea roja, desde el conector gris) llega al **perno de arriba del fusible
de tira de la derecha**. Abajo, el fusible baja por una barra a los bloques grandes, que parecen los contactores. **El de
fábrica ya hace una toma igual:** en el perno de abajo del fusible de la izquierda hay un cable fino con terminal de ojo
rojo, que alimenta el circuito de control.

**Dónde va la nuestra:** en el **perno de abajo del fusible de la derecha**, después del fusible principal y antes del
contactor. No la corta el hongo, y queda protegida por el fusible principal (además de por el nuestro).

**Cómo:**
- batería desenchufada;
- el terminal de ojo **arriba de todo, debajo de la arandela y la tuerca**. No entre el fusible y la barra, para que la
  corriente grande del equipo no pase por nuestro terminal;
- apretar de nuevo como estaba;
- **nuestro fusible a menos de 20 cm del perno**: 2 A para el ESP; para la Jetson, 5 A con cable 16 AWG;
- después, un interruptor (o el relé de llave), el DC-DC de 18–75 V, y lo nuestro.

**Antes, confirmar con la batería desenchufada:**
- perno de arriba del fusible derecho ↔ punto rojo de la foto anterior: ~0 Ω;
- arriba ↔ abajo del mismo fusible: ~0 Ω (fusible sano);
- abajo ↔ verde: abierto (el contactor está entre los dos).

**✔ Confirmado (10-dic, maje, batería desenchufada; puntos en `donde_medir.jpg`):**
- A ↔ B (arriba ↔ abajo del fusible derecho): **~0 Ω**, el fusible está sano;
- B ↔ C (abajo ↔ verde): **abierto**, B está antes del contactor.

**La toma va en B.** La tercera medición (A ↔ punto rojo) no hizo falta: la línea roja va directo a la batería.
Falta: comprar el ojal, el portafusible y el DC-DC de 18–75 V, y ponerla. No se ha conectado nada.

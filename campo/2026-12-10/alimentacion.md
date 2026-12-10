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

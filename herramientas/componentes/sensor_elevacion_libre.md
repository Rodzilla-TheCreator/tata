# El «sensor de altura de las secciones de la torre» (18-dic-2026)

**Miguel, jefe de taller:** «tiene un sensor de altura, pero para las secciones de la torre». Lo que dice el manual de
servicio (`herramientas/Codigos de error reach color_*.pdf`, leído con `pdftotext -layout`):

## Qué es: el sensor de elevación libre

- **Es un interruptor, no una medida.** Tiene dos contactos redundantes, uno NC y uno NA. El evento `1.24.3`, «Lógica
  de entradas redundantes del sensor de elevación libre no plausible», salta si los dos están igual más de 250 ms.
- **Dice en qué tramo va la elevación**:
  - en **elevación libre**: sube solo el carro, la torre no crece;
  - en **elevación de mástil**: ya salen las secciones de la torre.
- **Dónde cambia, lo dice un parámetro:** `0x23BB` «Altura elevación libre», que es la altura parte superior de la
  horquilla → piso cuando pasa de elevación libre a elevación de mástil. Va de 60 a 5000 mm, y de fábrica 2500 mm
  (según la tabla; **sin confirmar en este equipo**).
- **El Maestro integra la carrera de elevación por su cuenta** y la cruza con este interruptor. Eventos `1.24.4` y
  `1.24.8`: «la carrera de elevación integrada es mayor que 2 veces / 1.5 veces la altura de elevación libre establecida;
  sin embargo, el sensor indica elevación libre». O sea que **el equipo ya calcula una altura aproximada**, contando la
  bomba, y la corrige con este interruptor.
- **Hay otros interruptores en el mismo grupo:** dos señales de altura, «superior» e «inferior» (`1.24.1`), el final de
  carrera de elevación (`1.24.5`) y el límite de descenso inicial (`1.24.6`). No todos tienen que estar en el EDR: la
  lista de eventos es de toda la familia Jungheinrich, y trae cosas que este equipo no tiene (lanzaderas, colectores de
  corriente).
- **Lo que no es:** el «incrementador de medición de altura de elevación» (`1.17.9`–`1.17.18`) es otro sensor, de la
  **opción** de indicador o preselector de altura (`0x23BA`). Ese sí mide continuo, con un encoder de dos canales.

## Para qué nos sirve

- **Para la meta (N1): para nada.** En N1 la elevación no sale nunca de la elevación libre.
- **Para N2 en adelante: como punto de referencia.** La altura se puede estimar como lo hace el Maestro: **integrar la
  bomba**, que sí está en el bus (`0x187`/`0x387` mientras se mueve; 09-dic), con cero en el piso, y **corregirla
  cada vez que el interruptor cambia**, porque ahí la altura es `0x23BB`. Con dos puntos conocidos por subida, el error
  de integrar no se acumula.
- **Si alguna PDO trae la altura integrada del Maestro o el estado del interruptor, mejor todavía.** El 09-dic no se
  vio nada, pero no sabemos si en esa grabación se subió por encima de la elevación libre (~2.5 m).

## Cómo confirmarlo (solo escuchando)

1. **En el bus, LISTEN_ONLY:** subir despacio desde el piso hasta pasar claramente la elevación libre (3 m o más), y
   bajar. Se busca un bit que cambie una sola vez, en la misma altura al subir y al bajar, que es el interruptor. Y
   algún valor que crezca con la altura, que sería la altura integrada. Con flexómetro, anotar la altura de las uñas
   en el momento del cambio: eso da el `0x23BB` real.
2. **Físicamente:** foto del interruptor. Suele ser un sensor de proximidad en el mástil, que detecta cuando la
   sección interior deja su apoyo de abajo, o cuando el carro llega arriba del cilindro de elevación libre. Preguntarle
   a Miguel dónde está.
(18-dic: todo esto **en el taller**, no en RETHINK.)
3. **En el equipo del cliente no se lee por SDO** (eso es transmitir; `docs/25`). En un EDR del taller, cuando vuelva
   uno, sí: `0x23BB` y `0x23BA` con `herramientas/can/sdo_lee/`, que es solo lectura.

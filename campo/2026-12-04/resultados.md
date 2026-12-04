
## 04-dic · banco del pedal doble con `pedal_n` (laptop de maje)

**Las 9 pruebas de `PEDAL_BANCO.md` bien** (maje). Al desenchufar el ESP con todo corriendo, los relés cayeron a suelto:
**269 mV el bajo, 4810 mV el alto** (dato de maje; el alto esperado era ~12–13.8 V con la DROK: anotar a qué voltaje
estaba la DROK).
**Respuesta de maje: la DROK estaba DESCONECTADA** en esa medición. Sin la DROK, el 4.81 V del alto no puede venir de
ahí: **dato en tensión**, fuente sin identificar (¿los 5 V de los módulos por algún camino? ¿el ESP seguía alimentado?).
Las 9 pruebas se hicieron con la DROK conectada y dieron bien. Control pendiente, cuando se pueda: DROK a 13.8 V, ESP
desenchufado, pin 4 contra pin 3 → ~13.8 V; y DROK desconectada → ~0 en todos.

## 04-dic · el pedal dentro de `teleop_wasd` (cargado en el ESP)

`teleop_wasd.ino`: GPIO27 a los relés, GPIO35 el paro. Arranca **DISPARADO**; `R` rearma a SUELTO solo con paro OK,
latido vivo y el pedido suelto; pisa solo con `e=1` visto desde suelto, **marcha en 0**, CAN OPERACIONAL **y 0x184
llegando** (nunca encender pisando); dispara con watchdog 200 ms, paro cortado, CAN no operacional, sin 0x184 o `X`.
T lleva `pie=` y `paro=`. Ventana: **P** pisa/suelta, **R** rearma, etiqueta PEDAL; con el control, el pedal es **LB
sostenido**; espacio, perder el foco y cerrar sueltan. `recta_auto.py`: si ve el emulador (paro > 2000 mV) rearma,
pisa en la cuenta con la marcha en 0, corta si el pedal deja de estar PISADO y lo suelta ya parado.

Banco sin equipo, con el GPIO35 en 142 mV (módulos sin 5 V): arranca DISPARADO · `R` no rearma con el paro cortado ·
el watchdog dispara. **Falta:** con el interruptor cerrado, `R` → SUELTO y `e=1` → «no pisa con el CAN no
operacional» (sin equipo no tiene que pisar nunca). El PISADO solo se ve en el equipo.


## 04-dic · banco del pedal doble con `pedal_n` (laptop de maje)

**Las 9 pruebas de `PEDAL_BANCO.md` bien** (maje). Al desenchufar el ESP con todo corriendo, los relés cayeron a
suelto: **2, 6, 9 bajos · 4, 8, 10 altos**, como debía.

> Corrección: maje escribió «269 low 4810 high» = los pines 2-6-9 bajos y 4-8-10 altos. Se leyó como «269 mV y
> 4810 mV» y se anotó un «4.81 V con la DROK desconectada» como dato en tensión. No existe: eran números de pin.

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

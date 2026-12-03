# Sensor del pedal de hombre muerto Jungheinrich 51297587 — todo lo que sabemos (02-dic-2026)

Resumen para intentar **reparar el cilindro**. Todo lo de abajo es medido salvo donde dice «hipótesis» o «testimonio».

## Qué es

- **Pieza:** Jungheinrich **`51297587`** (etiqueta de la caja, foto del 03-dic: **`51297587-D`**, `800053` u `800083`, **`02/25`**, `2412714`: revisión D, fabricada en febrero de 2025, o sea un repuesto reciente. La etiqueta no dice el voltaje. Sin hoja de datos en la web), ítem 12 del «pedal doble» del manual de servicio,
  descrito como «Montaje; sensores» (plural). Se instala con dos tornillos M4×30 (Loctite 242, 3 Nm) y el montaje
  a 10 −2 Nm.
- **Equipo:** montacargas reach Mitsubishi **EDR18N2**, que es un **Jungheinrich ETR 335d** con otra placa.
- **Función:** hombre muerto. El operador va parado sobre **dos placas de pedal**, y el equipo **no se mueve si no
  están pisadas las dos**. Cada placa tiene su sensor debajo: **el cilindro** bajo una y **la caja** bajo la otra.
- **Conector único para los dos sensores:** TE **`1-965423-1`** (Junior Power Timer, 10 vías, 2 filas, paso 5 mm,
  macho, terminación por soldadura), etiqueta `XS160`. Pines 1–4 = cilindro, 5–10 = caja. El conector del equipo
  es una carcasa hembra marcada `SAAB 6114013`.
- **Lo que exige el equipo (manual, evento `1.06`):** cada interruptor de seguridad tiene dos salidas que deben
  estar **siempre opuestas** (0/1 o 1/0). Si quedan iguales (0/0 o 1/1) más de 500 ms, falla y el equipo frena.
  Evento `9.18.2`: si el pedal está pisado **al encender**, da error. El manual menciona **dos entradas** de hombre
  muerto (`6.29.5`) y canales A/B (`7.02.42`).
- **Alimentación que da el equipo al sensor:** ~12 V máximo, según maje. **No medido** en el conector suelto.

## El cilindro (el que falla)

- **Físico:** cuerpo roscado **M12** de acero inoxidable con dos tuercas. **Le falta la punta, o la cara sensora
  está dañada**: la cara visible no es la tapa plana normal de un sensor M12. Cable gris con 4 hilos, marcado
  `AWM 2464 80 °C 300 V VW-1` (cable genérico).
- **Testimonio:** los mecánicos dicen que está «roto del infrarrojo, no detecta». El técnico (el Chino) dice que lo
  que falla es el cilindro, no la caja.

**Pines:**

| Pin | Color | Qué es |
|---|---|---|
| 1 | café | + |
| 2 | blanco | salida A |
| 3 | azul | − |
| 4 | negro | salida B (complementaria de la A) |

**Sin alimentar:**
- café–blanco **47 k** · café–negro **47 k** · blanco–negro **94 k**: cada salida tiene 47 k al +, y entre ellas
  solo hay camino a través del café.
- azul contra todo: **abierto** en ohmios, en las dos polaridades.
- Modo diodo café (+) → azul: **~1600 mV que en un segundo se va a «1»**. Es un capacitor cargándose: el azul sí
  llega a la electrónica.

**Alimentado** (fuente al café a través de una resistencia R en serie, − al azul):

| R en serie | caída en R | voltaje en el sensor | corriente |
|---|---|---|---|
| 10 kΩ | 9 V | 2.8 V | 0.9 mA |
| 1 kΩ | 5.3 V | 6.67 V | 5.3 mA |
| 100 Ω | 0.94 V | 11.22 V | 9.4 mA |

- La corriente crece más rápido que el voltaje: es una electrónica que «arranca» (regulador u oscilador), no una
  resistencia.
- **Prende un LED amarillo**, que se ve por debajo, cerca de la entrada del cable.

**Salidas a 12 V, con 100 Ω, medidas contra el azul:**

| Qué tiene enfrente | blanco (2) | negro (4) | LED |
|---|---|---|---|
| nada | 10.7 V | 0.3 V | prendido |
| destornillador o pinza de acero en la cara | 10.7 V | 0.3 V | no cambia |
| la mano | 10.7 V | 0.3 V | no cambia |

- **Alimentación y salidas funcionan**, en un estado válido (una alta, una baja), pero **no cambian con nada**: queda
  clavado.
- **No se probó:** un imán contra la cara, ni la cámara del celular para ver si hay luz infrarroja.
- **Hipótesis principal:** es un sensor **inductivo** con la bobina o la cara dañada. Sin bobina, el oscilador no
  trabaja y la salida queda fija. Que la caja del mismo conjunto detecte acero apoya esta hipótesis (ver abajo).
- **Tipo de salida (hipótesis):** cada salida tiene 47 k interna al + y un transistor que la baja al − (bajo
  ≈ 0.3 V). Son dos salidas complementarias, del tipo NO + NC.

## La caja (sana; sirve de referencia de cómo debería portarse el cilindro)

Una caja negra rellena con una tarjeta. En su **cara trasera tiene dos círculos incrustados**, uno en cada punta.
Cable de 6 hilos:

| Pin | Color | Qué es |
|---|---|---|
| 5 | café | + |
| 7 | negro | − |
| 6 | amarillo | salida |
| 8 | verde | salida |
| 9 | naranja | salida |
| 10 | rojo | salida |

- **Ojo con los colores:** no siguen el mismo código que el cilindro. En la caja el negro es el −; en el cilindro el
  negro es una salida.
- **Sin alimentar:** el café da 47 k a cada salida, 94 k entre cualquier par de salidas, y el negro da abierto contra
  todo. Al medir continuidad café → negro aparece un destello y después abierto (un capacitor).
- **Alimentada:**

| R en serie | caída en R | voltaje en el sensor | corriente |
|---|---|---|---|
| 10 kΩ | 9.6 V | 2.3 V | 0.96 mA |
| 1 kΩ | 5.47 V | 6.60 V | 5.5 mA |
| 100 Ω | 0.96 V | 11.0 V | 9.6 mA |

  Casi idéntica al cilindro.
- **Dos LEDs** en la cara.
- **Detecta acero:** una pinza de cromo-vanadio contra un círculo hace brillar más un LED e invierte un par de
  salidas; contra el otro círculo, el otro LED y el otro par. Son dos canales independientes.

| Salida | Suelto (nada) | Acero en los dos círculos |
|---|---|---|
| 6, 9 | 0.7 V | ~11 V |
| 8, 10 | 10.6 V | 0.7 V |

## Lo que haría falta para repararlo o reemplazarlo

1. **¿Qué tiene la placa del pedal frente al cilindro?** Una chapa de acero, un imán o nada. Mirar en un equipo
   que funcione (el MT 122).
2. **¿A qué distancia de la placa queda la cara del cilindro?** Esa distancia define el alcance de detección que
   necesita un reemplazo.
3. **¿El sensor tiene que dar los dos niveles, o el equipo pone uno?** Para eso: el conector del equipo suelto, llave
   en ON, y medir los pines 2 y 4 contra el 3. Si dan 0 V, el equipo no tiene resistencia de subida y el sensor tiene
   que poner el alto, como el original con sus 47 k.
4. **Un reemplazo genérico posible (hipótesis):** sensor inductivo M12 de 4 hilos con salidas complementarias
   (antivalentes, NO + NC), que funcione a 12 V. Si es NPN, se le agrega una 47 k de cada salida al + para copiar al
   original. Hay que verificar el alcance (en M12 suele ser 2–4 mm) y el tipo de salida.
5. **Repuesto original:** pedir el `51297587` por Montasa (MCF Parts Client).

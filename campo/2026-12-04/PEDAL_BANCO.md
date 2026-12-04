# Encargo para el Claude de campo (i3) · 04-dic-2026 · el emulador del pedal doble, en el BANCO

Si te dicen «tenés un nuevo task en el CLAUDE.md», es esto. **maje armó el emulador del pedal doble** (cilindro + caja
en un solo conector, con dos módulos de relé). Hay que **cargar `pedal_n` en el ESP y probarlo en el banco**, con la
DROK haciendo de montacargas. **NO se conecta al equipo hoy.** Todo el contexto: `herramientas/emulador_pedal/PEDAL_DOBLE.md`.

## Lo que armó maje (para que sepas qué medís)

```
caja 2 (relés)                                          conector del sensor viejo (TE 1-965423-1, XS160)
  pin 1 (+) ──[10k + 5k1]──┬── NC del módulo B           puentes: 2–6–9  y  4–8–10
                           └── NO del módulo A           5 y 7 sin conectar
  pin 3 (−) ───────────────┬── NC del módulo A
                           └── NO del módulo B
  COM A ── 2–6–9           COM B ── 4–8–10
  5 V del ESP ── interruptor ── VCC de los módulos; IN de los dos al GPIO27; GND al GND del ESP
  divisor en la caja 2: 10 k del VCC (después del interruptor) + 20 k a GND → hilo → GPIO35
caja 1 (ESP): 100 k del GPIO35 a GND (si se corta el hilo, lee 0 V)
```

Lo que tiene que dar (detectando = pisado):

| Estado | 2 | 4 | 6, 9 | 8, 10 |
|---|---|---|---|---|
| **suelto** (relés sin bobina) | bajo | alto | bajo | alto |
| **pisado** (relés con bobina) | alto | bajo | alto | bajo |

## 1 · Cargar el ESP

```
cd C:\Users\rodm_\Desktop\tata_repo
git pull origin main
arduino-cli board list
arduino-cli compile --upload -p COM6 --fqbn esp32:esp32:esp32 herramientas\rig\pedal_n
```

(core esp32 **3.3.12**; el puerto puede no ser COM6). Si no hay `arduino-cli`, maje carga `herramientas/rig/pedal_n/`
con el Arduino IDE. **Ojo: esto reemplaza al `teleop_wasd`.** Para los giros hay que volver a cargar
`herramientas/rig/teleop_wasd` al terminar.

Monitor serie a **115200** (`arduino-cli monitor -p COM6 -c baudrate=115200`, o el del IDE). Teclas: **`n`** alterna
suelto/pisado y muestra el GPIO35 en mV en cada cambio; **`v`** lo muestra sin cambiar nada.

## 2 · Las pruebas (una a la vez, anotar cada número)

DROK a **12–13.8 V** (el equipo da 13.8 V, dato de maje): **+ al pin 1 y − al pin 3 del conector**. Multímetro en
DC, **punta negra en el pin 3**, puntas fijas con caimanes.

| # | Qué | Esperado | Medido |
|---|---|---|---|
| 1 | ESP **desenchufado** | fila «suelto»: 2, 6, 9 ≈ 0 · 4, 8, 10 ≈ alto | |
| 2 | ESP enchufado, recién arrancado (no se aprieta nada), interruptor cerrado | «suelto» igual; `v` ≈ **3100 mV** | |
| 3 | **`n`** (pisado) | fila «pisado»: 2, 6, 9 alto · 4, 8, 10 ≈ 0 | |
| 4 | **`n`** otra vez | vuelve a «suelto» | |
| 5 | pisado, después **abrir el interruptor** | relés caen → «suelto»; serie dice `CORTE`; `v` ≈ 0 | |
| 6 | **cerrar el interruptor** | sigue **suelto** (no vuelve a pisar solo) hasta otra `n` | |
| 7 | **control:** pisado, soltar el hilo del GPIO35 en la caja 2 | `CORTE`, `v` ≈ 0, relés caen, `n` no pisa | |
| 8 | pisado, **desenchufar el ESP** | «suelto» | |
| 9 | 20 veces `n` | siempre una fila entera, nunca dos salidas iguales del mismo par al quedar quieto | |

**Valores de «alto»:** sin el equipo solo carga el multímetro, así que el alto da casi lo de la DROK (~12–13.8 V).
**«Bajo»** ≈ 0 V. Si alguna salida queda a medias (2–8 V), una conexión está floja: parar y revisar.

**Si en el paso 3 sale al revés** (2, 6, 9 bajos con `n`): están cruzados el NC y el NO de un módulo, o los COM. Avisá
antes de tocar.

## 3 · Al terminar

- Anotá la tabla en **`campo/2026-12-04/resultados.md`** (con fotos de las cajas si maje las manda).
- **Volvé a cargar `herramientas/rig/teleop_wasd`** en el ESP.
- En `CLAUDE.md`, la tarea **E** con «✔» y una línea de resultado; commit + push a `main`.

**Pendiente (no hoy):** el `pedal_n` no tiene watchdog. Para el equipo, el pedal tiene que ir en el firmware del teleop
(GPIO27 con el latido de 200 ms y el GPIO35 pasando a DISPARADO con rearme manual). Eso lo hace el Claude de la nube.

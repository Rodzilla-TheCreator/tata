# 01-dic-2026 · MT 122 — teleop con la placa del timón soldada, recta con odometría, calibración del 122

**Equipo: EDR18N2 MT 122** (el del 21/23-nov fue el **MT 118**). Mañana (02-dic) se sigue en el **mismo 122**.
maje parado en el pedal real en todas las pruebas de movimiento. CAN aislado al DB9, timón emulado (placa soldada),
multipiloto falso. Laptop de maje (COM6 = ESP con `herramientas/rig/teleop_wasd`).

Detalle de cada corrida: `campo/giros_odometria/resultados.md`. Logs en `herramientas/rig/logs/` (`teleop_wasd_20261201-*`,
`recta_auto_20261201-*`).

## Antes, en banco (26–27-nov)

- **Placa aislada soldada** (ADuM1201 + B0505S + TJA nuevo): loopback contra el TJA viejo con `herramientas/can/loopback_dos`:
  aislado → bus → viejo **20/20**, y 0 con el CANH suelto (control). `herramientas/can/LEEME.md`.
- **Placa del emulador del timón soldada**: banco con el Arduino leyendo (`herramientas/emulador_timon/banco_timon.py`):
  **PASA** (error máx 0.023 V, radio 1.94–2.03). Calibración nueva verde k=1.380 o=0.093, café k=1.374 o=0.123, en los
  tres sketches. `herramientas/emulador_timon/LEEME.md`.

## Lo que se encontró hoy

| # | Decía | Es | Cómo se supo |
|---|---|---|---|
| 1 | signo del timón −1 (23-nov) | **+1 con la placa soldada** (verde/café quedaron cruzados respecto al protoboard) | todo objetivo iba al revés; con «invertir timón» respondió bien |
| 2 | «la rueda saltó a 40° por volante acumulado» | **el equipo centra la rueda solo al arrancar**: 5.0 s después de `OPERACIONAL` la lleva a ~+40° (~50 °/s) y la vuelve a `ang` 0.4–0.9, sin mando | tres arranques iguales (12:51:09, 13:22:04, 13:30:43); maje: «el equipo solo alinea la rueda». El 23-nov 13:13:48 tiene la misma forma |
| 3 | escala del `0x188` 7.30e-4 | **6.61e-4 en el 122** (×0.905) | 3 m de cinta ida y vuelta con el teleop: 3.302 y 3.324 de odometría; las dos rectas de antes daban lo mismo |
| 4 | recta del `0x184` en +1.20 (a ojo, 118) | **−1.3 ± 0.3 en el 122** | tiza en I/D: con +1.20 giró −4.5° y se corrió 12.3 cm en 3 m; con −1.07 giró −0.5…−1.0° y 1–2.5 cm |
| 5 | escala lineal hasta 0.35 m/s (23-nov) | a **0.40 m/s da ~7 % alto** aun con 6.61e-4 | recta de 14:14 sin tortuga (olvido): tiza 3.10 contra 3.36 de log. Sin explicar (¿no lineal? ¿patina?) |
| 6 | — | **frenado: 29 cm desde 0.38 m/s, 4.6 cm desde 0.12 m/s** | rectas automáticas, del corte de marcha a parado |

Parámetros por equipo:

| Parámetro | MT 118 (23-nov) | MT 122 (01-dic) |
|---|---|---|
| escala del `0x188` | 7.30e-4 (una corrida, 3.443 contra ~3.4) | **6.61e-4** (a 0.12–0.14 m/s) |
| recta del `0x184` | +1.20 (a ojo) | **−1.3 ± 0.3** (tiza) |
| topes de la rueda | −103 / +81 | sin medir (los botones mandan −100 / +78) |
| centrado al arrancar | (visto una vez, sin el arranque en el log) | ~+40° y vuelta, termina en 0.4–0.9 |

## Lo que se cambió en el código (todo en `main`)

- `herramientas/rig/teleop_wasd/teleop_wasd.ino` (cargado en el ESP): **signo +1**; **ESCALA_VEL 6.61e-4** (MT 122);
  **anti-acumulación del timón**: empuja el volante hasta 0.4 s sin avance de la rueda y después espera (`tim=ESPERA`)
  hasta que la rueda avance 0.3°; `SENTIDO AL REVES` pide 2° en 0.6 s; `SIN RESPUESTA` a los 2 s. Calibración k/o nueva.
- `herramientas/rig/teleop_wasd.py`: **ya no desarma el ESP al cerrar** (se puede alternar con `recta_auto.py` sin ciclar
  la llave); muestra ARMADO si el ESP ya venía armado; **rueda recta = −1.3** (`RECTA`), recetas como δ desde la recta,
  odometría en vivo desde −1.3.
- `herramientas/rig/recta_auto.py` (nuevo): recta automática **con corrección por odometría** (pose del medio del eje con
  `percepcion/odometria.py`; `sin δ = WB·(K1·y + K2·σ·θ)`, K1 1, K2 2, ±10°). Arma desde cero si hace falta (llave OFF +
  Enter) o sigue si el equipo ya está prendido; espera el centrado del arranque; no toca el timón quieto; marcha 100/255
  por defecto (tope 120); `--recta` −1.30 por defecto; `--escala` 1.0 (la escala ya va en el ESP); deja `MARCA 1` para
  `odometria_log.py`; imprime el corrimiento del eje y del culo. Corta si: Enter, llega, desvío > 30 cm o 10°, rueda
  > 14° de la recta, `SIGNO_MAL`/`SIN_184`, sin ESP, CAN caído, 8 s sin moverse, 180 s.
- `herramientas/emulador_timon/timon_lazo/timon_lazo.ino`: signo +1 y calibración nueva (el lazo viejo, sin la
  anti-acumulación: no se usó hoy).

## Pendiente

- **Mañana, en el 122: los giros (T2–T6 de `campo/giros_odometria/LEEME.md`)**, con el teleop. Primero **T2**: rueda al
  tope corto (+78) con el equipo quieto, tiza I1/D1, **M**, W hasta que la ventana diga −90°, **M**, tiza I2/D2, seis
  distancias. Después T3 (tope largo) para el `e` de la motriz. Medir de paso **los topes reales del 122**.
- Control de la recta con −1.30 (I1-I2 = D1-D2), si sobra tiempo.
- Escala a 0.40 m/s (~7 % alta): andar con tortuga hasta entenderlo.
- `odometria_log.py`: su «cierre» da 1.8–3.6 cm con medidas que un ajuste propio cierra en 0.3 cm. Revisar el cálculo.
- `timon_lazo.ino` sin la anti-acumulación del timón.
- Para volver al 118 hay que recargar el ESP con su escala (7.30e-4) y usar `--recta` / `RECTA` +1.20.

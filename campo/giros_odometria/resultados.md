# Giros con odometría y tiza · resultados

Protocolo en `LEEME.md`. Una sección por prueba, apenas termina. Medidas en cm.

**Fecha:** —  · **Equipo:** EDR18N2 funcional prestado · **Log:** `herramientas/rig/logs/teleop_wasd_<fecha>.log`

## T0 · Preparación

| Qué | Valor |
|---|---|
| `odometria_log.py --prueba` | — |
| marcas I / D sobre el eje de carga, o cuánto por delante (`--adelante`) | — |
| I ↔ D en el equipo (`--ancho`) | — |
| piso (superficie, libre de cuánto) | — |

## Plantilla (copiar por prueba)

### Tn · <rueda> · <marcha> · MARCA n

| Etiqueta al parar | giro … · avance … · de lado … · medio del eje … |
|---|---|

| | 1ª | 2ª | (3ª) |
|---|---|---|---|
| I1 ↔ D1 | | | |
| I2 ↔ D2 | | | |
| I1 ↔ I2 | | | |
| D1 ↔ D2 | | | |
| I1 ↔ D2 | | | |
| D1 ↔ I2 | | | |

Lo que dio `odometria_log.py … --marca n --tiza …`:

```
```

Notas (la rueda, el piso, si patinó, si se paró a mitad):

## Resumen

| Prueba | Giro log / tiza | Medio del eje: log vs tiza | Lo que ajusta |
|---|---|---|---|
| T1a | | | centro · marcha |
| T1b | | | centro · marcha |
| T2 | | | e · giro |
| T3 | | | e · giro |
| T4 | | | **¿la vuelta con odometría sola?** |
| T5 | | | giro ×4 |
| T6 | | | escala del ángulo |

## 01-dic-2026 · notas de la mañana (recta_auto.py, placa del timón soldada)

- **El equipo centra la rueda solo al arrancar.** 5.0 s después de `OPERACIONAL` (12:51:09, 13:22:04, 13:30:43), node 4
  lleva la rueda a ~+40° (~50 °/s) y la vuelve al centro, **sin mando nuestro** (gps 0, sin objetivo). Termina en
  `ang` 0.4–0.9 (la recta del modelo es 1.20). Decía: «salto por volante acumulado» → es: la rutina de arranque
  (maje: «el equipo solo alinea la rueda al centro»). El 23-nov 13:13:48 tiene la misma forma (sin el arranque en el log).
- El sentido del timón con la placa soldada es **+1** (con el protoboard era −1).
- `recta_auto.py`: arma siempre desde cero (llave OFF + Enter), espera la vuelta de centrado y no toca el timón
  hasta arrancar. Primer intento de marcha: 4 s con `x182=003C0000 02…` y el equipo no se movió (¿pedal?, sin confirmar).

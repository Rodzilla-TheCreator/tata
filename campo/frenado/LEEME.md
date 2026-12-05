# Distancia de frenado, por velocidad (preparado el 05-dic-2026)

**Para qué:** saber cuánto se pasa el equipo después de cortar, para que el programa corte antes (la G11, la llegada a
la cruz de la bahía, cualquier parada). Obed (operador de RETHINK): el equipo trabaja a **5–8 km/h (1.4–2.2 m/s)**. Eso
queda lejos por ahora: se mide de a poco, primero en **tortuga** y después sin tortuga, hasta donde dé el espacio.

## Lo que ya hay (01-dic, MT 122, cortando la marcha, `herramientas/rig/frenado.py`)

| v al cortar | Frenó | Tardó |
|---|---|---|
| 0.047 m/s | 1.6 cm | 0.62 s |
| 0.117 m/s | 4.6 cm | 0.61 s |
| 0.130 m/s | 5.0 cm | 0.59 s |
| 0.379 m/s | 28.6 cm | 1.84 s |

Ajuste `d = v·t0 + v²/(2a)`: **t0 = 0.22 s, a = 0.35 m/s²**, residuo 0.3 cm. **Extrapolado** (no medido): 0.8 m/s →
~1.1 m; 1.4 m/s → ~3 m; 2.2 m/s → ~7 m. **Soltar la marcha frena suave** (la rampa del controlador): a las velocidades
de Obed, parar así toma metros. Por eso hay que medir también las otras dos formas de frenar (abajo).

## Las tres formas de frenar

| Forma | Qué es | Cuándo la usa el sistema |
|---|---|---|
| **1 · Soltar la marcha** (marcha 0) | la rampa del controlador, regenerativa | toda parada normal: llegar a la cruz, la G11 |
| 2 · Contramarcha | pedir marcha al revés hasta parar (frenado regenerativo fuerte) | paradas cortas a más velocidad. **Todavía no está en `recta_auto.py`** |
| 3 · Pedal suelto | el hombre muerto: freno de resorte | el paro, el watchdog. Es la del Bloque 3 del hito |

**Hoy se mide la 1**, que ya funciona. La 2 y la 3 piden cambios en `recta_auto.py` y van después.

## Cómo (forma 1, con `recta_auto.py`)

maje en el pedal real. Rueda recta. Piso libre de ~5 m. Ida con W y vuelta con `--atras`, así el equipo vuelve al
mismo lugar y cada velocidad sale medida en los dos sentidos.

```
cd C:\Users\rodm_\Desktop\tata_repo\herramientas\rig
py recta_auto.py COM6 --metros 2.5 --marcha 40
py recta_auto.py COM6 --metros 2.5 --marcha 40 --atras
... (60, 80, 100, 120)
py frenado.py --desde 20261206
```

| Tanda | Marchas (de 255; `recta_auto` topa en 120) | Repeticiones |
|---|---|---|
| **Tortuga** | 40 · 60 · 80 · 100 · 120 | ida y vuelta, ×2 |
| **Sin tortuga** | 40 · 60 · 80 · 100 · 120 | ida y vuelta, ×2. Si no alcanza el espacio, `--metros 2` |

- `recta_auto` imprime «frenó en …» al final de cada corrida, y lo deja en el log.
- **Control con tiza**, una vez por tanda: marca al arrancar y al parar, y comparar con lo que dice la odometría (la
  escala dio ~7 % alta a 0.40 m/s el 01-dic; si se repite, la distancia de frenado sale larga en la misma proporción).
- Anotar si la velocidad llegó a estabilizarse antes del corte (sin eso, la `v` al cortar no es la de crucero).
- Al terminar: `py frenado.py --desde AAAAMMDD` → la tabla y el ajuste van a `campo/frenado/resultados.md`.

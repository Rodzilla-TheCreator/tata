#!/usr/bin/env python3
"""¿Línea en el piso + odometría? (05-dic-2026). Entrar a una bahía desde el pasillo con la receta del pasillo
(analisis/giro_opciones.py, la vuelta de la G11: rueda −96.6°, W hasta giro +90°, rueda recta, W 7 cm), cortando cada
tramo por lo que CREE la odometría (campo/giros_odometria/presupuesto_error.py), y viendo dónde quedan las uñas.

La línea da lo lateral y el rumbo durante el traslado; lo longitudinal (a lo largo del pasillo) sale de una marca en la
bahía o de la odometría. Después del giro de 90°, el error longitudinal del pasillo se vuelve error LATERAL en la bahía.

    python3 analisis/linea_odometria.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "campo", "giros_odometria"))
from presupuesto_error import E0, run   # noqa: E402  (misma cinemática: entre ejes 1.688, motriz corrida 0.325)

PUNTA = 0.981                      # medio del eje de carga → punta de las uñas, retraído
ENTRA = [(-96.6, 1, "giro", 90), (0, 1, "s", 0.07)]
TOL, DESPL = 4.5, 12.0             # cm: requisito lateral (docs/02) · carrera del desplazador


def componer(p0, rel):
    x0, y0, t0 = p0
    x, y, t = rel
    return x0 + x * math.cos(t0) - y * math.sin(t0), y0 + x * math.sin(t0) + y * math.cos(t0), t0 + t


def punta(p):
    return p[0] + PUNTA * math.cos(p[2]), p[1] + PUNTA * math.sin(p[2]), p[2]


def caso(nombre, n, s_long, s_lat, s_th, s_k, s_e, s_b, antes=None, rng=None):
    """s_*: desvíos de la pose al empezar el giro (cm, cm, °) y de la planta (escala, e en m, recta en °).
    antes: tramos previos (traslado por odometría) en vez de una pose inicial con error."""
    ref = punta(run((antes or []) + ENTRA, 0, 1, E0))
    lat, prof, rumbo = [], [], []
    for _ in range(n):
        b, k, e = rng.normal(0, s_b), 1 + rng.normal(0, s_k), E0 + rng.normal(0, s_e)
        p0 = (rng.normal(0, s_long) / 100, rng.normal(0, s_lat) / 100, math.radians(rng.normal(0, s_th)))
        p = punta(componer(p0, run((antes or []) + ENTRA, b, k, e)))
        lat.append(abs(p[0] - ref[0]) * 100)      # a lo largo del pasillo = de lado en la bahía
        prof.append(abs(p[1] - ref[1]) * 100)     # hacia el fondo de la bahía
        rumbo.append(abs(math.degrees(p[2] - ref[2])))
    lat, prof, rumbo = map(np.array, (lat, prof, rumbo))
    print("%-58s de lado p50/p95 %4.1f/%4.1f cm · fondo %4.1f/%4.1f · rumbo %.2f/%.2f° · ±%.1f cm: %3.0f %% · "
          "dentro del desplazador: %3.0f %%" % (nombre, *np.percentile(lat, [50, 95]), *np.percentile(prof, [50, 95]),
                                               *np.percentile(rumbo, [50, 95]), TOL, 100 * np.mean(lat <= TOL),
                                               100 * np.mean(lat <= DESPL)))
    return lat


if __name__ == "__main__":
    rng = np.random.default_rng(5)
    N = 1500
    print("Entrar a la bahía con la receta. Error de la PUNTA DE LAS UÑAS respecto del plan.\n")
    caso("A · línea + marca en la bahía, giro calibrado", N, 1.0, 1.0, 0.3, 0.01, 0.02, 0.3, rng=rng)
    caso("B · línea, sin marca: lo longitudinal por odometría (10 m)", N, 10.0, 1.0, 0.3, 0.01, 0.02, 0.3, rng=rng)
    caso("C · línea + marca, giro SIN calibrar (escala ±3 %, e ±5 cm)", N, 1.0, 1.0, 0.3, 0.03, 0.05, 0.3, rng=rng)
    caso("D · odometría sola: 10 m de traslado + giro, calibrado", N, 0, 0, 0, 0.01, 0.02, 0.3,
         antes=[(0, 1, "s", 10.0)], rng=rng)
    caso("E · control: línea + marca, sin error en la planta", N, 1.0, 1.0, 0.3, 1e-9, 1e-9, 0.0, rng=rng)
    print("\nUna fuente a la vez, sobre A (+1σ):")
    ref = punta(run(ENTRA, 0, 1, E0))
    for nom, k, e in (("escala +1 %", 1.01, E0), ("e +2 cm", 1, E0 + 0.02)):
        p = punta(run(ENTRA, 0, k, e))
        print("  %-12s de lado %+.1f cm, fondo %+.1f cm, rumbo %+.2f°" % (
            nom, (p[0] - ref[0]) * 100, (p[1] - ref[1]) * 100, math.degrees(p[2] - ref[2])))

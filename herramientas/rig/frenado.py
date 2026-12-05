#!/usr/bin/env python3
"""frenado.py — la distancia de frenado de cada corrida de recta_auto.py (05-dic-2026).

Lee los logs de herramientas/rig/logs/recta_auto_*.log: la velocidad al cortar la marcha (línea «PARA … vel=»), cuánto
avanzó después (FIN x − PARA x, por odometría) y cuánto tardó en parar (desde el PARA hasta |vel| < 0.005 en las T).
Descarta los logs del banco simulado (el x182 de las T no trae los 8 bytes). Ajusta

    d = v·t0 + v² / (2·a)        t0 = el retardo hasta que empieza a frenar · a = la desaceleración

por mínimos cuadrados y dice cuánto daría a otras velocidades. Arriba de la velocidad más alta medida es EXTRAPOLACIÓN.
Ojo: la escala del 0x188 dio ~7 % alta a 0.40 m/s (01-dic); a esa velocidad la distancia sale ~7 % larga.

    py frenado.py                 todas las corridas reales
    py frenado.py --desde 20261206 solo desde esa fecha (AAAAMMDD)
"""
import argparse
import glob
import os
import re

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
T_RE = re.compile(r"^(\d\d):(\d\d):(\d\d\.\d+) T .*x182=([0-9A-F]+) .*vel=(-?[\d.]+)")
PARA_RE = re.compile(r"^>>> (\d\d):(\d\d):(\d\d\.\d+) PARA \((.*)\) x=(-?[\d.]+) vel=(-?[\d.]+)")
FIN_RE = re.compile(r"^>>> \S+ FIN x=(-?[\d.]+)")


def seg(h, m, s):
    return int(h) * 3600 + int(m) * 60 + float(s)


def leer(ruta):
    real, para, fin, ts = False, None, None, []
    with open(ruta, encoding="utf-8", errors="replace") as f:
        for l in f:
            m = T_RE.match(l)
            if m:
                real |= len(m.group(4)) == 16
                ts.append((seg(*m.groups()[:3]), float(m.group(5))))
                continue
            m = PARA_RE.match(l)
            if m:
                para = (seg(*m.groups()[:3]), m.group(4), float(m.group(5)), float(m.group(6)))
                continue
            m = FIN_RE.match(l)
            if m:
                fin = float(m.group(1))
    if not (real and para and fin is not None) or abs(para[3]) < 0.02:
        return None
    t_para = para[0]
    t_parado = next((t for t, v in ts if t > t_para and abs(v) < 0.005), None)
    return dict(log=os.path.basename(ruta), motivo=para[1], v=abs(para[3]), d=abs(fin - para[2]),
                t=(t_parado - t_para) if t_parado else float("nan"))


def ajustar(v, d):
    """d = t0·v + (1/2a)·v²  → mínimos cuadrados en (t0, 1/2a), sin término constante."""
    A = np.column_stack([v, v * v])
    (t0, k), *_ = np.linalg.lstsq(A, d, rcond=None)
    return t0, (1 / (2 * k) if k > 0 else float("inf"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", default="")
    a = ap.parse_args()
    rutas = sorted(glob.glob(os.path.join(AQUI, "logs", "recta_auto_*.log")))
    filas = [r for r in (leer(p) for p in rutas if os.path.basename(p)[11:19] >= a.desde) if r]
    if not filas:
        raise SystemExit("no hay corridas reales con un corte en marcha")
    print("%-34s %8s %9s %8s  %s" % ("log", "v (m/s)", "frenó (cm)", "t (s)", "motivo del corte"))
    for r in sorted(filas, key=lambda r: r["v"]):
        print("%-34s %8.3f %9.1f %8.2f  %s" % (r["log"], r["v"], 100 * r["d"], r["t"], r["motivo"]))
    v = np.array([r["v"] for r in filas])
    d = np.array([r["d"] for r in filas])
    if len(set(np.round(v, 2))) < 2:
        raise SystemExit("\nhace falta medir al menos dos velocidades distintas para ajustar")
    t0, acel = ajustar(v, d)
    res = d - (t0 * v + v * v / (2 * acel))
    print("\nAjuste d = v·t0 + v²/(2a):  t0 = %.2f s · a = %.2f m/s² · residuo máx %.1f cm (%d corridas)" %
          (t0, acel, 100 * np.max(np.abs(res)), len(filas)))
    vmax = v.max()
    print("\n%10s %10s %12s" % ("v (m/s)", "km/h", "frena (cm)"))
    for vv in (0.05, 0.12, 0.25, 0.40, 0.60, 0.80, 1.0, 1.4, 1.8, 2.2):
        dd = t0 * vv + vv * vv / (2 * acel)
        print("%10.2f %10.1f %12.0f%s" % (vv, 3.6 * vv, 100 * dd, "   EXTRAPOLADO" if vv > vmax * 1.05 else ""))

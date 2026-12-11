#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · barrido_unas.py — encargo K paso 3 (11-dic-2026): bajar el HUECO_NO_VISTO moviendo la cámara de las uñas.

    python3 sim-gazebo/barrido_unas.py [n]          # barre UNAS_H × UNAS_ATRAS, una corrida de Gazebo por variante
    python3 sim-gazebo/barrido_unas.py --tabla      # la tabla de lo ya corrido (barrido_unas.pkl)

La cámara (C920) va con las uñas: H sobre el FONDO de la uña (0.05–0.25) y ATRÁS del dorso (0.03–0.20). Lo que cuenta es
la distancia que decide (la punta a 0–3 cm de la cara, 1.23–1.26 m de la cámara a la cara, ±3 cm de alto, ±5 cm de lado,
±2° de rumbo): cuántas ven el PAR de huecos, con el detector por estructura (camara_unas.detectar, K §6), en las tres
bases de RETHINK (galva, negro, mixta) y la galva con luz detrás (claro). Las corridas van de a una: unas_mundo.main
reescribe los .sdf de mundo/.

DÓNDE NO PUEDE IR: detrás del dorso el IBC no llega (el carro lo para), así que ATRÁS ≥ 0.03 nunca lo toca. Más arriba
que la base (la entrada del galva llega a 0.11 sobre su fondo) la cámara mira por encima del larguero; con la uña
arriba 6 cm (SUBE) y la inclinación de 4°, una cámara alta y atrás queda detrás de la jaula: no la golpea.
"""
import os
import pickle
import subprocess
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, 'barrido_unas.pkl')
HS = (0.05, 0.10, 0.15, 0.20, 0.25)
ATRAS = (0.03, 0.10, 0.20)
VARS = ('galva', 'negro', 'mixta', 'galva_claro')

HIJO = r'''
import sys, pickle
sys.path.insert(0, %r)
import unas_gz as UG
out = {}
for v in %r:
    out[v] = UG.correr(v, %d, semilla=5)
pickle.dump(out, open(%r, 'wb'))
'''


def correr(n, hs=HS, atras=ATRAS):
    tabla = pickle.load(open(SALIDA, 'rb')) if os.path.exists(SALIDA) else {}
    for h in hs:
        for a in atras:
            if (h, a) in tabla:
                continue
            tmp = SALIDA + '.tmp'
            env = dict(os.environ, UNAS_H=str(h), UNAS_ATRAS=str(a))
            r = subprocess.run([sys.executable, '-c', HIJO % (AQUI, VARS, n, tmp)], env=env, cwd=AQUI)
            if r.returncode != 0:
                print(f'h {h} atrás {a}: falló ({r.returncode})', flush=True)
                continue
            tabla[(h, a)] = pickle.load(open(tmp, 'rb'))
            pickle.dump(tabla, open(SALIDA, 'wb'))
            imprimir({(h, a): tabla[(h, a)]})
    return tabla


def fila(filas, cam='c920'):
    F = [f for f in filas if 1.23 <= f['d'] < 1.27]
    dos = [f for f in F if f['det'][cam] and f['det'][cam]['n'] == 2]
    e = np.array([[abs(f['det'][cam][k] - f['verdad'][k]) * s for k, s in
                   (('lateral', 100), ('distancia', 100), ('altura', 100), ('rumbo', 1))] for f in dos]).reshape(-1, 4)
    malas = int((e[:, 0] > 1.0).sum() + (e[:, 1] > 2.0).sum()) if len(e) else 0
    return len(dos), len(F), (e.max(axis=0) if len(e) else None), malas


def imprimir(tabla):
    for (h, a), res in sorted(tabla.items()):
        txt = f'  h {h:.2f} atrás {a:.2f}:'
        tot, n_tot = 0, 0
        for v in VARS:
            d, n, e, m = fila(res[v])
            tot, n_tot = tot + d, n_tot + n
            txt += f'  {v} {d}/{n}' + (f' (lat {e[0]:.1f} dist {e[1]:.1f} cm{", MALAS " + str(m) if m else ""})'
                                        if e is not None else '')
        print(txt + f'   → par visto {tot}/{n_tot} ({100 * tot / max(1, n_tot):.0f} %)', flush=True)


if __name__ == '__main__':
    if '--tabla' in sys.argv:
        imprimir(pickle.load(open(SALIDA, 'rb')))
    else:
        # --solo-atras 0.03: «atrás» no cambió nada en h 0.05–0.15 (11-dic); para terminar el barrido más rápido
        at = (float(sys.argv[sys.argv.index('--solo-atras') + 1]),) if '--solo-atras' in sys.argv else ATRAS
        n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 30
        correr(n, atras=at)

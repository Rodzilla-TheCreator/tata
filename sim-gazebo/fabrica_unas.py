#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · fabrica_unas.py — encargo L §1 (17-dic-2026): la cámara de las uñas COMO LAS DE FÁBRICA (asumida), contra la C920.

    python3 sim-gazebo/fabrica_unas.py quieto [n]     # las 4 bases × h 0.20 / 0.25, quieto, con los controles del giro
    python3 sim-gazebo/fabrica_unas.py mov [n]        # en movimiento (pantógrafo, desplazador, elevación), h 0.20
    python3 sim-gazebo/fabrica_unas.py --tabla        # la tabla de lo corrido (fabrica_unas.pkl)

La de fábrica (unas_mundo.CAMS['fabrica']): PAL 720×576 entrelazada desde un sensor de ~640×480, HFOV 50°, sobre la uña
izquierda (y +0.235), el lente girado 10° hacia la otra uña. La C920 de I/K: 640×480 progresiva, 54°, centrada, derecha.
Las dos a la misma altura sobre el fondo de la uña y 3 cm detrás del dorso. Se leen con el mismo detector por estructura
(camara_unas.detectar), la de fábrica con su montaje (cámara virtual derecha).

  fabrica          el cuadro entrelazado entero (verdad: la mitad entre los dos campos)
  fabrica_campo    un solo campo (desentrelazar: las filas pares, las impares interpoladas; verdad: el primer campo)
  fabrica_sin_yaw  CONTROL: el cuadro con el montaje SIN los 10° (tiene que salir mal)
  fabrica_yaw_2    el cuadro con 8° en vez de 10 (cuánto pesa el giro mal medido)
"""
import os
import pickle
import subprocess
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, 'fabrica_unas.pkl')
VARS = ('galva', 'negro', 'mixta', 'galva_claro')
MOVS = {'pantografo 0.30 m/s': (0.30, 0.0, 0.0), 'desplazador 0.08 m/s': (0.0, 0.08, 0.0),
        'elevacion 0.20 m/s': (0.0, 0.0, 0.20)}
CAMS = ('c920', 'fabrica', 'fabrica_campo', 'fabrica_sin_yaw', 'fabrica_yaw_2')

HIJO = r'''
import sys, pickle
sys.path.insert(0, %r)
import unas_gz as UG
out = {}
for v in %r:
    out[v] = UG.correr(v, %d, semilla=%d, mov=%r, control_yaw=True)
pickle.dump(out, open(%r, 'wb'))
'''


def una(clave, h, vars_, n, mov, semilla=7):
    tabla = pickle.load(open(SALIDA, 'rb')) if os.path.exists(SALIDA) else {}
    if clave in tabla:
        return tabla
    tmp = SALIDA + '.tmp'
    env = dict(os.environ, UNAS_H=str(h), UNAS_CAMS='c920,fabrica')
    r = subprocess.run([sys.executable, '-c', HIJO % (AQUI, vars_, n, semilla, mov, tmp)], env=env, cwd=AQUI)
    if r.returncode != 0:
        print(clave, 'falló', r.returncode, flush=True)
        return tabla
    tabla[clave] = pickle.load(open(tmp, 'rb'))
    pickle.dump(tabla, open(SALIDA, 'wb'))
    imprimir({clave: tabla[clave]})
    return tabla


def fila(filas, cam, a=1.23, b=1.27):
    F = [f for f in filas if a <= f['d'] < b and cam in f['det']]
    dos = [f for f in F if f['det'][cam] and f['det'][cam]['n'] == 2]
    e = np.array([[(f['det'][cam][k] - f['ver'].get(cam, f['verdad'])[k]) * s for k, s in
                   (('lateral', 100), ('altura', 100), ('rumbo', 1), ('distancia', 100))] for f in dos]).reshape(-1, 4)
    malas = int(((np.abs(e[:, 0]) > 1.0) | (np.abs(e[:, 3]) > 2.0)).sum()) if len(e) else 0
    return len(dos), len(F), e, malas


def imprimir(tabla):
    for clave, res in tabla.items():
        print(f'  {clave}')
        for cam in CAMS:
            txt = f'    {cam:16s}'
            for v in res:
                d, n, e, m = fila(res[v], cam)
                txt += f' │ {v} {d:2d}/{n:<2d}'
                if len(e):
                    a = np.abs(e)
                    txt += f' lat {np.median(e[:, 0]):+.1f}/{a[:, 0].max():.1f} alt {a[:, 1].max():.1f} dis {a[:, 3].max():.1f} cm rb {a[:, 2].max():.1f}°'
                    txt += f' MALAS {m}' if m else ''
            print(txt, flush=True)


if __name__ == '__main__':
    if '--tabla' in sys.argv:
        imprimir(pickle.load(open(SALIDA, 'rb')))
        sys.exit()
    modo = sys.argv[1] if len(sys.argv) > 1 else 'quieto'
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    if modo == 'quieto':
        for h in (0.20, 0.25):
            una(f'quieto h {h:.2f}', h, VARS, n, (0.0, 0.0, 0.0))
    elif modo == 'mov':
        for nom, m in MOVS.items():
            una(f'{nom} h 0.20', 0.20, ('galva', 'mixta'), n, m)
    else:
        print(__doc__)

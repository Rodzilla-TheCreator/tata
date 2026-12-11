#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · sucia.py — encargo K paso 2 (11-dic-2026): la imagen sucia, sobre los MISMOS cuadros de Gazebo.

    FRANJA_DIST=1 FRANJA_GUARDAR=<carpeta> python3 sim-gazebo/camara_franja.py --prueba rethink sin_franja ...   # 1 vez
    python3 sim-gazebo/sucia.py <carpeta> [variantes...]                                                         # tabla

Los cuadros se renderizan una vez (con la distorsión real, K paso 1) y se guardan con su verdad. Acá cada cuadro pasa
por ensuciar.py (cada variante sola y 'todo'), con una semilla por cuadro y variante, y por los detectores de
camara_franja.py con la dist calibrada. 'limpia' tiene que dar lo mismo que la prueba de Gazebo (el control de que la
cadena guardar → leer no cambia nada). Los mundos sin franja / sin cinta / sin protectores son los controles: 0 falsas.
"""
import os
import pickle
import sys
import zlib
from multiprocessing import Pool

os.environ.setdefault('FRANJA_DIST', '1')
import numpy as np                                             # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camara_franja as CF                                     # noqa: E402
import ensuciar as EN                                          # noqa: E402
import franja_mundo as FM                                      # noqa: E402

MUNDOS = [('rethink', 'amarilla', 'rethink'), ('sin_franja', 'amarilla', 'sin_franja'),
          ('sin_prot', 'amarilla', 'sin_prot'), ('gastada50', 'amarilla', 'gastada50'),
          ('taller_amarilla', 'amarilla', 'taller_amarilla'), ('taller_negra', 'negra', 'taller_negra'),
          ('taller_sin', 'negra', 'taller_sin')]


def cargar(carpeta, archivo, mundo):
    import cv2
    with open(os.path.join(carpeta, f'filas_{archivo}.pkl'), 'rb') as fh:
        filas = pickle.load(fh)
    for i, f in enumerate(filas):
        f['png'] = os.path.join(carpeta, f'{mundo}_{i + 1:03d}_{f["lado"]}.png')
        assert os.path.exists(f['png']), f['png']
    return filas


def _uno(a):
    import cv2
    carpeta, mundo, cinta, var, filas = a
    K, dist = FM.c920()
    out = []
    for i, f in enumerate(filas):
        img = cv2.cvtColor(cv2.imread(f['png']), cv2.COLOR_BGR2RGB)
        sem = zlib.crc32(f'{mundo}|{var}|{i}'.encode())
        if var != 'limpia':
            # el desplazamiento a lo largo de la imagen (la cámara mira de costado: el equipo se mueve en u)
            img = EN.ensuciar(img, var, sem, px_por_m=1100.0, dir_mov=(1.0, 0.0))
        R, C = CF.montaje(f['lado'])
        det = CF.detectar_franja(img, f['lado'], K, dist, R, C, cinta,
                                 FM.W_CINTA if mundo.startswith('taller') else FM.WF, z=FM.Z_PINTURA)
        pr = CF.detectar_protectores(img, f['lado'], K, dist, R, C, CF.largo_prot(mundo)) if cinta == 'amarilla' else []
        out.append(dict(f, det=det, prot=pr, det_gz=f['det']))
    return mundo, var, out


def main():
    carpeta = sys.argv[1]
    variantes = sys.argv[2:] or list(EN.VARIANTES)
    trab = []
    for archivo, cinta, mundo in MUNDOS:
        if not os.path.exists(os.path.join(carpeta, f'filas_{archivo}.pkl')):
            continue
        filas = cargar(carpeta, archivo, mundo)
        trab += [(carpeta, mundo, cinta, v, filas) for v in variantes]
    with Pool(max(1, os.cpu_count() - 2)) as pool:
        res = pool.map(_uno, trab, chunksize=1)
    tabla = {}
    for mundo, var, filas in res:
        r = CF.resumir(f'{mundo}·{var}', filas)
        if var == 'limpia':                      # el control de la cadena: lo mismo que dio la prueba en Gazebo
            dif = sum((f['det'] is None) != (f['det_gz'] is None) or
                      (f['det'] is not None and abs(f['det']['y_in'] - f['det_gz']['y_in']) > 1e-9) for f in filas)
            r['variante'] += f' (≠ Gazebo: {dif})'
        tabla[(mundo, var)] = r
        CF.imprimir(r)
    with open(os.path.join(carpeta, 'sucia.pkl'), 'wb') as fh:
        pickle.dump(tabla, fh)
    return tabla


if __name__ == '__main__':
    main()

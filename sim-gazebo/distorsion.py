#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · distorsion.py — la distorsión de la cámara real, aplicada DESPUÉS del render (encargo K paso 1, 07-dic-2026).

Gazebo ignora <distortion> (H paso 3): renderiza un pinhole ideal. Así que se renderiza un pinhole con MÁS campo y algo
más de resolución (K_r), y cada cuadro se deforma con cv2.remap a la cámara real (K y dist calibradas): para cada píxel
de salida, undistortPoints da su rayo, y el rayo se muestrea en el render. La imagen sale como la daría la webcam.

    K_r, w_r, h_r = render_K(K, dist, 640, 480)
    mx, my = mapa(K, dist, 640, 480, K_r)
    img = deformar(render, mx, my)

Ojo de pez (cv2.fisheye, 4 coeficientes): mapa(..., ojo=True). Para la cámara de las uñas analógica de ~120°.
"""
import math

import numpy as np

SOBREMUESTREO = 1.25            # el render tiene 1.25 × la resolución de la cámara en el centro


def _rayos(K, dist, w, h, ojo=False, paso=1):
    import cv2
    u, v = np.meshgrid(np.arange(0, w, paso, dtype=np.float64), np.arange(0, h, paso, dtype=np.float64))
    p = np.c_[u.ravel(), v.ravel()].reshape(-1, 1, 2)
    if ojo:
        r = cv2.fisheye.undistortPoints(p, K, np.asarray(dist, np.float64).reshape(4, 1)).reshape(-1, 2)
    else:
        r = cv2.undistortPoints(p, K, np.asarray(dist, np.float64)).reshape(-1, 2)
    return r.reshape(u.shape + (2,))


def render_K(K, dist, w, h, ojo=False, margen=1.04):
    """El pinhole a renderizar: cubre todos los rayos de la cámara real (con 4 % de margen) a SOBREMUESTREO × fx."""
    r = _rayos(K, dist, w, h, ojo, paso=4)
    ax = margen * max(abs(r[..., 0].min()), abs(r[..., 0].max()))
    ay = margen * max(abs(r[..., 1].min()), abs(r[..., 1].max()))
    f = SOBREMUESTREO * K[0, 0]
    if ojo:                                       # una ojo de pez de 120°+ no entra en un pinhole a esa resolución
        f = min(f, 1200 / (2 * ax))
    w_r, h_r = int(math.ceil(2 * ax * f / 2) * 2), int(math.ceil(2 * ay * f / 2) * 2)
    # en la convención de OpenCV (centro del píxel en i), el medio de la imagen es (w − 1)/2. Al escribirlo en el SDF se le
    # suma 0.5 (Gazebo pone el centro del píxel en i + 0.5): franja_mundo y unas_mundo lo hacen
    Kr = np.array([[f, 0, (w_r - 1) / 2], [0, f, (h_r - 1) / 2], [0, 0, 1.0]])
    return Kr, w_r, h_r


def mapa(K, dist, w, h, Kr, ojo=False):
    r = _rayos(K, dist, w, h, ojo)
    mx = (Kr[0, 0] * r[..., 0] + Kr[0, 2]).astype(np.float32)
    my = (Kr[1, 1] * r[..., 1] + Kr[1, 2]).astype(np.float32)
    return mx, my


def deformar(img, mx, my):
    import cv2
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def prueba_grilla(K, dist, w=640, h=480, ojo=False, paso=40, dist_det=None):
    """El instrumento, sin Gazebo: puntos blancos en el render (en rayos conocidos), deformar, hallar los centroides y
    compararlos con projectPoints(dist). dist_det: con qué distorsión se predice (el CONTROL usa ceros)."""
    import cv2
    Kr, wr, hr = render_K(K, dist, w, h, ojo)
    u, v = np.meshgrid(np.arange(paso / 2, w, paso), np.arange(paso / 2, h, paso))
    p = np.c_[u.ravel(), v.ravel()].reshape(-1, 1, 2).astype(np.float64)
    if ojo:
        r = cv2.fisheye.undistortPoints(p, K, np.asarray(dist, float).reshape(4, 1)).reshape(-1, 2)
    else:
        r = cv2.undistortPoints(p, K, np.asarray(dist, float)).reshape(-1, 2)
    img = np.zeros((hr, wr), np.uint8)
    rad = 3 * Kr[0, 0] / K[0, 0]
    for x, y in r:
        cv2.circle(img, (int(round(16 * (Kr[0, 0] * x + Kr[0, 2]))), int(round(16 * (Kr[1, 1] * y + Kr[1, 2])))),
                   int(16 * rad), 255, -1, cv2.LINE_AA, shift=4)
    out = deformar(img, *mapa(K, dist, w, h, Kr, ojo))
    n, _, st, cen = cv2.connectedComponentsWithStats((out > 60).astype(np.uint8))
    cen = cen[1:][st[1:, cv2.CC_STAT_AREA] >= 4]
    # el centroide ponderado por intensidad
    cen2 = []
    for c in cen:
        x0, y0 = int(c[0]) - 6, int(c[1]) - 6
        sub = out[max(0, y0):y0 + 13, max(0, x0):x0 + 13].astype(float)
        yy, xx = np.mgrid[max(0, y0):max(0, y0) + sub.shape[0], max(0, x0):max(0, x0) + sub.shape[1]]
        cen2.append(((sub * xx).sum() / sub.sum(), (sub * yy).sum() / sub.sum()))
    cen2 = np.array(cen2)
    dd = np.zeros(4 if ojo else 5) if dist_det is None and False else (dist if dist_det is None else dist_det)
    P = np.c_[r, np.ones(len(r))].reshape(-1, 1, 3)
    if ojo and dist_det is None:
        pr = cv2.fisheye.projectPoints(P, np.zeros(3), np.zeros(3), K, np.asarray(dd, float).reshape(4, 1))[0].reshape(-1, 2)
    else:
        pr = cv2.projectPoints(P, np.zeros(3), np.zeros(3), K, np.asarray(dd if not ojo else np.zeros(5), float))[0].reshape(-1, 2)
    e = np.array([np.min(np.hypot(*(cen2 - q).T)) for q in pr])
    borde = (np.minimum.reduce([p[:, 0, 0], w - p[:, 0, 0], p[:, 0, 1], h - p[:, 0, 1]]) < 70)
    return dict(n=len(pr), hallados=len(cen2), mediana=float(np.median(e)), max=float(e.max()),
                max_borde=float(e[borde].max()), max_centro=float(e[~borde].max()))


if __name__ == '__main__':
    import os
    import sys
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for n in ('calib_c920_640x480', 'calib_trasera_640x480'):
        d = np.load(os.path.join(raiz, 'percepcion', f'{n}.npz'), allow_pickle=True)
        K, D = d['camera_matrix'], d['dist_coeffs'].ravel()
        Kr, wr, hr = render_K(K, D, 640, 480)
        print(n, f'render {wr}×{hr}, f {Kr[0, 0]:.0f}, HFOV {math.degrees(2 * math.atan(wr / 2 / Kr[0, 0])):.1f}°')
        for nom, dd in (('dist real', None), ('CONTROL dist = 0', np.zeros(5))):
            g = prueba_grilla(K, D, dist_det=dd)
            print(f'   {nom:17s} {g["hallados"]}/{g["n"]} · error px mediana {g["mediana"]:.2f}, máx {g["max"]:.2f} '
                  f'(borde {g["max_borde"]:.2f}, centro {g["max_centro"]:.2f})')
    sys.exit(0)

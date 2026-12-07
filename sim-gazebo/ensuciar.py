#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · ensuciar.py — lo que Gazebo headless no hace, aplicado al cuadro después del render (encargo K paso 2, 07-dic).

    img = ensuciar(rgb, 'todo', semilla, px_por_m=900, dir_mov=(1, 0))

Variantes (cada una sola, o 'todo' = todas a la vez):
    sombra     un polígono oscurecido 30–60 % (el equipo o una persona) cruzando la mitad de abajo
    mov05      desenfoque por movimiento a 0.5 m/s, exposición 1/60–1/30 s (supuesta: webcam en interior)
    mov10      ídem a 1.0 m/s
    brillo     una mancha casi blanca (el vinil bajo una luz), sobre la cinta si se la encuentra
    exp+1      exposición +1 paso   ·  exp-1  −1 paso
    sodio      balance corrido a luz de sodio (amarillenta)  ·  fluor  fluorescente (verdosa/azulada)
    ruido      ruido de sensor (disparo + lectura)
    jpeg       JPEG calidad 70
Todo se hace en lineal (sRGB ^2.2) donde importa: exposición, sombra, balance.
"""
import math

import numpy as np

VARIANTES = ('limpia', 'sombra', 'mov05', 'mov10', 'brillo', 'exp+1', 'exp-1', 'sodio', 'fluor', 'ruido', 'jpeg', 'todo')
EXPOSICION = (1 / 60, 1 / 30)           # supuesta: webcam con exposición automática en un galpón


def _lin(img):
    return (img.astype(np.float32) / 255.0) ** 2.2


def _srgb(lin):
    return (np.clip(lin, 0, 1) ** (1 / 2.2) * 255.0 + 0.5).astype(np.uint8)


def sombra(img, rng):
    import cv2
    h, w = img.shape[:2]
    # un cuadrilátero que cruza la imagen de un borde a otro, en la mitad de abajo (donde está el piso)
    y0, y1 = rng.uniform(0.45, 0.95, 2) * h
    a = rng.uniform(0.15, 0.45) * h
    pts = np.array([[0, y0], [w, y1], [w, y1 + a], [0, y0 + a]], np.float32)
    pts[:, 0] += rng.uniform(-0.2, 0.2, 4) * w
    m = np.zeros((h, w), np.float32)
    cv2.fillPoly(m, [pts.astype(np.int32)], 1.0)
    m = cv2.GaussianBlur(m, (0, 0), rng.uniform(2, 8))              # penumbra
    k = rng.uniform(0.30, 0.60)
    return _srgb(_lin(img) * (1 - k * m)[..., None])


def movimiento(img, rng, v, px_por_m, dir_mov):
    import cv2
    L = v * rng.uniform(*EXPOSICION) * px_por_m
    n = max(1, int(round(L)))
    if n < 2:
        return img
    k = np.zeros((n * 2 + 1, n * 2 + 1), np.float32)
    dx, dy = dir_mov
    nrm = math.hypot(dx, dy)
    dx, dy = dx / nrm, dy / nrm
    for t in np.linspace(-L / 2, L / 2, 4 * n + 1):
        k[int(round(n + t * dy)), int(round(n + t * dx))] = 1.0
    k /= k.sum()
    return _srgb(cv2.filter2D(_lin(img), -1, k))


def brillo(img, rng):
    import cv2
    h, w = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    am = cv2.inRange(hsv, (15, 80, 80), (40, 255, 255))              # amarillo: la franja, si está
    ys, xs = np.nonzero(am)
    if len(xs) > 50:
        i = rng.integers(len(xs))
        cx, cy = xs[i], ys[i]
    else:
        cx, cy = rng.uniform(0.1, 0.9) * w, rng.uniform(0.5, 0.95) * h
    m = np.zeros((h, w), np.float32)
    ax = rng.uniform(15, 50)
    cv2.ellipse(m, (int(cx), int(cy)), (int(ax), int(ax * rng.uniform(0.3, 0.7))), rng.uniform(0, 180), 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), ax / 3)
    m = np.clip(m * 1.5, 0, 1) * rng.uniform(0.7, 0.95)
    lin = _lin(img)
    return _srgb(lin * (1 - m[..., None]) + 0.95 * m[..., None])


def exposicion(img, pasos):
    return _srgb(_lin(img) * 2.0 ** pasos)


def balance(img, cual):
    g = {'sodio': (1.30, 1.05, 0.55), 'fluor': (0.88, 1.05, 1.12)}[cual]
    lin = _lin(img) * np.array(g, np.float32)
    return _srgb(lin / max(g) * 1.0 if cual == 'sodio' else lin)


def ruido(img, rng):
    lin = _lin(img)
    # disparo (∝ √señal) + lectura, en unidades lineales; una webcam de 640×480 en interior, ganancia media
    s = np.sqrt(np.maximum(lin, 0) * 0.0004 + 0.00002)
    return _srgb(lin + s * rng.standard_normal(lin.shape).astype(np.float32))


def jpeg(img, q=70):
    import cv2
    ok, b = cv2.imencode('.jpg', img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])
    return cv2.imdecode(b, cv2.IMREAD_COLOR)[..., ::-1].copy()


def ensuciar(img, variante, semilla=0, px_por_m=900.0, dir_mov=(1.0, 0.0)):
    """img RGB uint8 → RGB uint8. px_por_m: píxeles por metro de piso en el medio de la imagen (para el movimiento);
    dir_mov: hacia dónde se corre la imagen cuando el equipo avanza."""
    if variante in (None, '', 'limpia'):
        return img
    rng = np.random.default_rng(semilla)
    todas = variante == 'todo'
    out = img
    if todas:
        # el orden físico: la escena (sombra, brillo) → el lente y el obturador (movimiento) → el sensor → el códec
        out = sombra(out, rng)
        out = brillo(out, rng)
        out = movimiento(out, rng, rng.choice([0.5, 1.0]), px_por_m, dir_mov)
        out = exposicion(out, rng.choice([-1.0, 1.0]))
        out = balance(out, rng.choice(['sodio', 'fluor']))
        out = ruido(out, rng)
        return jpeg(out)
    if variante == 'sombra':
        return sombra(out, rng)
    if variante in ('mov05', 'mov10'):
        return movimiento(out, rng, 0.5 if variante == 'mov05' else 1.0, px_por_m, dir_mov)
    if variante == 'brillo':
        return brillo(out, rng)
    if variante in ('exp+1', 'exp-1'):
        return exposicion(out, 1.0 if variante == 'exp+1' else -1.0)
    if variante in ('sodio', 'fluor'):
        return balance(out, variante)
    if variante == 'ruido':
        return ruido(out, rng)
    if variante == 'jpeg':
        return jpeg(out)
    raise ValueError(variante)


if __name__ == '__main__':
    import os
    import sys
    import cv2
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else '/tmp'
    img = cv2.imread(src)[..., ::-1]
    os.makedirs(dst, exist_ok=True)
    for v in VARIANTES:
        cv2.imwrite(os.path.join(dst, f'sucia_{v}.png'), ensuciar(img, v, 3)[..., ::-1])
    print('listo', dst)

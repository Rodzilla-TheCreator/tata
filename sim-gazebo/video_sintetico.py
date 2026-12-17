#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · video_sintetico.py — encargo L §3 (17-dic-2026): una grabación de RETHINK de mentira, con el mismo formato que la
de verdad, para probar percepcion/lector_rethink.py.

    python3 sim-gazebo/video_sintetico.py <carpeta> [--desfase 1.37] [--mtime-error 0.4] [--sin-extension]

Gazebo con la cámara de fábrica (unas_mundo.CAMS['fabrica'], PAL entrelazado: dos rendiciones a 20 ms por cuadro, pal()),
la base galvanizada, y este guion (el equipo quieto salvo la marcha del principio):
   0.0–1.0  quieto a 2.6 m de la cara        1.0–2.0  la PALMADA (el lente tapado: cuadros negros)
   2.0–7.5  se acerca a 0.25 m/s hasta 1.25  7.5–9.5  quieto (MIDE): lateral +2 cm, rumbo +1°
   9.5–13.1 el pantógrafo sale a 0.30 m/s    13.1–14  quieto afuera      14–17.6 vuelve        17.6–19 quieto
Escribe <carpeta>/unas_1.avi (MJPEG 720×576 a 25 fps), unas_1_cuadros.csv (la hora de la laptop de cada cuadro, como
grabar_unas.py: la del cuadro + la demora de la capturadora, 90 ms ± 5), tof_1.csv (con el modelo de tof.py, las columnas
de tof_leer.py y la hora de la laptop) y verdad.json. La hora de la laptop del cuadro 0 es T0 + desfase; la
fecha del archivo se pone al último cuadro + mtime-error (ffmpeg cierra un poco después). --sin-extension: CONTROL, el
pantógrafo no sale (no hay con qué sincronizar).
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
os.environ.setdefault('UNAS_CAMS', 'fabrica')
os.environ.setdefault('UNAS_H', '0.20')
os.environ.setdefault('UNAS_SUFIJO', '_video')
import unas_gz as UG                                           # noqa: E402
import tof as TOF                                              # noqa: E402

FPS = 25.0
T_TOTAL = 19.0
D_LEJOS, D_MIDE, LAT, RUMBO = 2.6, 1.25, 0.02, 1.0


def guion(t, extiende=True):
    """(d de la cámara a la cara SIN la extensión, extensión, tapado)"""
    if t < 2.0:
        d = D_LEJOS
    elif t < 7.5:
        d = max(D_MIDE, D_LEJOS - 0.25 * (t - 2.0))
    else:
        d = D_MIDE
    e = 0.0
    if extiende:
        if 9.5 <= t < 14.0:
            e = min(TOF.EXT_MAX, 0.30 * (t - 9.5))
        elif 14.0 <= t < 17.6:
            e = max(0.0, TOF.EXT_MAX - 0.30 * (t - 14.0))
    return d, e, 1.0 <= t < 2.0


DEMORA_CAPTURA = 0.090


def cuadros(carpeta, t0_video, n, rng=None):
    rng = rng or np.random.default_rng(4)
    with open(os.path.join(carpeta, 'unas_1_cuadros.csv'), 'w', encoding='utf-8') as fh:
        fh.write('cuadro,t_laptop\n')
        for k in range(n):
            fh.write(f'{k},{t0_video + k / FPS + DEMORA_CAPTURA + rng.uniform(-0.005, 0.005):.4f}\n')


def main(carpeta, desfase=1.37, mtime_error=0.4, extiende=True):
    import cv2
    os.makedirs(carpeta, exist_ok=True)
    UG.PARTICION = 'tata_video'
    gz = UG.Gz('galva')
    rng = np.random.default_rng(3)
    T0 = 1_797_000_000.0                         # la hora de la laptop (epoch) de cuando arranca la ToF
    t0_video = T0 + desfase                      # la hora del cuadro 0
    ruta_v = os.path.join(carpeta, 'unas_1.avi')
    vw = cv2.VideoWriter(ruta_v, cv2.VideoWriter_fourcc(*'MJPG'), FPS, (720, 576))
    n = int(T_TOTAL * FPS)
    verdad = []
    try:
        for k in range(n):
            t = k / FPS
            imgs = []
            for dt_ in (0.0, UG.T_CAMPO):
                d, e, tapado = guion(t + dt_, extiende)
                q, ver = UG.pose_carro(gz.V, d - e, LAT, 0.0, RUMBO)
                r = gz.tomar(q)
                if r is None:
                    raise RuntimeError('Gazebo no dio imagen')
                imgs.append(r['fabrica'])
            cuadro = UG.pal(imgs[0], imgs[1], rng, jpeg=0)
            if guion(t, extiende)[2]:
                cuadro = np.clip(rng.normal(6, 2, cuadro.shape), 0, 255).astype(np.uint8)
            vw.write(cv2.cvtColor(cuadro, cv2.COLOR_RGB2BGR))
            d, e, _ = guion(t, extiende)
            verdad.append(dict(t=t, d=d - e, ext=e))
            if k % 50 == 0:
                print(f'  {k}/{n}', flush=True)
    finally:
        vw.release()
        gz.cerrar()
    # la ToF: desde T0, hasta 2 s después del último cuadro; el guion en la hora de la laptop
    s = TOF.ToF(np.random.default_rng(11))
    ms0 = 123456
    with open(os.path.join(carpeta, 'tof_1.csv'), 'w', encoding='utf-8') as fh:
        fh.write('t_laptop,ms_esp,mm,estado\n')
        tl = T0
        while tl < t0_video + T_TOTAL + 2.0:
            tv = tl - t0_video                   # el tiempo del guion
            e = guion(min(max(tv, 0.0), T_TOTAL), extiende)[1]
            for tm, v in s.leer(tl - T0, e):
                # la hora de la laptop: la de la medida + el retraso del USB (3–8 ms) + el que ya trae el modelo
                t_lap = T0 + tm + TOF.RETRASO + rng.uniform(0.003, 0.008)
                mm = 0 if v is None else int(round(1000 * (TOF.GAP0 + v)))
                fh.write(f'{t_lap:.3f},{ms0 + int(1000 * tm)},{mm},{0 if v is not None else 4}\n')
            tl += 0.05
    cuadros(carpeta, t0_video, n, rng)
    t_ultimo = t0_video + (n - 1) / FPS
    os.utime(ruta_v, (t_ultimo + mtime_error, t_ultimo + mtime_error))
    with open(os.path.join(carpeta, 'verdad.json'), 'w', encoding='utf-8') as fh:
        json.dump(dict(t0_video=t0_video, t_ultimo=t_ultimo, desfase=desfase, mtime_error=mtime_error, fps=FPS,
                       lateral=LAT, rumbo=RUMBO, altura=-0.022, d_mide=D_MIDE, extiende=extiende,
                       h=float(os.environ['UNAS_H']), cuadros=verdad), fh)
    print('listo:', carpeta)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit()
    arg = sys.argv[1:]
    op = lambda k, d: float(arg[arg.index(k) + 1]) if k in arg else d
    main(arg[0], op('--desfase', 1.37), op('--mtime-error', 0.4), '--sin-extension' not in arg)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · giro_unas.py — encargo L §1 (17-dic-2026): el giro del lente de la cámara de fábrica, MEDIDO por el punto de fuga
de las uñas (camara_unas.giro_de_unas), en Gazebo.

    python3 sim-gazebo/giro_unas.py            # mundo con −6 … −14°, con y sin IBC, y el control

Por qué: con el giro mal 2°, el lateral sale 4.4 cm corrido (fabrica_unas.py, fabrica_yaw_2): el 10° de la carcasa no se
puede suponer. Las dos uñas son paralelas a su eje; su punto de fuga da el giro. CONTROL: la misma imagen con la mitad de
abajo (las uñas) pintada lisa → tiene que devolver None.
"""
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
HIJO = r'''
import os, sys, json
sys.path.insert(0, %r)
import numpy as np
import unas_gz as UG, unas_mundo as UM, camara_unas as CU
UG.PARTICION = 'tata_giro'
out = []
K, _, _ = UM.intrinsecos('fabrica')
for var in ('sin_ibc', 'galva'):
    gz = UG.Gz(var)
    try:
        for d, lat, rb in ((1.25, 0.0, 0.0), (1.25, 0.04, -2.0), (2.0, -0.03, 1.5), (0.6, 0.0, 0.0)):
            q, ver = UG.pose_carro(gz.V, d, lat, 0.0, rb)
            im = gz.tomar(q)
            if im is None:
                continue
            img = UG.pal(im['fabrica'], im['fabrica'], np.random.default_rng(1))
            r = CU.giro_de_unas(img, K)
            c = img.copy(); c[int(0.45 * c.shape[0]):] = 128
            rc = CU.giro_de_unas(c, K)
            out.append(dict(var=var, d=d, r=r, control=rc))
    finally:
        gz.cerrar()
print('JSON' + json.dumps(out))
'''


def main():
    import json
    print('  mundo   variante  d     medido        cabeceo   cantos   CONTROL sin uñas')
    for yaw in (-6, -8, -10, -12, -14):
        env = dict(os.environ, UNAS_CAMS='fabrica', UNAS_H='0.20', UNAS_FAB_YAW=str(yaw), UNAS_SUFIJO='_giro')
        p = subprocess.run([sys.executable, '-c', HIJO % (AQUI,)], env=env, cwd=AQUI, capture_output=True, text=True)
        lin = [x for x in p.stdout.splitlines() if x.startswith('JSON')]
        if not lin:
            print(yaw, 'falló', p.stderr[-400:])
            continue
        for o in json.loads(lin[0][4:]):
            r = o['r']
            txt = (f"{r['yaw']:+7.2f}° ({r['yaw'] - yaw:+.2f})  {r['cabeceo']:+.2f}°   {r['n']:3d}" if r else 'None')
            print(f"  {yaw:+4d}°  {o['var']:8s} {o['d']:.2f}   {txt:32s} {'None' if o['control'] is None else 'DIO ' + format(o['control']['yaw'], '+.1f')}")


if __name__ == '__main__':
    main()

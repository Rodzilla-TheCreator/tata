#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · unas_mundo.py — el mundo de la cámara de las uñas (encargo I paso 2, 07-dic-2026): un IBC en la bahía con los dos
huecos de su base, el poste y el protector al lado, el IBC vecino, y el carro con las uñas y la cámara entre ellas.

    python3 sim-gazebo/unas_mundo.py <variante>        →  mundo/unas_<variante>.sdf y .json (la verdad)

  n1        el IBC al piso (N1), lleno (los huecos oscuros: la sombra bajo un cubo lleno)
  n3        en N3: la base a 3.925, sobre la plataforma, con la viga naranja delante
  vacio     N1, el IBC vacío: el hueco deja pasar la luz (sin el fondo oscuro), el CONTROL de contraste
  sin_ibc   la bahía sin IBC (queda el vecino): CONTROL, cero huecos
  tapado    N1 con una manguera negra cruzando el hueco izquierdo a media altura y una etiqueta blanca: CONTROL, que no
            invente el otro hueco
  corrido5  N1 con el IBC 5 cm corrido a la izquierda (+y): CONTROL, tiene que medir 5 cm

EL MARCO del mundo: la cara de la tarima en x = 0 (el pasillo en x < 0), su medio en y = 0, z arriba; el fondo de los
huecos en z = ZB (0 en N1, 3.925 en N3). El carro es un modelo aparte, con su origen EN LA CÁMARA (x adelante): la uña
abajo a −H_CAM, de x 0.03 a 1.23 (la cámara 3 cm detrás del talón).

SUPUESTOS (falta medir, anotado para maje): la base de 0.15 de alto con los huecos de 0.32 × 0.08 desde su borde de abajo,
centrados en ±0.235 (los centros de las uñas); la cara galvanizada; el retranqueo poste → cara de 6 cm. Gazebo headless
NO hace sombras: el hueco oscuro se pinta (el techo, los costados y el piso del túnel, y el fondo si está lleno).
"""
import json
import math
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import generar_mundo as GM                                    # noqa: E402
from generar_mundo import caja, f, pose                       # noqa: E402

SALIDA = os.path.join(AQUI, 'mundo')
VARIANTES = ('n1', 'n3', 'vacio', 'sin_ibc', 'tapado', 'corrido5')
HUECO_W, HUECO_H, SEP = 0.32, 0.08, 0.235
BASE_H, PROF, ANCHO = 0.15, 1.20, 1.00
RETRANQUEO = 0.06
H_CAM = float(os.environ.get("UNAS_H", "0.10"))   # la cámara sobre el FONDO de la uña (UNAS_H para barrer)
UNA_L, UNA_W, UNA_T = 1.20, 0.13, 0.036
CAM_ATRAS = 0.03
GALVA, OSCURO, PISO = (0.62, 0.63, 0.65), (0.03, 0.03, 0.03), (0.50, 0.49, 0.46)
AZUL, NARANJA, BLANCO = (0.10, 0.25, 0.65), (0.90, 0.40, 0.05), (0.90, 0.91, 0.92)
UNA_COL = (0.12, 0.12, 0.12)
N3_Z = 3.925
# las dos cámaras: la C920 calibrada (640×480) y una gran angular de 120° a 720×480 (la analógica tras la capturadora,
# ya sin distorsión: Gazebo no la hace)
CAMS = {'c920': dict(w=640, h=480), 'ancha': dict(w=720, h=480, hfov=120.0)}


def intrinsecos(nombre):
    import numpy as np
    if nombre == 'c920':
        d = np.load(os.path.join(os.path.dirname(AQUI), 'percepcion', 'calib_c920_640x480.npz'), allow_pickle=True)
        K = d['camera_matrix']
    else:
        c = CAMS[nombre]
        fx = (c['w'] / 2) / math.tan(math.radians(c['hfov'] / 2))
        K = np.array([[fx, 0, c['w'] / 2], [0, fx, c['h'] / 2], [0, 0, 1.0]])
    return K, CAMS[nombre]['w'], CAMS[nombre]['h']


def ibc(nombre, yc, zb, variante, verdad):
    """Un IBC con la cara de la base en x = 0, su medio en y = yc, el fondo de los huecos en zb."""
    v = []
    x0 = PROF / 2
    lleno = variante != 'vacio'
    # la base, alrededor de los dos huecos: tres pilares y la franja de arriba, a todo lo hondo
    bordes = [-ANCHO / 2, -SEP - HUECO_W / 2, -SEP + HUECO_W / 2, SEP - HUECO_W / 2, SEP + HUECO_W / 2, ANCHO / 2]
    for k, (a, b) in enumerate(((bordes[0], bordes[1]), (bordes[2], bordes[3]), (bordes[4], bordes[5]))):
        v.append(caja(f'{nombre}_pilar{k}', PROF, b - a, HUECO_H, x0, yc + (a + b) / 2, zb + HUECO_H / 2, GALVA))
    v.append(caja(f'{nombre}_arriba', PROF, ANCHO, BASE_H - HUECO_H, x0, yc, zb + (HUECO_H + BASE_H) / 2, GALVA))
    # el túnel oscuro (la sombra que Gazebo no hace), al ras de la cara: el borde oscuro ES el borde del hueco (07-dic: a 1 cm
    # adentro, el canto claro de los pilares achicaba el hueco 1 cm y la distancia salía 2.5 % larga)
    osc = OSCURO if lleno else (0.30, 0.30, 0.30)
    for s in (1, -1):
        cy = yc + s * SEP
        v.append(caja(f'{nombre}_techo{s}', PROF - 0.02, HUECO_W, 0.002, (PROF - 0.02) / 2 + 0.0005, cy, zb + HUECO_H - 0.001, osc))
        for t in (1, -1):
            v.append(caja(f"{nombre}_lado{s}{t}", PROF - 0.02, 0.002, HUECO_H, (PROF - 0.02) / 2 + 0.0005,
                          cy + t * (HUECO_W / 2 - 0.001), zb + HUECO_H / 2, osc))
        if lleno:
            v.append(caja(f'{nombre}_suelo{s}', PROF - 0.02, HUECO_W, 0.002, (PROF - 0.02) / 2 + 0.0005, cy, zb + 0.001, osc))
            v.append(caja(f'{nombre}_fondo{s}', 0.002, HUECO_W, HUECO_H, PROF - 0.02, cy, zb + HUECO_H / 2, osc))
    # la jaula y el cubo
    zt = zb + BASE_H
    for k, yy in enumerate((-0.49, -0.17, 0.17, 0.49)):
        v.append(caja(f'{nombre}_tubo{k}', 0.02, 0.02, 1.01, -0.01, yc + yy, zt + 0.505, GALVA))
    for k, zz in enumerate((0.33, 0.67, 1.0)):
        v.append(caja(f'{nombre}_barra{k}', 0.02, ANCHO, 0.02, -0.01, yc, zt + zz, GALVA))
    if lleno:
        v.append(caja(f'{nombre}_cubo', PROF - 0.04, ANCHO - 0.04, 1.0, x0, yc, zt + 0.5, BLANCO))
    else:
        v.append(caja(f'{nombre}_cubo', PROF - 0.04, ANCHO - 0.04, 1.0, x0, yc, zt + 0.5, (0.97, 0.97, 0.98)))
    verdad['ibcs'].append(dict(nombre=nombre, y=yc, zb=zb))
    return v


def main(variante='n1'):
    assert variante in VARIANTES, variante
    zb = N3_Z if variante == 'n3' else 0.0
    m = [GM.ENCABEZADO.replace('<world name="pasillo">', '<world name="unas">').replace('{motor}', 'ogre2')
         .replace('{cam}', f"{f(-3)} 0 {f(zb + 1.5)} 0 0.3 0")]
    verdad = dict(variante=variante, generado='sim-gazebo/unas_mundo.py (07-dic-2026)', zb=zb, ibcs=[],
                  sep=SEP, hueco=[HUECO_W, HUECO_H], h_cam=H_CAM)
    v = [caja('piso', 12, 12, 0.02, 0, 0, -0.01, PISO)]
    # la pared del fondo del rack (lo que se ve por el hueco de un IBC vacío): clara
    v.append(caja('pared', 0.05, 8, 8, PROF + 0.30, 0, 4, (0.85, 0.85, 0.82)))
    # el rack: postes a los dos costados de la bahía (dos IBC por bahía, 11.7 cm entre ellos y al poste)
    g = (2.35 - 2.0) / 3
    y_poste = ANCHO / 2 + g + 0.06                       # el centro del poste a la izquierda (+y) del IBC
    y_vecino = -(ANCHO + g)
    for k, yp in enumerate((y_poste, y_vecino - ANCHO / 2 - g - 0.06)):
        v.append(caja(f'poste{k}', 0.08, 0.12, 8.0, -RETRANQUEO + 0.04, yp, 4.0, AZUL))
        v.append(caja(f'prot{k}', 0.16, 0.20, 0.45, -RETRANQUEO - 0.08, yp, 0.225, NARANJA))
    if zb > 0:                                           # N3: la plataforma y la viga naranja delante
        v.append(caja('plataforma', PROF + 0.2, 2.6, 0.115, PROF / 2, y_vecino / 2, zb - 0.0575, (0.45, 0.45, 0.45)))
        v.append(caja('viga', 0.06, 2.6, 0.115, -RETRANQUEO + 0.03, y_vecino / 2, zb - 0.0575, NARANJA))
    if variante != 'sin_ibc':
        yc = 0.05 if variante == 'corrido5' else 0.0
        v += ibc('ibc', yc, zb, variante, verdad)
    v += ibc('vecino', y_vecino, zb, 'n1', verdad)
    if variante == 'tapado':
        # una manguera negra que cruza el hueco izquierdo (+y) a media altura, delante de la cara, y una etiqueta blanca
        v.append(caja('manguera', 0.025, 0.50, 0.025, -0.02, SEP + 0.05, zb + 0.045, (0.02, 0.02, 0.02)))
        v.append(caja('etiqueta', 0.002, 0.15, 0.10, -0.002, -SEP, zb + 0.115, (0.97, 0.97, 0.97)))
    m.append(f"<model name='rack'><static>true</static><link name='l'>{''.join(v)}</link></model>")
    # el carro: las uñas y las dos cámaras
    vis = []
    for s in (1, -1):
        vis.append(caja(f'una{s}', UNA_L, UNA_W, UNA_T, CAM_ATRAS + UNA_L / 2, s * SEP, -H_CAM + UNA_T / 2, UNA_COL))
    vis.append(caja('carro', 0.03, 0.75, 0.40, -0.03, 0, 0.0, (0.15, 0.15, 0.15)))
    sens = []
    for nom in CAMS:
        K, w, h = intrinsecos(nom)
        fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
        sens.append(f"""<sensor name='cam_unas_{nom}' type='camera'>{pose(0, 0, 0)}
      <topic>/tata/cam_unas_{nom}</topic><update_rate>10</update_rate><always_on>true</always_on>
      <camera><horizontal_fov>{f(2 * math.atan(w / 2 / fx))}</horizontal_fov><image><width>{w}</width><height>{h}</height><format>R8G8B8</format></image>
      <clip><near>0.02</near><far>8</far></clip>
      <lens><intrinsics><fx>{f(fx)}</fx><fy>{f(fy)}</fy><cx>{f(cx)}</cx><cy>{f(cy)}</cy><s>0</s></intrinsics></lens>
      </camera></sensor>""")
    m.append(GM.modelo_movil('carro', ''.join(vis) + ''.join(sens), -1.5, 0, zb + 0.122, 0.0))
    m.append("</world>\n</sdf>\n")
    ruta = os.path.join(SALIDA, f'unas_{variante}.sdf')
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(m))
    with open(ruta.replace('.sdf', '.json'), 'w', encoding='utf-8') as fh:
        json.dump(verdad, fh)
    return ruta


if __name__ == '__main__':
    if '--todos' in sys.argv:
        for vv in VARIANTES:
            print(main(vv))
    elif len(sys.argv) > 1:
        print(main(sys.argv[1]))
    else:
        print(__doc__)

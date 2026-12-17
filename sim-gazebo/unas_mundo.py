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

K §6 (07-dic, noche, fotos de RETHINK IMG_0206/0215/0216): las bases NO son una sola. Tres tipos, cada uno con el hueco
oscuro (sombra bajo la botella, algo detrás) o CLARO (luz detrás: la segunda posición vacía, o al aire libre):

  galva[_claro]      tarima de acero galvanizado (Schütz): larguero abajo, patas en las esquinas, la tira de arriba con
                     una V al centro (la válvula sale por ahí)
  negro[_claro]      la misma forma en plástico negro
  mixta[_claro]      un bloque de plástico negro con dos ventanas rectangulares, marcas rojas arriba
  <tipo>_corrido5    el IBC 5 cm corrido a la izquierda: CONTROL, tiene que medir 5 cm
  galva_n3           la galvanizada en N3
  sin_ibc            la bahía vacía (queda el vecino, galvanizado): CONTROL, cero
Las de antes (n1, n3, vacio, tapado, corrido5) son la base «rect» (dos rectángulos de 0.32 × 0.08): quedan para comparar.
La cara de la base de cada tipo está en BASES (y, z desde el piso de la base); la verdad de la altura es el FONDO DE LA
ENTRADA (el larguero, en galva), que es sobre lo que entra la uña.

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
TIPOS = ('galva', 'negro', 'mixta')
VARIANTES = (('n1', 'n3', 'vacio', 'sin_ibc', 'tapado', 'corrido5')
             + tuple(f'{t}{x}' for t in TIPOS for x in ('', '_claro', '_corrido5')) + ('galva_n3',)
             + ('aruco_n1', 'aruco_n3', 'aruco_mixta_n3', 'aruco_mixta_claro_n3', 'aruco_corrido5_n3', 'aruco_tapada_n3'))
# I paso 3 (11-dic): la ArUco en el RACK (no en la carga, que es del cliente). En N2+ va en la cara de la viga, centrada
# bajo la posición, entre las uñas: 8 cm (la viga mide 11.5). En N1 no hay viga: va en la cara del poste del costado, sobre
# el protector, de 12 cm en una placa de 15; a 1.23 m queda fuera de cuadro y solo se ve con el pantógrafo RETRAÍDO
# (~2.3 m). aruco_corrido5_n3: el IBC 5 cm corrido y la marca en su lugar (la marca mide el rack, no la carga).
# aruco_tapada_n3: la marca con una tira negra encima (CONTROL: no la inventa). galva_n3 es el control sin marca.
ARUCO = {'viga': dict(id=11, L=0.08, borde=0.015), 'poste': dict(id=10, L=0.12, borde=0.015, z=0.625)}
# K §6: la cara de cada tipo de base, en (y, z) desde el piso de la base, mitad izquierda (+y; la derecha es el espejo).
# SUPUESTAS a partir de las fotos (sin flexómetro). 'entrada': el contorno de la abertura por donde entra la uña
# (polígono y, z); 'fondo': el z del fondo de la entrada (donde apoya la uña al entrar)
BASES = {
    'rect': dict(entrada=[(0.075, 0.0), (0.395, 0.0), (0.395, 0.08), (0.075, 0.08)], fondo=0.0),
    'galva': dict(entrada=[(0.07, 0.025), (0.39, 0.025), (0.39, 0.11), (0.16, 0.11)], fondo=0.025),
    'negro': dict(entrada=[(0.07, 0.025), (0.39, 0.025), (0.39, 0.11), (0.16, 0.11)], fondo=0.025),
    'mixta': dict(entrada=[(0.10, 0.03), (0.38, 0.03), (0.38, 0.11), (0.10, 0.11)], fondo=0.03),
}
NEGRO_PL, ROJO = (0.05, 0.05, 0.05), (0.75, 0.08, 0.06)


def tipo_de(variante):
    if variante.startswith('aruco'):
        return 'mixta' if 'mixta' in variante else 'galva'
    for t in TIPOS:
        if variante.startswith(t):
            return t
    return 'rect'
HUECO_W, HUECO_H, SEP = 0.32, 0.08, 0.235
BASE_H, PROF, ANCHO = 0.15, 1.20, 1.00
RETRANQUEO = 0.06
H_CAM = float(os.environ.get("UNAS_H", "0.15"))   # la cámara sobre el FONDO de la uña (UNAS_H para barrer; 0.15 desde I)
UNA_L, UNA_W, UNA_T = 1.20, 0.13, 0.036
CAM_ATRAS = float(os.environ.get("UNAS_ATRAS", "0.03"))   # la cámara detrás del dorso de las uñas (K paso 3 la barre)
GALVA, OSCURO, PISO = (0.62, 0.63, 0.65), (0.03, 0.03, 0.03), (0.50, 0.49, 0.46)
AZUL, NARANJA, BLANCO = (0.10, 0.25, 0.65), (0.90, 0.40, 0.05), (0.90, 0.91, 0.92)
UNA_COL = (0.12, 0.12, 0.12)
N3_Z = 3.925
# las dos cámaras: la C920 calibrada (640×480) y una gran angular de 120° a 720×480 (la analógica tras la capturadora,
# ya sin distorsión: Gazebo no la hace)
CAMS = {'c920': dict(w=640, h=480), 'ancha': dict(w=720, h=480, hfov=120.0),
        # L (17-dic): la de fábrica ASUMIDA (percepcion/camara_unas_fabrica.md): PAL 720×576 (4:3 con el píxel no
        # cuadrado: fy = fx · 16/15), HFOV 50°, SOBRE LA UÑA IZQUIERDA (y +0.235) con el lente girado 10° hacia la otra
        # (yaw −10°). Gazebo la rinde progresiva; el entrelazado y el sensor de 640×480 los pone pal() en unas_gz.py
        'fabrica': dict(w=720, h=576, hfov=50.0, fy_fx=16 / 15,
                        y=float(os.environ.get('UNAS_FAB_Y', '0.235')), yaw=float(os.environ.get('UNAS_FAB_YAW', '-10')))}
# las que se rinden (L: UNAS_CAMS=c920,fabrica; por omisión las de I/K)
CAMS = {k: CAMS[k] for k in os.environ.get('UNAS_CAMS', 'c920,ancha').split(',')}


def intrinsecos(nombre):
    import numpy as np
    if nombre == 'c920':
        d = np.load(os.path.join(os.path.dirname(AQUI), 'percepcion', 'calib_c920_640x480.npz'), allow_pickle=True)
        K = d['camera_matrix']
    else:
        c = CAMS[nombre]
        fx = (c['w'] / 2) / math.tan(math.radians(c['hfov'] / 2))
        K = np.array([[fx, 0, c['w'] / 2], [0, fx * c.get('fy_fx', 1.0), c['h'] / 2], [0, 0, 1.0]])
    return K, CAMS[nombre]['w'], CAMS[nombre]['h']


def montaje(nombre):
    """El montaje de la cámara (y, yaw) para camara_unas.detectar: None si va centrada y derecha."""
    c = CAMS.get(nombre, {})
    return dict(y=c['y'], yaw=c['yaw']) if 'y' in c else None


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


def cara(nombre, pts_yz, x0, prof, color, yc=0.0, zb=0.0):
    """Un polígono en el plano de la cara (y, z), extruido de x0 a x0 + prof (hacia adentro de la bahía).
    (polyline extruye en z local; con pitch +90° el z local va a +x del mundo y el x local a −z)."""
    p = "".join(f"<point>{f(-z)} {f(y)}</point>" for y, z in pts_yz)
    return (f"<visual name='{nombre}'>{pose(x0, yc, zb, 0, math.pi / 2, 0)}<geometry><polyline>{p}<height>{f(prof)}"
            f"</height></polyline></geometry>{GM.material(*color)}</visual>")


def ibc_tipo(nombre, yc, zb, tipo, claro, verdad):
    """K §6: un IBC con la base de un tipo de las fotos. La cara de la base en x = 0, su medio en y = yc."""
    v = []
    B = BASES[tipo]
    est = GALVA if tipo == 'galva' else NEGRO_PL
    FR = 0.04                                          # lo hondo de la chapa / el plástico de la cara
    if tipo in ('galva', 'negro'):
        larg = GALVA if tipo == 'galva' else NEGRO_PL
        v.append(caja(f'{nombre}_larguero', FR, ANCHO, 0.025, FR / 2, yc, zb + 0.0125, larg))
        for s in (1, -1):
            v.append(caja(f'{nombre}_pata{s}', 0.15, 0.11, 0.085, 0.075, yc + s * 0.445, zb + 0.0675, est))
        # la tira de arriba con la V (4 cm de alto), de punta a punta
        tira = [(-0.50, 0.15), (-0.20, 0.15), (-0.11, 0.065), (0.11, 0.065), (0.20, 0.15), (0.50, 0.15),
                (0.50, 0.11), (0.16, 0.11), (0.07, 0.025), (-0.07, 0.025), (-0.16, 0.11), (-0.50, 0.11)]
        v.append(cara(f'{nombre}_tira', tira, 0.0, FR, est, yc, zb))
        # lo que se ve dentro de la V, arriba: el fondo de la botella, a la sombra
        v.append(caja(f'{nombre}_vfondo', 0.01, 0.40, 0.09, 0.20, yc, zb + 0.105, (0.35, 0.35, 0.36)))
        zv = 0.10
    else:                                              # mixta: el bloque negro con las dos ventanas
        v.append(caja(f'{nombre}_abajo', FR, ANCHO, 0.03, FR / 2, yc, zb + 0.015, NEGRO_PL))
        v.append(caja(f'{nombre}_arriba', FR, ANCHO, 0.04, FR / 2, yc, zb + 0.13, NEGRO_PL))
        v.append(caja(f'{nombre}_centro', 0.15, 0.20, 0.08, 0.075, yc, zb + 0.07, NEGRO_PL))
        for s in (1, -1):
            v.append(caja(f'{nombre}_poste{s}', 0.15, 0.12, 0.08, 0.075, yc + s * 0.44, zb + 0.07, NEGRO_PL))
            v.append(caja(f'{nombre}_rojo{s}', 0.005, 0.30, 0.012, -0.0025, yc + s * 0.30, zb + 0.144, ROJO))
        zv = 0.155
    # el caño de abajo de la jaula, encima de la base (galvanizado en los tres)
    v.append(caja(f'{nombre}_cano', 0.03, ANCHO, 0.02, 0.0, yc, zb + 0.16, GALVA))
    # la válvula: blanca, al medio, saliendo 5 cm de la cara (con la manija azul)
    v.append(caja(f'{nombre}_valvula', 0.10, 0.06, 0.06, -0.01, yc, zb + zv + 0.03, BLANCO))
    v.append(caja(f'{nombre}_manija', 0.02, 0.09, 0.015, -0.04, yc + 0.04, zb + zv + 0.07, AZUL))
    # la abertura por dentro: oscura (la sombra bajo la botella llena) o nada (se ve el piso y la pared, claros)
    ent = B['entrada']
    ys, zs = [p[0] for p in ent], [p[1] for p in ent]
    for s in (1, -1):
        cy = yc + s * (min(ys) + max(ys)) / 2
        if not claro:
            # (desde el canto de atrás del larguero y la tira, FR: a 5 cm quedaba una ranura que mostraba el piso)
            v.append(caja(f'{nombre}_sombra{s}', PROF - 0.10, max(ys) - min(ys) + 0.04, max(zs) - min(zs),
                          FR + (PROF - 0.10) / 2, cy, zb + (min(zs) + max(zs)) / 2, OSCURO))
    # la jaula y el cubo, como en ibc()
    zt = zb + 0.17
    for k, yy in enumerate((-0.49, -0.17, 0.17, 0.49)):
        v.append(caja(f'{nombre}_tubo{k}', 0.02, 0.02, 1.01, -0.01, yc + yy, zt + 0.505, GALVA))
    for k, zz in enumerate((0.33, 0.67, 1.0)):
        v.append(caja(f'{nombre}_barra{k}', 0.02, ANCHO, 0.02, -0.01, yc, zt + zz, GALVA))
    v.append(caja(f'{nombre}_cubo', PROF - 0.04, ANCHO - 0.04, 1.0, x0_cubo(), yc, zt + 0.5, BLANCO))
    verdad['ibcs'].append(dict(nombre=nombre, y=yc, zb=zb, tipo=tipo, claro=claro))
    return v


def x0_cubo():
    return PROF / 2


def png_marca(mid, L, borde, ruta):
    import cv2
    lado_px = 240
    b = int(round(lado_px * borde / L))
    img = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), mid, lado_px)
    img = cv2.copyMakeBorder(img, b, b, b, b, cv2.BORDER_CONSTANT, value=255)
    cv2.imwrite(ruta, cv2.cvtColor(img, cv2.COLOR_GRAY2BGR))


def marca_rack(variante, zb, y_poste, verdad):
    """La ArUco en la cara del rack que mira al pasillo (x = −RETRANQUEO), un plano con la textura (como generar_mundo)."""
    donde = 'poste' if zb == 0 else 'viga'
    A = ARUCO[donde]
    if donde == 'viga':
        xm, ym, zm = -RETRANQUEO - 0.001, 0.0, zb - 0.0575
    else:
        xm, ym, zm = -RETRANQUEO - 0.001, y_poste, A['z']
    os.makedirs(os.path.join(SALIDA, 'aruco'), exist_ok=True)
    png_marca(A['id'], A['L'], A['borde'], os.path.join(SALIDA, 'aruco', f"rack_{A['id']}.png"))
    verdad['marca'] = dict(id=A['id'], L=A['L'], donde=donde, x=xm, y=ym, z=zm)
    lado = A['L'] + 2 * A['borde']
    # el plano (normal +z) con roll +90° mira a −y; con yaw −90°, a −x (al pasillo)
    out = f"""<model name='marca'><static>true</static><pose>{f(xm)} {f(ym)} {f(zm)} {f(math.pi / 2)} 0 {f(-math.pi / 2)}</pose>
  <link name='l'><visual name='v'><geometry><plane><normal>0 0 1</normal><size>{f(lado)} {f(lado)}</size></plane></geometry>
  <material><diffuse>1 1 1 1</diffuse><ambient>1 1 1 1</ambient><emissive>0.55 0.55 0.55 1</emissive>
  <pbr><metal><albedo_map>aruco/rack_{A['id']}.png</albedo_map><metalness>0</metalness><roughness>1</roughness></metal></pbr></material></visual></link></model>"""
    if 'tapada' in variante:      # una tira negra de 3 cm cruzando la marca: CONTROL
        out += f"<model name='tira'><static>true</static><link name='l'>{caja('tira', 0.002, lado + 0.02, 0.03, xm - 0.003, ym, zm, (0.02, 0.02, 0.02))}</link></model>"
    return out


def main(variante='n1'):
    assert variante in VARIANTES, variante
    zb = N3_Z if (variante in ('n3', 'galva_n3') or variante.endswith('_n3')) else 0.0
    tipo = tipo_de(variante)
    m = [GM.ENCABEZADO.replace('<world name="pasillo">', '<world name="unas">').replace('{motor}', 'ogre2')
         .replace('{cam}', f"{f(-3)} 0 {f(zb + 1.5)} 0 0.3 0")]
    verdad = dict(variante=variante, generado='sim-gazebo/unas_mundo.py (07-dic-2026)', zb=zb, ibcs=[],
                  sep=SEP, hueco=[HUECO_W, HUECO_H], h_cam=H_CAM, tipo=tipo,
                  z_fondo=zb + BASES[tipo]['fondo'])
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
        # (11-dic) la plataforma arranca DETRÁS de la viga (x 0): antes arrancaba en −0.10, 4 cm delante de la cara de la
        # viga, y la tapaba (la viga es lo más adelante del rack)
        v.append(caja('plataforma', PROF + 0.1, 2.6, 0.115, (PROF + 0.1) / 2, y_vecino / 2, zb - 0.0575, (0.45, 0.45, 0.45)))
        v.append(caja('viga', 0.06, 2.6, 0.115, -RETRANQUEO + 0.03, y_vecino / 2, zb - 0.0575, NARANJA))
    if variante != 'sin_ibc':
        yc = 0.05 if (variante.endswith('corrido5') or 'corrido5' in variante) else 0.0
        if tipo == 'rect':
            v += ibc('ibc', yc, zb, variante, verdad)
        else:
            v += ibc_tipo('ibc', yc, zb, tipo, variante.endswith('_claro') or '_claro_' in variante, verdad)
    if tipo == 'rect':
        v += ibc('vecino', y_vecino, zb, 'n1', verdad)
    else:                                              # el vecino: galvanizado, oscuro (el distractor)
        v += ibc_tipo('vecino', y_vecino, zb, 'galva', False, verdad)
    if variante == 'sin_ibc':
        verdad['z_fondo'] = zb + BASES['galva']['fondo']
    if variante == 'tapado':
        # una manguera negra que cruza el hueco izquierdo (+y) a media altura, delante de la cara, y una etiqueta blanca
        v.append(caja('manguera', 0.025, 0.50, 0.025, -0.02, SEP + 0.05, zb + 0.045, (0.02, 0.02, 0.02)))
        v.append(caja('etiqueta', 0.002, 0.15, 0.10, -0.002, -SEP, zb + 0.115, (0.97, 0.97, 0.97)))
    m.append(f"<model name='rack'><static>true</static><link name='l'>{''.join(v)}</link></model>")
    if variante.startswith('aruco'):
        m.append(marca_rack(variante, zb, y_poste, verdad))
    # el carro: las uñas y las dos cámaras
    vis = []
    for s in (1, -1):
        vis.append(caja(f'una{s}', UNA_L, UNA_W, UNA_T, CAM_ATRAS + UNA_L / 2, s * SEP, -H_CAM + UNA_T / 2, UNA_COL))
    vis.append(caja('carro', 0.03, 0.75, 0.40, -0.03, 0, 0.0, (0.15, 0.15, 0.15)))
    sens = []
    # (K paso 1/§6, 07-dic: Gazebo pone el centro del píxel i en i + 0.5; OpenCV en i. La K es de OpenCV, así que a
    # Gazebo va cx + 0.5, cy + 0.5: sin eso la imagen salía corrida medio píxel arriba y a la izquierda)
    for nom in CAMS:
        K, w, h = intrinsecos(nom)
        fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
        c = CAMS[nom]
        sens.append(f"""<sensor name='cam_unas_{nom}' type='camera'>{pose(0, c.get('y', 0.0), 0, 0, 0, math.radians(c.get('yaw', 0.0)))}
      <topic>/tata/cam_unas_{nom}</topic><update_rate>10</update_rate><always_on>true</always_on>
      <camera><horizontal_fov>{f(2 * math.atan(w / 2 / fx))}</horizontal_fov><image><width>{w}</width><height>{h}</height><format>R8G8B8</format></image>
      <clip><near>0.02</near><far>8</far></clip>
      <lens><intrinsics><fx>{f(fx)}</fx><fy>{f(fy)}</fy><cx>{f(cx + 0.5)}</cx><cy>{f(cy + 0.5)}</cy><s>0</s></intrinsics></lens>
      </camera></sensor>""")
    m.append(GM.modelo_movil('carro', ''.join(vis) + ''.join(sens), -1.5, 0, zb + 0.122, 0.0))
    m.append("</world>\n</sdf>\n")
    ruta = os.path.join(SALIDA, f"unas_{variante}{os.environ.get('UNAS_SUFIJO', '')}.sdf")   # (L: dos a la vez)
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

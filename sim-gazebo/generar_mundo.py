#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · generar_mundo.py — el pasillo B del DXF en Gazebo (Harmonic), con los números de la v4 (24-nov-2026).

Lee TODO de sim/sim_datos.json (el mismo turno que sim/simulacion.html): postes, bahías, alturas de nivel,
zonas de carga y descarga, la silueta del equipo (culo de la ficha, uñas), las cámaras (montaje A2) y las
16 marcas ArUco (cada 2 bahías, en las dos caras, a 1.0 m, de 15 cm). Escribe:

    sim-gazebo/mundo/pasillo.sdf
    sim-gazebo/mundo/aruco/aruco_<id>.png        (DICT_4X4_50, como percepcion/generar_aruco.py)

    python3 sim-gazebo/generar_mundo.py

Modelos que se mueven (los mueve correr.py con /world/pasillo/set_pose_vector, cinemática propia):
    edr        el chasis, la torre y las dos cámaras (A2: lateral izq. C920 54.3° + trasera diagonal 1080p 42.6°), 640×480
    rueda      la rueda motriz, corrida 0.325 bajo el timón, gira con δ
    carro      el carro y las uñas (altura, pantógrafo, inclinación)
    ibc_unas   el cubo cuando va en las uñas
    ibc_<k>    los cubos del turno en el rack / en las zonas
    fantasma   dónde CREE el equipo que está (lo que estima el EKF), azul y transparente
Todo lo demás (racks, cubos de relleno, marcas) es estático.
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SALIDA = os.path.join(AQUI, 'mundo')

L_MARCA = 0.15            # lado del cuadro negro (percepcion/visibilidad.py)
BORDE = 0.03              # margen blanco alrededor (la zona quieta que pide el detector)
H_MARCA = 1.00            # centro de la marca sobre el poste
H_CAM = 1.00              # las cámaras A2 (visibilidad_v3.montajes)
HFOV = {'cam_lateral': math.radians(54.3),    # C920 (visibilidad.py)
        'cam_trasera': math.radians(42.6)}    # «GENERAL WEBCAM» 1080p, calibrada el 30-nov (antes: 54.3 también)
W_IMG, H_IMG = 640, 480
H_PLAT = 0.115            # grosor de plataforma (CLAUDE.md, el rack)
PROF_POSTE = 0.08
H_RACK = 8.2
H_BASE = 0.30             # chasis: la base (patas incluidas)
H_CAPO = 1.20             # el capó / compartimento de batería
H_TECHO = 2.413           # techo protector (VDI)
H_TORRE = 2.72            # mástil replegado (VDI h1)
TOL_CONTORNO = 0.002     # (07-dic) simplificar(): cuánto se puede apartar el contorno del de la ficha
H_CAM_LINEA = 0.18        # (07-dic, G paso 4) la cámara de línea, 18 cm sobre el piso (el encargo: 15–20)
HFOV_LINEA = math.radians(70.0)   # SUPUESTO: a 17.5 cm de la cinta ve 24.5 × 18.4 cm de piso


ENCABEZADO = """<?xml version="1.0"?>
<sdf version="1.9">
<world name="pasillo">
  <physics name="1ms" type="ignored"><max_step_size>0.004</max_step_size><real_time_factor>1.0</real_time_factor></physics>
  <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
  <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
  <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
  <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>{motor}</render_engine></plugin>
  <scene><ambient>0.55 0.55 0.55 1</ambient><background>0.75 0.8 0.85 1</background><shadows>false</shadows></scene>
  <gui fullscreen="0">
    <plugin filename="MinimalScene" name="3D View">
      <gz-gui><title>3D View</title><property type="bool" key="showTitleBar">false</property><property type="string" key="state">docked</property></gz-gui>
      <engine>{motor}</engine><scene>scene</scene><ambient_light>0.5 0.5 0.5</ambient_light><background_color>0.75 0.8 0.85</background_color>
      <camera_pose>{cam}</camera_pose>
    </plugin>
    <plugin filename="EntityContextMenuPlugin" name="Entity context menu"><gz-gui><property key="state" type="string">floating</property><property key="width" type="double">5</property><property key="height" type="double">5</property><property key="showTitleBar" type="bool">false</property></gz-gui></plugin>
    <plugin filename="GzSceneManager" name="Scene Manager"><gz-gui><property key="resizable" type="bool">false</property><property key="width" type="double">5</property><property key="height" type="double">5</property><property key="state" type="string">floating</property><property key="showTitleBar" type="bool">false</property></gz-gui></plugin>
    <plugin filename="InteractiveViewControl" name="Interactive view control"><gz-gui><property key="resizable" type="bool">false</property><property key="width" type="double">5</property><property key="height" type="double">5</property><property key="state" type="string">floating</property><property key="showTitleBar" type="bool">false</property></gz-gui></plugin>
    <plugin filename="CameraTracking" name="Camera Tracking"><gz-gui><property key="resizable" type="bool">false</property><property key="width" type="double">5</property><property key="height" type="double">5</property><property key="state" type="string">floating</property><property key="showTitleBar" type="bool">false</property></gz-gui></plugin>
    <plugin filename="ImageDisplay" name="Cámara lateral"><gz-gui><title>lateral</title><property type="string" key="state">docked</property></gz-gui><topic>/tata/cam_lateral</topic></plugin>
    <plugin filename="ImageDisplay" name="Cámara trasera"><gz-gui><title>trasera diag.</title><property type="string" key="state">docked</property></gz-gui><topic>/tata/cam_trasera</topic></plugin>
  </gui>
  <light type="directional" name="sol"><cast_shadows>false</cast_shadows><pose>0 0 20 0 0 0</pose><diffuse>0.9 0.9 0.88 1</diffuse><specular>0.2 0.2 0.2 1</specular><direction>-0.3 0.4 -1</direction></light>
  <light type="directional" name="luz_relleno"><cast_shadows>false</cast_shadows><pose>0 0 20 0 0 0</pose><diffuse>0.35 0.35 0.38 1</diffuse><specular>0 0 0 1</specular><direction>0.4 -0.3 -1</direction></light>
"""


def f(x):
    return f"{x:.4f}"


def pose(x=0, y=0, z=0, r=0, p=0, yaw=0):
    return f"<pose>{f(x)} {f(y)} {f(z)} {f(r)} {f(p)} {f(yaw)}</pose>"


def material(r, g, b, a=1.0, emisivo=None):
    e = f"<emissive>{emisivo}</emissive>" if emisivo else ""
    return (f"<material><ambient>{r} {g} {b} {a}</ambient><diffuse>{r} {g} {b} {a}</diffuse>"
            f"<specular>0.1 0.1 0.1 {a}</specular>{e}</material>")


def caja(nombre, sx, sy, sz, x, y, z, color, yaw=0.0, alfa=1.0):
    return (f"<visual name='{nombre}'>{pose(x, y, z, 0, 0, yaw)}<geometry><box><size>{f(sx)} {f(sy)} {f(sz)}"
            f"</size></box></geometry>{material(*color, alfa)}"
            + (f"<transparency>{1 - alfa:.2f}</transparency>" if alfa < 1 else "") + "</visual>")


def poligono(nombre, pts, z0, alto, color, alfa=1.0):
    p = "".join(f"<point>{f(a)} {f(b)}</point>" for a, b in pts)
    return (f"<visual name='{nombre}'>{pose(0, 0, z0)}<geometry><polyline>{p}<height>{f(alto)}</height>"
            f"</polyline></geometry>{material(*color, alfa)}"
            + (f"<transparency>{1 - alfa:.2f}</transparency>" if alfa < 1 else "") + "</visual>")


def simplificar(pts, n=120):
    """El contorno del cuerpo tiene 606 puntos (el culo de la ficha): simplificado se ve igual y carga rápido.
    07-dic: antes raleaba por índice parejo y se comía las esquinas (el arco del culo es denso; los costados rectos
    tienen pocos puntos): el costado derecho salía en diagonal, hasta y −0.639 en x −0.45 (es −0.532), y la cámara de
    línea derecha veía esa pared amarilla como una línea falsa. Ahora
    Douglas–Peucker a 2 mm (`TOL_CONTORNO`): el contorno simplificado no se aparta del de la ficha más de eso (606 → 24 puntos, 1.9 mm)."""
    pts = np.asarray(pts)
    if len(pts) <= n:
        return pts
    import cv2
    return cv2.approxPolyDP(pts.astype(np.float32).reshape(-1, 1, 2), TOL_CONTORNO, True).reshape(-1, 2).astype(float)


def recortar_x(pts, xmax):
    """Sutherland–Hodgman contra el semiplano x ≤ xmax (el capó es la parte de atrás del cuerpo)."""
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        ia, ib = a[0] <= xmax, b[0] <= xmax
        if ia:
            out.append(a)
        if ia != ib:
            t = (xmax - a[0]) / (b[0] - a[0])
            out.append((xmax, a[1] + t * (b[1] - a[1])))
    return out


def modelo_movil(nombre, cuerpo, x=0.0, y=0.0, z=0.0, yaw=0.0):
    """Modelo cinemático: sin gravedad ni colisiones; lo mueve correr.py."""
    return (f"<model name='{nombre}'>{pose(x, y, z, 0, 0, yaw)}<link name='base'><gravity>false</gravity>"
            f"<kinematic>true</kinematic>{cuerpo}</link></model>")


def png_aruco(mid, ruta):
    import cv2
    lado_px = 240
    borde_px = int(round(lado_px * BORDE / L_MARCA))
    img = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), mid, lado_px)
    img = cv2.copyMakeBorder(img, borde_px, borde_px, borde_px, borde_px, cv2.BORDER_CONSTANT, value=255)
    cv2.imwrite(ruta, cv2.cvtColor(img, cv2.COLOR_GRAY2BGR))


def main(ruta_datos=os.path.join(RAIZ, 'sim', 'sim_datos.json'), motor='ogre2', lidar=False, nombre='pasillo.sdf',
         cam_linea=False, cinta='normal', sombras=False, lineas=None):
    """cam_linea (07-dic, G paso 4): las dos cámaras de línea en la columna, mirando al piso, con su luz (camara_linea.py).
    cinta: 'normal' · 'ninguna' (el control: cero detecciones) · 'gastada' (huecos de 1–3 cm, más oscura).
    sombras: el sol hace sombra (el chasis y las ruedas sobre el piso).
    lineas (18-dic): 'franja' · la franja amarilla de RETHINK al pie de cada cara y un protector naranja en cada poste
    (el line follower vigente, encargos H y J: franja_mundo.py, sitios/rethink.json) · 'carril' · las dos cintas de
    carril con cortes del lado del centro (G, mundo/linea.json; las cámaras de línea de cam_linea las miran) ·
    'ninguna'. Por omisión: 'carril' con cam_linea, 'franja' sin."""
    if lineas is None:
        lineas = 'carril' if cam_linea else 'franja'
    with open(ruta_datos, encoding='utf-8') as fh:
        D = json.load(fh)
    G, EQ = D['geo'], D['equipo']
    HALF = G['PASILLO'] / 2
    os.makedirs(os.path.join(SALIDA, 'aruco'), exist_ok=True)
    m = []
    # la vista de arranque: desde detrás del principio del pasillo, alto, mirando por el eje hacia el fondo
    cam = f"{f(-G['ZONA_ATRAS'] - 3.0)} 0 7.5 0 0.5 0"
    enc = ENCABEZADO.replace('{motor}', motor).replace('{cam}', cam)
    if sombras:
        enc = enc.replace('<shadows>false</shadows>', '<shadows>true</shadows>').replace(
            "name=\"sol\"><cast_shadows>false", "name=\"sol\"><cast_shadows>true")
    m.append(enc)

    # ── el piso, las paredes y la línea del eje ─────────────────────────────────────────────────────────
    x_fondo = G['X_FONDO']
    largo = x_fondo + G['ZONA_ATRAS'] + 6
    piso = caja('piso', largo, 12, 0.02, (x_fondo - G['ZONA_ATRAS']) / 2, 0, -0.01, (0.62, 0.62, 0.6))
    eje = caja('eje', x_fondo + G['ZONA_ATRAS'], 0.04, 0.003, (x_fondo - G['ZONA_ATRAS']) / 2, 0, 0.002, (0.95, 0.8, 0.1))
    paredes = (caja('pared_fondo', 0.2, 8, 3.0, x_fondo + 0.1, 0, 1.5, (0.85, 0.85, 0.82))
               + caja('pared_principio', 0.2, 8, 3.0, -G['ZONA_ATRAS'] - 0.1, 0, 1.5, (0.85, 0.85, 0.82)))
    zonas = ''
    for nom, z in (('carga', G['zona_carga']), ('descarga', G['zona_descarga'])):
        if z:
            s = -1 if z['lado'] == 'R' else 1
            ancho = G['FONDO_RACK']
            zonas += caja(f'zona_{nom}', z['x1'] - z['x0'], ancho, 0.004, (z['x0'] + z['x1']) / 2,
                          s * (HALF + ancho / 2), 0.003, (0.2, 0.55, 0.9) if nom == 'carga' else (0.9, 0.5, 0.2))
    m.append(f"<model name='nave'><static>true</static><link name='l'>{piso}{eje}{paredes}{zonas}</link></model>")

    # ── 06-dic · las dos líneas de carril con sus cortes (mundo/linea.json, de linea.py): cinta amarilla de 5 cm, 1 mm.
    # Solo para verlas; el sensor de línea es geométrico (linea.py). Si no hay linea.json, no se dibujan.
    # (18-dic: ya no es el line follower; ahora va solo con lineas='carril')
    ruta_linea = os.path.join(SALIDA, 'linea.json')
    if lineas == 'carril' and os.path.exists(ruta_linea) and cinta != 'ninguna':
        with open(ruta_linea, encoding='utf-8') as fh:
            LN = json.load(fh)
        x_a, x_b = max(LN['x_desde'], -G['ZONA_ATRAS'] + 0.05), min(LN['x_hasta'], x_fondo - 0.05)
        cintas, n_seg = [], 0
        rng_g, huecos_g = np.random.default_rng(7), []
        for l, d in LN['lineas'].items():
            x = x_a
            for c0, c1 in d['cortes'] + [[x_b, x_b]]:
                c0, c1 = max(x_a, min(x_b, c0)), max(x_a, min(x_b, c1))
                if c0 - x > 0.005:
                    if cinta == 'gastada':          # huecos de 1–3 cm cada 8–25 cm, y el amarillo sucio. Los huecos
                        a = x                       # quedan a ≥ 5 cm de las puntas del tramo: un hueco en la punta
                        while a < c0:               # corre el borde de la pintura (ver resultados, G paso 4)
                            b = a + rng_g.uniform(0.08, 0.25)
                            h = rng_g.uniform(0.01, 0.03)
                            if b + h > c0 - 0.05:
                                b, h = c0, 0.0
                            cintas.append(caja(f'cinta{l}{n_seg}', b - a, LN['cinta'], 0.001, (a + b) / 2, d['y'],
                                               0.0045, (0.72, 0.55, 0.05)))
                            n_seg += 1
                            if h:
                                huecos_g.append((l, b, b + h))
                            a = b + h
                    else:
                        cintas.append(caja(f'cinta{l}{n_seg}', c0 - x, LN['cinta'], 0.001, (x + c0) / 2, d['y'],
                                           0.0045, (1.0, 0.78, 0.0)))
                        n_seg += 1
                x = max(x, c1)
        m.append(f"<model name='lineas'><static>true</static><link name='l'>{''.join(cintas)}</link></model>")

    # ── 18-dic · el line follower vigente (H/J): la franja amarilla de RETHINK al pie de cada cara y un protector naranja
    # en cada poste, como franja_mundo.py, corridos con la cara (allá la cara está en ±1.50; acá en ±HALF). La franja
    # va donde hay rack (de poste a poste, sin cruzar el hueco de 2.66: SUPUESTO, falta ver en RETHINK). Limpia: la
    # sucia y mal pintada está en franja_mundo.py (rethink). SIN MEDIR: y de la franja, ancho y el protector
    if lineas == 'franja':
        import franja_mundo as FMu
        dy = HALF - FMu.MEDIA
        y_in, w_fr = FMu.YF + dy, FMu.WF
        yprot = FMu.YF + FMu.WF + 0.03 + dy
        fr, prot = [], []
        tramos, a = [], G['postes'][0]
        for p0, p1 in zip(G['postes'], G['postes'][1:]):
            if p1 - p0 > G['BAHIA'] + G['POSTE'] + 0.05:          # el hueco del pasillo B: ahí no hay rack
                tramos.append((a, p0 + G['POSTE']))
                a = p1
        tramos.append((a, G['postes'][-1] + G['POSTE']))
        for s in (1, -1):
            for j, (x0, x1) in enumerate(tramos):
                fr.append(caja(f'fr{s}_{j}', x1 - x0, w_fr, 0.001, (x0 + x1) / 2, s * (y_in + w_fr / 2), 0.0012,
                               FMu.AMARILLO))
            for k, xp in enumerate(G['postes']):
                prot.append(caja(f'prot{s}_{k}', FMu.PROT[0], FMu.PROT[1], FMu.PROT[2], xp + G['POSTE'] / 2,
                                 s * (yprot + FMu.PROT[1] / 2), FMu.PROT[2] / 2, FMu.NARANJA))
        m.append(f"<model name='franja'><static>true</static><link name='l'>{''.join(fr)}</link></model>")
        m.append(f"<model name='protectores'><static>true</static><link name='l'>{''.join(prot)}</link></model>")

    # ── los racks: postes (adelante y atrás) y plataformas de N2 a N5 ────────────────────────────────────
    alt = G['ALTURAS']
    vis = []
    gris, naranja = (0.35, 0.38, 0.42), (0.85, 0.45, 0.1)
    for s in (1, -1):
        yf, yb = s * (HALF + PROF_POSTE / 2), s * (HALF + G['FONDO_RACK'] - PROF_POSTE / 2)
        for k, xp in enumerate(G['postes']):
            xc = xp + G['POSTE'] / 2
            vis.append(caja(f'p{s}_{k}', G['POSTE'], PROF_POSTE, H_RACK, xc, yf, H_RACK / 2, naranja))
            vis.append(caja(f'q{s}_{k}', G['POSTE'], PROF_POSTE, H_RACK, xc, yb, H_RACK / 2, naranja))
        for n, (x0, x1) in enumerate(G['bahias']):
            for nv in ('2', '3', '4', '5'):
                zb = alt[nv][0]
                vis.append(caja(f'pl{s}_{n}_{nv}', x1 - x0, G['FONDO_RACK'], H_PLAT, (x0 + x1) / 2,
                                s * (HALF + G['FONDO_RACK'] / 2), zb - H_PLAT / 2, gris))
    m.append(f"<model name='racks'><static>true</static><link name='l'>{''.join(vis)}</link></model>")

    # ── cubos de relleno: casi todos los huecos, menos los del turno (esos se mueven) ─────────────────────
    ocupados = {p['hueco'] for p in D['pedidos']}
    g = (G['BAHIA'] - 2 * 1.0) / 3                       # tres huelgos iguales con los 35 cm (bahias.centro_posicion)
    rel = []
    ibc_c, ibc_jaula = (0.93, 0.94, 0.95), (0.55, 0.57, 0.6)
    for s, lado in ((1, 'L'), (-1, 'R')):
        yc = s * (HALF + 0.06 + 0.60)
        for n, (x0, x1) in enumerate(G['bahias']):
            for pos, xc in (('a', x0 + g + 0.5), ('b', x0 + 2 * g + 1.5)):
                hay_1a = False
                for nv in ('1A', '1B', '2', '3', '4', '5'):
                    clave = f"{n + 1} {nv} {lado}{pos}"
                    debajo = f"{n + 1} 1B {lado}{pos}" in ocupados and nv == '1A'
                    vacio = (n * 7 + len(nv) * 3 + (pos == 'b') * 5 + (s > 0) * 2 + int(nv[0])) % 5 == 0
                    if clave in ocupados or (vacio and not debajo) or (nv == '1B' and not hay_1a):
                        continue
                    hay_1a = hay_1a or nv == '1A'
                    zb = alt[nv][0]
                    rel.append(caja(f'r{s}{n}{pos}{nv}', 1.0, 1.2, 1.0, xc, yc, zb + 0.15 + 0.5, ibc_c, alfa=0.9))
                    rel.append(caja(f't{s}{n}{pos}{nv}', 1.0, 1.2, 0.15, xc, yc, zb + 0.075, ibc_jaula))
    m.append(f"<model name='relleno'><static>true</static><link name='l'>{''.join(rel)}</link></model>")

    # ── las marcas ArUco (planas, en la cara de los postes, mirando al pasillo) ───────────────────────────
    lado_vis = L_MARCA + 2 * BORDE
    for mk in D['marcas']:
        ruta = os.path.join(SALIDA, 'aruco', f"aruco_{mk['id']}.png")
        png_aruco(mk['id'], ruta)
        s = 1 if mk['y'] > 0 else -1
        y = s * (HALF - 0.004)
        # el plano (normal +z) se acuesta con roll +90° (normal −y) y en el lado R se gira 180° (normal +y): así mira
        # al pasillo y la marca queda derecha, no espejada (probado con el detector en las dos caras)
        rot = f"{f(math.pi / 2)} 0 {f(0 if s > 0 else math.pi)}"      # el plano tiene una sola cara: mira al pasillo
        m.append(f"""<model name='aruco_{mk['id']}'><static>true</static><pose>{f(mk['x'])} {f(y)} {f(H_MARCA)} {rot}</pose>
  <link name='l'><visual name='v'><geometry><plane><normal>0 0 1</normal><size>{f(lado_vis)} {f(lado_vis)}</size></plane></geometry>
  <material><diffuse>1 1 1 1</diffuse><ambient>1 1 1 1</ambient><emissive>0.55 0.55 0.55 1</emissive>
  <pbr><metal><albedo_map>aruco/aruco_{mk['id']}.png</albedo_map><metalness>0</metalness><roughness>1</roughness></metal></pbr></material></visual></link></model>""")

    # ── el equipo ────────────────────────────────────────────────────────────────────────────────────────
    cuerpo = simplificar(EQ['piezas']['vacio'][0])
    amarillo, negro, acero = (0.95, 0.72, 0.05), (0.08, 0.08, 0.08), (0.25, 0.27, 0.3)
    am = EQ['a_mast']
    capo = recortar_x([tuple(p) for p in cuerpo], am - 0.25)
    vis = [poligono('base', cuerpo, 0.0, H_BASE, amarillo),
           poligono('capo', capo, H_BASE, H_CAPO - H_BASE, amarillo)]
    # techo protector sobre el compartimento (de la torre hacia atrás, ~1.0 m)
    xt0, xt1 = am - 1.25, am - 0.25
    for xx in (xt0, xt1):
        for yy in (0.45, -0.45):
            vis.append(caja(f'col{xx:.2f}{yy}', 0.05, 0.05, H_TECHO - H_CAPO, xx, yy, (H_TECHO + H_CAPO) / 2, negro))
    vis.append(caja('techo', xt1 - xt0 + 0.05, 0.95, 0.05, (xt0 + xt1) / 2, 0, H_TECHO, negro))
    # la torre (mástil replegado)
    for yy in (0.33, -0.33):
        vis.append(caja(f'torre{yy}', 0.12, 0.10, H_TORRE, am - 0.16, yy, H_TORRE / 2, acero))
    vis.append(caja('torre_trav', 0.10, 0.76, 0.12, am - 0.16, 0, H_TORRE - 0.06, acero))
    # las ruedas de carga y la de apoyo
    for yy in (0.6, -0.6):
        vis.append(caja(f'carga{yy}', 0.127 * 2, 0.20, 0.127, 0.0, yy, 0.0635, negro))
    e, wb = EQ.get('e', 0.0), EQ['wb']
    if e:
        vis.append(caja('apoyo', 0.18, 0.10, 0.18, -wb, -e, 0.09, negro))
    # las cámaras (montaje A2), con su cuerpito para verlas
    sensores = []
    for cam, top in zip(D['camaras'], ('cam_lateral', 'cam_trasera')):
        vis.append(caja(f"c_{top}", 0.08, 0.10, 0.06, cam['cx'], cam['cy'], H_CAM, negro, yaw=cam['yaw']))
        sensores.append(f"""<sensor name='{top}' type='camera'>{pose(cam['cx'], cam['cy'], H_CAM, 0, 0, cam['yaw'])}
      <topic>/tata/{top}</topic><update_rate>10</update_rate><always_on>true</always_on>
      <camera><horizontal_fov>{f(HFOV[top])}</horizontal_fov><image><width>{W_IMG}</width><height>{H_IMG}</height><format>R8G8B8</format></image>
      <clip><near>0.05</near><far>30</far></clip></camera></sensor>""")
    if lidar:
        # 06-dic · el Unitree L2 (sim-gazebo/lidar.py): 360° × 96°, 30 m, 2 cm. Montaje SUPUESTO (lidar.ALTURA_L2,
        # lidar.MONTAJE_X). 900 × 48 rayos a 10 Hz (el L2 real da ~64 000 puntos/s, sin patrón fijo).
        import lidar as LD
        sensores.append(f"""<sensor name='lidar' type='gpu_lidar'>{pose(LD.MONTAJE_X, 0, LD.ALTURA_L2)}
      <topic>/tata/lidar</topic><update_rate>{LD.HZ_LIDAR}</update_rate><always_on>true</always_on>
      <lidar><scan><horizontal><samples>900</samples><resolution>1</resolution><min_angle>{f(-math.pi)}</min_angle>
      <max_angle>{f(math.pi * (1 - 2 / 900))}</max_angle></horizontal><vertical><samples>48</samples><resolution>1</resolution>
      <min_angle>{f(math.radians(LD.V_FOV[0]))}</min_angle><max_angle>{f(math.radians(LD.V_FOV[1]))}</max_angle></vertical></scan>
      <range><min>0.05</min><max>{f(LD.ALCANCE)}</max><resolution>0.01</resolution></range>
      <noise><type>gaussian</type><mean>0</mean><stddev>{f(LD.RUIDO)}</stddev></noise></lidar></sensor>""")
    if cam_linea:
        # 07-dic · G paso 4: las cámaras de línea en la columna fija (turno_carril.CAMARA_X, ±CAMARA_YP), a H_CAM_LINEA del
        # piso, mirando abajo; el ancho de la imagen va a lo largo del equipo (+x a la derecha de la imagen). Luz propia:
        # un spot pegado a cada cámara, 2 cm más arriba, mirando abajo (blanco, cono 60°/90°, alcance 1 m).
        import turno_carril as TC
        for nom, sy in (('izq', 1), ('der', -1)):
            yc = sy * TC.CAMARA_YP
            sensores.append(f"""<sensor name='cam_linea_{nom}' type='camera'>{pose(TC.CAMARA_X, yc, H_CAM_LINEA, 0, math.pi / 2, math.pi / 2)}
      <topic>/tata/cam_linea_{nom}</topic><update_rate>10</update_rate><always_on>true</always_on>
      <camera><horizontal_fov>{f(HFOV_LINEA)}</horizontal_fov><image><width>{W_IMG}</width><height>{H_IMG}</height><format>R8G8B8</format></image>
      <clip><near>0.02</near><far>3</far></clip></camera></sensor>
    <light name='luz_linea_{nom}' type='spot'>{pose(TC.CAMARA_X, yc, H_CAM_LINEA + 0.02)}<cast_shadows>false</cast_shadows>
      <diffuse>0.9 0.9 0.9 1</diffuse><specular>0.1 0.1 0.1 1</specular><direction>0 0 -1</direction>
      <attenuation><range>1.0</range><constant>0.4</constant><linear>0.5</linear><quadratic>1.0</quadratic></attenuation>
      <spot><inner_angle>1.05</inner_angle><outer_angle>1.57</outer_angle><falloff>1.0</falloff></spot></light>""")
    p0 = D['S'][0]
    m.append(modelo_movil('edr', ''.join(vis) + ''.join(sensores), p0[1], p0[2], 0, p0[3]))

    # la rueda motriz (el cilindro de 343 × 140, eje horizontal)
    r_rueda, a_rueda = EQ['rueda'][0] / 2, EQ['rueda'][1]
    m.append(modelo_movil('rueda', f"<visual name='v'>{pose(0, 0, r_rueda, math.pi / 2, 0, 0)}<geometry><cylinder>"
                                   f"<radius>{f(r_rueda)}</radius><length>{f(a_rueda)}</length></cylinder></geometry>"
                                   f"{material(0.15, 0.15, 0.15)}</visual>"
                                   + caja('marca', 0.30, 0.02, 0.02, 0.0, a_rueda / 2 + 0.01, r_rueda, (0.9, 0.1, 0.1)),
                          0, 0, -5))
    # el carro y las uñas: origen en el dorso de las uñas, a la altura del fondo de la uña
    uñas = [caja('placa', 0.06, 0.825, 0.50, -0.03, 0, 0.25, acero)]
    for yy in (0.30, -0.30):
        uñas.append(caja(f'u{yy}', 1.20, 0.10, 0.036, 0.60, yy, 0.018, acero))
        uñas.append(caja(f'v{yy}', 0.05, 0.10, 0.50, 0.025, yy, 0.25, acero))
    m.append(modelo_movil('carro', ''.join(uñas), 0, 0, -5))
    # el cubo en las uñas y los cubos del turno
    cubo = (caja('t', 1.2, 1.0, 1.0, 0, 0, 0.15 + 0.5, ibc_c, alfa=0.9) + caja('b', 1.2, 1.0, 0.15, 0, 0, 0.075, ibc_jaula))
    m.append(modelo_movil('ibc_unas', cubo, 0, 0, -10))
    for k, c in enumerate(D['cubos']):
        m.append(modelo_movil(f'ibc_{k}', cubo, 0, 0, -10))
    # el fantasma: dónde cree el equipo que está
    m.append(modelo_movil('fantasma', poligono('f', cuerpo, 0.0, 0.06, (0.1, 0.45, 1.0), alfa=0.55), 0, 0, -5))
    m.append("</world>\n</sdf>\n")
    ruta = os.path.join(SALIDA, nombre)
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(m))
    print(f"{ruta}: {len(G['postes'])} postes por lado, {len(G['bahias'])} bahías por lado, {len(D['marcas'])} marcas, "
          f"{len(rel) // 2} cubos de relleno, {len(D['cubos'])} cubos del turno")
    return ruta


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('datos', nargs='?', default=os.path.join(RAIZ, 'sim', 'sim_datos.json'))
    ap.add_argument('--motor', default='ogre2', choices=['ogre2', 'ogre'],
                    help='ogre2 (por defecto); ogre si la gráfica es vieja o en WSL2 se ve mal')
    ap.add_argument('--lidar', action='store_true', help='con el L2 (gpu_lidar); escribe mundo/pasillo_lidar.sdf')
    ap.add_argument('--cam-linea', default=None, choices=['normal', 'ninguna', 'gastada'],
                    help='(G paso 4) las cámaras de línea; escribe mundo/pasillo_cam_<cinta>.sdf, con sombras')
    ap.add_argument('--lineas', default=None, choices=['franja', 'carril', 'ninguna'],
                    help='franja (por omisión): la de RETHINK y los protectores (H/J) · carril: las cintas de G')
    a = ap.parse_args()
    if a.cam_linea:
        main(a.datos, a.motor, False, f'pasillo_cam_{a.cam_linea}.sdf', cam_linea=True, cinta=a.cam_linea, sombras=True)
        sys.exit()
    main(a.datos, a.motor, a.lidar, 'pasillo_lidar.sdf' if a.lidar else 'pasillo.sdf', lineas=a.lineas)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · franja_mundo.py — los mundos de Gazebo de la franja (encargo H paso 3 / J paso 2, 07-dic-2026).

    python3 sim-gazebo/franja_mundo.py rethink      # mundo/franja_rethink.sdf
    python3 sim-gazebo/franja_mundo.py --todos       # todas las variantes de la prueba

Un tramo de pasillo de RETHINK (6 bahías, postes cada 2.47, 3.00 m entre caras), en el marco de franja.py (centro del
pasillo y = 0, primer poste en x = 0), y el equipo con las DOS cámaras oblicuas de la franja (franja.py paso 1b: C920 en
la columna fija, x −0.45, ±0.68, h 0.40, 46° bajo la horizontal, mirando hacia afuera), con los intrínsecos de la C920
calibrada (`percepcion/calib_c920_640x480.npz`). Las variantes:

  rethink         la franja amarilla MAL PINTADA: bordes irregulares (±5 mm), ancho variable (9–11 cm), tramos gastados
                  del 30–70 %, un tramo de 1 m borrado del todo, manchas de aceite al pie del rack, juntas de losa (una a
                  lo largo cerca del centro y transversales), la rejilla que cruza, el parche verde, IBC de N1 que tapan la
                  franja en dos bahías, postes azules y los protectores naranja.
  sin_franja      lo mismo SIN franja (control: cero franjas)
  sin_prot        lo mismo SIN protectores (control: cero protectores)
  gastada50       toda la franja gastada al 50 % (control: se sigue y no inventa)
  taller_amarilla la cinta amarilla de 5 cm nueva sobre piso de taller (manchas, polvo), cajas naranja de cartón donde van
                  los postes, sin rack
  taller_negra    lo mismo con cinta NEGRA mate, con una junta oscura de 1 cm a 3 cm de la cinta (H paso 4)
  taller_sin      el taller sin cinta: el control de la negra (juntas y manchas, cero cintas)

La verdad de cada variante queda en mundo/franja_<variante>.json (la franja, los tramos borrados, los protectores).
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import generar_mundo as GM                                    # noqa: E402
from generar_mundo import caja, f, pose, material             # noqa: E402

SALIDA = os.path.join(AQUI, 'mundo')
MEDIA, POSTE, PASO, NB = 1.50, 0.12, 2.47, 6
POSTES = [k * PASO for k in range(NB + 1)]
LARGO = POSTES[-1] + POSTE
YF, WF = 1.42, 0.10                         # la franja de RETHINK (SIN MEDIR, franja.py)
W_CINTA = 0.05                              # la cinta del taller (Wadfow, 50 mm)
Z_PINTURA = 0.0017                          # la cara de arriba de la franja en el mundo (caja de 1 mm en z 1.2 mm): el
                                            # detector de la sim proyecta a esta z (a z 0 el borde sale 1.7 mm afuera)
PROT = (0.20, 0.16, 0.45)                   # el protector: a lo largo, de fondo, alto (SUPUESTO)
CAM_X, CAM_Y, CAM_H, CAM_ALFA = -0.45, 0.68, 0.40, 46.0
PISO = (0.52, 0.52, 0.50)
AMARILLO = (0.95, 0.74, 0.04)
NARANJA = (0.90, 0.33, 0.04)
AZUL = (0.08, 0.12, 0.30)
# Gazebo Harmonic 8.15 IGNORA <distortion> con estos intrínsecos (07-dic: con y sin, la imagen es idéntica píxel a
# píxel, camara_franja.py --puntos). El render es un pinhole ideal con fx, fy, cx, cy de la C920; el detector de la
# simulación va con dist = 0 y el de verdad con la distorsión calibrada. FRANJA_DIST=1 lo escribe igual (por si otra
# versión de Gazebo lo aplica)
DISTORSION = os.environ.get('FRANJA_DIST', '0') == '1'
# K paso 1 (07-dic): con FRANJA_DIST=1 el mundo renderiza un pinhole más ancho (distorsion.render_K) y camara_franja.Gz
# lo deforma con cv2.remap a la cámara real. FRANJA_CAM=general usa la calibración de la GENERAL (k3 −0.48)
CAMARA = os.environ.get('FRANJA_CAM', 'c920')
VARIANTES = ('puntos', 'rethink', 'sin_franja', 'sin_prot', 'gastada50', 'taller_amarilla', 'taller_negra', 'taller_sin')


def c920():
    """La calibración de la cámara de la franja: la C920, o la GENERAL con FRANJA_CAM=general."""
    n = 'calib_trasera_640x480.npz' if CAMARA == 'general' else 'calib_c920_640x480.npz'
    d = np.load(os.path.join(RAIZ, 'percepcion', n), allow_pickle=True)
    # FRANJA_DIST_X: el CONTROL positivo del paso 1 (la distorsión calibrada mueve ≤ 3 px; con ×5, ¿la prueba la ve?)
    # FRANJA_DIST_K1: un barril puro (k1, el resto 0), como una gran angular barata: el control positivo que sí deforma la
    # banda del medio, donde cae la franja (la C920 ×5 no: sus términos se cancelan ahí, 07-dic)
    if os.environ.get('FRANJA_DIST_K1'):
        return d['camera_matrix'], np.array([float(os.environ['FRANJA_DIST_K1']), 0, 0, 0, 0])
    return d['camera_matrix'], d['dist_coeffs'].ravel() * float(os.environ.get('FRANJA_DIST_X', '1'))


def k_render():
    """Los intrínsecos y el tamaño del RENDER: la cámara misma sin distorsión, o el pinhole ancho si FRANJA_DIST=1."""
    K, dist = c920()
    if not DISTORSION:
        return K, 640, 480
    import distorsion as DS
    return DS.render_K(K, dist, 640, 480)


def disco(nombre, r, x, y, color, z=0.0006, alto=0.0004):
    return (f"<visual name='{nombre}'>{pose(x, y, z)}<geometry><cylinder><radius>{f(r)}</radius><length>{f(alto)}"
            f"</length></cylinder></geometry>{material(*color)}</visual>")


def franja_pintada(rng, lado, y0, w, gastar, borrados, color, nombre='fr', irregular=True, x0=-1.0, x1=LARGO + 1.0):
    """La franja en tiras de 5 cm a lo largo. Cada tira con su borde interior corrido ±5 mm y su ancho ±1 cm (si
    irregular). gastar(x) → fracción gastada en esa x (0–1): la tira se parte en 5 sub-tiras y cada una falta con esa
    probabilidad, y el color se lava hacia el piso. borrados: [(a, b)] donde no hay nada. Devuelve visuales y la verdad:
    las tiras que quedaron, [(xa, xb, y_in, y_out)] en |y| creciente hacia afuera."""
    s = 1 if lado == 'L' else -1
    vis, verdad = [], []
    x = x0
    k = 0
    while x < x1 - 1e-9:
        L = min(0.05, x1 - x)
        xm = x + L / 2
        if not any(a <= xm <= b for a, b in borrados):
            yi = y0 + (rng.uniform(-0.005, 0.005) if irregular else 0.0)
            ww = w + (rng.uniform(-0.01, 0.01) if irregular else 0.0)
            g = gastar(xm)
            col = tuple(c * (1 - 0.6 * g) + p * 0.6 * g for c, p in zip(color, PISO))
            for j in range(5):
                if g > 0 and rng.random() < g:
                    continue
                xa = x + j * L / 5
                vis.append(caja(f'{nombre}{lado}{k}_{j}', L / 5 + 0.0005, ww, 0.001, xa + L / 10, s * (yi + ww / 2),
                                0.0012, col))
                verdad.append((xa, xa + L / 5, yi, yi + ww))
        x += L
        k += 1
    return vis, verdad


def main(variante='rethink', semilla=7, cams=None):
    """cams: {'izq'|'der': dict(x, y, h, alfa_grados)} — el montaje VERDADERO de cada cámara (11-dic). Sin cams, el nominal
    (CAM_X, ±CAM_Y, CAM_H, CAM_ALFA). Con cams el mundo se escribe aparte (franja_<variante>_mont.sdf), para no pisar el
    versionado."""
    assert variante in VARIANTES, variante
    mont = {nom: (CAM_X, CAM_Y, CAM_H, CAM_ALFA) for nom in ('izq', 'der')}
    if cams:
        mont = {nom: (c['x'], abs(c['y']), c['h'], c.get('alfa_grados', c.get('alfa'))) for nom, c in cams.items()}
    rng = np.random.default_rng(semilla)
    taller = variante.startswith('taller')
    m = [GM.ENCABEZADO.replace('<world name="pasillo">', '<world name="franja">').replace('{motor}', 'ogre2').replace('{cam}', f"{f(-3)} 0 4 0 0.6 0")
         .replace('<ambient>0.55 0.55 0.55 1</ambient>', '<ambient>0.45 0.45 0.45 1</ambient>')
         # (18-dic) la ventana (lanzar.sh --linea) muestra las dos cámaras de la franja, no las de ArUco del pasillo
         .replace('/tata/cam_lateral', '/tata/cam_franja_izq').replace('/tata/cam_trasera', '/tata/cam_franja_der')
         .replace('<title>lateral</title>', '<title>franja izq.</title>').replace('<title>trasera diag.</title>', '<title>franja der.</title>')]
    verdad = dict(variante=variante, generado='sim-gazebo/franja_mundo.py (07-dic-2026)', lineas={}, borrados={},
                  protectores=[], tapados={}, cam=dict(x=CAM_X, y=CAM_Y, h=CAM_H, alfa=CAM_ALFA),
                  **({'cams': {k: dict(x=v[0], y=v[1], h=v[2], alfa=v[3]) for k, v in mont.items()}} if cams else {}))
    piso = [caja('piso', LARGO + 8, 8, 0.02, LARGO / 2, 0, -0.01, PISO)]
    # ── la suciedad del piso: juntas, manchas, la rejilla, el parche verde ──
    sucio = []
    junta = (0.20, 0.20, 0.19)
    sucio.append(caja('junta_largo', LARGO + 4, 0.010, 0.0006, LARGO / 2, 0.12, 0.0003, junta))
    for k, xj in enumerate(np.arange(1.3, LARGO, 4.1)):
        sucio.append(caja(f'junta_t{k}', 0.010, 6.0, 0.0006, xj, 0, 0.0003, junta))
    # una junta a lo largo cerca de la franja (taller: a 3 cm de la cinta, el caso difícil de la negra)
    y_cerca = (YF - 0.03 - 0.005) if taller else (YF - 0.06)
    sucio.append(caja('junta_cerca', LARGO + 4, 0.010, 0.0006, LARGO / 2, y_cerca, 0.0003, junta))
    # manchas de aceite al pie del rack (de los dos lados) y algunas en el medio: discos de 5–15 cm de radio
    for k in range(34):
        lado = 1 if k % 2 else -1
        x = rng.uniform(0, LARGO)
        y = lado * (rng.uniform(1.15, 1.40) if k < 26 else rng.uniform(0.0, 1.0))
        r = rng.uniform(0.05, 0.15)
        osc = rng.uniform(0.12, 0.30)
        sucio.append(disco(f'mancha{k}', r, x, y, (osc, osc, osc * 0.95), z=0.0008 + 0.0001 * k))
    # la rejilla que cruza (taller: no) y el parche verde
    if not taller:
        x_rej = POSTES[3] + 1.0
        sucio.append(caja('rejilla_marco', 0.30, 6.0, 0.002, x_rej, 0, 0.001, (0.18, 0.18, 0.18)))
        for k in range(14):
            sucio.append(caja(f'rejilla_{k}', 0.30, 0.012, 0.003, x_rej, -1.6 + 0.24 * k, 0.0025, (0.45, 0.45, 0.45)))
        verdad['rejilla'] = [x_rej - 0.15, x_rej + 0.15]
        sucio.append(caja('verde', 1.0, 0.9, 0.0008, POSTES[1] + 1.2, 0.55, 0.0004, (0.25, 0.62, 0.30)))
    else:
        for k in range(40):                                  # polvo: manchas chicas claras y oscuras
            o = rng.uniform(0.35, 0.70)
            sucio.append(disco(f'polvo{k}', rng.uniform(0.01, 0.04), rng.uniform(0, LARGO),
                               rng.uniform(-1.5, 1.5), (o, o, o), z=0.0010 + 0.0001 * k))
    m.append(f"<model name='nave'><static>true</static><link name='l'>{''.join(piso + sucio)}</link></model>")

    # ── 'puntos': el control del INSTRUMENTO. Cuadraditos rojos de 2 cm en puntos conocidos del piso, en el marco del
    # equipo puesto en (2.0, 0.349, 0): ¿caen donde dice la proyección de franja.py (intrínsecos + distorsión)?
    if variante == 'puntos':
        pts = []
        for xx in np.linspace(-0.85, -0.05, 5):
            for yy in np.linspace(0.80, 1.15, 5):            # (más afuera de 1.2 lo tapa el IBC de la bahía)
                pts.append((xx, yy))
        vis_p = [caja(f'pt{k}', 0.02, 0.02, 0.001, 2.0 + a, 0.349 + b, 0.0015, (0.9, 0.05, 0.05)) for k, (a, b) in enumerate(pts)]
        verdad['puntos'] = pts
        m.append(f"<model name='puntos'><static>true</static><link name='l'>{''.join(vis_p)}</link></model>")
    # ── la franja (o la cinta) ──
    lin = []
    if variante not in ('sin_franja', 'taller_sin', 'puntos'):
        for lado in 'LR':
            if taller:
                col = (0.06, 0.06, 0.06) if variante == 'taller_negra' else (1.0, 0.80, 0.02)
                v, t = franja_pintada(rng, lado, YF, W_CINTA, lambda x: 0.0, [], col, 'cinta', irregular=False,
                                      x0=-1.30, x1=LARGO + 0.5)   # El Aula: 1.30 m de cinta antes de la primera caja
                borr = []
            else:
                borr = [(POSTES[4] + 0.6, POSTES[4] + 1.6)] if lado == 'L' else []       # 1 m borrado, lado L
                if variante == 'gastada50':
                    gastar = (lambda x: 0.5)
                else:
                    tramos = [(rng.uniform(0, LARGO - 1.5), rng.uniform(0.6, 1.5), rng.uniform(0.3, 0.7))
                              for _ in range(4)]

                    def gastar(x, tramos=tramos):
                        for a, L, g in tramos:
                            if a <= x <= a + L:
                                return g
                        return 0.0
                v, t = franja_pintada(rng, lado, YF, WF, gastar, borr, AMARILLO)
            lin += v
            verdad['lineas'][lado] = dict(y_in=YF, ancho=W_CINTA if taller else WF, tiras=t)
            verdad['borrados'][lado] = borr
        m.append(f"<model name='franja'><static>true</static><link name='l'>{''.join(lin)}</link></model>")

    # ── el rack (RETHINK): postes azules, protectores naranja, IBC de N1 (dos tapan la franja) ──
    rack = []
    for s, lado in ((1, 'L'), (-1, 'R')):
        for k, xp in enumerate(POSTES):
            xc = xp + POSTE / 2
            if not taller:
                # el poste DETRÁS del protector (el protector abraza su pie desde el pasillo). 07-dic: estaba delante,
                # sobre la franja, y partía el naranja en dos tiras (camara_franja --prueba: protectores a ±15 cm)
                y_poste = YF + WF + 0.03 + 0.04
                rack.append(caja(f'poste{lado}{k}', POSTE, 0.08, 3.0, xc, s * (y_poste + 0.04), 1.5, AZUL))
            if variante != 'sin_prot':
                yprot = YF + WF + 0.03                                # la cara del protector
                if taller:                                            # caja de cartón naranja, 30 × 30 × 40
                    rack.append(caja(f'prot{lado}{k}', 0.30, 0.30, 0.40, xc, s * (yprot + 0.15), 0.20, (0.88, 0.42, 0.10)))
                    verdad['protectores'].append(dict(lado=lado, x=xc, y=yprot, lx=0.30))
                else:
                    rack.append(caja(f'prot{lado}{k}', PROT[0], PROT[1], PROT[2], xc, s * (yprot + PROT[1] / 2),
                                     PROT[2] / 2, NARANJA))
                    verdad['protectores'].append(dict(lado=lado, x=xc, y=yprot, lx=PROT[0]))
        if taller:
            continue
        g = (2.35 - 2.0) / 3
        for n in range(NB):
            x0 = POSTES[n] + POSTE
            for pos, xm in (('a', x0 + g + 0.5), ('b', x0 + 2 * g + 1.5)):
                if (n * 3 + (pos == 'b') + (s > 0) * 2) % 4 == 0:
                    continue
                sale = 0.0
                if (lado, n, pos) in (('L', 1, 'b'), ('R', 3, 'a')):         # dos IBC que sobresalen y tapan la franja
                    sale = 0.14
                    verdad['tapados'].setdefault(lado, []).append([xm - 0.5, xm + 0.5])
                yi = MEDIA + 0.06 - sale                                     # la cara del IBC
                rack.append(caja(f'ibc{lado}{n}{pos}', 1.0, 1.2, 1.0, xm, s * (yi + 0.6), 0.15 + 0.5, (0.85, 0.87, 0.9)))
                rack.append(caja(f'base{lado}{n}{pos}', 1.0, 1.2, 0.15, xm, s * (yi + 0.6), 0.075, (0.55, 0.57, 0.6)))
    m.append(f"<model name='rack'><static>true</static><link name='l'>{''.join(rack)}</link></model>")

    # ── el equipo: un cuerpo simple (para que se vea) y las dos cámaras oblicuas, con su luz ──
    K, wr, hr = k_render()
    fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    sens = []
    # (K paso 1/§6, 07-dic: Gazebo pone el centro del píxel i en i + 0.5; OpenCV en i. La K es de OpenCV, así que a
    # Gazebo va cx + 0.5, cy + 0.5: sin eso la imagen salía corrida medio píxel arriba y a la izquierda)
    # (Gazebo ignora <distortion>: ya no se escribe. Con FRANJA_DIST=1 se renderiza más ancho y se deforma después)
    dist_xml = ''
    import turno_carril as TC  # noqa: F401  (el contorno lo toma de sim_datos)
    with open(os.path.join(RAIZ, 'sim', 'sim_datos.json'), encoding='utf-8') as fh:
        D = json.load(fh)
    cuerpo = GM.simplificar(D['equipo']['piezas']['vacio'][0])
    vis = [GM.poligono('base', cuerpo, 0.0, GM.H_BASE, (0.95, 0.72, 0.05))]
    for nom, sy in (('izq', 1), ('der', -1)):
        cx_, cy_, ch_, ca_ = mont[nom]
        yc = sy * cy_
        vis.append(caja(f'soporte_{nom}', 0.06, 0.06, 0.06, cx_, yc - sy * 0.035, ch_, (0.1, 0.1, 0.1)))
        sens.append(f"""<sensor name='cam_franja_{nom}' type='camera'>{pose(cx_, yc, ch_, 0, math.radians(ca_), sy * math.pi / 2)}
      <topic>/tata/cam_franja_{nom}</topic><update_rate>10</update_rate><always_on>true</always_on>
      <camera><horizontal_fov>{f(2 * math.atan(wr / 2 / fx))}</horizontal_fov><image><width>{wr}</width><height>{hr}</height><format>R8G8B8</format></image>
      <clip><near>0.02</near><far>8</far></clip>
      <lens><intrinsics><fx>{f(fx)}</fx><fy>{f(fy)}</fy><cx>{f(cx + 0.5)}</cx><cy>{f(cy + 0.5)}</cy><s>0</s></intrinsics></lens>
      {dist_xml}
      </camera></sensor>""")
    m.append(GM.modelo_movil('edr', ''.join(vis) + ''.join(sens), 2.0, 0.349, 0, 0.0))
    # (sin focos puntuales: en ogre2 headless dibujan mosaicos de 40 px (la iluminación por tiles). Quedan el sol y el
    # relleno direccionales del encabezado de generar_mundo)
    m.append("</world>\n</sdf>\n")
    suf = '_mont' if cams else ''
    ruta = os.path.join(SALIDA, f'franja_{variante}{suf}.sdf')
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(m))
    with open(os.path.join(SALIDA, f'franja_{variante}{suf}.json'), 'w', encoding='utf-8') as fh:
        json.dump(verdad, fh)
    return ruta


if __name__ == '__main__':
    if '--todos' in sys.argv:
        for v in VARIANTES:
            print(main(v))
    elif len(sys.argv) > 1:
        print(main(sys.argv[1]))
    else:
        print(__doc__)

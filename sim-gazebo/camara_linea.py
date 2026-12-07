#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · camara_linea.py — la cámara de línea renderizada en Gazebo y su detector OpenCV (07-dic-2026, G paso 4,
Claude local de superspeed).

    python3 sim-gazebo/camara_linea.py --prueba            # los tres mundos (normal, sin cinta, gastada): ruido y controles
    python3 sim-gazebo/camara_linea.py --captura           # guarda captura_cam_linea.png (una pose sobre la cinta, con un corte)

LA CÁMARA. Dos, en la columna fija (turno_carril.CAMARA_X −0.45, ±CAMARA_YP 0.68), a 18 cm del piso, mirando abajo,
640×480, HFOV 70° (SUPUESTO): ve 24.5 cm a lo largo del equipo × 18.4 cm de lado. El ancho de la imagen va a lo largo
del equipo. **Luz propia: un spot pegado a cada cámara** (2 cm más arriba, cono 60°/90°, alcance 1 m). El sol del mundo
hace sombra (el chasis y las ruedas caen sobre el piso), para el control de sombras.

EL DETECTOR. HSV: amarillo de la cinta (H 12–38, S ≥ 90, V ≥ 50). Cada columna (un corte transversal a lo largo del
equipo) con ≥ 25 px de amarillo da un centro; los centros se llevan al piso con la geometría de la cámara (pinhole,
fx = fy = 320 / tan 35°) y se ajusta una recta por mínimos cuadrados con un recorte de los peores. Se acepta como cinta
si el ancho medido es de 3.5 a 6.5 cm y hay ≥ 4 cm de cinta vista. Da:
  · el DESVÍO: dónde cruza la cinta la vertical de la cámara (y en el marco del equipo, como el sensor geométrico);
  · el RUMBO de la cinta respecto del equipo;
  · los BORDES de corte: donde el perfil de presencia a lo largo pasa de cinta a piso y queda así ≥ 5 cm (un hueco de
    la cinta gastada, de 1–3 cm, no cuenta).
Todo se compara con la verdad de Gazebo (la pose que se le puso al equipo y la cinta de mundo/linea.json).
"""
import json
import math
import os
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import generar_mundo as GM                                    # noqa: E402
import turno_carril as TC                                     # noqa: E402

W, H = GM.W_IMG, GM.H_IMG
FX = (W / 2) / math.tan(GM.HFOV_LINEA / 2)
Z_CINTA = 0.005                     # la cara de arriba de la cinta (caja de 1 mm centrada en 4.5 mm)
CAMS = {'izq': (TC.CAMARA_X, TC.CAMARA_YP), 'der': (TC.CAMARA_X, -TC.CAMARA_YP)}
MIN_PX_COL, ANCHO_OK, MIN_LARGO, CORTE_MIN = 25, (0.035, 0.065), 0.04, 0.05
with open(os.path.join(AQUI, 'mundo', 'linea.json'), encoding='utf-8') as fh:
    LN = json.load(fh)


def _rot(r, p, y):
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    return Rz @ Ry @ Rx


R_CAM = _rot(0.0, math.pi / 2, math.pi / 2)       # la pose del sensor en generar_mundo (marco del equipo)


def al_piso(u, v, cam):
    """Píxeles → punto del plano de la cinta, en el marco del EQUIPO. Óptica de Gazebo: mira a +x, u crece hacia −y,
    v hacia −z."""
    xc, yc = CAMS[cam]
    d = np.stack([np.ones_like(u, float), -(u - W / 2) / FX, -(v - H / 2) / FX])
    d = R_CAM @ d
    t = (Z_CINTA - GM.H_CAM_LINEA) / d[2]
    return xc + t * d[0], yc + t * d[1]


def detectar(rgb, cam):
    """None si no hay cinta; si no, dict(y=desvío en x_c, th=rumbo de la cinta respecto del equipo, ancho, largo,
    bordes=[(x en el marco del equipo, 'cinta→piso' si x creciente pasa de cinta a piso, si no 'piso→cinta')])."""
    import cv2
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    m = cv2.inRange(hsv, (12, 90, 50), (38, 255, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n_col = (m > 0).sum(axis=0)
    cols = np.where(n_col >= MIN_PX_COL)[0]
    if len(cols) < 10:
        return None
    vv = np.arange(H)[:, None]
    mc = (m[:, cols] > 0)
    v_med = (vv * mc).sum(axis=0) / mc.sum(axis=0)
    v_ar = np.array([np.where(mc[:, k])[0].min() for k in range(len(cols))])
    v_ab = np.array([np.where(mc[:, k])[0].max() for k in range(len(cols))])
    x, y = al_piso(cols.astype(float), v_med, cam)
    _, y_ar = al_piso(cols.astype(float), v_ar - 0.5, cam)
    _, y_ab = al_piso(cols.astype(float), v_ab + 0.5, cam)
    ancho = float(np.median(np.abs(y_ar - y_ab)))
    largo = float(x.max() - x.min())
    if not (ANCHO_OK[0] <= ancho <= ANCHO_OK[1]) or largo < MIN_LARGO:
        return None
    A = np.c_[np.ones_like(x), x - CAMS[cam][0]]
    sel = np.ones(len(x), bool)
    for _ in range(3):
        c, *_ = np.linalg.lstsq(A[sel], y[sel], rcond=None)
        r = np.abs(A @ c - y)
        sel = r <= max(0.002, np.percentile(r, 90))
    # perfil de presencia a lo largo: columnas con cinta, en x del equipo (el ancho de la imagen va a lo largo)
    xs_col, _ = al_piso(np.arange(W, dtype=float), np.full(W, H / 2), cam)
    hay = n_col >= MIN_PX_COL
    paso = abs(xs_col[1] - xs_col[0])
    k_min = int(round(CORTE_MIN / paso))
    # tramos de presencia; un hueco de piso de < 5 cm entre dos tramos de cinta es desgaste, no corte: se rellena.
    # Un borde es un cambio cinta ↔ piso cuyo tramo de PISO mide ≥ 5 cm entero en la imagen (un tramo de piso que toca
    # el costado de la imagen y mide menos no se sabe qué es: no se informa).
    tr, i = [], 0
    while i < W:
        j = i
        while j < W and hay[j] == hay[i]:
            j += 1
        tr.append([bool(hay[i]), i, j])
        i = j
    k, rellenos = 1, 0
    while k < len(tr) - 1:
        if not tr[k][0] and tr[k - 1][0] and tr[k + 1][0] and tr[k][2] - tr[k][1] < k_min:
            tr[k - 1][2] = tr[k + 1][2]
            del tr[k:k + 2]
            rellenos += 1
        else:
            k += 1
    bordes = []
    for a, b in zip(tr[:-1], tr[1:]):
        piso = b if a[0] else a
        if piso[2] - piso[1] >= k_min:
            u = b[1]
            bordes.append((float((xs_col[u - 1] + xs_col[u]) / 2), 'cinta→piso' if a[0] else 'piso→cinta'))
    return dict(y=float(c[0]), th=float(math.atan(c[1])), ancho=ancho, largo=largo, bordes=bordes,
                rellenos=rellenos)


# ── la verdad ───────────────────────────────────────────────────────────────────────────────────────────────────
def verdad(q, cam):
    """Lo que tendría que ver la cámara `cam` con el equipo en q: la línea más cercana a su vertical (o None), el
    desvío en x_c y el rumbo en el marco del equipo, y los bordes de corte a la vista (x del marco del equipo)."""
    xc, yc = CAMS[cam]
    c, s = math.cos(q[2]), math.sin(q[2])
    px, py = q[0] + xc * c - yc * s, q[1] + xc * s + yc * c
    mejor = None
    for l, d in LN['lineas'].items():
        if abs(py - d['y']) < 0.09 and (mejor is None or abs(py - d['y']) < abs(py - mejor[1]['y'])):
            mejor = (l, d)
    if mejor is None:
        return None
    l, d = mejor
    # la recta y = d['y'] en el marco del equipo: punto donde cruza x = x_c, y su rumbo
    # equipo→mundo: X = q + R (x, y). Punto (x_c, y_e) con mundo Y = d['y']: q1 + x_c s + y_e c = Y
    y_e = (d['y'] - q[1] - xc * s) / c
    th_l = -q[2] if c > 0 else math.pi - q[2]
    th_l = math.atan(math.tan(th_l))
    x_a, x_b = LN['x_desde'], LN['x_hasta']
    bordes = []
    for a, b in d['cortes']:
        for xb, es_ini in ((a, True), (b, False)):
            if not (x_a < xb < x_b):
                continue
            # x del marco del equipo del punto del mundo (xb, Y)
            dxw, dyw = xb - q[0], d['y'] - q[1]
            xe = dxw * c + dyw * s
            bordes.append((xe, es_ini))
    # además la cinta termina en x_desde / x_hasta (no son cortes del mapa); no se esperan en las poses de la prueba
    en_corte = any(a <= px <= b for a, b in d['cortes'])
    return dict(linea=l, y=y_e, th=th_l, bordes=bordes, en_corte=en_corte)


def poses_prueba(rng, n=60):
    """n poses con alguna de las dos cámaras sobre una línea (desvío ±6 cm, rumbo 0 o 180 ± 5°), x al azar en el
    pasillo; un tercio puestas de modo que un borde de corte caiga en la vista."""
    out = []
    lineas = list(LN['lineas'].items())
    k = 0
    while len(out) < n:
        k += 1
        if k > 100 * n:
            raise RuntimeError('poses_prueba: no salen poses válidas')
        l, d = lineas[k % 2]
        th0 = (0.0, math.pi)[(k // 2) % 2]
        # la cámara del lado del centro (layout C): la que queda hacia el eje del pasillo leyendo esta línea
        cam = 'der' if (d['y'] < 0) == (th0 == 0.0) else 'izq'
        th = th0 + math.radians(rng.uniform(-5, 5))
        if k % 3 == 0:
            a, b = d['cortes'][rng.integers(len(d['cortes']))]
            px = (a if rng.random() < 0.5 else b) + rng.uniform(-0.07, 0.07)
        else:
            px = rng.uniform(1.0, 38.0)
        py = d['y'] + rng.uniform(-0.06, 0.06)
        xc, yc = CAMS[cam]
        c, s = math.cos(th), math.sin(th)
        q = (px - (xc * c - yc * s), py - (xc * s + yc * c), th)
        pis = [(q[0] + a * c - b * s, q[1] + a * s + b * c) for a, b in CAMS.values()]
        if max(abs(p[1]) for p in pis) > 1.40:   # las dos cámaras miran al piso del pasillo, no adentro del rack
            continue
        out.append((q, cam))
    return out


# ── Gazebo ─────────────────────────────────────────────────────────────────────────────────────────────────────
class Camaras:
    def __init__(self, cinta):
        import correr as C
        import nucleo as N
        from gz.msgs10.image_pb2 import Image
        ruta = GM.main(nombre=f'pasillo_cam_{cinta}.sdf', cam_linea=True, cinta=cinta, sombras=True)
        C.MUNDO = ruta
        self.D = N.cargar()
        self.gz = C.Gazebo(self.D, lanzar=True, headless=True)
        self.ult = {}
        for cam in CAMS:
            def f(msg, cam=cam):
                a = np.frombuffer(msg.data, dtype=np.uint8)
                if a.size == msg.height * msg.width * 3:
                    self.ult[cam] = (time.time(), a.reshape(msg.height, msg.width, 3).copy())
            self.gz.node.subscribe(Image, f'/tata/cam_linea_{cam}', f)

    def tomar(self, q):
        self.gz.escena(q, 0.0, dict(h=0.05, ext=0.0, ibc='nada', inc=0.0), 0.0, None, [])
        t0 = time.time() + 0.5
        while time.time() - t0 < 5.0 and min(self.ult.get(c, (0,))[0] for c in CAMS) < t0:
            time.sleep(0.05)
        if min(self.ult.get(c, (0,))[0] for c in CAMS) < t0:
            return None
        return {c: self.ult[c][1] for c in CAMS}

    def cerrar(self):
        self.gz.cerrar()
        time.sleep(2.0)


def corrida(cinta, casos):
    gz = Camaras(cinta)
    filas = []
    try:
        for q, cam in casos:
            imgs = gz.tomar(q)
            if imgs is None:
                print('  (no llegan las imágenes)')
                continue
            for c in CAMS:
                det = detectar(imgs[c], c)
                ver = verdad(q, c)
                filas.append(dict(q=q, cam=c, pedida=(c == cam), det=det, ver=ver))
    finally:
        gz.cerrar()
    return filas


def _bordes_a_la_vista(ver, margen=CORTE_MIN):
    """Los bordes de la verdad que caen dentro de la vista, a ≥ CORTE_MIN del costado de la imagen (más cerca, el
    detector no sabe si el piso que ve es un corte o desgaste, y no lo informa)."""
    xc = TC.CAMARA_X
    xs, _ = al_piso(np.array([0.0, W - 1.0]), np.array([H / 2, H / 2]), 'izq')
    medio = (xs.max() - xs.min()) / 2
    return [b for b in ver['bordes'] if abs(b[0] - xc) < medio - margen]


def resumir(cinta, filas):
    sobre = [f for f in filas if f['ver'] is not None and not f['ver']['en_corte']]
    fuera = [f for f in filas if f['ver'] is None]
    det_sobre = [f for f in sobre if f['det'] is not None]
    falsas = [f for f in fuera if f['det'] is not None]
    out = dict(cinta=cinta, n_sobre=len(sobre), n_det=len(det_sobre), n_fuera=len(fuera), n_falsas=len(falsas))
    if det_sobre:
        ey = np.array([f['det']['y'] - f['ver']['y'] for f in det_sobre])
        eth = np.array([math.degrees(f['det']['th'] - f['ver']['th']) for f in det_sobre])
        out.update(ey_sesgo=ey.mean(), ey_sig=ey.std(), ey_max=np.abs(ey).max(), eth_sesgo=eth.mean(),
                   eth_sig=eth.std(), eth_max=np.abs(eth).max(),
                   ancho=np.median([f['det']['ancho'] for f in det_sobre]))
    # bordes: cada borde de verdad a la vista (en una cámara que ve la línea) contra el detectado más cercano
    eb, faltan, inventados, n_b = [], 0, 0, 0
    for f in filas:
        if f['ver'] is None:
            continue
        vis = _bordes_a_la_vista(f['ver'])
        dets = f['det']['bordes'] if f['det'] else []
        usados = set()
        for xb, _ in vis:
            n_b += 1
            if not dets:
                faltan += 1
                continue
            k = int(np.argmin([abs(d[0] - xb) for d in dets]))
            if abs(dets[k][0] - xb) < 0.03:
                eb.append(dets[k][0] - xb)
                usados.add(k)
            else:
                faltan += 1
        # un borde detectado fuera de la ventana de puntaje (cerca del costado) que calza con uno real no es inventado
        todos = [b[0] for b in f['ver']['bordes']]
        inventados += len([k for k in range(len(dets)) if k not in usados
                           and min([abs(dets[k][0] - t) for t in todos] or [1.0]) > 0.005])
    out['rellenos'] = sum(f['det']['rellenos'] for f in filas if f['det'])
    out.update(n_bordes=n_b, bordes_ok=len(eb), bordes_faltan=faltan, bordes_inventados=inventados)
    if eb:
        eb = np.array(eb)
        out.update(eb_sesgo=eb.mean(), eb_sig=eb.std(), eb_max=np.abs(eb).max())
    return out


def imprimir(r):
    print(f"  cinta {r['cinta']:8s}: sobre la cinta {r['n_det']}/{r['n_sobre']} detectadas · sin línea a la vista "
          f"{r['n_falsas']} falsas de {r['n_fuera']} · huecos de desgaste rellenados {r['rellenos']}", flush=True)
    if 'ey_sig' in r:
        print(f"     desvío: sesgo {1000 * r['ey_sesgo']:+.2f} mm, σ {1000 * r['ey_sig']:.2f} mm, máx {1000 * r['ey_max']:.2f} mm"
              f" · rumbo: sesgo {r['eth_sesgo']:+.3f}°, σ {r['eth_sig']:.3f}°, máx {r['eth_max']:.3f}° · ancho "
              f"{100 * r['ancho']:.2f} cm")
    print(f"     bordes de corte a la vista {r['n_bordes']}: {r['bordes_ok']} bien, {r['bordes_faltan']} sin ver, "
          f"{r['bordes_inventados']} inventados"
          + (f" · error sesgo {1000 * r['eb_sesgo']:+.1f} mm, σ {1000 * r['eb_sig']:.1f} mm, máx {1000 * r['eb_max']:.1f} mm"
             if 'eb_sig' in r else ''), flush=True)


def prueba(n=60, semilla=0):
    casos = poses_prueba(np.random.default_rng(semilla), n)
    res = {}
    for cinta in ('normal', 'ninguna', 'gastada'):
        print(f"── mundo con cinta {cinta} ({len(casos)} poses, las dos cámaras en cada una)", flush=True)
        res[cinta] = resumir(cinta, corrida(cinta, casos))
        imprimir(res[cinta])
    return res


def captura():
    import cv2
    d = LN['lineas']['L']
    a, b = d['cortes'][5]
    xc, yc = CAMS['izq']
    q = (b + 0.04 - xc, d['y'] + 0.02 - yc, math.radians(2.0))
    gz = Camaras('normal')
    try:
        imgs = gz.tomar(q)
    finally:
        gz.cerrar()
    det = detectar(imgs['izq'], 'izq')
    print('detección:', det)
    print('verdad   :', {k: v for k, v in verdad(q, 'izq').items() if k != 'bordes'},
          [bb for bb in _bordes_a_la_vista(verdad(q, 'izq'))])
    ruta = os.path.join(AQUI, 'captura_cam_linea.png')
    cv2.imwrite(ruta, cv2.cvtColor(np.hstack([imgs['izq'], imgs['der']]), cv2.COLOR_RGB2BGR))
    print('→', ruta)


if __name__ == '__main__':
    if '--captura' in sys.argv:
        captura()
    elif '--prueba' in sys.argv:
        prueba()
    else:
        print(__doc__)

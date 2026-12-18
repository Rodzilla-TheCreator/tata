#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · camara_franja.py — la cámara oblicua de la franja, renderizada en Gazebo, y sus detectores (encargo H pasos 3–5,
J paso 2; 07-dic-2026).

    python3 sim-gazebo/camara_franja.py --puntos           # control del INSTRUMENTO: ¿Gazebo proyecta como franja.py?
    python3 sim-gazebo/camara_franja.py --prueba           # las variantes de franja_mundo.py: errores y controles
    python3 sim-gazebo/camara_franja.py --captura rethink  # guarda captura_franja_<variante>.png
    python3 sim-gazebo/camara_franja.py --vivo --calib percepcion/calib_c920_640x480.npz --cinta amarilla [--cam 0]
    python3 sim-gazebo/camara_franja.py --video <archivo|carpeta> --cinta amarilla|negra   # lo mismo sobre un video
    python3 sim-gazebo/camara_franja.py --grabar-video rethink <carpeta>   # cuadros de Gazebo para probar --video
  En la i3 (Windows): `py sim-gazebo\\camara_franja.py --vivo --foco 30 --h 0.40 --alfa 46` (DirectShow, MJPG, autofoco
  apagado). La altura y el ángulo son los del montaje: si cambian, cambian el borde y el ancho (el ancho medido contra
  el de la cinta es la primera comprobación). Escribe un CSV (tiempo, borde, desvío, rumbo, ancho, protectores).

LA CÁMARA (franja.py paso 1b): C920 en la columna fija (x −0.45, ±0.68), h 0.40, 46° bajo la horizontal, mirando hacia
afuera. La imagen va a lo largo del equipo (la cámara izquierda: +x a la derecha de la imagen).

LOS DETECTORES. Todo se lleva al PISO con la calibración (intrínsecos + distorsión) y el montaje (h, α): un píxel →
cv2.undistortPoints → rayo → plano z = 0, en el marco del equipo. Así el ancho y la rectitud se miden en cm, no en px.
  · amarilla (la franja pintada o la cinta): HSV H 18–40, S ≥ 70, V ≥ 60, y un cierre de 25 px a lo largo (el desgaste). En cada columna, los tramos de amarillo; su
    borde interior (el del lado del pasillo) y el exterior, al piso. Se ajusta una recta robusta al borde interior y otra
    al exterior. Se acepta si el ancho mediano es el esperado ±35 %, la recta es recta (residuo p90 < 1 cm) y se ven
    ≥ 20 cm a lo largo. Da el borde interior en la x de la cámara (desvío), el rumbo y el ancho.
  · negra (la cinta del taller): oscuro sobre claro. Umbral adaptativo (cv2.adaptiveThreshold, bloque 51, C 12) sobre el
    gris. Los tramos oscuros de cada columna, al piso, se quedan solo si miden 4.0–6.5 cm de ancho (una junta de 1 cm no
    pasa; una mancha de 20 cm tampoco) y, al final, solo la recta con más apoyo y continua (≥ 60 % de las columnas).
  · protectores (naranja): HSV H 3–21, S ≥ 120. Cada mancha grande: su pie (el píxel más bajo de cada columna), al piso;
    la x del medio del pie es la del protector. Se acepta si el pie mide 10–40 cm a lo largo.
"""
import json
import math
import os
import subprocess
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import franja_mundo as FM                                      # noqa: E402

W, H = 640, 480
EQ0 = (2.0, 0.349, 0.0)          # donde franja_mundo deja el equipo


# ── la geometría: montaje y del píxel al piso ───────────────────────────────────────────────────────────────
def montaje(lado, h=FM.CAM_H, alfa=FM.CAM_ALFA, xc=FM.CAM_X, yc=FM.CAM_Y):
    """(R, C): R lleva del marco del equipo al de la cámara (x imagen, y imagen abajo, z óptico). lado 'izq' mira a +y,
    'der' a −y. Igual que Gazebo: la óptica mira por +x del sensor y la imagen crece hacia −y del sensor."""
    sy = 1 if lado == 'izq' else -1
    a = math.radians(alfa)
    z = np.array([0.0, sy * math.cos(a), -math.sin(a)])
    x = np.array([float(sy), 0.0, 0.0])
    y = np.cross(z, x)
    return np.vstack([x, y, z]), np.array([xc, sy * yc, h])


def al_piso(u, v, K, dist, R, C, z=0.0):
    """Píxeles (con distorsión) → puntos (x, y) del plano z, en el marco del equipo. NaN si el rayo no baja."""
    import cv2
    pts = np.stack([np.asarray(u, float), np.asarray(v, float)], -1).reshape(-1, 1, 2)
    n = cv2.undistortPoints(pts, K, dist).reshape(-1, 2)
    d = (R.T @ np.c_[n, np.ones(len(n))].T).T
    with np.errstate(divide='ignore', invalid='ignore'):
        t = (z - C[2]) / d[:, 2]
    t[t <= 0] = np.nan
    return C[0] + t * d[:, 0], C[1] + t * d[:, 1]


def r_doblez(dist):
    """El radio normalizado donde el polinomio radial deja de crecer (la GENERAL, k3 −0.48: r 0.83). Más afuera, un punto
    fuera del campo vuelve a caer ADENTRO de la imagen (K paso 1: un cuadradito «a 64 px»). inf si no se dobla."""
    d = np.asarray(dist, float).ravel()
    if not d.any():
        return np.inf
    k1, k2, k3 = d[0], d[1], (d[4] if len(d) > 4 else 0.0)
    r = np.linspace(0, 3, 30001)
    rd = r * (1 + k1 * r ** 2 + k2 * r ** 4 + k3 * r ** 6)
    i = np.flatnonzero(np.diff(rd) <= 0)
    return float(r[i[0]]) if len(i) else np.inf


def al_pixel(P, K, dist, R, C):
    """Del piso (marco del equipo) al píxel. NaN si el punto queda detrás de la cámara o pasado el doblez de la
    distorsión: esos no los ve la cámara, aunque projectPoints los meta en la imagen."""
    import cv2
    Pc = (R @ (np.asarray(P, float) - C).T).T
    rv = np.zeros(3)
    px = cv2.projectPoints(Pc.reshape(-1, 1, 3), rv, rv, K, dist)[0].reshape(-1, 2)
    z = Pc[:, 2]
    with np.errstate(divide='ignore', invalid='ignore'):
        r = np.hypot(Pc[:, 0], Pc[:, 1]) / z
    px[(z <= 0.01) | ~(r < r_doblez(dist))] = np.nan
    return px


def _recta(x, y, iters=4):
    """y = a + b·x robusta (recorta los peores). Devuelve (a, b, residuo p90, máscara)."""
    sel = np.ones(len(x), bool)
    a = b = 0.0
    for _ in range(iters):
        if sel.sum() < 5:
            break
        b, a = np.polyfit(x[sel], y[sel], 1)
        r = np.abs(a + b * x - y)
        sel = r <= max(0.004, np.percentile(r, 85))
    r = np.abs(a + b * x - y)
    return a, b, float(np.percentile(r[sel], 90)) if sel.any() else 9.0, sel


# ── los detectores ────────────────────────────────────────────────────────────────────────────────────────────
def gris_mundo(rgb):
    """K paso 2: el balance de blancos del detector. La mediana de cada canal (el piso y el rack, grises, son casi
    toda la imagen; la franja no mueve la mediana) se iguala, en lineal. Sin esto, con luz de sodio el piso gris
    cae en el tono del amarillo y la franja se pierde: 0/42 (07-dic). La webcam lo hace con su AWB; acá no se
    supone que lo tenga prendido."""
    sub = rgb[::4, ::4].reshape(-1, 3).astype(np.float32)
    lin = (sub / 255.0) ** 2.2
    v = lin.max(1)
    ok = (v > 0.02) & (v < 0.9)
    if ok.sum() < 100:
        return rgb
    med = np.median(lin[ok], axis=0)
    g = med.mean() / np.maximum(med, 1e-4)
    if np.abs(np.log(g)).max() < 0.03:             # ya balanceada: no tocar (no mover nada en las imágenes limpias)
        return rgb
    tabla = np.clip(((np.arange(256) / 255.0) ** 2.2)[:, None] * g[None, :], 0, 1) ** (1 / 2.2) * 255
    out = np.empty_like(rgb)
    for c in range(3):
        out[..., c] = tabla[:, c].round().astype(np.uint8)[rgb[..., c]]
    return out


def bordes_px(rgb, cinta='amarilla'):
    """Etapa 1 (la imagen): los tramos de la franja en cada columna (cada 4 px): (u, v_arriba, v_abajo)."""
    import cv2
    if cinta == 'amarilla':
        hsv = cv2.cvtColor(gris_mundo(rgb), cv2.COLOR_RGB2HSV)
        m = cv2.inRange(hsv, (18, 70, 60), (40, 255, 255))
    else:
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        m = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 51, 12)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    # el desgaste deja huecos a lo largo de la franja (horizontal en la imagen): se cierran con 25 px de largo
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 25), np.uint8))
    us, vi, vo = [], [], []
    if cinta != 'amarilla':
        gf = g.astype(np.float32)
    for u in range(0, W, 4):
        col = m[:, u] > 0
        if not col.any():
            continue
        d = np.diff(np.r_[0, col.astype(np.int8), 0])
        ini, fin = np.where(d == 1)[0], np.where(d == -1)[0] - 1
        for a, b in zip(ini, fin):
            if b - a < 2:
                continue
            if cinta != 'amarilla':
                # K paso 2 (11-dic): una cinta negra tiene piso CLARO de los dos lados. El borde de abajo de una caja
                # sobre un piso quemado (+1 paso de exposición) también es «oscuro sobre claro», pero de un solo lado:
                # daba 1 falsa en el taller sin cinta. Arriba y abajo del tramo, 3–8 px afuera, más claro que el tramo
                if a - 8 < 0 or b + 8 >= H:
                    continue
                med = gf[a:b + 1, u].mean()
                if min(gf[a - 8:a - 2, u].mean(), gf[b + 3:b + 9, u].mean()) < med + 25:
                    continue
            us.append(u)
            vi.append(a - 0.5)
            vo.append(b + 0.5)
    return np.array(us, float), np.array(vi, float), np.array(vo, float)


def ajustar_franja(us, vi, vo, lado, K, dist, R, C, cinta='amarilla', ancho=FM.WF, z=0.0):
    """Etapa 2 (el piso): los tramos al piso con la calibración y el montaje, el ancho, la recta. None si no es franja;
    si no dict(y_in, th, ancho, largo, n, r90): el borde interior (|y| menor) en la x de la cámara, en |y| del marco del
    equipo; th el rumbo de la franja en el marco del equipo; ancho mediano."""
    sy = 1 if lado == 'izq' else -1
    if len(us) < 8:
        return None
    x1, y1 = al_piso(us, vi, K, dist, R, C, z)
    x2, y2 = al_piso(us, vo, K, dist, R, C, z)
    ya, yb = np.abs(y1), np.abs(y2)
    ok = np.isfinite(ya) & np.isfinite(yb)
    xi = np.where(ya < yb, x1, x2)
    yin, yout = np.minimum(ya, yb), np.maximum(ya, yb)
    w = yout - yin
    lo, hi = (0.65 * ancho, 1.40 * ancho) if cinta == 'amarilla' else (0.040, 0.065)
    sel = ok & (w >= lo) & (w <= hi)
    if sel.sum() < 8:
        return None
    a, b, r90, s2 = _recta(xi[sel], yin[sel])
    xs = xi[sel][s2]
    largo = float(xs.max() - xs.min())
    cols = len(set(us[sel][s2].astype(int)))
    cols_tot = len(set(us[ok].astype(int))) if cinta == 'negra' else cols
    # (K paso 2, 11-dic) la negra pide además apoyo ABSOLUTO: ≥ 40 puntos (las de verdad dan ≥ 99, con la imagen sucia
    # también). Con el filtro de contraste de bordes_px la basura deja de hacer de denominador del 60 %, y una mancha
    # oscura de 10 columnas pasaba
    if r90 > 0.010 or largo < 0.20 or (cinta == 'negra' and (cols < 0.6 * max(cols_tot, 1) or s2.sum() < 40)):
        return None
    xc = C[0]
    return dict(y_in=float(a + b * xc), th=float(math.atan(b)) * sy, ancho=float(np.median(w[sel][s2])), largo=largo,
                n=int(s2.sum()), r90=r90)


def detectar_franja(rgb, lado, K, dist, R, C, cinta='amarilla', ancho=FM.WF, z=0.0):
    """Las dos etapas juntas."""
    us, vi, vo = bordes_px(rgb, cinta)
    return ajustar_franja(us, vi, vo, lado, K, dist, R, C, cinta, ancho, z)


def pies_px(rgb):
    """Etapa 1: cada mancha naranja grande que no toca los costados ni el borde de abajo: (us, v del píxel más bajo)."""
    import cv2
    hsv = cv2.cvtColor(gris_mundo(rgb), cv2.COLOR_RGB2HSV)
    m = cv2.inRange(hsv, (3, 120, 60), (21, 255, 255))      # (21: el cartón en sombra da H 16.5; el amarillo, ~24)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, et, st, _ = cv2.connectedComponentsWithStats(m)
    out = []
    for k in range(1, n):
        if st[k, cv2.CC_STAT_AREA] < 300:
            continue
        x0, w = st[k, cv2.CC_STAT_LEFT], st[k, cv2.CC_STAT_WIDTH]
        if x0 <= 1 or x0 + w >= W - 1:                     # cortado por el costado: no se sabe dónde está su medio
            continue
        us = np.arange(x0, x0 + w)
        vb = np.array([np.where(et[:, u] == k)[0].max() if (et[:, u] == k).any() else -1 for u in us], float)
        good = vb >= 0
        if vb[good].max() >= H - 2:                       # el pie se sale por abajo: tampoco
            continue
        out.append((us[good].astype(float), vb[good] + 0.5))
    return out


def ajustar_pies(pies, K, dist, R, C, largo=None):
    """Etapa 2: [(x, largo)] de cada protector: la x del medio de su pie, en el marco del equipo.
    largo (K paso 2, 11-dic): el largo esperado del pie (el del sitio: protector 0.20, caja 0.30). Con él, el pie tiene
    que medir de largo − 3 cm a largo + 5 cm: un brillo sobre la franja se come una punta del pie, el largo baja (0.165 en
    vez de 0.20) y el medio se corre 2 cm; sin el largo esperado pasaba (10–40 cm) y daba hasta 6 cm de error."""
    out = []
    for us, vb in pies:
        px, py = al_piso(us, vb, K, dist, R, C)
        fin = np.isfinite(px)
        if fin.sum() < 5:
            continue
        # el pie es la línea del piso MÁS CERCANA a la cámara: en la vista oblicua las aristas verticales salen
        # inclinadas, y en las columnas de los costados el píxel más bajo es la arista en el aire (al piso cae lejos)
        ay = np.abs(py)
        fin &= ay <= np.nanmin(ay[fin]) + 0.02
        L = float(px[fin].max() - px[fin].min())
        if not (0.10 <= L <= 0.40) or (largo is not None and not (largo - 0.03 <= L <= largo + 0.05)):
            continue
        out.append((float((px[fin].max() + px[fin].min()) / 2), L))
    return out


def detectar_protectores(rgb, lado, K, dist, R, C, largo=None):
    """[(x, ancho)] de cada protector naranja a la vista (las dos etapas)."""
    return ajustar_pies(pies_px(rgb), K, dist, R, C, largo)


# ── la verdad ───────────────────────────────────────────────────────────────────────────────────────────────
def verdad_franja(V, q, lado):
    """Con el equipo en q: el borde interior de la franja de ese lado en la x de la cámara (|y| del marco del equipo) y
    su rumbo en el marco del equipo. Mira cuánta pintura hay en el piso que ve la cámara (±25 cm de la x de la cámara):
    'si' ≥ 30 % pintada y sin IBC encima · 'no' < 5 % · 'ambigua' en el medio (no se puntúa)."""
    c, s = math.cos(q[2]), math.sin(q[2])
    L = 'L' if (lado == 'izq') == (c > 0) else 'R'
    if L not in V['lineas']:
        return dict(clase='no')
    sy = 1 if lado == 'izq' else -1
    xw = q[0] + FM.CAM_X * c - sy * 1.0 * s                  # x del mundo del medio de la vista (y ≈ 1 m del eje)
    tiras = np.array(V['lineas'][L]['tiras'])
    m = (tiras[:, 1] > xw - 0.25) & (tiras[:, 0] < xw + 0.25)
    for a, b in V.get('tapados', {}).get(L, []):              # un IBC de piso encima: no se ve
        m &= ~((tiras[:, 0] < b) & (tiras[:, 1] > a))
    frac = float((np.minimum(tiras[m, 1], xw + 0.25) - np.maximum(tiras[m, 0], xw - 0.25)).sum()) / 0.50
    Ys = (1 if L == 'L' else -1) * V['lineas'][L]['y_in']
    y_e = (Ys - q[1] - FM.CAM_X * s) / c                     # la recta del mundo y = Ys, donde x del equipo = x_c
    th = math.atan(math.tan(-q[2]))                          # su rumbo en el marco del equipo (el del detector)
    # y si cae en lo que ve la cámara (franja.py paso 1b: el piso de ~0.86 a ~1.58 del eje): la de enfrente, no
    yv = abs(y_e)
    if yv > 1.62 or yv + V['lineas'][L]['ancho'] < 0.84:
        frac = 0.0
    elif yv > 1.50 or yv < 0.88:
        frac = min(frac, 0.29) if frac >= 0.05 else frac      # el borde de la imagen: ambigua
    clase = 'si' if frac >= 0.30 else ('no' if frac < 0.05 else 'ambigua')
    return dict(y_in=abs(y_e), th=th, linea=L, frac=frac, clase=clase)


def verdad_protectores(V, q, lado):
    sy = 1 if lado == 'izq' else -1
    c, s = math.cos(q[2]), math.sin(q[2])
    L = 'L' if (lado == 'izq') == (c > 0) else 'R'
    out = []
    for p in V['protectores']:
        if p['lado'] != L:
            continue
        dx, dy = p['x'] - q[0], (1 if L == 'L' else -1) * p['y'] - q[1]
        if abs(-dx * s + dy * c) > 1.62:                 # la cara, más allá de lo que ve la cámara: el de enfrente
            continue
        out.append(dx * c + dy * s)
    return out


# ── Gazebo ──────────────────────────────────────────────────────────────────────────────────────────────────
GUARDAR = os.environ.get('FRANJA_GUARDAR')     # una carpeta: guarda cada imagen de la prueba (para depurar)
PARTICION = 'tata_franja'      # aparte de cualquier Gazebo abierto (maje con lanzar.sh usa el mundo «pasillo»)
# (18-dic) FRANJA_VENTANA=1: Gazebo con ventana (lanzar.sh --linea), para VER al line follower andar. Las imágenes que lee
# el programa son las mismas: las renderiza el servidor igual, con o sin ventana. Al terminar espera un Enter
VENTANA = os.environ.get('FRANJA_VENTANA', '') not in ('', '0')


class Gz:
    def __init__(self, variante, cams=None):
        os.environ['GZ_PARTITION'] = PARTICION
        from gz.transport13 import Node
        from gz.msgs10.boolean_pb2 import Boolean
        from gz.msgs10.image_pb2 import Image
        from gz.msgs10.pose_v_pb2 import Pose_V
        self.Boolean, self.Pose_V = Boolean, Pose_V
        ruta = FM.main(variante, cams=cams)     # (11-dic) cams: el montaje verdadero; None: el nominal
        with open(ruta.replace('.sdf', '.json'), encoding='utf-8') as fh:
            self.V = json.load(fh)
        cmd = ['gz', 'sim', '-r', ruta] if VENTANA else ['gz', 'sim', '-s', '-r', '--headless-rendering', ruta]
        self.proc = subprocess.Popen(cmd, cwd=os.path.dirname(ruta),
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     env=dict(os.environ, GZ_PARTITION=PARTICION), start_new_session=True)
        self.node = Node()
        self.ult = {}
        for lado in ('izq', 'der'):
            def cb(msg, lado=lado):
                a = np.frombuffer(msg.data, dtype=np.uint8)
                if a.size == msg.height * msg.width * 3:
                    self.ult[lado] = (time.time(), a.reshape(msg.height, msg.width, 3).copy())
            self.node.subscribe(Image, f'/tata/cam_franja_{lado}', cb)
        t0 = time.time()
        while time.time() - t0 < 120:
            if self.poner(EQ0):
                break
            time.sleep(1.0)
        else:
            raise RuntimeError('Gazebo no contesta')

    def poner(self, q):
        req = self.Pose_V()
        p = req.pose.add()
        p.name = 'edr'
        p.position.x, p.position.y, p.position.z = float(q[0]), float(q[1]), 0.0
        p.orientation.w, p.orientation.z = math.cos(q[2] / 2), math.sin(q[2] / 2)
        try:
            ok, rep = self.node.request('/world/franja/set_pose_vector', req, self.Pose_V, self.Boolean, 500)
            return ok and rep.data
        except Exception:
            return False

    def deformar(self, img):
        """K paso 1: el render (pinhole ancho) → la imagen de la cámara real, con su distorsión."""
        if not FM.DISTORSION:
            return img
        if not hasattr(self, '_mapa'):
            import distorsion as DS
            K, dist = FM.c920()
            Kr, wr, hr = FM.k_render()
            self._mapa = DS.mapa(K, dist, W, H, Kr)
        import distorsion as DS
        return DS.deformar(img, *self._mapa)

    def tomar(self, q):
        self.poner(q)
        t0 = time.time() + 0.4
        while time.time() - t0 < 6 and min(self.ult.get(c, (0,))[0] for c in ('izq', 'der')) < t0:
            time.sleep(0.05)
        if min(self.ult.get(c, (0,))[0] for c in ('izq', 'der')) < t0:
            return None
        out = {c: self.deformar(self.ult[c][1]) for c in ('izq', 'der')}
        sucia = os.environ.get('FRANJA_SUCIA', '')
        if sucia:                                   # K paso 2: lo que Gazebo no hace, en el post (semilla por cuadro)
            import ensuciar as EN
            self._n_sucia = getattr(self, '_n_sucia', 0) + 1
            # px por m en el medio de la imagen: la cámara a h 0.40 y 46° mira el piso a ~0.56 m → ~1100 px/m
            out = {c: EN.ensuciar(im, sucia, 1000 * self._n_sucia + i, px_por_m=1100.0, dir_mov=(1.0, 0.0))
                   for i, (c, im) in enumerate(out.items())}
        return out

    def cerrar(self):
        """Solo el Gazebo que lanzó este objeto (su grupo de procesos: el servidor es un hijo de «gz sim»)."""
        import signal
        if VENTANA and sys.stdin.isatty():
            try:
                input('Terminó. Enter cierra Gazebo… ')
            except EOFError:
                pass
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
            self.proc.wait(10)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        time.sleep(1.0)


# ── pruebas ─────────────────────────────────────────────────────────────────────────────────────────────────
def prueba_puntos():
    """Control del instrumento: los 25 cuadraditos rojos, ¿dónde caen en la imagen de Gazebo contra la proyección de la
    calibración? Si Gazebo no aplica los intrínsecos o la distorsión como OpenCV, se ve acá, antes que en la franja."""
    import cv2
    K, dist = FM.c920()
    R, C = montaje('izq')
    gz = Gz('puntos')
    try:
        img = gz.tomar(EQ0)
    finally:
        gz.cerrar()
    cv2.imwrite(os.path.join(AQUI, 'captura_franja_puntos.png'), cv2.cvtColor(img['izq'], cv2.COLOR_RGB2BGR))
    hsv = cv2.cvtColor(img['izq'], cv2.COLOR_RGB2HSV)
    m = cv2.inRange(hsv, (0, 150, 60), (6, 255, 255)) | cv2.inRange(hsv, (170, 150, 60), (180, 255, 255))
    n, _, st, cen = cv2.connectedComponentsWithStats(m)
    det = cen[1:][st[1:, cv2.CC_STAT_AREA] >= 4]
    pts = np.array(gz.V['puntos'])
    # los cuadraditos son cajas de 1 mm con centro a 1.5 mm: la cara que ve la cámara está a 2 mm del piso
    # (con z = 0 quedaba un sesgo de −1.3 px vertical, K paso 1)
    P = np.c_[pts, np.full(len(pts), 0.002)]
    res = {}
    for nombre, d in (('con distorsión', dist), ('sin distorsión', np.zeros(5))):
        pr = al_pixel(P, K, d, R, C)
        dent = (pr[:, 0] > 5) & (pr[:, 0] < W - 5) & (pr[:, 1] > 5) & (pr[:, 1] < H - 5)
        e = [np.min(np.hypot(*(det - p).T)) for p in pr[dent]] if len(det) else [np.nan]
        res[nombre] = np.array(e)
        print(f'  {nombre}: {dent.sum()} puntos dentro de la imagen, {len(det)} detectados · error px: mediana '
              f'{np.median(e):.2f}, máx {np.max(e):.2f}')
    # y al revés: los detectados, al piso, contra la verdad (en cm)
    if not len(det):
        print('  ninguno detectado')
        return res
    x, y = al_piso(det[:, 0], det[:, 1], K, dist, R, C, z=0.002)
    e = [np.min(np.hypot(pts[:, 0] - a, pts[:, 1] - b)) for a, b in zip(x, y)]
    print(f'  al piso (con distorsión): error mediana {1000 * np.median(e):.1f} mm, máx {1000 * np.max(e):.1f} mm')
    return res


def poses(rng, n, V):
    """n poses: el equipo en su carril (±0.349) ± 6 cm, rumbo 0 o 180 ± 3°, x en el tramo de bahías."""
    out = []
    for k in range(n):
        th0 = (0.0, math.pi)[k % 2]
        lado = 'LR'[(k // 2) % 2]
        y = (0.349 if lado == 'L' else -0.349) + rng.uniform(-0.06, 0.06)
        th = th0 + math.radians(rng.uniform(-3, 3))
        x = rng.uniform(1.2, FM.LARGO - 0.4) if th0 == 0 else rng.uniform(0.4, FM.LARGO - 1.2)
        out.append((x, y, th))
    return out


def largo_prot(variante):
    """El largo del pie del protector (RETHINK, franja_mundo.PROT) o de la caja de cartón del taller (30 cm)."""
    return 0.30 if variante.startswith('taller') else FM.PROT[0]


def correr_variante(variante, qs, cinta='amarilla'):
    K, dist = FM.c920()
    # sin FRANJA_DIST la imagen es pinhole ideal: el detector con dist = 0. Con FRANJA_DIST=1 la imagen sale deformada
    # (K paso 1) y el detector va con la dist calibrada; FRANJA_DET_DIST0=1 es el CONTROL: la deformada con dist = 0
    if not FM.DISTORSION or os.environ.get('FRANJA_DET_DIST0') == '1':
        dist = dist * 0
    mont = {l: montaje(l) for l in ('izq', 'der')}
    gz = Gz(variante)
    filas = []
    try:
        for q in qs:
            imgs = gz.tomar(q)
            if imgs is None:
                print('   (no llegan imágenes)')
                continue
            for lado in ('izq', 'der'):
                R, C = mont[lado]
                det = detectar_franja(imgs[lado], lado, K, dist, R, C, cinta,
                                      FM.W_CINTA if variante.startswith('taller') else FM.WF, z=FM.Z_PINTURA)
                ver = verdad_franja(gz.V, q, lado)
                pr = detectar_protectores(imgs[lado], lado, K, dist, R, C, largo_prot(variante)) \
                    if cinta == 'amarilla' else []
                pv = verdad_protectores(gz.V, q, lado)
                filas.append(dict(q=q, lado=lado, det=det, ver=ver, prot=pr, prot_v=pv, V=gz.V))
                if GUARDAR:
                    import cv2
                    os.makedirs(GUARDAR, exist_ok=True)
                    cv2.imwrite(os.path.join(GUARDAR, f'{variante}_{len(filas):03d}_{lado}.png'),
                                cv2.cvtColor(imgs[lado], cv2.COLOR_RGB2BGR))
    finally:
        gz.cerrar()
    return filas


def resumir(variante, filas):
    con = [f for f in filas if f['ver']['clase'] == 'si']
    sin = [f for f in filas if f['ver']['clase'] == 'no']
    det_con = [f for f in con if f['det'] is not None]
    falsas = [f for f in sin if f['det'] is not None]
    r = dict(variante=variante, n_con=len(con), n_det=len(det_con), n_sin=len(sin), n_falsas=len(falsas))
    if det_con:
        ey = np.array([f['det']['y_in'] - f['ver']['y_in'] for f in det_con])
        eth = np.array([math.degrees(f['det']['th'] - f['ver']['th']) for f in det_con])
        r.update(ey=(ey.mean(), ey.std(), np.abs(ey).max()), eth=(eth.mean(), eth.std(), np.abs(eth).max()),
                 ancho=float(np.median([f['det']['ancho'] for f in det_con])))
        r['malas'] = int((np.abs(ey) > 0.02).sum())
    # protectores: cada uno visto, contra el de verdad más cerca
    ep, falsos, n_det = [], 0, 0
    for f in filas:
        for x, L in f['prot']:
            n_det += 1
            d = [x - v for v in f['prot_v']]
            if d and min(abs(t) for t in d) < 0.10:
                ep.append(min(d, key=abs))
            else:
                falsos += 1
    r.update(prot_n=n_det, prot_falsos=falsos)
    if ep:
        ep = np.array(ep)
        r['prot'] = (ep.mean(), ep.std(), np.abs(ep).max())
    return r


def imprimir(r):
    s = (f"  {r['variante']:16s} franja a la vista: detectada {r['n_det']}/{r['n_con']} · sin franja a la vista: "
         f"{r['n_falsas']} falsas de {r['n_sin']}")
    if 'ey' in r:
        s += (f" · borde: sesgo {1000 * r['ey'][0]:+.1f} mm, σ {1000 * r['ey'][1]:.1f}, máx {1000 * r['ey'][2]:.1f} "
              f"(> 2 cm: {r['malas']}) · rumbo: sesgo {r['eth'][0]:+.2f}°, σ {r['eth'][1]:.2f}°, máx {r['eth'][2]:.2f}° "
              f"· ancho {100 * r['ancho']:.1f} cm")
    s += f" · protectores: {r['prot_n']} vistos, {r['prot_falsos']} falsos"
    if 'prot' in r:
        s += f", x: sesgo {1000 * r['prot'][0]:+.1f} mm, σ {1000 * r['prot'][1]:.1f}, máx {1000 * r['prot'][2]:.1f}"
    print(s, flush=True)


def prueba(n=50, semilla=0, solo=None):
    out = {}
    for variante, cinta in [vc for vc in (('rethink', 'amarilla'), ('sin_franja', 'amarilla'), ('sin_prot', 'amarilla'),
                            ('gastada50', 'amarilla'), ('taller_amarilla', 'amarilla'), ('taller_negra', 'negra'),
                            ('taller_sin', 'negra'), ('taller_amarilla', 'negra')) if not solo or vc[0] in solo]:
        qs = poses(np.random.default_rng(semilla), n, None)
        nombre = variante + ('' if cinta == 'amarilla' or variante != 'taller_amarilla' else ' (detector negro)')
        filas = correr_variante(variante, qs, cinta)
        if GUARDAR:
            import pickle
            with open(os.path.join(GUARDAR, f'filas_{nombre.replace(" ", "_")}.pkl'), 'wb') as fh:
                pickle.dump([{k: v for k, v in f.items() if k != 'V'} for f in filas], fh)
        out[nombre] = resumir(nombre, filas)
        imprimir(out[nombre])
    return out


def captura(variante):
    import cv2
    q = (FM.POSTES[2] + 0.06 - FM.CAM_X, 0.349 + 0.03, math.radians(1.5))
    gz = Gz(variante)
    try:
        imgs = gz.tomar(q)
    finally:
        gz.cerrar()
    ruta = os.path.join(AQUI, f'captura_franja_{variante}.png')
    cv2.imwrite(ruta, cv2.cvtColor(np.hstack([imgs['izq'], imgs['der']]), cv2.COLOR_RGB2BGR))
    print('→', ruta)


# ── 5 · el detector en vivo (la i3, Windows) y sobre un video ─────────────────────────────────────────────────
def _fuente(args):
    """Un generador de (t, bgr): la webcam (--vivo) o un video / una carpeta de imágenes (--video)."""
    import cv2
    import glob
    if args.video:
        if os.path.isdir(args.video):
            for k, p in enumerate(sorted(glob.glob(os.path.join(args.video, '*.png')))):
                yield k / 10.0, cv2.imread(p)
            return
        cap = cv2.VideoCapture(args.video)
        fps = cap.get(cv2.CAP_PROP_FPS) or 10.0
        k = 0
        while True:
            ok, img = cap.read()
            if not ok:
                return
            yield k / fps, img
            k += 1
    api = cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY
    cap = cv2.VideoCapture(args.cam, api)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    # el FOCO FIJO: la C920 enfoca sola, y con autofoco la calibración deja de valer (la distancia focal cambia)
    cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
    if args.foco is not None:
        cap.set(cv2.CAP_PROP_FOCUS, args.foco)
    af = cap.get(cv2.CAP_PROP_AUTOFOCUS)
    if af == 0:
        txt_af = 'APAGADO'
    elif af < 0:
        txt_af = 'la cámara no expone el control (foco fijo, o el driver no lo deja: revisar)'
    else:
        txt_af = f'{af}: NO se pudo apagar (revisar en el panel de la cámara; con autofoco la calibración no vale)'
    print(f'cámara {args.cam}: {int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}×{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}, '
          f'autofoco {txt_af}, foco {cap.get(cv2.CAP_PROP_FOCUS)}')
    t0 = time.time()
    while True:
        ok, img = cap.read()
        if not ok:
            print('la cámara no da imagen')
            return
        yield time.time() - t0, img


def vivo(args):
    """--vivo / --video: la franja (o la cinta) y los protectores en cada cuadro, dibujados, y un CSV."""
    import csv
    import cv2
    d = np.load(args.calib, allow_pickle=True)
    K, dist = d['camera_matrix'], d['dist_coeffs'].ravel()
    if args.sin_dist:
        dist = dist * 0
    R, C = montaje(args.lado, args.h, args.alfa, args.xc, args.yc)
    ancho = args.ancho if args.ancho else (FM.WF if args.cinta == 'amarilla' and not args.cinta_taller else FM.W_CINTA)
    salida = args.csv or f'franja_{time.strftime("%Y%m%d_%H%M%S")}.csv'
    n = n_det = 0
    with open(salida, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['t_s', 'detecta', 'borde_interior_m', 'desvio_cm', 'rumbo_grados', 'ancho_cm', 'largo_visto_m',
                    'protectores_x_m'])
        for t, bgr in _fuente(args):
            if args.cuadros and n >= args.cuadros:
                break
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            det = detectar_franja(rgb, args.lado, K, dist, R, C, args.cinta, ancho)
            prot = detectar_protectores(rgb, args.lado, K, dist, R, C) if args.cinta == 'amarilla' else []
            n += 1
            n_det += det is not None
            desvio = None if det is None else det['y_in'] - args.y_esperado if args.y_esperado else None
            w.writerow([f'{t:.3f}', int(det is not None),
                        '' if det is None else f"{det['y_in']:.4f}",
                        '' if desvio is None else f'{100 * desvio:.2f}',
                        '' if det is None else f"{math.degrees(det['th']):.2f}",
                        '' if det is None else f"{100 * det['ancho']:.2f}",
                        '' if det is None else f"{det['largo']:.2f}",
                        ' '.join(f'{x:.3f}' for x, _ in prot)])
            if args.sin_ventana:
                continue
            vis = bgr.copy()
            if det is not None:                       # el borde interior detectado, de vuelta a la imagen
                xs = np.linspace(C[0] - 0.4, C[0] + 0.4, 30)
                sy = 1 if args.lado == 'izq' else -1
                ys = sy * (det['y_in'] + math.tan(det['th'] * sy) * (xs - C[0]))
                pix = al_pixel(np.c_[xs, ys, np.zeros_like(xs)], K, dist, R, C).astype(int)
                cv2.polylines(vis, [pix.reshape(-1, 1, 2)], False, (0, 255, 0), 2)
                txt = f"borde {100 * det['y_in']:.1f} cm  rumbo {math.degrees(det['th']):+.2f}  ancho {100 * det['ancho']:.1f} cm"
                if desvio is not None:
                    txt = f'desvio {100 * desvio:+.1f} cm  ' + txt
                cv2.putText(vis, txt, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
            else:
                cv2.putText(vis, 'SIN FRANJA', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            for k, (x, L) in enumerate(prot):
                cv2.putText(vis, f'protector x {100 * x:+.1f} cm', (8, 50 + 22 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                            (0, 140, 255), 2)
            cv2.imshow('TaTa · franja (q sale)', vis)
            if cv2.waitKey(1) & 0xFF in (ord('q'), 27):
                break
    if not args.sin_ventana:
        cv2.destroyAllWindows()
    print(f'{n} cuadros, {n_det} con franja ({100 * n_det / max(n, 1):.0f} %) → {salida}')
    return n, n_det


def grabar_video(variante, carpeta, n=40, semilla=3):
    """Para probar --video sin cámara: n cuadros de la cámara izquierda de Gazebo, recorriendo el carril L a lo largo."""
    import cv2
    os.makedirs(carpeta, exist_ok=True)
    rng = np.random.default_rng(semilla)
    gz = Gz(variante)
    try:
        for k, x in enumerate(np.linspace(1.5, FM.LARGO - 0.5, n)):
            q = (x, 0.349 + rng.uniform(-0.03, 0.03), math.radians(rng.uniform(-1.5, 1.5)))
            imgs = gz.tomar(q)
            if imgs is not None:
                cv2.imwrite(os.path.join(carpeta, f'{k:04d}.png'), cv2.cvtColor(imgs['izq'], cv2.COLOR_RGB2BGR))
    finally:
        gz.cerrar()
    print('→', carpeta)


if __name__ == '__main__':
    if '--vivo' in sys.argv or '--video' in sys.argv:
        import argparse
        ap = argparse.ArgumentParser(description='la franja en vivo (o sobre un video): borde, rumbo, ancho, protectores')
        ap.add_argument('--vivo', action='store_true')
        ap.add_argument('--video', default=None, help='un video, o una carpeta de .png')
        ap.add_argument('--calib', default=os.path.join(RAIZ, 'percepcion', 'calib_c920_640x480.npz'))
        ap.add_argument('--cinta', default='amarilla', choices=['amarilla', 'negra'])
        ap.add_argument('--cinta-taller', action='store_true', help='la amarilla de 5 cm (no la franja de 10)')
        ap.add_argument('--ancho', type=float, default=None, help='ancho esperado (m)')
        ap.add_argument('--cam', type=int, default=0)
        ap.add_argument('--foco', type=float, default=None, help='el foco fijo (C920: 0–250, de a 5)')
        ap.add_argument('--lado', default='izq', choices=['izq', 'der'])
        ap.add_argument('--h', type=float, default=FM.CAM_H, help='altura de la cámara (m)')
        ap.add_argument('--alfa', type=float, default=FM.CAM_ALFA, help='grados bajo la horizontal')
        ap.add_argument('--xc', type=float, default=FM.CAM_X)
        ap.add_argument('--yc', type=float, default=FM.CAM_Y, help='la cámara, del eje del equipo (m)')
        ap.add_argument('--y-esperado', type=float, default=None, help='el borde que se espera (m): da el desvío')
        ap.add_argument('--csv', default=None)
        ap.add_argument('--sin-dist', action='store_true', help='sin distorsión (los cuadros de Gazebo)')
        ap.add_argument('--sin-ventana', action='store_true')
        ap.add_argument('--cuadros', type=int, default=0, help='parar a los N cuadros (0: hasta q)')
        vivo(ap.parse_args())
    elif '--grabar-video' in sys.argv:
        i = sys.argv.index('--grabar-video')
        grabar_video(sys.argv[i + 1], sys.argv[i + 2])
    elif '--puntos' in sys.argv:
        prueba_puntos()
    elif '--prueba' in sys.argv:
        i = sys.argv.index('--prueba')
        prueba(solo=sys.argv[i + 1:] or None)
    elif '--captura' in sys.argv:
        captura(sys.argv[sys.argv.index('--captura') + 1])
    else:
        print(__doc__)

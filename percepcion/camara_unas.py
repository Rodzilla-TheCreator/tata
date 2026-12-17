#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · camara_unas.py — la cámara de las uñas: los dos huecos de la tarima del IBC, SIN marcas (encargo I, 07-dic-2026).

    py percepcion\\camara_unas.py --vivo --calib percepcion\\calib_unas_<res>.npz [--cam 0] [--h 0.10] [--csv x.csv]
    python3 percepcion/camara_unas.py --video <archivo o carpeta> --calib <npz> [--h 0.10]
    (L, la de fábrica) ... --res 720x576 --montaje-y 0.235 --yaw <el medido> --h 0.20 [--desentrelazar]
    (L, medir el giro del lente) ... --giro         (las uñas libres, el pantógrafo adentro; se usa la mediana)

La cámara va en el carro, centrada entre las uñas, h sobre el FONDO de la uña, mirando al frente sin inclinar.

QUÉ MIDE, en el marco de las uñas (x adelante desde la cámara, y a la izquierda, z arriba desde el fondo de la uña):
  lateral    el medio de los dos huecos respecto del medio de las uñas (+ = a la izquierda): lo corrige el desplazador
  altura     el fondo de los huecos respecto del fondo de la uña (al entrar tiene que ser −0.022): la elevación
  rumbo      el de la cara de la tarima (+ = el hueco izquierdo más lejos): si pasa de ±1°, lo corrige el equipo
  distancia  de la cámara a la cara (la punta de las uñas está a 1.23): lo pone la marcha
  sep        la separación entre los centros de los huecos (sale de la imagen: no se supone)

CÓMO: los huecos son las zonas más oscuras (la sombra bajo el cubo). Con las uñas adentro, la uña tapa la parte de abajo
del hueco; lo que se ve siempre es el BORDE DE ARRIBA (la franja de la base encima) y los dos COSTADOS (los pilares). De
cada hueco salen sus dos esquinas de arriba (la recta de arriba cortada con las rectas de los costados), y con las cuatro
esquinas se ajustan distancia, lateral, altura, rumbo y separación (la cámara sin cabeceo ni rolido, que el carro fija).
Con un solo hueco a la vista (muy cerca, o el otro tapado): lateral, altura y distancia, eligiendo el lado que da el
lateral más chico (el desvío que deja la llegada es mucho menor que la separación). **Es solo informativo: NO se extiende
con un hueco** (en Gazebo, con una manguera cruzando un hueco, la lectura de uno solo erró hasta 8 cm de lado y 80 cm de
distancia). Para extender hace falta n == 2; si no, HUECO_NO_VISTO (percepcion/fsm_falla.py).

SUPUESTOS (sin medir): el hueco de 0.32 × 0.08 (CLAUDE.md). La separación no hace falta.
"""
import math
import os
import sys
import time

import numpy as np

HUECO_W, HUECO_H = 0.32, 0.08
SEP_RANGO = (0.38, 0.58)
LAT_MAX = 0.30                  # la llegada deja ±5 cm y el desplazador corrige ±12: un par más corrido es de OTRA tarima
# las uñas en el marco de la cámara (fijas: van en el mismo carro). Con las uñas adentro, cada uña parte su hueco en dos
# franjas oscuras; sabiendo dónde cae la uña en la imagen, las dos mitades se vuelven a unir
UNAS = dict(y=0.235, ancho=0.13, alto=0.036, x0=0.03, largo=1.20)


def _umbral(g):
    return float(np.clip(0.35 * np.median(g), 25, 60))


def _cruce(perfil, i):
    """El borde subpíxel en un perfil que pasa de claro (antes de i) a oscuro (desde i): donde cruza la MITAD entre el
    claro y el oscuro de ese lugar (07-dic: al umbral fijo, el hueco salía medio píxel más angosto de cada lado y la
    distancia 1–2 % larga)."""
    n = len(perfil)
    claro = perfil[max(0, i - 3):max(1, i - 1)].mean() if i >= 2 else perfil[max(0, i - 1)]
    oscuro = perfil[min(n - 1, i + 1):min(n, i + 3)].mean() if i + 1 < n else perfil[i]
    nivel = 0.5 * (claro + oscuro)
    for j in (i - 1, i, i - 2, i + 1):
        if 0 <= j < n - 1 and (perfil[j] - nivel) * (perfil[j + 1] - nivel) <= 0 and perfil[j] != perfil[j + 1]:
            return j + (perfil[j] - nivel) / (perfil[j] - perfil[j + 1])
    return i - 0.5


def _bordes_hueco(g, mask, x0, y0, w, h, mu=None):
    """Las dos esquinas de arriba de un hueco (subpíxel): la recta de arriba (v = a + b u) cortada con la de cada costado
    (u = c + e v). None si no son rectas."""
    thr = _umbral(g)
    gf = g.astype(np.float32)
    # el borde de arriba, columna por columna en el 70 % del medio: la primera fila oscura, interpolada
    us, vs = [], []
    for u in range(x0 + int(0.15 * w), x0 + int(0.85 * w) + 1):
        col = np.where(mask[y0:y0 + h, u])[0]
        if not len(col):
            continue
        v = y0 + col[0]
        if v < 1 or (mu is not None and mu[max(0, v - 3):v + 1, u].any()):   # el borde lo hace la uña, no el hueco
            continue
        vs.append(_cruce(gf[:, u], v))
        us.append(u)
    if len(us) < 5:
        return None
    us, vs = np.array(us, float), np.array(vs, float)
    A = np.c_[np.ones_like(us), us]
    sol = np.linalg.lstsq(A, vs, rcond=None)[0]
    r = vs - A @ sol
    ok = np.abs(r) < max(1.0, 2.5 * np.median(np.abs(r)))      # (una etiqueta sobre el borde: afuera)
    sol = np.linalg.lstsq(A[ok], vs[ok], rcond=None)[0]
    if np.abs(vs[ok] - A[ok] @ sol).max() > 2.0 or ok.sum() < 5:
        return None
    a_t, b_t = sol
    if abs(b_t) > 0.2:                                       # el borde de arriba de un hueco es casi horizontal
        return None
    # los costados, fila por fila en la mitad de arriba del hueco (la uña tapa la de abajo)
    v_top = a_t + b_t * (x0 + w / 2)
    filas = range(int(math.ceil(v_top)) + 1, int(v_top + max(3, 0.9 * h)))
    lados = []
    for sgn in (-1, 1):
        vv, uu = [], []
        for v in filas:
            if v < 0:
                continue
            if v >= g.shape[0]:
                break
            row = np.where(mask[v, x0:x0 + w])[0]
            if not len(row):
                continue
            if sgn < 0:
                u = x0 + row[0]
                if u < 1 or (mu is not None and mu[v, max(0, u - 3):u + 1].any()):
                    continue
                uu.append(_cruce(gf[v], u))
            else:
                u = x0 + row[-1]
                if u >= g.shape[1] - 1 or (mu is not None and mu[v, u:u + 4].any()):
                    continue
                fila = gf[v, ::-1]                              # el perfil al revés: claro a la derecha
                uu.append(g.shape[1] - 1 - _cruce(fila, g.shape[1] - 1 - u))
            vv.append(v)
        if len(vv) < 3:
            return None
        vv, uu = np.array(vv, float), np.array(uu, float)
        # robusto: la uña (o su costado oscuro) asoma en algunas filas de abajo y corre el extremo
        ok = np.abs(uu - np.median(uu)) < 3.0
        for _ in range(2):
            if ok.sum() < 3:
                return None
            c, e = np.polyfit(vv[ok], uu[ok], 1)[::-1] if np.ptp(vv[ok]) > 0 else (uu[ok].mean(), 0.0)
            ok = np.abs(uu - (c + e * vv)) < 1.0
        if ok.sum() < 3 or ok.sum() < 0.5 * len(uu):
            return None
        lados.append((c, e))
    esq = []
    for c, e in lados:                                      # u = c + e v, v = a + b u
        v = (a_t + b_t * c) / (1 - b_t * e)
        esq.append((c + e * v, v))
    return np.array(esq)                                    # [izquierda de la imagen, derecha]


def mascara_unas(shape, K, dist, h_cam, y_cam=0.0):
    """Dónde caen las dos uñas en la imagen (la caja de cada una, proyectada). y_cam: la cámara corrida a la izquierda
    (+y) del medio de las uñas (L, 17-dic: la de fábrica va sobre una uña)."""
    import cv2
    m = np.zeros(shape[:2], np.uint8)
    u = UNAS
    for s in (1, -1):
        P = []
        for x in (u['x0'], u['x0'] + u['largo']):
            for y in (s * u['y'] - u['ancho'] / 2, s * u['y'] + u['ancho'] / 2):
                for z in (0.0, u['alto']):
                    P.append((-(y - y_cam), -(z - h_cam), x))  # al marco óptico (x derecha, y abajo, z adelante)
        px = cv2.projectPoints(np.array(P, np.float64), np.zeros(3), np.zeros(3), K, dist)[0].reshape(-1, 2)
        cv2.fillConvexPoly(m, cv2.convexHull(px.astype(np.int32)), 1)
    return m


def candidatos(rgb, K=None, dist=None, h_cam=None):
    """Las zonas oscuras con forma de hueco: [(esquinas 2×2 px, bbox)]."""
    import cv2
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) if rgb.ndim == 3 else rgb
    thr = _umbral(g)
    mask = (g < thr).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    mu = None
    if K is not None:
        # por donde pasa una uña: si a los dos lados de su tramo de fila hay oscuro, el tramo también es hueco
        mu = cv2.dilate(mascara_unas(g.shape, K, dist, h_cam), np.ones((5, 5), np.uint8))
        mask[mu > 0] = 0                                   # la uña misma no es hueco (pintada de negro, se confunde)
        for v in np.where(mu.any(1))[0]:
            cols = np.where(mu[v])[0]
            tramos = np.split(cols, np.where(np.diff(cols) > 1)[0] + 1)
            for t in tramos:
                a, b = t[0] - 1, t[-1] + 1
                if a >= 0 and b < g.shape[1] and mask[v, max(0, a - 2)] and mask[v, min(g.shape[1] - 1, b + 2)]:
                    mask[v, t[0]:t[-1] + 1] = 1
    n, et, st, _ = cv2.connectedComponentsWithStats(mask)
    out = []
    for k in range(1, n):
        x0, y0, w, h, area = st[k]
        if area < 60 or w < 12 or h < 4 or w < 1.5 * h:
            continue
        if y0 < 2:                                          # sin borde de arriba a la vista
            continue
        arriba = g[max(0, y0 - 4):y0, x0 + w // 4:x0 + 3 * w // 4]
        if K is not None:                                   # (sin contar la punta de la uña, si asoma delante)
            arriba = arriba[mu[max(0, y0 - 4):y0, x0 + w // 4:x0 + 3 * w // 4] == 0]
        if not arriba.size or np.median(arriba) < 1.6 * thr:  # encima tiene que haber base clara
            continue
        esq = _bordes_hueco(g, et == k, x0, y0, w, h, mu)
        if esq is None:
            continue
        out.append((esq, (x0, y0, w, h)))
    return out


def _rayos(px, K, dist):
    import cv2
    p = cv2.undistortPoints(np.asarray(px, np.float64).reshape(-1, 1, 2), K, dist).reshape(-1, 2)
    return p                                               # (x_cv/z, y_cv/z)


def _proyectar(P, h_cam):
    """Puntos del marco de las uñas (x, y, z desde el fondo de la uña) → (x_cv/z, y_cv/z) de la cámara."""
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2] - h_cam
    return np.c_[-Y / X, -Z / X]


def ajustar(huecos_px, K, dist, h_cam, sep0=0.47):
    """huecos_px: 1 o 2 arreglos de esquinas de arriba [(u, v) izquierda de la imagen, derecha]. Si son dos, ordenados de
    izquierda a derecha de la imagen (= +y a −y). Devuelve dict(lateral, altura, rumbo, distancia, sep, n, residuo_px)."""
    from scipy.optimize import least_squares
    obs = [_rayos(h, K, dist) for h in huecos_px]
    fx = K[0, 0]
    # el arranque: la distancia por el ancho de cada hueco
    ds = [HUECO_W / max(abs(o[1, 0] - o[0, 0]), 1e-4) for o in obs]
    d0 = float(np.median(ds))
    ys = [-(o[0, 0] + o[1, 0]) / 2 * d for o, d in zip(obs, ds)]
    zt = [-(o[0, 1] + o[1, 1]) / 2 * d + h_cam for o, d in zip(obs, ds)]

    def esquinas(p, n):
        d, lat, alt, rb = p[:4]
        sep = p[4] if n == 2 else 0.0
        t = np.array([math.sin(rb), math.cos(rb)])       # la recta de la cara, de derecha (−y) a izquierda (+y)
        C = np.array([d, lat])
        cs = [C + sep / 2 * t, C - sep / 2 * t] if n == 2 else [C]
        P = []
        for c in cs:
            for s in (1, -1):                             # la esquina izquierda de la imagen (+y) primero
                q = c + s * HUECO_W / 2 * t
                P.append((q[0], q[1], alt + HUECO_H))
        return np.array(P)

    n = len(obs)
    o = np.vstack(obs)

    def res(p):
        return (_proyectar(esquinas(p, n), h_cam) - o).ravel() * fx

    if n == 2:
        p0 = [d0, float(np.mean(ys)), float(np.mean(zt)) - HUECO_H, 0.0, abs(ys[0] - ys[1])]
        sol = least_squares(res, p0)
        d, lat, alt, rb, sep = sol.x
    else:
        # con un hueco el rumbo queda casi libre y hay una solución espejo a ~10 cm (07-dic): se fija en 0
        def res1(p):
            return res(np.r_[p, 0.0])
        sol = least_squares(res1, [d0, ys[0], zt[0] - HUECO_H], bounds=([0.15, -3, -1], [5, 3, 1]))
        d, lat, alt = sol.x
        rb, sep = 0.0, None
    return dict(distancia=float(d), lateral=float(lat), altura=float(alt), rumbo=float(math.degrees(rb)),
                sep=None if sep is None else float(sep), n=n, residuo_px=float(np.sqrt(np.mean(sol.fun ** 2))))


def detectar_oscuro(rgb, K, dist, h_cam, sep0=0.47):
    """(I, 07-dic) Los dos huecos (o uno) de la tarima, buscándolos OSCUROS. None si no hay ninguno que cierre.
    Superado por detectar() (K §6): con la base de plástico negro o con luz detrás del hueco, «oscuro» no sirve."""
    cands = candidatos(rgb, K, dist, h_cam)
    if not cands:
        return None
    sol1 = []
    for esq, bb in cands:
        try:
            r = ajustar([esq], K, dist, h_cam)
        except Exception:
            continue
        if 0.1 < r['distancia'] < 3.0 and r['residuo_px'] < 2.0:
            sol1.append((r, esq))
    # el par: misma distancia (±10 cm) y altura (±2 cm), separados lo que separa una tarima; el más centrado
    mejor = None
    for i in range(len(sol1)):
        for j in range(i + 1, len(sol1)):
            a, b = sol1[i][0], sol1[j][0]
            if abs(a['distancia'] - b['distancia']) > 0.10 or abs(a['altura'] - b['altura']) > 0.02:
                continue
            s = abs(a['lateral'] - b['lateral'])
            if not (SEP_RANGO[0] <= s <= SEP_RANGO[1]):
                continue
            iz, de = (sol1[i], sol1[j]) if a['lateral'] > b['lateral'] else (sol1[j], sol1[i])
            r = ajustar([iz[1], de[1]], K, dist, h_cam, sep0)
            if r['residuo_px'] > 2.0 or abs(r['lateral']) > LAT_MAX:
                continue
            if mejor is None or abs(r['lateral']) < abs(mejor['lateral']):
                mejor = r
    if mejor is not None:
        mejor['esquinas'] = None
        return mejor
    # uno solo: el lado que deja el lateral más chico
    if not sol1:
        return None
    r, esq = min(sol1, key=lambda t: min(abs(t[0]['lateral'] - sep0 / 2), abs(t[0]['lateral'] + sep0 / 2)))
    lat_iz, lat_de = r['lateral'] - sep0 / 2, r['lateral'] + sep0 / 2
    r = dict(r)
    r['lateral'] = lat_iz if abs(lat_iz) < abs(lat_de) else lat_de
    r['rumbo'] = None                                       # con un hueco el rumbo es débil: no se informa
    r['lado'] = 'izquierdo' if r['lateral'] == lat_iz else 'derecho'
    if abs(r['lateral']) > LAT_MAX:
        return None
    return r


# ── K §6 (07-dic, noche): por ESTRUCTURA, no por «oscuro» ─────────────────────────────────────────────────────
# Las bases de RETHINK son de tres tipos (galvanizada, plástico negro, mixta) y el hueco puede verse oscuro (sombra bajo la
# botella) o CLARO (luz detrás). Lo que no cambia es la FORMA: el contorno de cada entrada, en el plano de la cara. La
# plantilla de cada tipo es ese contorno (y, z desde el piso de la base; mitad izquierda, la derecha es el espejo), y
# 'fondo' es el z del fondo de la entrada (sobre lo que entra la uña). SUPUESTAS de las fotos, sin flexómetro: las mide maje.
# 'hondo': a qué profundidad detrás de la cara queda el borde que se VE de cada lado [abajo, afuera, arriba, adentro], con
# la cámara arriba (h 0.15 sobre la uña: ~0.2 sobre el piso de la base) y cerca del medio: el de arriba es el canto de
# adelante de la tira; el de abajo, el de atrás del larguero (se le ve la cara de arriba); el de afuera, el de atrás de la
# pata (se le ve el costado de adentro: 07-dic, sin esto la distancia salía 10 cm larga). 'usar': los lados que entran al
# ajuste: ni el de afuera ni el de abajo, porque su hondo (la pata, el larguero) no está medido y el de abajo da la
# escala: 1 cm de error en lo hondo del larguero eran 8 cm de distancia. Quedan arriba y adentro, en el plano de la cara.
PLANTILLAS = {
    # (la base de I, rectangular: no está en RETHINK; solo si se pide)
    'rect': dict(entrada=[(0.075, 0.0), (0.395, 0.0), (0.395, 0.08), (0.075, 0.08)], fondo=0.0,
                 hondo=[0.0, 0.0, 0.0, 0.0], usar=(0, 1, 2, 3), extras=[]),
    # K §6, 07-dic noche: una plantilla por lo que SE VE de cada base, no por su forma (galva y negro tienen la misma
    # forma, pero en la galva la tira se pierde contra el caño y en la negra la entrada se pierde contra su sombra; con
    # todos los bordes juntos el grueso se iba a +1.7 m)
    # galva (Schütz): la entrada (arriba y adentro: el canto de la V de abajo), la V de arriba sobre la placa, la punta
    'galva': dict(entrada=[(0.07, 0.025), (0.39, 0.025), (0.39, 0.11), (0.16, 0.11)], fondo=0.025,
                  hondo=[0.04, 0.15, 0.0, 0.0], usar=(2, 3),
                  extras=[(0.50, 0.0, 0.50, 0.15, 0.0),        # la punta de la base (la silueta: da la escala)
                          (0.20, 0.15, 0.11, 0.065, 0.0),      # la V de arriba (el canto inclinado)
                          (0.11, 0.065, 0.0, 0.065, 0.0),      # el fondo de la V de arriba (sobre la placa)
                          (0.50, 0.17, 0.06, 0.17, 0.0)]),     # el caño: sin él, la entrada calzaba contra el caño
                                                               # (+5.9 cm de altura, 3 de 60; 07-dic noche)
    # negro (plástico, misma forma): el borde de arriba de la tira contra el caño, la V de arriba, el caño, la punta
    'negro': dict(entrada=[(0.07, 0.025), (0.39, 0.025), (0.39, 0.11), (0.16, 0.11)], fondo=0.025,
                  hondo=[0.04, 0.15, 0.0, 0.0], usar=(),
                  extras=[(0.50, 0.0, 0.50, 0.15, 0.0),
                          (0.50, 0.15, 0.20, 0.15, 0.0),       # el borde de arriba de la tira (sin la V)
                          (0.20, 0.15, 0.11, 0.065, 0.0),
                          (0.11, 0.065, 0.0, 0.065, 0.0),
                          (0.50, 0.17, 0.06, 0.17, 0.0)]),     # el caño (sin la válvula)
    # mixta: bloque negro con ventanas (casi sin contraste) y tiras rojas
    # (las ventanas se ven, gris oscuro en el marco negro: sin ellas la escala colgaba de las puntas, y la derecha,
    # negra contra el vecino oscuro, se pegaba al final de la tira roja: +6 cm, 07-dic noche)
    'ventanas': dict(entrada=[(0.10, 0.03), (0.38, 0.03), (0.38, 0.11), (0.10, 0.11)], fondo=0.03,
                     hondo=[0.0, 0.0, 0.0, 0.0], usar=(0, 1, 2, 3),
                     extras=[(0.50, 0.0, 0.50, 0.15, 0.0),
                             (0.50, 0.15, 0.06, 0.15, 0.0),    # el borde de arriba (contra el caño; la roja lo toca)
                             (0.15, 0.138, 0.45, 0.138, 0.0),  # el borde de abajo de la tira roja
                             (0.50, 0.17, 0.06, 0.17, 0.0)]),
}
TIPOS_RETHINK = ('galva', 'negro', 'ventanas')
# los bordes que distinguen a cada tipo (los demás, la silueta, el caño, el borde de arriba, los comparten): el tipo se
# elige por cuántos de ESTOS se ven (con todos, la negra le ganaba a la mixta 5 de 20: 07-dic noche)
PROPIOS = {'rect': (0, 1, 2, 3), 'galva': (2, 3, 11, 12), 'negro': (12, 13), 'ventanas': (0, 1, 2, 3)}
DECIDEN = (2, 3)                # (hasta 07-dic, noche: el contraste que decidía; en la base negra no hay: ver _decide)
CONTRASTE_MIN = 6.0             # niveles de gris (0–255) a través de un borde para contarlo como visto
VISTO_MIN = 0.45                # la fracción de puntos vistos que pide cada grupo (cada lado; horizontales y verticales)
D_RANGO = (0.35, 2.2)
G_SAT = float(os.environ.get('UNAS_GSAT', '2.0'))   # el gradiente del grueso (σ 3), saturado: ~15 niveles de salto
ALT_RANGO = (-0.25, 0.15)       # el piso de la base respecto del fondo de la uña


def _bordes_plantilla(nombre, paso=0.004):
    """Los puntos de los bordes de la cara, con su normal en el plano de la cara: [(y, z, ny, nz, lado, borde, hondo)],
    lado 0 = izquierda (+y), 1 = derecha; borde = índice del lado del polígono de la entrada (0 abajo, 1 afuera, 2
    arriba, 3 adentro) o 10 + j para el extra j (la silueta, la tira, la V, el caño: K §6, 07-dic noche); hondo =
    detrás de la cara, m."""
    E = PLANTILLAS[nombre]['entrada']
    hondo, usar = PLANTILLAS[nombre]['hondo'], PLANTILLAS[nombre]['usar']
    segs = [(E[k], E[(k + 1) % 4], k, hondo[k]) for k in usar]
    segs += [((y0, z0), (y1, z1), 10 + j, h) for j, (y0, z0, y1, z1, h) in enumerate(PLANTILLAS[nombre]['extras'])]
    out = []
    for lado, sg in ((0, 1.0), (1, -1.0)):
        for (y0, z0), (y1, z1), k, hd in segs:
            L = math.hypot(y1 - y0, z1 - z0)
            ny, nz = (z1 - z0) / L, -(y1 - y0) / L
            for t in np.arange(paso / 2, L, paso):
                y, z = y0 + (y1 - y0) * t / L, z0 + (z1 - z0) * t / L
                out.append((sg * y, z, sg * ny, nz, lado, k, hd))
    return np.array(out)


OSCURA = {'galva': False, 'negro': True, 'ventanas': True}     # el tono de la tira de cada tipo
TONO_CORTE = 0.5                # tira / jaula: galva ~0.8–1, plástico negro ~0.2 (07-dic noche)


def _tono(gris, p, K, h_cam):
    """El gris de la base (la pata de la punta) sobre el de la jaula de arriba (z 0.30), en la pose p. Galva y negro
    tienen la misma forma: lo que los separa es el color (con la forma sola, la plantilla galva calzaba sobre una negra
    corrida 4 cm, 6 de 20)."""
    # la pata de la punta (|y| 0.41–0.48, z 0.03–0.13): toda base, en los tres tipos; un corrimiento de 4 cm no la saca
    # (con una tira de 3 cm a z 0.13, la pose equivocada caía en el caño, claro, y pasaba como galva)
    # Cada pata por separado (una pose corrida 14 cm ponía una pata en el piso claro y pasaba como galva): devuelve las
    # dos; el tipo pide que coincidan las dos
    out = []
    for sg in (1, -1):
        yy, zz = np.meshgrid(sg * np.linspace(0.41, 0.48, 4), np.linspace(0.03, 0.13, 6))
        med = []
        for ys, zs in ((yy.ravel(), zz.ravel()), (yy.ravel(), np.full(yy.size, 0.30))):
            B = np.zeros((len(ys), 7))
            B[:, 0], B[:, 1] = ys, zs
            u, v, _, _, X = _proy4(B, p, K, h_cam)
            val, ok = _bilineal(gris, u, v)
            med.append(float(np.median(val[ok])) if ok.sum() >= 6 else np.nan)
        out.append(med[0] / max(med[1], 1.0))
    return out


def _decide(B, c, ok):
    """¿Se ve la base? Lo que se pide (07-dic, noche): en CADA lado, y en los bordes horizontales y en los que no lo son
    (verticales y la V: dan el lateral y la escala), al menos VISTO_MIN de los puntos con contraste ≥ CONTRASTE_MIN
    (sin signo). Devuelve (pasa, la fracción mínima)."""
    visto = ok & (c >= CONTRASTE_MIN)
    horiz = np.abs(B[:, 3]) > 0.7
    grupos = [B[:, 4] == 0, B[:, 4] == 1, horiz, ~horiz]
    fr = [float(visto[g].mean()) if g.any() else 0.0 for g in grupos]
    return min(fr) >= VISTO_MIN, min(fr)


_CACHE = {}


def _pinhole(rgb, K, dist):
    """La imagen sin distorsión, con la misma K (si dist = 0, tal cual). Se ajusta en la imagen corregida (K paso 1)."""
    import cv2
    d = np.asarray(dist, float).ravel() if dist is not None else np.zeros(5)
    if not d.any():
        return rgb
    clave = ('und', rgb.shape, tuple(np.round(K.ravel(), 4)), tuple(np.round(d, 6)))
    if clave not in _CACHE:
        if len(d) == 4:
            _CACHE[clave] = cv2.fisheye.initUndistortRectifyMap(K, d.reshape(4, 1), np.eye(3), K, rgb.shape[1::-1],
                                                                cv2.CV_32FC1)
        else:
            _CACHE[clave] = cv2.initUndistortRectifyMap(K, d, None, K, rgb.shape[1::-1], cv2.CV_32FC1)
    mx, my = _CACHE[clave]
    return cv2.remap(rgb, mx, my, cv2.INTER_LINEAR)


def _proy4(B, p, K, h_cam):
    """Los puntos de la plantilla con la pose p = (d, lat, alt, rumbo rad) → píxeles (pinhole) y la normal en la imagen."""
    d, lat, alt, rb = p
    t = np.array([math.sin(rb), math.cos(rb)])
    nrm = np.array([t[1], -t[0]])                      # hacia adentro de la bahía
    X = d + B[:, 0] * t[0] + B[:, 6] * nrm[0]
    Y = lat + B[:, 0] * t[1] + B[:, 6] * nrm[1]
    Z = alt + B[:, 1]
    fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    u, v = cx - fx * Y / X, cy - fy * (Z - h_cam) / X
    e = 1e-3
    X2 = X + e * B[:, 2] * t[0]
    Y2 = Y + e * B[:, 2] * t[1]
    Z2 = Z + e * B[:, 3]
    du, dv = cx - fx * Y2 / X2 - u, cy - fy * (Z2 - h_cam) / X2 - v
    n = np.hypot(du, dv) + 1e-12
    return u, v, du / n, dv / n, X


def _bilineal(img, u, v):
    h, w = img.shape
    ok = (u >= 0) & (u < w - 1) & (v >= 0) & (v < h - 1)
    u0 = np.clip(np.floor(u).astype(int), 0, w - 2)
    v0 = np.clip(np.floor(v).astype(int), 0, h - 2)
    a, b = np.clip(u - u0, 0, 1), np.clip(v - v0, 0, 1)
    val = (img[v0, u0] * (1 - a) * (1 - b) + img[v0, u0 + 1] * a * (1 - b) + img[v0 + 1, u0] * (1 - a) * b
           + img[v0 + 1, u0 + 1] * a * b)
    return val, ok


def _puntaje(B, p, K, h_cam, gx, gy, libre):
    u, v, nu, nv, X = _proy4(B, p, K, h_cam)
    a, ok1 = _bilineal(gx, u, v)
    b, _ = _bilineal(gy, u, v)
    m, _ = _bilineal(libre, u, v)
    ok = ok1 & (X > 0.05) & (m > 0.5)
    g = np.abs(a * nu + b * nv)
    return g, ok


def _contraste(B, p, K, h_cam, gris, libre, paso=2.0):
    """El salto de gris a través de cada punto del borde, SIN SIGNO (oscuro o claro detrás, da igual)."""
    u, v, nu, nv, X = _proy4(B, p, K, h_cam)
    a, ok1 = _bilineal(gris, u + paso * nu, v + paso * nv)
    b, ok2 = _bilineal(gris, u - paso * nu, v - paso * nv)
    m, _ = _bilineal(libre, u, v)
    ok = ok1 & ok2 & (X > 0.05) & (m > 0.5)
    return np.abs(a - b), ok


def _refinar(B, p, K, h_cam, gx, gy, libre, iters=6, busca=4.0, g_min=4.0):
    """El fino (tipo RAPiD): cada punto de la plantilla busca sobre su normal en la imagen (±busca px) el pico de gradiente
    más fuerte, subpíxel; Gauss–Newton sobre (d, lat, alt, rumbo) con esas distancias perpendiculares; se repite. Los
    puntos sin pico (≥ g_min) o que no calzan (> 3σ) quedan afuera. (07-dic: sumar gradiente sobre la plantilla con
    Nelder–Mead tenía varios máximos y la distancia salía 5 cm larga.) Devuelve (p, residuo px, cuántos puntos)."""
    p = np.array(p, float)
    ts = np.arange(-busca, busca + 1e-9, 0.25)
    pasos = np.array([1e-3, 1e-4, 1e-4, 1e-4])
    res_rms, n_ok = np.inf, 0
    for it in range(iters):
        u, v, nu, nv, X = _proy4(B, p, K, h_cam)
        U = u[:, None] + ts[None, :] * nu[:, None]
        V = v[:, None] + ts[None, :] * nv[:, None]
        a, ok1 = _bilineal(gx, U.ravel(), V.ravel())
        b, _ = _bilineal(gy, U.ravel(), V.ravel())
        m, _ = _bilineal(libre, U.ravel(), V.ravel())
        gn = np.abs(a * np.repeat(nu, len(ts)) + b * np.repeat(nv, len(ts))) * (m > 0.5) * ok1
        gn = gn.reshape(len(B), len(ts))
        k = np.argmax(gn, 1)
        pico = gn[np.arange(len(B)), k]
        # subpíxel: la parábola por el pico y sus vecinos
        k1, k0, k2 = np.clip(k, 1, len(ts) - 2), np.clip(k - 1, 0, len(ts) - 1), np.clip(k + 1, 0, len(ts) - 1)
        y0, y1, y2 = gn[np.arange(len(B)), k0], gn[np.arange(len(B)), k1], gn[np.arange(len(B)), k2]
        den = y0 - 2 * y1 + y2
        with np.errstate(divide='ignore', invalid='ignore'):
            off = np.where(np.abs(den) > 1e-6, 0.5 * (y0 - y2) / den, 0.0)
        t = ts[k1] + np.clip(off, -0.5, 0.5) * 0.25
        ok = (pico >= g_min) & (k > 0) & (k < len(ts) - 1) & (X > 0.05)
        if it >= 2 and ok.sum() > 10:                       # robusto: afuera lo que no calza
            sig = 1.4826 * np.median(np.abs(t[ok])) + 0.05
            ok &= np.abs(t) < max(3 * sig, 0.5)
        if ok.sum() < 12:
            return p, np.inf, int(ok.sum())
        # el jacobiano numérico del corrimiento sobre la normal
        J = np.zeros((len(B), 4))
        for j in range(4):
            q = p.copy()
            q[j] += pasos[j]
            u2, v2, _, _, _ = _proy4(B, q, K, h_cam)
            J[:, j] = ((u2 - u) * nu + (v2 - v) * nv) / pasos[j]
        Jo, to = J[ok], t[ok]
        A = Jo.T @ Jo
        dp = np.linalg.solve(A + 1e-3 * np.diag(np.diag(A)) + 1e-9 * np.eye(4), Jo.T @ to)   # Levenberg–Marquardt
        tope = np.array([0.05 * p[0], 0.02, 0.02, math.radians(2)])                         # pasos chicos
        dp = np.clip(dp, -tope, tope)
        p = p + dp
        res_rms, n_ok = float(np.sqrt(np.mean((to - Jo @ dp) ** 2))), int(ok.sum())
        if np.all(np.abs(dp) < [1e-5, 1e-5, 1e-5, 1e-5]):
            break
    return p, res_rms, n_ok


def _fino(nom, p, K, h_cam, gx3, gy3, gx1, gy1, g1, libre):
    """El fino de un tipo desde p, y todo lo que decide: la fracción vista, la de los bordes propios, el tono."""
    B = _bordes_plantilla(nom)
    p, _, _ = _refinar(B, p, K, h_cam, gx3, gy3, libre, iters=6, busca=6.0, g_min=2.0)
    p, rms, n_pts = _refinar(B, p, K, h_cam, gx1, gy1, libre, iters=8, busca=3.0)
    c, ok = _contraste(B, p, K, h_cam, g1, libre)
    pasa, frac = _decide(B, c, ok)
    pr = np.isin(B[:, 5], PROPIOS[nom])
    propios = float((ok & (c >= CONTRASTE_MIN))[pr].mean()) if pr.any() else 0.0
    pasa = pasa and propios >= VISTO_MIN    # un tipo tiene que mostrar lo SUYO (la negra sobre una mixta: su V, 10 %)
    # y la silueta: las DOS puntas de la base (la galva corrida 14 cm sobre una mixta clara pasaba todo lo demás)
    visto = ok & (c >= CONTRASTE_MIN)
    for lado in (0, 1):
        sel = (B[:, 5] == 10) & (B[:, 4] == lado)
        if sel.any() and visto[sel].mean() < VISTO_MIN:
            pasa = False
    tonos = _tono(g1, p, K, h_cam)
    tono = float(np.nanmax(tonos)) if np.isfinite(tonos).any() else np.nan
    if nom in OSCURA and not all((t < TONO_CORTE) == OSCURA[nom] for t in tonos):
        pasa = False                     # el color de la base no es el de este tipo en las DOS patas (NaN: no se ve)
    g, okg = _puntaje(B, p, K, h_cam, gx1, gy1, libre)
    return dict(tipo=nom, p=p, contraste=frac, propios=propios, pasa=pasa, residuo_px=rms, puntos=n_pts, tono=tono,
                puntaje=float(g[okg].mean()) if okg.any() else 0.0)


def desentrelazar(img, campo=0):
    """L (17-dic): un solo campo de la analógica PAL (las filas pares, campo 0, o las impares, 1), con las filas que faltan
    interpoladas entre sus vecinas: la imagen queda del mismo tamaño y con la MISMA K (repetir cada fila, como hacía
    _fuente, corría la imagen media fila: 0.8 mm de altura a 1.25 m)."""
    h = img.shape[0]
    f = img[campo::2].astype(np.float32)
    pos = np.arange(campo, h, 2, dtype=np.float32)
    out = np.empty(img.shape, np.float32)
    filas = np.arange(h, dtype=np.float32)
    j = np.clip(np.searchsorted(pos, filas) - 1, 0, len(pos) - 2)
    a = np.clip((filas - pos[j]) / 2.0, 0.0, 1.0)
    a = a.reshape((-1,) + (1,) * (img.ndim - 1))
    out[:] = f[j] * (1 - a) + f[j + 1] * a
    return np.clip(out + 0.5, 0, 255).astype(img.dtype)


def montaje_virtual(img, K, yaw_g):
    """L (17-dic): la cámara girada yaw_g grados en la carcasa (+ = hacia la izquierda, +y) → la imagen de una cámara
    VIRTUAL en el mismo lugar, mirando derecho a lo largo de las uñas (una rotación pura: K_v R K⁻¹, exacta en pinhole).
    La K virtual es la misma con cx corrido, para que el eje de la física caiga en el medio y no se pierda campo. Devuelve
    (imagen, K_v, válido): válido = 1 donde la imagen virtual tiene datos de la física."""
    import cv2
    if not yaw_g:
        return img, K, None
    ps = math.radians(yaw_g)
    th = -ps                                         # alrededor del eje y de OpenCV (abajo): + gira el eje a +x (derecha)
    R = np.array([[math.cos(th), 0, math.sin(th)], [0, 1, 0], [-math.sin(th), 0, math.cos(th)]])
    Kv = K.astype(np.float64).copy()
    Kv[0, 2] = K[0, 2] + K[0, 0] * math.tan(ps)
    H = Kv @ R @ np.linalg.inv(K)
    w, h = img.shape[1], img.shape[0]
    out = cv2.warpPerspective(img, H, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    val = cv2.warpPerspective(np.ones((h, w), np.uint8), H, (w, h), flags=cv2.INTER_NEAREST, borderValue=0)
    return out, Kv, val


N_CANTOS = 5


def giro_de_unas(rgb, K, dist=None, yaw_max=25.0, pitch_max=8.0, devolver_lineas=False):
    """L (17-dic): el giro de la cámara respecto de las uñas, MEDIDO en la imagen. Los cantos largos de las dos uñas son
    paralelos al eje de las uñas: su punto de fuga está en u = cx + fx·tan(yaw), v = cy + fy·tan(cabeceo). Se buscan
    los segmentos rectos largos de la mitad de abajo (Canny + Hough), se elige el punto de fuga con RANSAC (los que
    pasan a menos de 1° de él) y se ajusta por mínimos cuadrados. Devuelve dict(yaw, cabeceo, n, residuo_grados) en
    grados (yaw + = la cámara mira a la izquierda, como montaje['yaw']) o None si no hay al menos 3 cantos que coincidan.
    Lo mejor: el pantógrafo retraído, nada encima de las uñas, contra el piso. En Gazebo (giro_unas.py): ≤ 0.10° de −6 a
    −14°, con y sin IBC adelante a 1.25–2 m."""
    import cv2
    img = _pinhole(rgb, K, dist if dist is not None else np.zeros(5))
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) if img.ndim == 3 else img
    h, w = g.shape
    ed = cv2.Canny(cv2.GaussianBlur(g, (5, 5), 1.2), 30, 90)
    ed[:int(0.45 * h)] = 0
    segs = cv2.HoughLinesP(ed, 1, np.pi / 720, 40, minLineLength=int(0.10 * w), maxLineGap=6)
    if segs is None:
        return None
    S = segs.reshape(-1, 4).astype(np.float64)
    fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    # solo los que pueden ir al punto de fuga: no horizontales (las caras de la tarima y la línea del piso)
    ang = np.degrees(np.arctan2(S[:, 3] - S[:, 1], S[:, 2] - S[:, 0]))
    S = S[np.abs(np.sin(np.radians(ang))) > 0.25]
    if len(S) < 3:
        return None
    L = np.cross(np.c_[S[:, :2], np.ones(len(S))], np.c_[S[:, 2:], np.ones(len(S))])
    L /= np.linalg.norm(L[:, :2], axis=1, keepdims=True)
    largo = np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1])
    mid = 0.5 * (S[:, :2] + S[:, 2:])

    def desvio(vp):                                   # el ángulo entre cada segmento y la recta medio → vp, grados
        d = vp[None, :] - mid
        a1 = np.arctan2(d[:, 1], d[:, 0])
        a2 = np.arctan2(S[:, 3] - S[:, 1], S[:, 2] - S[:, 0])
        x = np.abs((a1 - a2 + np.pi / 2) % np.pi - np.pi / 2)
        return np.degrees(x)

    def valido(vp):
        return (abs(math.degrees(math.atan2(vp[0] - cx, fx))) <= yaw_max and
                abs(math.degrees(math.atan2(vp[1] - cy, fy))) <= pitch_max)
    mejor, mejor_n = None, 0
    rng = np.random.default_rng(0)
    for _ in range(min(400, len(S) * (len(S) - 1) // 2 * 2)):
        i, j = rng.choice(len(S), 2, replace=False)
        p = np.cross(L[i], L[j])
        if abs(p[2]) < 1e-9:
            continue
        vp = p[:2] / p[2]
        if not valido(vp):
            continue
        dv = desvio(vp)
        n = float(largo[dv < 1.0].sum())
        if n > mejor_n:
            mejor, mejor_n = vp, n
    if mejor is None:
        return None
    for _ in range(3):                                # mínimos cuadrados: a·u + b·v + c = 0 para los que coinciden
        ok = desvio(mejor) < 1.0
        if ok.sum() < 3:
            return None
        A = L[ok, :2] * largo[ok, None]
        b = -L[ok, 2] * largo[ok]
        mejor = np.linalg.lstsq(A, b, rcond=None)[0]
    ok = desvio(mejor) < 1.0
    # (con las uñas metidas en la base, a 0.6 m, quedaban 3–4 cantos y el giro salía 5–14° mal: se piden 5)
    if ok.sum() < N_CANTOS or not valido(mejor):
        return None
    out = dict(yaw=math.degrees(math.atan2(mejor[0] - cx, fx)), cabeceo=math.degrees(math.atan2(mejor[1] - cy, fy)),
               n=int(ok.sum()), residuo_grados=float(np.median(desvio(mejor)[ok])))
    if devolver_lineas:
        out['segmentos'] = S[ok]
    return out


def detectar(rgb, K, dist, h_cam, plantillas=None, devolver_todo=False, d_rango=None, alt_rango=None, montaje=None):
    """K §6: la base por lo que se ve de su FORMA. Devuelve dict(distancia, lateral, altura, rumbo, n=2, tipo,
    contraste, puntaje) o None. altura = el fondo de la entrada respecto del fondo de la uña (al entrar: −0.022).
    d_rango = (d_min, d_max): dónde buscar la cara. En MIDE el programa sabe que está a ~1.25 ± 0.1 (la línea y
    APROXIMA): se pasa. Sin él busca de 0.35 a 2.2 m, y una base de bordes casi todos horizontales (la mixta) calza
    también más chica contra las barras de la jaula (07-dic noche: +85 cm).
    montaje = dict(y=…, yaw=…) (L, 17-dic): la cámara corrida y (m, + izquierda) del medio de las uñas y girada yaw (°,
    + hacia la izquierda) dentro de la carcasa, como la de fábrica (sobre una uña, el lente a 10° hacia la otra). Se
    pasa a una cámara virtual derecha (montaje_virtual) y el lateral sale respecto del MEDIO DE LAS UÑAS. Sin montaje:
    centrada y derecha (la C920 de I/K)."""
    y_cam = float((montaje or {}).get('y', 0.0))
    yaw_g = float((montaje or {}).get('yaw', 0.0))
    d_rango = d_rango or D_RANGO
    # alt_rango: lo mismo para la altura (la que devuelve: el fondo de la entrada respecto del fondo de la uña). En MIDE
    # el nivel se sabe a ± 4 cm: el alias de la galva (la entrada contra el caño, +6 cm) queda afuera
    import cv2
    img = _pinhole(rgb, K, dist)
    img, K, valido = montaje_virtual(img, K, yaw_g)
    gris = (cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) if img.ndim == 3 else img).astype(np.float32)
    g1 = cv2.GaussianBlur(gris, (0, 0), 1.0)
    gx1, gy1 = cv2.Sobel(g1, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(g1, cv2.CV_32F, 0, 1, ksize=3) / 8
    g3 = cv2.GaussianBlur(gris, (0, 0), 3.0)
    gx3, gy3 = cv2.Sobel(g3, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(g3, cv2.CV_32F, 0, 1, ksize=3) / 8
    mu = mascara_unas(gris.shape, K, np.zeros(5), h_cam, y_cam)
    libre = (cv2.dilate(mu, np.ones((7, 7), np.uint8)) == 0).astype(np.float32)
    if valido is not None:                           # el borde de lo que la cámara física no ve no es un borde
        libre *= cv2.erode(valido, np.ones((9, 9), np.uint8)).astype(np.float32)
    fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    # el grueso, a media resolución (07-dic: a resolución completa tardaba 3.5 s por cuadro, casi todo en filter2D)
    R = 2
    gxR, gyR = gx3[::R, ::R].copy(), gy3[::R, ::R].copy()
    libreR = libre[::R, ::R].copy()
    H, W = gxR.shape
    fxR, fyR, cxR, cyR = fx / R, fy / R, cx / R, cy / R
    cand = []
    for nom in (plantillas or TIPOS_RETHINK):
        B = _bordes_plantilla(nom)
        # 1 · grueso, sin rumbo: para cada distancia la plantilla es una copia escalada; el puntaje sobre todas las
        # traslaciones es una correlación (filter2D) del gradiente en la normal de cada borde, por la plantilla dibujada
        mejor = None
        n_esc = max(6, int(round(24 * math.log(d_rango[1] / d_rango[0]) / math.log(D_RANGO[1] / D_RANGO[0]))))
        escalas = list(np.geomspace(*d_rango, n_esc))
        refinado = False
        while escalas:
            d = escalas.pop(0)
            Xp = d + B[:, 6]
            du, dv = -fxR * B[:, 0] / Xp, -fyR * B[:, 1] / Xp
            # (con hondo, la referencia en v depende de la profundidad: se corrige abajo con el v de un punto de la cara)
            # (el kernel incluye el punto de referencia, que puede quedar fuera de la plantilla: el piso de la base)
            u0, v0 = int(math.floor(min(du.min(), 0))) - 2, int(math.floor(min(dv.min(), 0))) - 2
            kw, kh = int(math.ceil(max(du.max(), 0))) - u0 + 3, int(math.ceil(max(dv.max(), 0))) - v0 + 3
            if kw > 2 * W or kh > 2 * H:
                continue
            mapa = np.zeros((H, W), np.float32)
            for ny_, nz_ in {(round(a, 4), round(b, 4)) for a, b in B[:, 2:4]}:
                sel = (np.round(B[:, 2], 4) == ny_) & (np.round(B[:, 3], 4) == nz_)
                nu, nv = -ny_, -nz_
                # saturado: cada borde vale parecido (sin esto la silueta, de contraste 134, mandaba sobre las ventanas
                # de la mixta, de 8, y el grueso caía 5 cm corrido; 07-dic noche)
                G = np.minimum(np.abs(gxR * nu + gyR * nv), G_SAT) * libreR
                ker = np.zeros((kh, kw), np.float32)
                for a_, b_ in zip(du[sel] - u0, dv[sel] - v0):
                    ia, ib = int(a_), int(b_)
                    fa, fb = a_ - ia, b_ - ib
                    ker[ib, ia] += (1 - fa) * (1 - fb)
                    ker[ib, ia + 1] += fa * (1 - fb)
                    ker[ib + 1, ia] += (1 - fa) * fb
                    ker[ib + 1, ia + 1] += fa * fb
                mapa += cv2.filter2D(G, -1, ker, anchor=(-u0, -v0), borderType=cv2.BORDER_CONSTANT)
            mapa /= len(B)
            # el punto de referencia (y 0, z 0: el medio del piso de la base) → lateral y altura; fuera de rango, nada
            uu = np.arange(W, dtype=np.float32)
            vv = np.arange(H, dtype=np.float32)
            lat = (cxR - uu) * d / fxR
            # el punto de referencia en la imagen está en v = cy − fy (alt − h)/d (la cara), pero los puntos hondos
            # caen en cy − fy (alt + z − h)/(d + hondo): el kernel los puso en −fy z/(d+hondo) respecto de la referencia,
            # y les falta − fy (alt − h)(1/(d+hondo) − 1/d): pequeño (≤ 2 px con 0.15 de hondo); lo arregla el fino
            alt = h_cam - (vv - cyR) * d / fyR
            mapa[:, np.abs(lat + y_cam) > LAT_MAX] = 0
            a0, a1 = (alt_rango[0] - PLANTILLAS[nom]['fondo'], alt_rango[1] - PLANTILLAS[nom]['fondo']) if alt_rango \
                else ALT_RANGO
            mapa[(alt < a0) | (alt > a1), :] = 0
            k = int(np.argmax(mapa))
            if mejor is None or mapa.flat[k] > mejor[0]:
                vk, uk = divmod(k, W)
                mejor = (float(mapa.flat[k]), d, float(lat[uk]), float(alt[vk]))
            if not escalas and not refinado and mejor is not None:
                # segunda pasada: escalas finas alrededor de la mejor (el paso de 8 % dejaba el fino en el otro canto
                # de la tira)
                refinado = True
                paso = (d_rango[1] / d_rango[0]) ** (1 / max(1, n_esc - 1))
                escalas = list(mejor[1] * paso ** np.linspace(-1, 1, 9))
        if mejor is None:
            continue
        if os.environ.get('UNAS_DEBUG'):
            print('  grueso', nom, [round(x, 4) for x in mejor])
        # 2 · fino, con rumbo: los bordes, primero en la imagen suavizada (σ 3, busca lejos), después en la nítida
        cand.append(_fino(nom, np.array([mejor[1], mejor[2], mejor[3], 0.0]), K, h_cam, gx3, gy3, gx1, gy1, g1, libre))
    # 3 · cada tipo, también desde la pose que hallaron los otros (comparten la silueta: el grueso de uno a veces cae
    # bien donde el de otro no; 07-dic noche, mixta 0: el fino de la mixta quedaba a 1 cm y veía el 30 %)
    for k, c in enumerate(list(cand)):
        for o in cand[:]:
            if o['tipo'] == c['tipo'] or np.allclose(o['p'][:3], c['p'][:3], atol=0.005):
                continue
            c2 = _fino(c['tipo'], o['p'].copy(), K, h_cam, gx3, gy3, gx1, gy1, g1, libre)
            if (c2['propios'], c2['contraste']) > (cand[k]['propios'], cand[k]['contraste']):
                cand[k] = c2
    if devolver_todo:
        return cand
    ok = [c for c in cand if c['pasa'] and d_rango[0] - 0.03 <= c['p'][0] <= d_rango[1] + 0.03
          and (alt_rango is None or alt_rango[0] - 0.01 <= c['p'][2] + PLANTILLAS[c['tipo']]['fondo'] <= alt_rango[1] + 0.01)
          and abs(c['p'][1] + y_cam) <= LAT_MAX and abs(math.degrees(c['p'][3])) < 15]
    if not ok:
        return None
    # el tipo: el que ve más de sus bordes (galva y negro tienen la misma forma: el puntaje medio elegía la galva sobre
    # una negra, 07-dic noche); a igualdad, el puntaje
    c = max(ok, key=lambda c: (round(c['propios'], 2), round(c['contraste'], 2), c['puntaje']))
    d, lat, alt, rb = c['p']
    return dict(distancia=float(d), lateral=float(lat + y_cam), altura=float(alt + PLANTILLAS[c['tipo']]['fondo']),
                rumbo=float(math.degrees(rb)), sep=None, n=2, tipo=c['tipo'], contraste=c['contraste'],
                puntaje=c['puntaje'], residuo_px=c['residuo_px'])


def detectar_marca(rgb, K, dist, h_cam, marca, girar=False):
    """I paso 3 (11-dic): la alternativa CON marca. Una ArUco (DICT_4X4_50) pegada en el RACK, no en la carga: en la cara de
    la viga bajo la posición (N2+) o en el poste del costado (N1, solo se ve con el pantógrafo retraído).
    marca = dict(id, L, ref): ref = (dx, dy, dz) desde el centro de la marca al punto que mide `detectar` (la cara de la
    tarima, en el medio de la posición, a la altura del fondo de la entrada), en el marco del rack (x hacia adentro de la
    bahía, y a la izquierda mirando desde el pasillo, z arriba). Sale con las mismas claves que `detectar`.
    OJO: mide DÓNDE ESTÁ EL RACK, no la carga. Un IBC corrido en su posición, o metido más al fondo, no lo ve.
    girar=False (lo de por omisión, 11-dic): la referencia se suma SIN la rotación de la marca, como si el rack estuviera
    paralelo a las uñas (la línea lo deja a ±1°). La rotación de una marca de 30–40 px sale mal (2–35°) y con un brazo de
    0.68 m (el poste en N1) se volvía 30 cm de lateral. El rumbo que devuelve es el de la marca, solo informativo."""
    import cv2
    gris = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) if rgb.ndim == 3 else rgb
    par = cv2.aruco.DetectorParameters()
    par.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), par)
    esq, ids, _ = det.detectMarkers(gris)
    if ids is None or marca['id'] not in ids.ravel():
        return None
    c = esq[list(ids.ravel()).index(marca['id'])].reshape(4, 2).astype(np.float64)
    L = marca['L']
    obj = np.array([[-L / 2, L / 2, 0], [L / 2, L / 2, 0], [L / 2, -L / 2, 0], [-L / 2, -L / 2, 0]], np.float64)
    ok, rv, tv = cv2.solvePnP(obj, c, K, np.asarray(dist, np.float64).ravel(), flags=cv2.SOLVEPNP_IPPE_SQUARE)
    if not ok:
        return None
    R, _ = cv2.Rodrigues(rv)
    # el marco de la marca: x a la derecha mirándola desde el pasillo (= −y del rack), y arriba (= z), z hacia el pasillo
    # (= −x). El punto de referencia en la marca, y de ahí a la cámara (OpenCV: x derecha, y abajo, z adelante)
    dx, dy, dz = marca['ref']
    # sin girar: la referencia en el marco de la cámara con el rack paralelo (x del rack = z, y = −x, z = −y de OpenCV)
    P = (R @ np.array([-dy, dz, -dx]) if girar else np.array([-dy, -dz, dx])) + tv.ravel()
    # la cara, de derecha a izquierda (+y del rack = −x de la marca), en el marco de las uñas (x adelante, y izq, z arriba)
    v = R @ np.array([-1.0, 0.0, 0.0])
    vx, vy = v[2], -v[0]
    return dict(distancia=float(P[2]), lateral=float(-P[0]), altura=float(-P[1] + h_cam),
                rumbo=float(math.degrees(math.atan2(vx, vy))), sep=None, n=2, tipo='aruco',
                px=float(np.mean(np.linalg.norm(c - np.roll(c, 1, axis=0), axis=1))))


# ── en vivo / video ─────────────────────────────────────────────────────────────────────────────────────────
def _fuente(args):
    import cv2
    if args.video:
        if os.path.isdir(args.video):
            fs = sorted(os.path.join(args.video, x) for x in os.listdir(args.video)
                        if x.lower().endswith(('.png', '.jpg', '.jpeg')))
            for fn in fs:
                yield cv2.imread(fn)
            return
        cap = cv2.VideoCapture(args.video)
    else:
        cap = cv2.VideoCapture(args.cam, cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY)
        if args.res:
            w, h = (int(x) for x in args.res.split('x'))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        if args.desentrelazar:                               # la analógica: un solo campo (L: interpolado, sin correrse)
            bgr = desentrelazar(bgr, 0)
        yield bgr
    cap.release()


def main():
    import argparse
    import csv
    import cv2
    ap = argparse.ArgumentParser()
    ap.add_argument('--vivo', action='store_true')
    ap.add_argument('--video', default=None)
    ap.add_argument('--calib', default=None, help='el .npz de calibrar_camara.py (sin él: --hfov, pinhole)')
    ap.add_argument('--hfov', type=float, default=None, help='sin calibración: HFOV en grados (pinhole ideal)')
    ap.add_argument('--fy-fx', type=float, default=1.0, help='sin calibración: fy/fx (PAL 4:3 en 720×576: 1.0667)')
    ap.add_argument('--cam', type=int, default=0)
    ap.add_argument('--res', default='640x480')
    ap.add_argument('--h', type=float, default=0.15, help='la cámara sobre el FONDO de la uña, m (I: 0.15)')
    ap.add_argument('--d-esperada', type=float, default=None,
                    help='dónde se espera la cara (m): busca ± 0.15 (en MIDE, ~1.25). Sin esto, de 0.35 a 2.2')
    ap.add_argument('--alt-esperada', type=float, default=None,
                    help='la entrada respecto del fondo de la uña (m, al entrar −0.022): busca ± 0.045')
    ap.add_argument('--desentrelazar', action='store_true')
    ap.add_argument('--montaje-y', type=float, default=0.0,
                    help='la cámara corrida del medio de las uñas, m (+ izquierda); la de fábrica: 0.235 sobre una uña')
    ap.add_argument('--yaw', type=float, default=0.0,
                    help='el lente girado en la carcasa, ° (+ izquierda). MEDIRLO con --giro: 1° mal = 2.2 cm de lateral')
    ap.add_argument('--giro', action='store_true',
                    help='solo mide el giro del lente por el punto de fuga de las uñas (pantógrafo adentro, uñas libres)')
    ap.add_argument('--csv', default=None)
    ap.add_argument('--sin-ventana', action='store_true')
    a = ap.parse_args()
    if not (a.vivo or a.video):
        print(__doc__)
        return
    K = dist = None
    if a.calib:
        d = np.load(a.calib, allow_pickle=True)
        K, dist = d['camera_matrix'], d['dist_coeffs'].ravel()
    fh = open(a.csv, 'w', newline='', encoding='utf-8') if a.csv else None
    w = csv.writer(fh) if fh else None
    if w:
        w.writerow(['t_s', 'huecos', 'lateral_cm', 'altura_cm', 'rumbo_grados', 'distancia_m', 'sep_cm', 'residuo_px'])
    t0, n, nd = time.time(), 0, 0
    giros = []
    for bgr in _fuente(a):
        if K is None:
            hh, ww = bgr.shape[:2]
            fx = (ww / 2) / math.tan(math.radians((a.hfov or 60) / 2))
            K, dist = np.array([[fx, 0, ww / 2], [0, fx * a.fy_fx, hh / 2], [0, 0, 1.0]]), np.zeros(5)
        if a.giro:
            g = giro_de_unas(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), K, dist)
            n += 1
            nd += g is not None
            if g:
                giros.append(g['yaw'])
            txt = 'sin uñas' if not g else f"giro {g['yaw']:+.2f}° · cabeceo {g['cabeceo']:+.2f}° · {g['n']} cantos"
            print(txt + (f'   (mediana {np.median(giros):+.2f}° de {len(giros)})' if giros else ''))
            continue
        r = detectar(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), K, dist, a.h, montaje=dict(y=a.montaje_y, yaw=a.yaw),
                     d_rango=None if a.d_esperada is None else (a.d_esperada - 0.15, a.d_esperada + 0.15),
                     alt_rango=None if a.alt_esperada is None else (a.alt_esperada - 0.045, a.alt_esperada + 0.045))
        n += 1
        nd += r is not None
        txt = 'sin huecos'
        if r:
            txt = (f"{r['n']} hueco(s) · lateral {100 * r['lateral']:+.1f} cm · altura {100 * r['altura']:+.1f} cm · "
                   f"rumbo {'—' if r['rumbo'] is None else format(r['rumbo'], '+.2f') + '°'} · "
                   f"distancia {r['distancia']:.3f} m")
        if w:
            w.writerow([f'{time.time() - t0:.3f}', 0 if not r else r['n'],
                        '' if not r else f"{100 * r['lateral']:.2f}", '' if not r else f"{100 * r['altura']:.2f}",
                        '' if not r or r['rumbo'] is None else f"{r['rumbo']:.3f}",
                        '' if not r else f"{r['distancia']:.4f}", '' if not r or r['sep'] is None else f"{100 * r['sep']:.1f}",
                        '' if not r else f"{r['residuo_px']:.2f}"])
        if not a.sin_ventana:
            vis = bgr.copy()
            for esq, bb in candidatos(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), K, dist, a.h):
                for u, v in esq:
                    cv2.circle(vis, (int(round(u)), int(round(v))), 4, (0, 255, 0), 2)
            cv2.putText(vis, txt, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
            cv2.imshow('camara_unas', vis)
            if cv2.waitKey(1) & 0xFF in (27, ord('q')):
                break
        else:
            print(txt)
    if fh:
        fh.close()
    print(f'{n} cuadros, {nd} con huecos')


if __name__ == '__main__':
    main()

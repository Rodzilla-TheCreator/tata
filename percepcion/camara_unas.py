#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · camara_unas.py — la cámara de las uñas: los dos huecos de la tarima del IBC, SIN marcas (encargo I, 07-dic-2026).

    py percepcion\\camara_unas.py --vivo --calib percepcion\\calib_unas_<res>.npz [--cam 0] [--h 0.10] [--csv x.csv]
    python3 percepcion/camara_unas.py --video <archivo o carpeta> --calib <npz> [--h 0.10]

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


def mascara_unas(shape, K, dist, h_cam):
    """Dónde caen las dos uñas en la imagen (la caja de cada una, proyectada)."""
    import cv2
    m = np.zeros(shape[:2], np.uint8)
    u = UNAS
    for s in (1, -1):
        P = []
        for x in (u['x0'], u['x0'] + u['largo']):
            for y in (s * u['y'] - u['ancho'] / 2, s * u['y'] + u['ancho'] / 2):
                for z in (0.0, u['alto']):
                    P.append((-y, -(z - h_cam), x))          # al marco óptico (x derecha, y abajo, z adelante)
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


def detectar(rgb, K, dist, h_cam, sep0=0.47):
    """Los dos huecos (o uno) de la tarima. None si no hay ninguno que cierre."""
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
        if args.desentrelazar:                               # la analógica: una sola media imagen, duplicada
            bgr = np.repeat(bgr[::2], 2, axis=0)[:bgr.shape[0]]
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
    ap.add_argument('--cam', type=int, default=0)
    ap.add_argument('--res', default='640x480')
    ap.add_argument('--h', type=float, default=0.10, help='la cámara sobre el FONDO de la uña, m')
    ap.add_argument('--desentrelazar', action='store_true')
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
    for bgr in _fuente(a):
        if K is None:
            hh, ww = bgr.shape[:2]
            fx = (ww / 2) / math.tan(math.radians((a.hfov or 60) / 2))
            K, dist = np.array([[fx, 0, ww / 2], [0, fx, hh / 2], [0, 0, 1.0]]), np.zeros(5)
        r = detectar(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), K, dist, a.h)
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

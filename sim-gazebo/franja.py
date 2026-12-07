#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · franja.py — seguir la franja amarilla que YA ESTÁ pintada en RETHINK (encargo H, 07-dic-2026).

    python3 sim-gazebo/franja.py --ruedas       # paso 1a: ¿alguna rueda pisa la franja? (todas las maniobras del turno)
    python3 sim-gazebo/franja.py --camara       # paso 1b: la cámara oblicua, barrido de altura e inclinación

LA FRANJA (campo/rethink/IMG_0209_pasillo.jpg): una franja amarilla continua al pie de cada cara de rack, delante de los
protectores naranja de los postes. NADA DE ESTO ESTÁ MEDIDO: el borde interior y_f (distancia del centro del pasillo al
borde del lado del pasillo) va de 1.35 a 1.47, el ancho de 8 a 10 cm. Los protectores: una caja delante de cada poste,
supuesta de 20 cm a lo largo, 45 cm de alto, su cara a 3 cm por fuera de la franja.

Marco: el de sim/linea.html (linea.py): el centro del pasillo en y = 0, las caras en ±1.50, el primer poste en x = 0.
"""
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import linea as LN                                             # noqa: E402
from linea import RUEDAS, YCAR, correr                          # noqa: E402
import turno_carril as TC                                       # noqa: E402

YF_RANGO, YF_NOM = (1.35, 1.47), 1.42           # borde interior de la franja (SIN MEDIR: estimado de la foto)
W_RANGO, W_NOM = (0.08, 0.10), 0.10             # ancho (SIN MEDIR)
DESVIO = 0.06                                   # lo que el equipo puede correrse de su carril y aún así leerla
PROT_LX, PROT_H, PROT_GAP = 0.20, 0.45, 0.03    # el protector naranja: SUPUESTO
CAM_X, CAM_Y = -0.45, 0.68                      # la columna fija (G paso 7)
PATA_Y = 1.315 / 2


# ── 1a · las ruedas contra la franja ──────────────────────────────────────────────────────────────────────────
def todas_las_maniobras():
    """Las del turno por carril (turno_carril.maniobras: bahías a/b de los dos lados en los dos sentidos, zonas,
    VUELTA, cambios de carril) más el tránsito recto por los dos carriles."""
    man = list(TC.maniobras())
    for lado in 'LR':
        for th in (0.0, math.pi):
            man.append((f'tránsito {lado} θ{int(math.degrees(th))}',
                        [(x, YCAR[lado], th) for x in np.arange(TC.TRAMO[0], TC.TRAMO[1], 0.02)]))
    return man


def ruedas_mundo(poses):
    P = np.array(poses)
    out = {}
    for nom, wx_, wy_, ancho in RUEDAS:
        c, s = np.cos(P[:, 2]), np.sin(P[:, 2])
        out[nom] = (P[:, 0] + wx_ * c - wy_ * s, P[:, 1] + wx_ * s + wy_ * c, max(ancho, 0.12) / 2)
    return out


def en_rack(x):
    """¿Hay rack (y franja) a esa x? Los dos tramos de bahías; no en el hueco ni en las zonas (lado R)."""
    P = LN.POSTES
    return ((x >= P[0]) & (x <= P[LN.N1] + LN.POSTE)) | ((x >= P[LN.N1 + 1]) & (x <= P[-1] + LN.POSTE))


def prueba_ruedas():
    man = todas_las_maniobras()
    print(f'{len(man)} maniobras · la franja: borde interior |y| = y_f (de {YF_RANGO[0]} a {YF_RANGO[1]}), hacia afuera')
    print('holgura = |y| del borde interior − (|y| de la rueda + su medio ancho, mín 6 cm). Negativa: la pisa.\n')
    peor_g = {}
    filas = []
    for nom, poses in man:
        W = ruedas_mundo(poses)
        for rn, (wx, wy, r) in W.items():
            m = en_rack(wx)
            if not m.any():
                continue
            h = np.abs(wy[m]) + r                        # el borde exterior de la rueda, en |y|
            k = int(np.argmax(h))
            filas.append((nom, rn, float(h[k]), float(wx[m][k]), float(wy[m][k])))
    filas.sort(key=lambda f: -f[2])
    print('las 12 maniobras-rueda que más se acercan (|y| exterior de la rueda, donde hay rack):')
    for nom, rn, h, x, y in filas[:12]:
        print(f'  {nom:22s} {rn:11s} llega a |y| {h:.3f} (x {x:6.2f}, y {y:+.3f}) · holgura a y_f 1.35: '
              f'{100 * (1.35 - h):+5.1f} cm · a 1.42: {100 * (1.42 - h):+5.1f} cm')
    h_max = filas[0][2]
    for rn in [r[0] for r in RUEDAS]:
        hs = [f for f in filas if f[1] == rn]
        if hs:
            print(f'  {rn:11s}: máx |y| exterior {hs[0][2]:.3f} en «{hs[0][0]}»')
    print(f'\n→ la rueda que más se abre llega a |y| {h_max:.3f}. Con la franja a y_f ≥ {h_max:.3f} ninguna rueda la pisa '
          f'(margen a 1.35: {100 * (1.35 - h_max):+.1f} cm).')
    # las zonas (sin rack): por si la franja sigue
    zona = []
    for nom, poses in man:
        W = ruedas_mundo(poses)
        for rn, (wx, wy, r) in W.items():
            m = ~en_rack(wx)
            if m.any():
                zona.append((float((np.abs(wy[m]) + r).max()), nom, rn))
    zona.sort(reverse=True)
    print(f'   fuera del rack (zonas de carga/descarga y el hueco), la que más se abre: |y| {zona[0][0]:.3f} '
          f'(«{zona[0][1]}», {zona[0][2]}): ahí no hay franja que seguir; si la hubiera, la pisa.')
    return filas


# ── 1b · la cámara oblicua ───────────────────────────────────────────────────────────────────────────────────
def cargar_cam(nombre):
    d = np.load(os.path.join(RAIZ, 'percepcion', f'calib_{nombre}_640x480.npz'), allow_pickle=True)
    return d['camera_matrix'], d['dist_coeffs'].ravel()


CAMS = {'C920': cargar_cam('c920'), 'GENERAL': cargar_cam('trasera')}


def pose_cam(h, alfa, xc=CAM_X, yc=CAM_Y):
    """La cámara izquierda: en (xc, yc, h) del marco del equipo, mirando hacia afuera (+y) y abajo, alfa bajo la
    horizontal. Devuelve (R, C): R lleva del marco del equipo al de la cámara (x imagen = +x equipo, y imagen abajo)."""
    a = math.radians(alfa)
    z = np.array([0.0, math.cos(a), -math.sin(a)])
    x = np.array([1.0, 0.0, 0.0])
    y = np.cross(z, x)
    return np.vstack([x, y, z]), np.array([xc, yc, h])


def proyectar(P, R, C, K, dist):
    """P (n, 3) en el marco del equipo → (u, v) en px, y la máscara de 'delante de la cámara'."""
    import cv2
    Pc = (R @ (np.asarray(P, float) - C).T).T
    delante = Pc[:, 2] > 0.02
    uv = np.full((len(P), 2), np.nan)
    # fuera de la imagen el polinomio de distorsión se dobla (k3 −0.48 en la GENERAL) y mete adentro puntos de afuera:
    # qué se ve lo decide la proyección IDEAL (con 10 % de holgura); la distorsión solo para dónde cae lo que sí se ve
    with np.errstate(divide='ignore', invalid='ignore'):
        ui = K[0, 0] * Pc[:, 0] / Pc[:, 2] + K[0, 2]
        vi = K[1, 1] * Pc[:, 1] / Pc[:, 2] + K[1, 2]
    delante &= (ui > -64) & (ui < 704) & (vi > -48) & (vi < 528)
    if delante.any():
        rv = np.zeros(3)
        uv[delante] = cv2.projectPoints(Pc[delante].reshape(-1, 1, 3), rv, rv, K, dist)[0].reshape(-1, 2)
    return uv, delante


def dentro(uv, borde=15):
    return (uv[:, 0] >= borde) & (uv[:, 0] <= 640 - borde) & (uv[:, 1] >= borde) & (uv[:, 1] <= 480 - borde)


def evaluar(cam, h, alfa, yf=YF_NOM, w=W_NOM, xc=CAM_X, yc=CAM_Y, rumbo=0.0):
    """Lo que ve la cámara de la franja, con el equipo en su carril (eje en YCAR L) ± DESVIO.
    En el marco del equipo la franja está a d = yf − YCAR − (0 | desvío) del eje."""
    K, dist = CAMS[cam]
    R, C = pose_cam(h, alfa, xc, yc)
    ycar = YCAR['L']
    out = dict(cam=cam, h=h, alfa=alfa)
    # ¿entra la franja completa (los dos bordes) con ±6 cm de desvío? En la columna de la cámara (x = xc)
    ok = True
    for dv in (-DESVIO, 0.0, DESVIO):
        for borde in (yf, yf + w):
            yb = borde - ycar - dv
            xs = xc + np.linspace(-0.05, 0.05, 3)
            th = math.radians(rumbo)
            P = np.c_[xs * math.cos(th) - yb * math.sin(th) * 0 + 0 * xs, np.full(3, yb), np.zeros(3)]
            uv, dl = proyectar(P, R, C, K, dist)
            ok &= bool((dl & dentro(uv)).all())
    out['entra'] = ok
    # px por cm del ancho de la franja (desvío 0), en el centro de la imagen a lo largo
    yb0, yb1 = yf - ycar, yf + w - ycar
    uv, dl = proyectar(np.array([[xc, yb0, 0], [xc, yb1, 0]]), R, C, K, dist)
    out['px_cm'] = float(np.hypot(*(uv[1] - uv[0])) / (100 * w)) if dl.all() else 0.0
    out['dist'] = float(np.linalg.norm(np.array([xc, (yb0 + yb1) / 2, 0]) - C))
    # cuánta franja a lo largo entra (en el centro del ancho)
    xs = np.linspace(xc - 2, xc + 2, 801)
    uv, dl = proyectar(np.c_[xs, np.full_like(xs, (yb0 + yb1) / 2), np.zeros_like(xs)], R, C, K, dist)
    v = dl & dentro(uv, 5)
    out['largo'] = float(xs[v].max() - xs[v].min()) if v.any() else 0.0
    # el protector: su cara (a lo largo PROT_LX, de 0 a PROT_H de alto), centrado en la x de la cámara
    yp = yf + w + PROT_GAP - ycar
    gx, gz = np.meshgrid(np.linspace(xc - PROT_LX / 2, xc + PROT_LX / 2, 9), np.linspace(0, PROT_H, 10))
    uv, dl = proyectar(np.c_[gx.ravel(), np.full(gx.size, yp), gz.ravel()], R, C, K, dist)
    vis = (dl & dentro(uv, 0)).reshape(gz.shape)
    out['prot'] = float(vis.mean())
    out['prot_alto'] = float(gz[:, 4][vis[:, 4]].max()) if vis[:, 4].any() else 0.0     # alto visto en su centro
    # lateral visto del piso en la columna de la cámara (dónde empieza y dónde termina)
    ys = np.linspace(0.0, 3.0, 3001)
    uv, dl = proyectar(np.c_[np.full_like(ys, xc), ys, np.zeros_like(ys)], R, C, K, dist)
    v = dl & dentro(uv, 0)
    out['piso_y'] = (float(ys[v].min() + yc - yc), float(ys[v].max())) if v.any() else (np.nan, np.nan)
    return out


def prueba_camara():
    print('La cámara izquierda en la columna fija (x −0.45, y +0.68), mirando hacia afuera y abajo; el equipo en el carril L '
          f'(eje en y {YCAR["L"]:+.3f}).')
    print(f'La franja, en el marco del equipo: de y_f − {YCAR["L"]:.3f} a y_f + w − {YCAR["L"]:.3f}, ± {100 * DESVIO:.0f} cm de desvío.')
    print('«entra»: los dos bordes de la franja en la imagen (15 px de borde) con el desvío, PARA TODO el rango de y_f y w '
          'sin medir.\n')
    res = []
    for cam in CAMS:
        for h in np.arange(0.25, 0.601, 0.05):
            for alfa in range(20, 91, 2):
                e_all = all(evaluar(cam, h, alfa, yf, w)['entra'] for yf in YF_RANGO for w in W_RANGO)
                e = evaluar(cam, h, alfa)
                e['entra_rango'] = e_all
                res.append(e)
    for cam in CAMS:
        print(f'── {cam} ──')
        print('   h    mejor α  px/cm  dist  franja a lo largo  protector: cara vista / alto  piso visto (y del equipo)')
        for h in np.arange(0.25, 0.601, 0.05):
            c = [r for r in res if r['cam'] == cam and abs(r['h'] - h) < 1e-6 and r['entra_rango']]
            if not c:
                print(f'  {h:.2f}   — no entra el rango entero con ningún α')
                continue
            al = [r['alfa'] for r in c]
            # el MEDIO de la ventana de α que sirve: lo que más aguanta un montaje corrido (no el que da más px/cm, que
            # deja la franja al borde de la imagen)
            b = min(c, key=lambda r: abs(r['alfa'] - (min(al) + max(al)) / 2))
            print(f'  {h:.2f}   {b["alfa"]:3d}°     {b["px_cm"]:4.1f}  {b["dist"]:.2f}  {b["largo"]:5.2f} m'
                  f'           {100 * b["prot"]:3.0f} % / {100 * b["prot_alto"]:2.0f} cm         {b["piso_y"][0]:.2f}–{b["piso_y"][1]:.2f}'
                  f'   (α que sirven: {min(al)}–{max(al)}°, tolerancia ±{(max(al) - min(al)) / 2:.0f}°)')
    return res


# ── 2 · el turno ─────────────────────────────────────────────────────────────────────────────────────────────
def prueba_turno(semillas=(0, 1, 2)):
    print('el turno por carril con la franja existente (layout F: cámara oblicua en la columna fija, sin cortes), '
          f'y_f {TC.FRANJA_YF} (sin medir)', flush=True)
    F = dict(lay='F')
    return TC.tabla([
        ('layout C (cinta con cortes), referencia', dict(odo=True, linea=True, lay='C')),
        ('F · odometría + franja + protectores', dict(odo=True, linea=True, prot=True)),
        ('F · odometría + franja (puntas en el hueco)', dict(odo=True, linea=True)),
        ('F · odometría + franja SOLA, nada a lo largo', dict(odo=True, linea=True, sin_bordes=True)),
        ('F · odometría + franja + L2', dict(odo=True, linea=True, lidar=True, sin_bordes=True)),
        ('F · odometría + franja + protectores + L2', dict(odo=True, linea=True, prot=True, lidar=True)),
        ('CONTROL F franja 5 cm corrida (+prot)', dict(odo=True, linea=True, prot=True, real_dy=0.05)),
        ('CONTROL F protectores 5 cm corridos', dict(odo=True, linea=True, prot=True, prot_dx=0.05)),
        ('CONTROL F 2 m de franja borrada (+prot)', dict(odo=True, linea=True, prot=True, borrada=2.0)),
        ('CONTROL F brazo al revés (+prot)', dict(odo=True, linea=True, prot=True, brazo_mal=True)),
        ('F · y_f 1.35 (+prot)', dict(odo=True, linea=True, prot=True, yf=1.35)),
        ('F · y_f 1.47 (+prot)', dict(odo=True, linea=True, prot=True, yf=1.47)),
    ], semillas, extra=F)


def prueba_perdido(semillas=(0, 1, 2)):
    print('PERDIDO con la franja (layout F): sin falla no salta; con falla para', flush=True)
    return TC.tabla([
        ('F sin falla, franja + prot + supervisor', dict(linea=True, prot=True, sup=True)),
        ('F PATINA 40 cm, franja + prot, SIN supervisor', dict(linea=True, prot=True, falla='patina')),
        ('F PATINA 40 cm, franja + prot + supervisor', dict(linea=True, prot=True, sup=True, falla='patina')),
        ('F 2 m BORRADA, franja + prot, SIN supervisor', dict(linea=True, prot=True, borrada=2.0)),
        ('F 2 m BORRADA, franja + prot + supervisor', dict(linea=True, prot=True, sup=True, borrada=2.0)),
        ('F PATINA 40 cm a los 100 s (lejos del hueco), + supervisor', dict(linea=True, prot=True, sup=True,
                                                                            falla='patina', t_falla=100.0)),
        ('F PATINA 40 cm a los 100 s, franja SOLA + supervisor', dict(linea=True, sup=True, falla='patina',
                                                                     t_falla=100.0, sin_bordes=True)),
        ('F sin falla, franja SOLA + supervisor', dict(linea=True, sup=True, sin_bordes=True)),
        ('F 0.3 m BORRADA (gastada), + supervisor', dict(linea=True, prot=True, sup=True, borrada=0.3)),
    ], semillas, extra=dict(lay='F'))


if __name__ == '__main__':
    if '--ruedas' in sys.argv:
        prueba_ruedas()
    elif '--camara' in sys.argv:
        prueba_camara()
    elif '--turno' in sys.argv:
        prueba_turno()
    elif '--perdido' in sys.argv:
        prueba_perdido()
    else:
        print(__doc__)

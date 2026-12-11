#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · calibrar_sitio.py — la calibración en el sitio (encargo J paso 3, 07-dic-2026). Deja el archivo del sitio listo
(sitios/<sitio>.json) a partir de tres pruebas cortas con tiza. El procedimiento de campo: campo/linea/LEEME.md.

    python3 sim-gazebo/calibrar_sitio.py --sim [--marca-mal 0.05]    # en la sim, con el equipo de verdad_mal()
    py sim-gazebo\\calibrar_sitio.py --camaras --sitio taller --cams 0 1 [--recta -1.3 --e 0.30]   # en la i3: las cámaras
    py sim-gazebo\\calibrar_sitio.py --desde <carpeta> [--guardar --recta -1.3 --e 0.30]           # repetir el ajuste
    python3 sim-gazebo/calibrar_sitio.py --prueba-carpeta     # el camino de campo con la sim, y su control

    (07-dic noche: el «--equipo COM6» que anunciaba esto no existía. La recta y e salen de la tiza con
    herramientas/rig/odometria_log.py; las cámaras, con --camaras, que no usa el ESP: el teleop mueve el equipo.)

1. RECTA (T1): 3 m con la rueda fija en la recta que dice el sitio, sin corregir. Tiza en las dos ruedas de carga al
   principio y al final → el avance y el giro de verdad. escala = avance de verdad / avance de la odometría; el giro
   dice cuánto está corrida la recta: δ = −asin(Δθ·WB / s).
2. GIRO (la receta, G11): rueda a la receta, 90° con la odometría. Tiza del medio del eje antes y después → e: la
   corrida de la motriz es lo que mueve el eje de carga en un giro sobre él.
3. CÁMARAS: h (piso → lente) e y (eje del equipo → lente) con flexómetro. Después el equipo quieto sobre la línea, en
   3 desvíos medidos con tiza (−4, 0, +4 cm) y en 3 x de cada uno, con una caja (o un protector) a la vista. De los
   bordes de la franja en la imagen sale α (mínimos cuadrados contra el borde interior y el exterior: h y α juntos NO
   se separan con una línea); de las cajas, la x. Si las cajas no dan la misma x (± 1.5 cm),
   NO CIERRA: una marca está mal medida, y no se guarda.
"""
import json
import math
import os
import sys
import time

import numpy as np
from scipy.optimize import least_squares, minimize_scalar

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import campo_linea as CL                                       # noqa: E402
import camara_franja as CF                                     # noqa: E402
import odometria as od                                         # noqa: E402
from ekf import envolver                                       # noqa: E402

SIG_TIZA, SIG_TIZA_TH = 0.003, math.radians(0.2)               # cuánto se equivoca la tiza (supuesto)
SIG_FLEX = 0.003                                               # el flexómetro, h e y de cada cámara (supuesto)


def tiza(F, rng):
    x, y, th = F.q
    return (x + SIG_TIZA * rng.standard_normal(), y + SIG_TIZA * rng.standard_normal(),
            th + SIG_TIZA_TH * rng.standard_normal())


def andar(F, m, r, hasta):
    """Manda (m, r) hasta que hasta(obs) sea verdadero; devuelve la última obs."""
    while True:
        F.mandar(m, r)
        o = F.leer()
        if hasta(o):
            return o


def recta(F, S, rng, metros=3.0):
    recta0, wb = S['odometria']['recta_0x184_grados'], od.WB
    andar(F, 0, recta0, lambda o: abs(o['ang'] - recta0) < 0.3)
    a, d0 = tiza(F, rng), F.dist
    andar(F, 100, recta0, lambda o: o['dist'] - d0 >= metros)
    andar(F, 0, recta0, lambda o: abs(o['vel']) < 1e-4)
    b, d1 = tiza(F, rng), F.dist
    s_ver = math.hypot(b[0] - a[0], b[1] - a[1])
    dth = envolver(b[2] - a[2])
    escala = s_ver / (d1 - d0)
    delta = -math.asin(max(-1, min(1, dth * wb / s_ver)))        # el ángulo de verdad de la rueda «recta»
    return dict(escala=escala, recta=recta0 - math.degrees(delta) / od.LADO_MOTRIZ, s=s_ver, dth=math.degrees(dth))


def giro(F, S, rng, recta, escala, lado='L'):
    r = recta + CL.RECETA[lado] * od.LADO_MOTRIZ
    andar(F, 0, r, lambda o: abs(o['ang'] - r) < 0.3)
    a, d0 = tiza(F, rng), F.dist
    o = andar(F, 60, r, lambda o: abs(envolver(F.q[2] - a[2])) >= math.radians(90) and False or
              (o['dist'] - d0) * escala >= abs(math.radians(90) * od.WB / math.sin(math.radians(CL.RECETA[lado]))))
    andar(F, 0, r, lambda o: abs(o['vel']) < 1e-4)
    b, d1 = tiza(F, rng), F.dist
    s = (d1 - d0) * escala
    delta = math.radians(CL.RECETA[lado])

    def err(e):
        p = (a[0], a[1], a[2])
        n = 200
        for _ in range(n):
            p = od.avanzar_rueda(p, s / n, delta, 1.0, e=e)
        return (p[0] - b[0]) ** 2 + (p[1] - b[1]) ** 2
    e = minimize_scalar(err, bounds=(0.0, 0.6), method='bounded').x
    return dict(e=float(e), giro=math.degrees(envolver(b[2] - a[2])), residuo_cm=100 * math.sqrt(err(e)))


def camaras(F, S, rng, marca_mal=0.0):
    """En la sim: las poses (la verdad con el error de la tiza) y lo que ve cada cámara en cada una; después el ajuste."""
    obs = {'izq': [], 'der': []}
    xs_caja = CL.postes_x(S)
    xcam = S['camaras']['izq']['x']
    # cada cámara frente a DOS cajas (la 1 y la 2): si una caja está mal anotada, las dos no dan la misma x de cámara
    for caja in (1, 2):
        for dy in (-0.04, 0.0, 0.04):
            for dx in (-0.08, 0.0, 0.08):
                # la izquierda: uñas hacia +x, la cámara 5 cm delante de la caja
                F.q = (xs_caja[caja] - xcam + 0.05 + dx, CL.YCAR + dy, math.radians(0.3) * rng.standard_normal())
                obs['izq'].append((tiza(F, rng), F._camaras()['izq'], caja))
                # la derecha: el equipo dado vuelta (uñas hacia −x) en el mismo carril: ve la misma línea
                F.q = (xs_caja[caja] + xcam - 0.05 + dx, CL.YCAR + dy, math.pi + math.radians(0.3) * rng.standard_normal())
                obs['der'].append((tiza(F, rng), F._camaras()['der'], caja))
    # h e y se miden con flexómetro (piso → centro del lente; eje del equipo → lente)
    flex = {lado: (F.V['cams'][lado]['h'] + SIG_FLEX * rng.standard_normal(),
                   abs(F.V['cams'][lado]['y']) + SIG_FLEX * rng.standard_normal()) for lado in obs}
    return ajustar_camaras(S, obs, flex, marca_mal)


def ajustar_camaras(S, obs, flex, marca_mal=0.0):
    """El ajuste, el mismo en la sim y en el campo. obs = {lado: [((x, y, θ) del medio del eje de carga, lo que dio la
    etapa 1, caja)]}; flex = {lado: (h, |y|)} del flexómetro. Devuelve ({lado: montaje}, cierra)."""
    out, ok = {}, True
    xs_caja = CL.postes_x(S)
    yL = abs(S['lineas'][0]['y_interior'])
    w = S['lineas'][0]['ancho']
    xs_mapa = xs_caja.copy()
    xs_mapa[1] += marca_mal                                   # el control: la caja anotada corrida
    for lado, lista in obs.items():
        if not lista:
            continue
        K, dist = CL.calib(S['camaras'][lado])
        c0 = S['camaras'][lado]
        # con una sola línea, h y α se compensan entre sí (h 0.26 / α 33.5° explica la misma imagen que 0.39 / 43°):
        # h e y van del flexómetro y solo α sale de la imagen
        h_m, y_m = flex[lado]

        def resid(par):
            alfa, = par
            h, yc = h_m, y_m
            R, C = CF.montaje(lado, h, alfa, c0['x'], yc)
            res = []
            for (x, y, th), pix, _ in lista:
                us, vi, vo = pix['franja']
                if len(us) < 5:
                    continue
                Ys = []
                for v_ in (vi, vo):
                    px, py = CF.al_piso(us, v_, K, dist, R, C)
                    # el punto (px, py) del equipo, al mundo: su |y| tiene que ser el borde
                    Ys.append(np.abs(y + px * math.sin(th) + py * math.cos(th)))
                # el borde de arriba en la imagen es el lejano (el exterior): se ordena por |y| y no por v
                res.append(np.nan_to_num(np.minimum(*Ys) - yL, nan=1.0))
                res.append(np.nan_to_num(np.maximum(*Ys) - (yL + w), nan=1.0))
            return np.concatenate(res) if res else np.ones(2)
        sol = least_squares(resid, [c0['alfa_grados']])
        alfa, = sol.x
        h, yc = h_m, y_m
        r = resid(sol.x)
        # la x de la cámara, con las cajas: cada caja vista da una
        R, C = CF.montaje(lado, h, alfa, c0['x'], yc)
        xcs, cual = [], []
        for (x, y, th), pix, caja in lista:
            for xd, L in CF.ajustar_pies(pix['pies'], K, dist, R, C, S['longitudinales'].get('largo')):
                X = x + xd * math.cos(th)                       # (con el rumbo ~0 o ~π)
                j = int(np.argmin(np.abs(xs_mapa - X)))
                xcs.append(c0['x'] + (xs_mapa[j] - X) * math.cos(th))
                cual.append(j)
        xcs, cual = np.array(xcs), np.array(cual)
        med = {int(j): float(np.median(xcs[cual == j])) for j in set(cual.tolist())}
        dif = max(med.values()) - min(med.values()) if len(med) >= 2 else None
        rms = float(np.sqrt(np.mean(r ** 2)))
        # cierra: dos cajas distintas que dan la misma x (2 cm) y los bordes de la línea a menos de 5 mm (rms)
        cierra = dif is not None and dif < 0.02
        ok &= bool(cierra) and rms < 0.005
        out[lado] = dict(h=float(h), alfa_grados=float(alfa), y=float(yc if lado == 'izq' else -yc),
                         x=float(np.median(xcs)) if len(xcs) else c0['x'], residuo_mm=1000 * rms,
                         cajas=len(med), dispersion_x_cm=None if dif is None else 100 * dif, cierra=bool(cierra))
    return out, ok


def imprimir_camaras(cams, verdad=None):
    for lado, c in cams.items():
        v = (verdad or {}).get(lado)
        ver = (lambda k, fmt: f' ({fmt.format(v[k])})' if v else '')
        print(f"3 · cámara {lado}: h {c['h']:.3f}{ver('h', '{:.3f}')} · α {c['alfa_grados']:.2f}°{ver('alfa_grados', '{:.2f}')}"
              f" · y {c['y']:+.3f}{ver('y', '{:+.3f}')} · x {c['x']:+.3f}{ver('x', '{:+.3f}')} · residuo "
              f"{c['residuo_mm']:.1f} mm · {c['cajas']} cajas, entre cajas {c['dispersion_x_cm'] or 0:.1f} cm → "
              f"{'CIERRA' if c['cierra'] else 'NO CIERRA'}")


# ══ en el campo: las cámaras (sin el ESP: maje mueve el equipo con el teleop y mide con flexómetro) ═══════════
def _pedir(txt, n, conv=float):
    while True:
        r = input(txt).replace(',', '.').split()
        try:
            if len(r) == n:
                return [conv(x) for x in r]
        except ValueError:
            pass
        print(f'   (hacen falta {n} números)')


def campo_camaras(S, sitio, cams=(0, 1), lados=('izq', 'der'), carpeta=None):
    """El paso 3 en el equipo. Para cada cámara: h e y con flexómetro; después 9 poses frente a la caja 1 y 9 frente a
    la 2. En cada pose el programa dice dónde poner el medio del eje de carga; maje lo pone con el teleop (otra ventana,
    que tiene el COM), marca con tiza y mide:
        a = a lo largo del pasillo, de la raya de tiza de la caja (su centro, perpendicular al pasillo) a la marca del
            medio del eje de carga, en cm (+ hacia donde crece x: hacia la caja siguiente)
        b = de la marca del medio del eje de carga al borde INTERIOR de la cinta, perpendicular, en cm
    El rumbo se supone 0 (uñas hacia +x, cámara izquierda) o 180 (dado vuelta, cámara derecha): la rueda en la recta.
    Todo se guarda en la carpeta (cada cuadro como JPEG y poses.json): `--desde <carpeta>` repite el ajuste."""
    import cv2
    carpeta = carpeta or os.path.join(RAIZ, 'campo', 'linea', time.strftime('calib_camaras_%Y%m%d_%H%M%S'))
    os.makedirs(carpeta, exist_ok=True)
    xs_caja = CL.postes_x(S)
    yL = abs(S['lineas'][0]['y_interior'])
    cinta = 'negra' if S['lineas'][0]['color'] == 'negra' else 'amarilla'
    if cinta != 'amarilla':
        print('  OJO: con cinta negra el programa no ve las cajas naranja (los pies son de la amarilla): saldrá α pero no x')
    api = cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY
    reg = dict(sitio=sitio, flex={}, poses=[])
    for lado, idx in zip(('izq', 'der'), cams):
        if lado not in lados:
            continue
        print(f'\n══ cámara {lado} (índice {idx}) ══')
        h, y = _pedir(f'  flexómetro, en cm: h (piso → centro del lente) e y (eje del equipo → lente): ', 2)
        reg['flex'][lado] = (h / 100, abs(y) / 100)
        cap = cv2.VideoCapture(idx, api)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
        cap.set(cv2.CAP_PROP_FOCUS, S['camaras'][lado].get('foco', 30))
        xcam = S['camaras'][lado]['x']
        try:
            for caja in (1, 2):
                for dy in (-4, 0, 4):
                    for dx in (-8, 0, 8):
                        sg = 1 if lado == 'izq' else -1          # la derecha: el equipo dado vuelta (uñas hacia −x)
                        a_obj = 100 * (-sg * xcam + sg * 5 / 100) + dx
                        b_obj = 100 * (yL - CL.YCAR) - dy
                        print(f'  caja {caja}: el medio del eje de carga a  a ≈ {a_obj:+.0f} cm  de la raya de la caja, '
                              f' b ≈ {b_obj:.0f} cm  del borde de la cinta, {"uñas hacia +x" if sg > 0 else "DADO VUELTA"}')
                        a, b = _pedir('     medido (a b, en cm; quieto): ', 2)
                        for _ in range(5):                   # el último cuadro, no uno viejo del búfer
                            ok, bgr = cap.read()
                        if not ok:
                            print('     la cámara no entrega: se salta esta pose')
                            continue
                        nombre = f'{lado}_c{caja}_{len(reg["poses"]):02d}.jpg'
                        jpg, pix = CL.cuadro(bgr, cinta)
                        with open(os.path.join(carpeta, nombre), 'wb') as fh:
                            fh.write(jpg)
                        n_f, n_p = len(pix['franja'][0]), len(pix['pies'])
                        print(f'     cuadro {nombre}: cinta en {n_f} columnas, {n_p} cajas a la vista'
                              + ('   ← SIN CINTA: revisar' if n_f < 5 else ''))
                        reg['poses'].append(dict(lado=lado, caja=caja, x=float(xs_caja[caja] + a / 100),
                                                 y=float(yL - b / 100), th=0.0 if sg > 0 else math.pi, jpg=nombre))
                        with open(os.path.join(carpeta, 'poses.json'), 'w', encoding='utf-8') as fh:
                            json.dump(reg, fh, indent=1)
        finally:
            cap.release()
    print(f'\nGuardado en {carpeta}')
    return carpeta


def desde_carpeta(carpeta, guardar=False, recta=None, e=None, marca_mal=0.0):
    """El ajuste de las cámaras sobre lo guardado (en el campo o por la prueba). Si cierra y guardar: al sitio."""
    with open(os.path.join(carpeta, 'poses.json'), encoding='utf-8') as fh:
        reg = json.load(fh)
    S = CL.cargar_sitio(reg['sitio'])
    cinta = 'negra' if S['lineas'][0]['color'] == 'negra' else 'amarilla'
    obs = {}
    for p in reg['poses']:
        if p.get('pix') is not None:
            pix = dict(franja=tuple(np.array(v) for v in p['pix']['franja']),
                       pies=[(np.array(u), np.array(v)) for u, v in p['pix']['pies']])
        else:
            with open(os.path.join(carpeta, p['jpg']), 'rb') as fh:
                pix = CL.etapa1(fh.read(), cinta)
        obs.setdefault(p['lado'], []).append(((p['x'], p['y'], p['th']), pix, p['caja']))
    flex = {k: tuple(v) for k, v in reg['flex'].items()}
    cams, ok = ajustar_camaras(S, obs, flex, marca_mal)
    imprimir_camaras(cams, reg.get('verdad'))
    print('→', 'CIERRA' if ok else 'NO CIERRA: no se guarda (revisar la tiza, las medidas y las cajas)')
    if ok and guardar:
        ruta = os.path.join(AQUI, 'sitios', reg['sitio'] + '.json')
        with open(ruta, encoding='utf-8') as fh:
            js = json.load(fh)
        with open(ruta + time.strftime('.antes_%Y%m%d_%H%M%S'), 'w', encoding='utf-8') as fh:
            json.dump(js, fh, indent=1, ensure_ascii=False)
        for lado, c in cams.items():
            js['camaras'][lado].update({k: c[k] for k in ('h', 'alfa_grados', 'y', 'x')})
        if recta is not None:
            js['odometria']['recta_0x184_grados'] = recta
        if e is not None:
            js['odometria']['e_motriz_m'] = e
        with open(ruta, 'w', encoding='utf-8') as fh:
            json.dump(js, fh, indent=1, ensure_ascii=False)
        print(f'   guardado en {ruta} (el anterior quedó al lado, .antes_<fecha>)')
    return cams, ok


def prueba_carpeta(marca_mal=0.0, semilla=0, sitio='taller'):
    """La prueba del camino de campo: la sim escribe una carpeta como la del campo (con la etapa 1 en vez de los JPEG y
    la pose de la tiza como la mediría maje) y desde_carpeta tiene que dar lo mismo que el camino de la sim."""
    import tempfile
    S = CL.cargar_sitio(sitio)
    V = CL.verdad_mal(S)
    rng = np.random.default_rng(semilla)
    F = CL.FuenteSim(S, V, (-1.0, CL.YCAR, 0.0), semilla)
    xs_caja = CL.postes_x(S)
    xcam = S['camaras']['izq']['x']
    reg = dict(sitio=sitio, poses=[], verdad={k: V['cams'][k] for k in ('izq', 'der')},
               flex={lado: (V['cams'][lado]['h'] + SIG_FLEX * rng.standard_normal(),
                            abs(V['cams'][lado]['y']) + SIG_FLEX * rng.standard_normal()) for lado in ('izq', 'der')})
    for caja in (1, 2):
        for dy in (-0.04, 0.0, 0.04):
            for dx in (-0.08, 0.0, 0.08):
                for lado, sg in (('izq', 1), ('der', -1)):
                    F.q = (xs_caja[caja] - sg * xcam + sg * 0.05 + dx, CL.YCAR + dy,
                           (0.0 if sg > 0 else math.pi) + math.radians(0.3) * rng.standard_normal())
                    pix = F._camaras()[lado]
                    x, y, th = tiza(F, rng)
                    # lo que anota maje: a y b redondeados al medio cm, y el rumbo supuesto (0 o π)
                    a = round(200 * (x - xs_caja[caja])) / 200
                    b = round(200 * (abs(S['lineas'][0]['y_interior']) - y)) / 200
                    reg['poses'].append(dict(lado=lado, caja=caja, x=float(xs_caja[caja] + a),
                                             y=float(abs(S['lineas'][0]['y_interior']) - b),
                                             th=0.0 if sg > 0 else math.pi, jpg=None,
                                             pix=dict(franja=[np.asarray(v).tolist() for v in pix['franja']],
                                                      pies=[[np.asarray(u).tolist(), np.asarray(v).tolist()]
                                                            for u, v in pix['pies']])))
    d = tempfile.mkdtemp(prefix='calib_')
    with open(os.path.join(d, 'poses.json'), 'w', encoding='utf-8') as fh:
        json.dump(reg, fh)
    return desde_carpeta(d, marca_mal=marca_mal)


def sim(marca_mal=0.0, semilla=0, sitio='taller'):
    S = CL.cargar_sitio(sitio)
    V = CL.verdad_mal(S)
    rng = np.random.default_rng(semilla)
    F = CL.FuenteSim(S, V, (-1.0, CL.YCAR, 0.0), semilla)
    r1 = recta(F, S, rng)
    r2 = giro(F, S, rng, r1['recta'], r1['escala'])
    F2 = CL.FuenteSim(S, V, (-1.0, CL.YCAR, 0.0), semilla)
    cams, ok = camaras(F2, S, rng, marca_mal)
    print(f"1 · recta: avance {r1['s']:.3f} m, giró {r1['dth']:+.2f}° → escala ×{r1['escala']:.4f} (verdad "
          f"{V['escala']:.4f}), recta {r1['recta']:+.2f}° (verdad {V['recta']:+.2f})")
    print(f"2 · giro de la receta: {r2['giro']:+.1f}° → e {r2['e']:.3f} (verdad {V['e']:.3f}), residuo {r2['residuo_cm']:.1f} cm")
    imprimir_camaras(cams, V['cams'])
    print('→', 'CALIBRADO' if ok else 'NO CIERRA: no se guarda (revisar la tiza y las marcas)')
    cal = dict(escala_0x188_m_s=None, recta_0x184_grados=r1['recta'], e_motriz_m=r2['e'],
               camaras={k: {kk: v[kk] for kk in ('h', 'alfa_grados', 'y', 'x')} for k, v in cams.items()})
    return cal, r1['escala'], ok


BAHIA = {'taller': 1, 'rethink': 4}     # (11-dic) la bahía de prueba de cada sitio (rethink: entre los postes 4 y 5)


def aceptacion(n=30, calibrado=True, gz=False, sitio='taller', bahia=None, verdad_extra=None):
    S = CL.cargar_sitio(sitio)
    V = CL.verdad_mal(S)
    V.update(verdad_extra or {})
    bahia = BAHIA[sitio] if bahia is None else bahia
    cal = None
    if calibrado:
        cal, escala, ok = sim(sitio=sitio)
        cal = dict(recta_0x184_grados=cal['recta_0x184_grados'], e_motriz_m=cal['e_motriz_m'], camaras=cal['camaras'])
        V = dict(V)
        V['escala'] = V['escala'] / escala                   # la escala corregida va al ESP (como el 6.61e-4 del 01-dic)
    res = [CL.una(sitio, s, verdad=V, calibrado=cal, gz=gz, bahia=bahia) for s in range(n)]
    dx = np.array([r['dx'] for r in res])
    dy = np.array([r['dy'] for r in res])
    dth = np.array([r['dth'] for r in res])
    fin = sum(r['estado'] == 'FIN' for r in res)
    dentro = sum(1 for r in res if r['estado'] == 'FIN' and abs(r['dx']) <= 0.045 and abs(r['dth']) <= 1.0)
    print(f"{sitio} · {'CALIBRADO' if calibrado else 'SIN CALIBRAR'}{' (Gazebo)' if gz else ''}: {n} corridas · FIN {fin} · "
          f"en la cruz (x ±4.5 cm, rumbo ±1°) {dentro}/{n} · x (a lo largo del pasillo, el lateral de las uñas): "
          f"media {100 * dx.mean():+.1f}, máx |{100 * np.abs(dx).max():.1f}| cm · y (hacia el rack) media "
          f"{100 * dy.mean():+.1f}, máx |{100 * np.abs(dy).max():.1f}| cm · rumbo media {dth.mean():+.2f}°, máx "
          f"|{np.abs(dth).max():.2f}|° · cajas contadas {np.mean([r['contados'] for r in res]):.1f}")
    for r in res:
        if r['estado'] != 'FIN':
            print('   ', r['estado'], r['razon'])
    return res


def _arg(nombre, conv=str, defecto=None):
    return conv(sys.argv[sys.argv.index(nombre) + 1]) if nombre in sys.argv else defecto


if __name__ == '__main__':
    if '--camaras' in sys.argv:
        # en el campo (i3): py sim-gazebo\calibrar_sitio.py --camaras --sitio taller [--cams 0 1] [--solo izq]
        sitio = _arg('--sitio', str, 'taller')
        cams = tuple(int(x) for x in sys.argv[sys.argv.index('--cams') + 1:sys.argv.index('--cams') + 3]) \
            if '--cams' in sys.argv else (0, 1)
        lados = (_arg('--solo'),) if '--solo' in sys.argv else ('izq', 'der')
        carpeta = campo_camaras(CL.cargar_sitio(sitio), sitio, cams, lados)
        desde_carpeta(carpeta, guardar='--guardar' in sys.argv, recta=_arg('--recta', float), e=_arg('--e', float))
    elif '--desde' in sys.argv:
        desde_carpeta(_arg('--desde'), guardar='--guardar' in sys.argv, recta=_arg('--recta', float),
                      e=_arg('--e', float), marca_mal=_arg('--marca-mal', float, 0.0))
    elif '--prueba-carpeta' in sys.argv:
        print('el camino de campo (carpeta) con la sim, sin marcas corridas:')
        _, ok1 = prueba_carpeta()
        print('CONTROL, la caja 1 anotada 2 cm corrida: tiene que dar NO CIERRA')
        _, ok2 = prueba_carpeta(marca_mal=0.02)
        print('RESULTADO:', 'PASA' if ok1 and not ok2 else 'FALLA')
    elif '--sim' in sys.argv:
        mm = float(sys.argv[sys.argv.index('--marca-mal') + 1]) if '--marca-mal' in sys.argv else 0.0
        sim(mm, sitio=_arg('--sitio', str, 'taller'))
    elif '--aceptacion' in sys.argv:
        n = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 30
        aceptacion(n, calibrado='--sin-calibrar' not in sys.argv, gz='--gz' in sys.argv,
                   sitio=_arg('--sitio', str, 'taller'), bahia=_arg('--bahia', int))
    else:
        print(__doc__)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · calibrar_sitio.py — la calibración en el sitio (encargo J paso 3, 07-dic-2026). Deja el archivo del sitio listo
(sitios/<sitio>.json) a partir de tres pruebas cortas con tiza. El procedimiento de campo: campo/linea/LEEME.md.

    python3 sim-gazebo/calibrar_sitio.py --sim [--marca-mal 0.05]    # en la sim, con el equipo de verdad_mal()
    py sim-gazebo\\calibrar_sitio.py --equipo COM6 --sitio taller       # en la i3 (guía las tres pruebas y pide la tiza)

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

import numpy as np
from scipy.optimize import least_squares, minimize_scalar

AQUI = os.path.dirname(os.path.abspath(__file__))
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
    """Las poses (medidas con tiza) y lo que ve cada cámara en cada una; después el ajuste."""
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
    out, ok = {}, True
    yL = abs(S['lineas'][0]['y_interior'])
    w = S['lineas'][0]['ancho']
    xs_mapa = xs_caja.copy()
    xs_mapa[1] += marca_mal                                   # el control: la caja anotada 5 cm corrida
    for lado, lista in obs.items():
        K, dist = CL.calib(S['camaras'][lado])
        c0 = S['camaras'][lado]

        # h e y se miden con flexómetro (piso → centro del lente; eje del equipo → lente): con una sola línea, h y α se
        # compensan entre sí (h 0.26 / α 33.5° explica la misma imagen que 0.39 / 43°). Solo α sale de la imagen.
        v = F.V['cams'][lado]
        h_m = v['h'] + SIG_FLEX * rng.standard_normal()
        y_m = abs(v['y']) + SIG_FLEX * rng.standard_normal()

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
            return np.concatenate(res)
        sol = least_squares(resid, [c0['alfa_grados']])
        alfa, = sol.x
        h, yc = h_m, y_m
        r = resid(sol.x)
        # la x de la cámara, con las cajas: cada caja vista da una
        R, C = CF.montaje(lado, h, alfa, c0['x'], yc)
        xcs, cual = [], []
        for (x, y, th), pix, caja in lista:
            for xd, L in CF.ajustar_pies(pix['pies'], K, dist, R, C):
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
    for lado, c in cams.items():
        v = V['cams'][lado]
        print(f"3 · cámara {lado}: h {c['h']:.3f} (verdad {v['h']:.3f}) · α {c['alfa_grados']:.2f}° ({v['alfa_grados']:.2f}) · "
              f"y {c['y']:+.3f} ({v['y']:+.3f}) · x {c['x']:+.3f} ({v['x']:+.3f}) · residuo {c['residuo_mm']:.1f} mm · "
              f"{c['cajas']} cajas, entre cajas {c['dispersion_x_cm'] or 0:.1f} cm → {'CIERRA' if c['cierra'] else 'NO CIERRA'}")
    print('→', 'CALIBRADO' if ok else 'NO CIERRA: no se guarda (revisar la tiza y las marcas)')
    cal = dict(escala_0x188_m_s=None, recta_0x184_grados=r1['recta'], e_motriz_m=r2['e'],
               camaras={k: {kk: v[kk] for kk in ('h', 'alfa_grados', 'y', 'x')} for k, v in cams.items()})
    return cal, r1['escala'], ok


def aceptacion(n=30, calibrado=True, gz=False):
    S = CL.cargar_sitio('taller')
    V = CL.verdad_mal(S)
    cal = None
    if calibrado:
        cal, escala, ok = sim()
        cal = dict(recta_0x184_grados=cal['recta_0x184_grados'], e_motriz_m=cal['e_motriz_m'], camaras=cal['camaras'])
        V = dict(V)
        V['escala'] = V['escala'] / escala                   # la escala corregida va al ESP (como el 6.61e-4 del 01-dic)
    res = [CL.una('taller', s, verdad=V, calibrado=cal, gz=gz) for s in range(n)]
    dx = np.array([r['dx'] for r in res])
    dy = np.array([r['dy'] for r in res])
    dth = np.array([r['dth'] for r in res])
    fin = sum(r['estado'] == 'FIN' for r in res)
    dentro = sum(1 for r in res if r['estado'] == 'FIN' and abs(r['dx']) <= 0.045 and abs(r['dth']) <= 1.0)
    print(f"{'CALIBRADO' if calibrado else 'SIN CALIBRAR'}{' (Gazebo)' if gz else ''}: {n} corridas · FIN {fin} · "
          f"en la cruz (x ±4.5 cm, rumbo ±1°) {dentro}/{n} · x (a lo largo del pasillo, el lateral de las uñas): "
          f"media {100 * dx.mean():+.1f}, máx |{100 * np.abs(dx).max():.1f}| cm · y (hacia el rack) media "
          f"{100 * dy.mean():+.1f}, máx |{100 * np.abs(dy).max():.1f}| cm · rumbo media {dth.mean():+.2f}°, máx "
          f"|{np.abs(dth).max():.2f}|° · cajas contadas {np.mean([r['contados'] for r in res]):.1f}")
    for r in res:
        if r['estado'] != 'FIN':
            print('   ', r['estado'], r['razon'])
    return res


if __name__ == '__main__':
    if '--sim' in sys.argv:
        mm = float(sys.argv[sys.argv.index('--marca-mal') + 1]) if '--marca-mal' in sys.argv else 0.0
        sim(mm)
    elif '--aceptacion' in sys.argv:
        n = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 30
        aceptacion(n, calibrado='--sin-calibrar' not in sys.argv, gz='--gz' in sys.argv)
    else:
        print(__doc__)

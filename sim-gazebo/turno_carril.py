#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · turno_carril.py — el turno de sim/sim_datos.json, pero por el CARRIL de la bahía, siguiendo la línea (06-dic-2026).

    python3 sim-gazebo/turno_carril.py --cortes     # los cortes con las maniobras de los dos sentidos → mundo/linea.json
    python3 sim-gazebo/turno_carril.py --plan       # el plan: pasos, metros, segundos

POR QUÉ HACE FALTA. El turno de sim/sim_datos.json va por el carril central, donde la línea no sirve. Este es el mismo
turno (los mismos 4 pedidos, los mismos huecos) yendo por las líneas de ±0.349 como sim/linea.html. Pero el turno usa
los DOS sentidos, y la página solo el de las uñas hacia +x (θ = 0):
  · la zona de DESCARGA (x 0–3.07, lado R) solo se alcanza con las uñas hacia −x (θ = π): con θ = 0, antes de girar el
    culo queda 0.5 m detrás de la pared del principio;
  · la zona de CARGA (x 38.08–41.13, lado R) solo con las uñas hacia +x (θ = 0): con θ = π el culo pasa la pared del fondo.
  Para cambiar de sentido el turno real hace una VUELTA en la bahía R7 (x 19.18): entra 90° con una receta y sale en
  reversa con la otra. Acá igual: VUELTA = girar 90° hacia R7 con la receta de ese lado, y salir en reversa con la del
  otro lado del equipo (sin los 7 cm: los dos giros se encuentran en el mismo punto).
  Con θ = π el lado L del pasillo queda a la DERECHA del equipo: la receta es la otra (−96.6° ↔ +74.9°).
LAS LÍNEAS se cortan donde pasa una rueda en CUALQUIER maniobra posible: cada bahía a/b de los dos lados EN LOS DOS
SENTIDOS, las dos zonas, la VUELTA en R7 y los cambios de carril. Los cambios van solo en la zona del hueco (x 20.5–23.1):
la zona de «entrada» de sim/linea.html (2.6 m antes del primer poste) está detrás de la pared en el mundo del DXF.
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import linea as LN                                            # noqa: E402
from linea import (BAHIAS, CINTA, DELTA, HX, LARGO, FONDO, MARGEN, PASO_S, RUEDAS, YCAR, cambio, correr,   # noqa: E402
                   slot_x, tramo)
import nucleo as N                                            # noqa: E402
from ekf import envolver                                      # noqa: E402

RAD = math.radians
X0 = 3.07                                    # marco de sim_datos.json = marco de linea.html + X0
SALIDA = os.path.join(AQUI, 'mundo', 'linea.json')
SALIDA_HTML = os.path.join(AQUI, 'mundo', 'linea_html.json')
ZONA_CAMBIO = (HX[0] + HX[1]) / 2            # el hueco (marco linea.html)
SLOT_DESCARGA = 1.535 - X0                   # donde el turno deja en la zona de descarga (cubo «principio»)
SLOT_CARGA = 39.605 - X0                     # donde toma en la zona de carga
SLOT_VUELTA = BAHIAS[6]['x0'] + (BAHIAS[6]['x1'] - BAHIAS[6]['x0']) / 2    # el medio de R7 (19.18 en el turno)
DS_CAMBIO = 30.0
V_TRANSITO, V_APROX, V_GIRO, V_CORTO = 1.0, 0.3, 0.3, 0.1
TRAMO_MIN = 0.10            # dos cortes a menos de esto se unen. (Con 1 cm, como linea.html, quedó una tira de 11 mm entre
                            # dos cortes que el sensor salta a 1 m/s y 50 Hz: el supervisor la esperaba y paraba sin falla)


def lado_equipo(lado_mundo, th):
    """El lado del EQUIPO (para la receta) que mira al lado del pasillo, según hacia dónde van las uñas."""
    if math.cos(th) > 0:
        return lado_mundo
    return 'R' if lado_mundo == 'L' else 'L'


def giro(lado_eq, sen=1):
    return dict(d=DELTA[lado_eq], sen=sen, giro=90)


def x_inicio(slot, lado_mundo, th, con_7cm=True):
    """La x del carril desde donde se arranca el giro para que el eje termine en el slot."""
    le = lado_equipo(lado_mundo, th)
    ts = [giro(le)] + ([dict(d=0, sen=1, s=0.07)] if con_7cm else [])
    return slot - correr((0.0, 0.0, th), ts)[1][0]


# ── los cortes, con todas las maniobras posibles ──────────────────────────────────────────────────────────────
def maniobras():
    man = []
    for th in (0.0, math.pi):
        for lado in 'LR':
            for b in BAHIAS:
                for s in 'ab':
                    sl = slot_x(b['n'], s)
                    x0 = x_inicio(sl, lado, th)
                    le = lado_equipo(lado, th)
                    man.append((f"{lado}{b['n']}{s} θ{int(round(math.degrees(th)))}",
                                correr((x0, YCAR[lado], th), [giro(le), dict(d=0, sen=1, s=0.07)])[0]))
    man.append(('descarga θ180', correr((x_inicio(SLOT_DESCARGA, 'R', math.pi), YCAR['R'], math.pi),
                                         [giro('L'), dict(d=0, sen=1, s=0.07)])[0]))
    man.append(('carga θ0', correr((x_inicio(SLOT_CARGA, 'R', 0.0), YCAR['R'], 0.0), [giro('R'), dict(d=0, sen=1, s=0.07)])[0]))
    for th in (0.0, math.pi):                                  # la VUELTA en R7, desde los dos sentidos
        le = lado_equipo('R', th)
        otro = 'R' if le == 'L' else 'L'
        x0 = x_inicio(SLOT_VUELTA, 'R', th, con_7cm=False)
        man.append((f'vuelta R7 θ{int(round(math.degrees(th)))}',
                    correr((x0, YCAR['R'], th), [giro(le), dict(d=DELTA[otro], sen=-1, giro=90)])[0]))
    for de, a in (('L', 'R'), ('R', 'L')):
        for sen in (1, -1):
            ts = cambio(de, a, sen, DS_CAMBIO)
            rel = correr((0, 0, 0), ts)[1]
            man.append((f'cambio {de}→{a}', correr((ZONA_CAMBIO - rel[0] / 2, YCAR[de], 0.0), ts)[0]))
    return man


def cortes_de(man):
    cortes = {'L': [], 'R': []}
    for _, poses in man:
        P = np.array(poses)
        for _, wx_, wy_, ancho in RUEDAS:
            c, s = np.cos(P[:, 2]), np.sin(P[:, 2])
            wx = P[:, 0] + wx_ * c - wy_ * s
            wy = P[:, 1] + wx_ * s + wy_ * c
            rad = ancho / 2 + CINTA / 2 + MARGEN
            for l in 'LR':
                m = np.abs(wy - YCAR[l]) < rad
                cortes[l] += [[x - rad, x + rad] for x in wx[m]]
    for l in 'LR':
        v, u = sorted(cortes[l]), []
        for c in v:
            if u and c[0] <= u[-1][1] + TRAMO_MIN:      # una tira de cinta de menos de 10 cm no se pega ni se ve
                u[-1][1] = max(u[-1][1], c[1])
            else:
                u.append(list(c))
        cortes[l] = u
    return cortes


TRAMO = (-X0 + 0.05, LARGO + FONDO - 0.05)                      # del principio (pared) al fondo, marco linea.html


def resumen(cortes, nombre):
    largo = TRAMO[1] - TRAMO[0]
    for l in 'LR':
        cs = [c for c in cortes[l] if c[1] > TRAMO[0] and c[0] < TRAMO[1]]
        perd = sum(min(b, TRAMO[1]) - max(a, TRAMO[0]) for a, b in cs)
        trozos = []
        x = TRAMO[0]
        for a, b in cs:
            if a > x:
                trozos.append(a - x)
            x = max(x, b)
        if TRAMO[1] > x:
            trozos.append(TRAMO[1] - x)
        print(f"  {nombre}: línea {l}: {len(cs)} cortes · se pierde el {100 * perd / largo:.0f} % de {largo:.1f} m · "
              f"tramos de cinta: mediana {100 * np.median(trozos):.0f} cm, {sum(t < 0.15 for t in trozos)} de < 15 cm")


def escribir(cortes, ruta, regla):
    out = dict(generado=f'sim-gazebo/turno_carril.py (06-dic-2026): {regla}', marco='sim/sim_datos.json (x = x_linea + X0)',
               X0=X0, cinta=CINTA, margen=MARGEN, x_desde=TRAMO[0] + X0, x_hasta=TRAMO[1] + X0,
               lineas={l: dict(y=round(YCAR[l], 4), cortes=[[round(a + X0, 4), round(b + X0, 4)] for a, b in cortes[l]])
                       for l in 'LR'})
    with open(ruta, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)


# ── el plan ───────────────────────────────────────────────────────────────────────────────────────────────────
class Planificador:
    """Arma las filas S (t, x, y, θ, δ, sentido, v, etapa, cargado) para nucleo.Plan, en el marco de sim_datos.json."""

    def __init__(self, p0, lado):
        self.S, self.s_acum = [], []
        self.t, self.p, self.d, self.s, self.c = 0.0, tuple(p0), 0.0, 0.0, 0
        self.lado = lado
        self.llegadas, self.eventos = [], []

    def fila(self, sen, v, etapa):
        x, y, th = self.p
        self.S.append([round(self.t, 4), x + X0, y, th, self.d, sen, v, etapa, self.c])
        self.s_acum.append(self.s)

    def quieto(self, etapa, dur, d_fin=None):
        self.fila(0, 0.0, etapa)
        self.t += dur
        if d_fin is not None:
            self.d = RAD(d_fin)

    def rueda(self, d_fin):
        dur = abs(RAD(d_fin) - self.d) / RAD(50) + 0.3
        if dur > 0.31:
            self.quieto('RUEDA', dur, d_fin)

    def mover(self, t, v, etapa, cada=0.05):
        poses = tramo(self.p, t)
        if not poses:
            return
        self.d = RAD(t['d'])
        k = max(1, int(round(cada / PASO_S)))
        idx = list(range(0, len(poses), k))
        if idx[-1] != len(poses) - 1:
            idx.append(len(poses) - 1)
        prev = -1
        for i in idx:
            self.fila(t['sen'], t['sen'] * v, etapa)
            n = i - prev
            self.t += n * PASO_S / v
            self.s += n * PASO_S
            self.p = poses[i]
            prev = i
        self.p = (self.p[0], self.p[1], envolver(self.p[2]))

    def ir_a(self, xa):
        """Por la línea hasta x = xa (marco linea.html), adelante o atrás según hacia dónde miran las uñas."""
        x, _, th = self.p
        dx = (xa - x) * (1 if math.cos(th) > 0 else -1)          # lo que hay que andar, en el sentido de las uñas
        if abs(dx) < 1e-4:
            return
        self.rueda(0)
        sen = 1 if dx > 0 else -1
        if abs(dx) > 0.4:
            self.mover(dict(d=0, sen=sen, s=abs(dx) - 0.4), V_TRANSITO, 'TRANSITO', 0.25)
        self.mover(dict(d=0, sen=sen, s=min(0.4, abs(dx))), V_APROX, 'TRANSITO', 0.05)
        self.p = (xa, YCAR[self.lado], round(self.p[2] / math.pi) * math.pi)

    def bahia(self, lado, slot, accion, nombre):
        assert lado == self.lado, (lado, self.lado)
        th = self.p[2]
        le = lado_equipo(lado, th)
        self.ir_a(x_inicio(slot, lado, th))
        self.rueda(DELTA[le])
        self.mover(giro(le), V_GIRO, 'GIRO', 0.03)
        self.rueda(0)
        self.mover(dict(d=0, sen=1, s=0.07), V_CORTO, 'APROXIMA', 0.01)
        self.llegadas.append((nombre, self.p))
        self.quieto('ELEVA', 0.5)
        self.quieto('EXTIENDE', 2.0)
        if accion == 'toma':
            self.quieto('TOMA', 1.0)
            self.c = 1
        else:
            self.quieto('DEPOSITA', 1.0)
            self.c = 0
        self.quieto('RETRAE', 1.0)
        self.mover(dict(d=0, sen=-1, s=0.07), V_CORTO, 'RETROCEDE', 0.01)
        self.rueda(DELTA[le])
        self.mover(giro(le, -1), V_GIRO, 'DESGIRA', 0.03)
        self.p = (self.p[0], YCAR[lado], round(self.p[2] / math.pi) * math.pi)
        self.eventos.append(f'{accion} {nombre}')

    def vuelta(self):
        assert self.lado == 'R'
        th = self.p[2]
        le = lado_equipo('R', th)
        otro = 'R' if le == 'L' else 'L'
        self.ir_a(x_inicio(SLOT_VUELTA, 'R', th, con_7cm=False))
        self.rueda(DELTA[le])
        self.mover(giro(le), V_GIRO, 'VUELTA', 0.03)
        self.rueda(DELTA[otro])
        self.mover(dict(d=DELTA[otro], sen=-1, giro=90), V_GIRO, 'VUELTA', 0.03)
        self.p = (self.p[0], YCAR['R'], round(self.p[2] / math.pi) * math.pi)
        self.eventos.append(f'vuelta R7 → θ {math.degrees(self.p[2]) % 360:.0f}°')

    def cambio(self, a, x_destino):
        assert math.cos(self.p[2]) > 0, 'los cambios de carril, con las uñas hacia +x'
        de = self.lado
        sen = 1 if x_destino >= ZONA_CAMBIO else -1
        ts = cambio(de, a, sen, DS_CAMBIO)
        rel = correr((0, 0, 0), ts)[1]
        self.ir_a(ZONA_CAMBIO - rel[0] / 2)
        for t in ts:
            self.rueda(t['d'])
            self.mover(t, V_APROX, 'CAMBIO', 0.05)
        self.lado = a
        self.p = (self.p[0], YCAR[a], 0.0)
        self.eventos.append(f'cambio {de}→{a}')

    def cerrar(self, D):
        self.rueda(0)
        self.quieto('LIBRE', 1.0)
        self.fila(0, 0.0, 'LIBRE')
        D2 = dict(D)
        D2['S'] = self.S
        D2['V'] = [[0.0, 0.0, 0.0, 0, 'LIBRE', 0.0], [self.S[-1][0], 0.0, 0.0, 0, 'LIBRE', 0.0]]
        return D2, np.array(self.s_acum)


def plan_turno(D):
    """Los 4 pedidos del turno (sim_datos.json): 1 sale R5a → descarga; 2 entra carga → L11b; 3 sale R9b → descarga;
    4 entra carga → L3a. Arranca donde el turno (x 9.3, uñas hacia −x), pero sobre la línea R."""
    P = Planificador((9.305 - X0, YCAR['R'], math.pi), 'R')
    P.bahia('R', slot_x(5, 'a'), 'toma', 'R5a')
    P.bahia('R', SLOT_DESCARGA, 'deja', 'descarga')
    P.vuelta()
    P.bahia('R', SLOT_CARGA, 'toma', 'carga')
    P.cambio('L', slot_x(11, 'b'))
    P.bahia('L', slot_x(11, 'b'), 'deja', 'L11b')
    P.cambio('R', slot_x(9, 'b'))
    P.bahia('R', slot_x(9, 'b'), 'toma', 'R9b')
    P.vuelta()
    P.bahia('R', SLOT_DESCARGA, 'deja', 'descarga')
    P.vuelta()
    P.bahia('R', SLOT_CARGA, 'toma', 'carga')
    P.cambio('L', slot_x(3, 'a'))
    P.bahia('L', slot_x(3, 'a'), 'deja', 'L3a')
    D2, s = P.cerrar(D)
    return D2, s, P


def cortes_turno():
    return cortes_de(maniobras())


# ── el turno por carril, con las llaves, el supervisor y fallas ───────────────────────────────────────────────
def correr_turno(odo=True, aruco=False, linea=True, lidar=False, semilla=0, sup=False, falla=None, real_dx=0.0,
                 real_dy=0.0, hasta=None, t_falla=200.0, icp=True):
    """falla: None · 'patina' o 'patina:1.10' (a los t_falla s de plan, en tránsito, el equipo se corre 40 cm, o lo que
    diga, sin que la rueda lo mida) · 'cinta_rota' (la cinta de verdad tiene un hueco de 25 cm, en x 3.75–4.00, que el mapa no tiene) ·
    'cinta_tapada' (el primer corte de la línea R pasado x = 15 se volvió a tapar con cinta)."""
    import lidar as LD
    import supervisor as SV
    D = N.cargar()
    D2, s_acum, P = plan_turno(D)
    cortes = cortes_turno()
    mapa = LN.Linea(cortes, X0)
    real = LN.Linea(cortes, X0, dx=real_dx, dy=real_dy)
    if falla in ('cinta_rota', 'cinta_tapada'):
        cr = {l: [list(c) for c in cortes[l]] for l in 'LR'}
        if falla == 'cinta_rota':                # un hueco nuevo de 25 cm en el medio del tramo de cinta más largo de
            cr['R'].append([3.745 - X0, 3.995 - X0])     # la línea R entre la descarga y R7 (3.49–4.25 del turno)
            cr['R'].sort()
        else:                                    # el primer corte de la línea R pasado x = 15 del turno, tapado
            k = next(i for i, c in enumerate(cr['R']) if c[0] > 15.0 - X0)
            cr['R'].pop(k)
        real = LN.Linea(cr, X0, dx=real_dx, dy=real_dy)
    c = LN.CorridaLinea(D2, s_acum, odo, aruco, linea, semilla, real, mapa)
    if lidar:
        c.est.lidar = icp                         # icp=False: el L2 solo cuenta postes (no localiza)
        S_mapa = LD.segmentos(LD.rectangulos())
        S_real = LD.segmentos(LD.rectangulos(), dx=real_dx)
        rng_l = np.random.default_rng(1000 + semilla)
    q0 = c.planta.q
    cont = LD.Contador(D['geo']['postes'], q0[0] + LD.MONTAJE_X * math.cos(q0[2])) if lidar else None
    S = SV.Supervisor(mapa if linea else None, D['geo']['postes'] if lidar else None) if sup else None
    if S is not None:
        orig = c.ejec.mando

        def mando(*a, **k):
            v, d, r = orig(*a, **k)
            return (0.0 if S.perdido else v), d, r
        c.ejec.mando = mando
    T = hasta or c.plan.T_FIN
    lleg, e_est, m_min, ant, k = [], 0.0, 9.0, None, 0
    hecho_falla, t_f, s_f, s_tot = False, None, None, 0.0
    lleg_desp = []
    while not c.ejec.fin and c.t < 3 * T and c.ejec.S_t() < T:
        q_ant = c.planta.q
        r = c.paso()
        k += 1
        s_tot += math.hypot(c.planta.q[0] - q_ant[0], c.planta.q[1] - q_ant[1])
        if falla and falla.startswith('patina') and not hecho_falla and c.ejec.S_t() > t_falla \
                and r['etapa'] == 'TRANSITO' and abs(c.planta.v) > 0.5:
            x, y, th = c.planta.q
            salto = float(falla.split(':')[1]) if ':' in falla else 0.40
            c.planta.q = (x + salto * math.copysign(1, c.planta.v) * math.cos(th), y, th)
            hecho_falla, t_f, s_f = True, c.t, s_tot
        if falla in ('cinta_rota', 'cinta_tapada') and t_f is None:
            t_f, s_f = 0.0, 0.0
        if aruco and k % 5 == 0:
            for nom, mid, z, R in N.aruco_geometrico(c.planta.q, c.M, c.cams, c.rng):
                c.est.marca(z, R)
        if lidar and k % 5 == 0:
            q = c.planta.q
            scan = LD.escanear(q, S_real, rng_l, cargado=r['c'])
            cont.paso(scan, c.est.pose[2])
            res = LD.icp(scan, c.est.pose, S_mapa) if icp else None
            if res is not None:
                c.est.ekf.update_aruco(res[0], res[1])
            if S is not None:
                S.conteo(c.t, cont, c.est.pose)
        if S is not None:
            S.linea(c.t, c.sensor, c.est.pose, r['etapa'], c.ds) if c.sensor else S.linea(c.t, _Nada, c.est.pose, r['etapa'], c.ds)
            if S.perdido and S.t is not None and c.t > S.t + 3.0:
                break
        q, e = c.planta.q, c.est.pose
        e_est = max(e_est, math.hypot(q[0] - e[0], q[1] - e[1]))
        if k % 5 == 0:
            m_min = min(m_min, c.margen(q, r['c'], 'APROXIMA' if r['etapa'] == 'ELEVA' else r['etapa'])[0])
        if r['etapa'] == 'EXTIENDE' and ant != 'EXTIENDE':
            ll = c.llegada(r) + (abs(math.degrees(envolver(e[2] - q[2]))),)
            lleg.append(ll)
            if t_f is not None and c.t > t_f:
                lleg_desp.append(ll)
        ant = r['etapa']
    out = dict(lleg=lleg, lleg_desp=lleg_desp, e_est=e_est, m_min=m_min, t=c.t, fin=c.ejec.fin or c.ejec.S_t() >= T - 1e-6,
               t_falla=t_f,
               perdido=None if S is None else (S.estado, S.razon, S.t), s_falla=s_f, s_tot=s_tot,
               bordes=getattr(c.sensor, 'n_bordes', 0), bordes_rech=getattr(c.sensor, 'n_bordes_rechazados', 0),
               sin_asociar=getattr(c.sensor, 'n_sin_asociar', 0))
    if S is not None and S.perdido:
        out['s_hasta_parar'] = s_tot - (s_f or 0.0)
    return out


class _Nada:
    lect, evento = None, None


def _uno(args):
    nombre, kw = args
    return nombre, kw.get('semilla', 0), correr_turno(**kw)


def tabla(casos, semillas=(0, 1, 2)):
    from multiprocessing import Pool
    trabajos = [(n, dict(kw, semilla=s)) for n, kw in casos for s in semillas]
    with Pool(min(len(trabajos), max(1, os.cpu_count() - 2))) as pool:
        res = pool.map(_uno, trabajos)
    filas = []
    for n, kw in casos:
        rs = [r for nn, _, r in res if nn == n]
        L = np.array(sum((r['lleg'] for r in rs), [])).reshape(-1, 4)
        f = dict(nombre=n, n=len(L), fuera=int((L[:, 0] > N.REQ_LAT).sum()) if len(L) else 0,
                 lat_max=100 * L[:, 0].max() if len(L) else float('nan'),
                 lat_med=100 * np.median(L[:, 0]) if len(L) else float('nan'),
                 punta_max=100 * L[:, 1].max() if len(L) else float('nan'),
                 rumbo_cree=L[:, 3].max() if len(L) else float('nan'),
                 cree_max=100 * max(r['e_est'] for r in rs), margen=100 * min(r['m_min'] for r in rs),
                 completos=sum(r['fin'] for r in rs), perdidos=[r['perdido'] for r in rs],
                 bordes=np.mean([r['bordes'] for r in rs]), bordes_rech=sum(r['bordes_rech'] for r in rs),
                 sin_asociar=sum(r['sin_asociar'] for r in rs), crudo=rs)
        filas.append(f)
        print(f"  {n:46s} llegadas {f['n']:2d} · fuera de ±4.5 {f['fuera']} · uñas máx {f['lat_max']:5.1f} cm (mediana "
              f"{f['lat_med']:.1f}) · punta máx {f['punta_max']:5.1f} · cree vs real máx {f['cree_max']:6.1f} cm · "
              f"margen mín {f['margen']:6.1f} cm · turnos completos {f['completos']}/{len(rs)} · bordes por turno "
              f"{f['bordes']:.0f} (rechazados {f['bordes_rech']}, sin asociar {f['sin_asociar']})", flush=True)
        for r in rs:
            if r['perdido'] and r['perdido'][0] == 'PERDIDO':
                tf = r['t_falla']
                extra = '' if tf is None else (f" · {r['perdido'][2] - tf:.1f} s y {100 * r.get('s_hasta_parar', 0):.0f} cm "
                                                f"después de la falla")
                print(f"      PERDIDO a los {r['perdido'][2]:.1f} s: {r['perdido'][1]}{extra} · llegadas después de la "
                      f"falla: {len(r['lleg_desp'])}")
            elif r['t_falla'] is not None and r['t_falla'] > 0 or (r['t_falla'] == 0.0):
                ld = np.array(r['lleg_desp']).reshape(-1, 4)
                print(f"      sin PERDIDO · llegadas después de la falla: {len(ld)}, uñas máx "
                      f"{100 * ld[:, 0].max() if len(ld) else float('nan'):.1f} cm, punta máx "
                      f"{100 * ld[:, 1].max() if len(ld) else float('nan'):.1f} cm")
    return filas


if __name__ == '__main__':
    if '--cortes' in sys.argv:
        c_html = LN.calcular_cortes()
        resumen(c_html, 'regla de linea.html (θ = 0, dos zonas)')
        escribir(c_html, SALIDA_HTML, 'la regla de sim/linea.html (solo θ = 0)')
        c = cortes_turno()
        resumen(c, 'turno (los dos sentidos, VUELTA, zona del hueco)')
        escribir(c, SALIDA, 'las maniobras del turno por carril, en los dos sentidos')
        print('→', SALIDA, 'y', SALIDA_HTML)
    elif '--prueba' in sys.argv:
        print('el turno por carril (3 semillas): las llaves', flush=True)
        tabla([('solo odometría', dict(odo=True, linea=False)),
               ('odometría + ArUco', dict(odo=True, aruco=True, linea=False)),
               ('odometría + línea', dict(odo=True, linea=True)),
               ('odometría + LiDAR', dict(odo=True, linea=False, lidar=True)),
               ('odometría + línea + LiDAR', dict(odo=True, linea=True, lidar=True)),
               ('odometría + línea + LiDAR + ArUco', dict(odo=True, aruco=True, linea=True, lidar=True)),
               ('CONTROL línea 5 cm de lado (odo + línea)', dict(odo=True, linea=True, real_dy=0.05)),
               ('CONTROL cortes 5 cm a lo largo (odo + línea)', dict(odo=True, linea=True, real_dx=0.05))])
    elif '--perdido' in sys.argv:
        print('PERDIDO: sin falla (no tiene que saltar) y con fallas (tiene que parar)', flush=True)
        tabla([('sin falla, odo + línea + supervisor', dict(linea=True, sup=True)),
               ('sin falla, odo + línea + LiDAR + supervisor', dict(linea=True, lidar=True, sup=True)),
               ('sin falla, odo + L2 SOLO CONTANDO + supervisor', dict(linea=False, lidar=True, icp=False, sup=True)),
               ('PATINA 40 cm, odo + línea, SIN supervisor', dict(linea=True, falla='patina')),
               ('PATINA 40 cm, odo + línea + supervisor', dict(linea=True, sup=True, falla='patina')),
               ('PATINA 40 cm, odo + LiDAR + supervisor', dict(linea=False, lidar=True, sup=True, falla='patina')),
               ('PATINA 1.10 m (alias IBC), odo + LiDAR + supervisor', dict(linea=False, lidar=True, sup=True,
                                                                          falla='patina:1.10')),
               ('PATINA 2.47 m (un poste), odo + LiDAR, SIN supervisor', dict(linea=False, lidar=True,
                                                                             falla='patina:2.47')),
               ('PATINA 2.47 m (un poste), odo + LiDAR + supervisor', dict(linea=False, lidar=True, sup=True,
                                                                           falla='patina:2.47')),
               ('CINTA ROTA, odo + línea + supervisor', dict(linea=True, sup=True, falla='cinta_rota')),
               ('CINTA TAPADA, odo + línea + supervisor', dict(linea=True, sup=True, falla='cinta_tapada'))])
    elif '--plan' in sys.argv:
        D2, s, P = plan_turno(N.cargar())
        print(' · '.join(P.eventos))
        print(f"{len(D2['S'])} filas, {s[-1]:.1f} m de rueda, {D2['S'][-1][0]:.0f} s de plan (el turno de sim_datos.json: "
              f"{N.cargar()['S'][-1][0]:.0f} s)")
    else:
        print(__doc__)
